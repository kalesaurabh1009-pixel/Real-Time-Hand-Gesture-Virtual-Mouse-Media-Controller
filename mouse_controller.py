"""
Cursor, clicks, dragging and scrolling.

- The cursor is smoothed by speed: steady when the hand is still, direct when it moves.
- A small thread glides the cursor 120 times a second between two camera pictures.
- When you pinch, the fingertip moves too. The click still lands where you were
  pointing before the finger started to bend.
"""

import math
import sys
import threading
import time
from collections import deque

import numpy as np
import pyautogui

import config

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.0

IS_WINDOWS = sys.platform.startswith("win")
WHEEL_STEP = 120 if IS_WINDOWS else 1      # Windows counts one wheel step as 120
if IS_WINDOWS:
    import ctypes

INDEX_KNUCKLE, INDEX_TIP = 5, 8


def set_cursor(x, y):
    if IS_WINDOWS:
        ctypes.windll.user32.SetCursorPos(x, y)
    else:
        pyautogui.moveTo(x, y)


class SmoothPoint:
    """One Euro filter for a point: less smoothing when it moves faster."""

    def __init__(self):
        self.value = None

    def reset(self, value=None, now=0.0):
        self.value = None if value is None else np.array(value, float)
        self.raw = self.value
        self.speed = np.zeros(2)
        self.time = now

    def __call__(self, value, now):
        value = np.array(value, float)
        if self.value is None:
            self.reset(value, now)
            return self.value
        dt = min(max(now - self.time, 0.001), 0.2)
        self.time = now
        self.speed += self._share(config.SMOOTH_SPEED_CUTOFF, dt) * ((value - self.raw) / dt - self.speed)
        self.raw = value
        cutoff = config.SMOOTH_MIN_CUTOFF + config.SMOOTH_BETA * math.hypot(*self.speed)
        self.value = self.value + self._share(cutoff, dt) * (value - self.value)
        return self.value

    def ahead(self, seconds):
        """Where the point will be in a moment. Only fast, steady movement counts."""
        speed = math.hypot(*self.speed)
        sure = min(max((speed - 150) / 600, 0.0), 1.0)
        return self.value + self.speed * seconds * sure

    @staticmethod
    def _share(cutoff, dt):
        return 1.0 / (1.0 + 1.0 / (2 * math.pi * cutoff * dt))


class CursorGlide(threading.Thread):
    """Moves the real cursor smoothly to the newest target, and rests when there is none."""

    def __init__(self):
        super().__init__(daemon=True)
        self._lock = threading.Lock()
        self._wake = threading.Event()
        self._target = self._spot = self._shown = None
        self._running = True

    def go_to(self, spot):
        with self._lock:
            if self._target is None:
                self._spot = np.array(pyautogui.position(), float)   # start from the real cursor
                self._shown = None
            self._target = np.array(spot, float)
        self._wake.set()

    def jump(self, spot):
        """Puts the cursor there at once (used for clicks) and stops gliding."""
        with self._lock:
            self._target = None
            set_cursor(int(round(spot[0])), int(round(spot[1])))

    def rest(self):
        """Lets go of the cursor, so the normal mouse works too."""
        with self._lock:
            self._target = None

    def step(self, dt):
        with self._lock:
            if self._target is None:
                return False
            self._spot = self._spot + (self._target - self._spot) * (1 - math.exp(-dt / config.CURSOR_GLIDE))
            arrived = np.abs(self._target - self._spot).max() < 0.4
            if arrived:
                self._spot = self._target
            shown = (int(round(self._spot[0])), int(round(self._spot[1])))
            if shown != self._shown:
                set_cursor(*shown)
                self._shown = shown
            if arrived:
                self._target = None
            return not arrived

    def run(self):
        if IS_WINDOWS:
            ctypes.windll.winmm.timeBeginPeriod(1)      # exact short waits
        before = time.perf_counter()
        while self._running:
            now = time.perf_counter()
            moving = self.step(min(now - before, 0.05))
            before = now
            if moving:
                time.sleep(1.0 / config.CURSOR_RATE)
            else:
                self._wake.wait(0.5)
                self._wake.clear()
                before = time.perf_counter() - 1.0 / config.CURSOR_RATE
        if IS_WINDOWS:
            ctypes.windll.winmm.timeEndPeriod(1)

    def stop(self):
        self._running = False
        self._wake.set()


class MouseController:
    def __init__(self):
        self.screen = np.array(pyautogui.size(), float)
        self.glide = CursorGlide()
        self.smooth = SmoothPoint()
        self.holding = False             # left button is down
        self.dragging = False
        self.time = 0.0
        self.released = -10.0            # when the left button was let go
        self.last_click = None           # (time, spot) of the last click that was not a drag
        self.reset()

    def start(self):
        self.glide.start()

    def reset(self):
        """Forgets the hand. Called when the hand is gone or the mode changes."""
        self.release()
        self.smooth.reset()
        self.glide.rest()
        self.spot = None                 # where the cursor is meant to be
        self.waiting = False             # True while the cursor waits for the fingers
        self.wait_end = self.next_wait = 0.0
        self.offset = np.zeros(2)        # fades out after the cursor has waited
        self.history = deque(maxlen=40)  # (time, index gap, middle gap, spot, knuckle)
        self.seen = False
        self.stop_scroll()

    # ------------------------------------------------------------- the hand
    def look(self, hand, size, now):
        """Takes in the newest hand picture. Must be called once for every picture."""
        self.dt = min(max(now - self.time, 0.001), 0.2) if self.seen else 0.033
        self.time, self.seen = now, True
        self.size = np.array(size, float)
        self.palm = hand.palm
        self.tip = np.array(hand.points[INDEX_TIP], float)
        self.knuckle = np.array(hand.points[INDEX_KNUCKLE], float)
        self.history.append((now, hand.index_gap, hand.middle_gap, self.spot, self.knuckle))

    def _to_screen(self, point):
        low = np.array([config.ZONE_LEFT, config.ZONE_TOP])
        high = np.array([config.ZONE_RIGHT, config.ZONE_BOTTOM])
        return (point / self.size - low) / (high - low) * self.screen

    def _on_screen(self, spot):
        return np.clip(spot, 0, self.screen - 1)

    def _pinching(self):
        """True while thumb and index quickly close (or open after a click) and the hand stays."""
        gap = self.history[-1][1]
        opens = self.time - self.released < 0.35
        for when, earlier, _, _, place in self.history:
            if self.time - when <= 0.14:
                stays = math.hypot(*(self.knuckle - place)) < 0.22 * self.palm
                return stays and (earlier - gap > 0.10 or (opens and gap - earlier > 0.10))
        return False

    def _opening(self):
        """True when a closed pinch has just begun to open."""
        recent = [entry[1] for entry in self.history if self.time - entry[0] < 0.4]
        return self.history[-1][1] > min(recent) + 0.06

    def _spot_before_pinch(self, finger):
        """Where the cursor was before this finger (1 = index, 2 = middle) began to bend."""
        recent = [entry for entry in self.history if self.time - entry[0] < 0.6 and entry[3] is not None]
        if not recent:
            return self._on_screen(self._to_screen(self.tip))
        widest = max(entry[finger] for entry in recent)
        spot = next(entry[3] for entry in reversed(recent) if entry[finger] >= 0.92 * widest)
        if self.last_click is not None:
            when, place = self.last_click
            if self.time - when < config.DOUBLE_CLICK_TIME and math.hypot(*(spot - place)) < 0.05 * self.screen[0]:
                return place             # a quick second pinch hits the same spot: double click
        return spot

    # ------------------------------------------------------------- actions
    def move(self):
        """Cursor follows the fingertip. It waits while the fingers close or open for a pinch."""
        if self._wait_for_fingers():
            self.glide.go_to(self.spot)
            return
        target = self._to_screen(self.tip)
        if self.waiting:                 # go on from here without a jump
            self.waiting = False
            self.offset = self.spot - target
            self.smooth.reset(self.spot, self.time)
        self.offset = self.offset * math.exp(-self.dt / 0.10)
        self._follow(target + self.offset)

    def _wait_for_fingers(self):
        if self.spot is None or not self._pinching():
            return False
        if not self.waiting:
            if self.time < self.next_wait:
                return False
            self.waiting, self.wait_end = True, self.time + 0.30
            self.next_wait = self.time + 0.80        # a wobbling thumb cannot hold the cursor
            self.spot = self._spot_before_pinch(1)
        return self.time < self.wait_end

    def _follow(self, target):
        self.spot = self._on_screen(self.smooth(target, self.time))
        self.glide.go_to(self._on_screen(self.smooth.ahead(config.CURSOR_AHEAD)))

    def press(self):
        """Thumb and index have just met: left button down."""
        self.spot = self._spot_before_pinch(1)
        self.press_knuckle = self.knuckle
        self.glide.jump(self.spot)
        pyautogui.mouseDown(button="left")
        self.holding, self.dragging = True, False

    def hold(self):
        """Pinch goes on. The cursor stays still until the whole hand moves: then it drags."""
        if self._opening():              # letting go: no last-moment movement
            return self.dragging
        if not self.dragging:
            if math.hypot(*(self.knuckle - self.press_knuckle)) < config.DRAG_START * self.palm:
                return False
            self.dragging = True
            self.press_spot = self.spot
            self.smooth.reset(self.spot, self.time)
        # The knuckle moves only with the whole hand, so bending a finger does not disturb the drag.
        moved = self._to_screen(self.knuckle) - self._to_screen(self.press_knuckle)
        self._follow(self.press_spot + moved)
        return True

    def release(self):
        if not self.holding:
            return
        if self.dragging:
            self.glide.jump(self.spot)   # the drop must happen exactly here
        pyautogui.mouseUp(button="left")
        self.last_click = None if self.dragging else (self.time, self.spot)
        self.holding = self.dragging = False
        self.released = self.time
        self._wait_after_click()

    def right_click(self):
        self.spot = self._spot_before_pinch(2)
        self.glide.jump(self.spot)
        pyautogui.click(button="right")
        self.last_click = None
        self._wait_after_click()

    def _wait_after_click(self):
        self.waiting, self.wait_end, self.next_wait = True, self.time + 0.30, 0.0

    def scroll(self):
        """Moves the page with the hand. Returns 1 for up, -1 for down, 0 for no movement."""
        if self.scroll_y is not None:
            self.scroll_part += (self.scroll_y - self.knuckle[1]) / self.palm / config.SCROLL_STEP
        self.scroll_y = self.knuckle[1]
        steps = int(self.scroll_part)
        if steps:
            self.scroll_part -= steps
            pyautogui.scroll(steps * WHEEL_STEP)
        return (steps > 0) - (steps < 0)

    def stop_scroll(self):
        self.scroll_y = None
        self.scroll_part = 0.0
