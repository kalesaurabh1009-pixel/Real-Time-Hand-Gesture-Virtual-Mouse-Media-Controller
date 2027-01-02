"""
Decides what each gesture does.

A gesture counts only after it has been steady for a short moment. Fist, little
finger, three fingers and open palm act once, and act again only after the hand
has shown something else.
"""

import config
import gestures as g
from gestures import GestureReader, Hand
from media_controller import MediaController
from mouse_controller import MouseController

# Seconds a new gesture must be steady before it takes over
STEADY = {
    g.LEFT_PINCH: 0.03,
    g.MOVE: 0.05,
    g.RIGHT_PINCH: 0.06,
    g.NONE: 0.06,
    g.SCROLL: 0.08,
    g.PALM: 0.10,
    g.FIST: 0.10,
    g.LITTLE: 0.10,
    g.THREE: 0.10,
    g.VOLUME: 0.15,
}
MEDIA_KEYS = {
    g.FIST: ("play_pause", "PLAY / PAUSE"),
    g.LITTLE: ("mute", "MUTE ON / OFF"),
    g.THREE: ("next_track", "NEXT TRACK"),
}
SAME_GESTURE = 0.35     # a gesture that flickers for less than this is still the same one


class GestureController:
    def __init__(self, mouse=None, media=None):
        self.mode = "MOUSE"
        self.mouse = mouse or MouseController()
        self.media = media or MediaController()
        self.reader = GestureReader()
        self.text = ""                   # what the bottom bar shows
        self.palm_progress = 0.0         # 0 to 1 while an open palm is held
        self.gap = None                  # thumb-index gap while the volume gesture is used
        self.note, self.note_until = "", 0.0
        self.quiet_until = 0.0           # no media key before this time
        self.last_time = self.last_seen = None
        self._start_fresh()

    def _start_fresh(self):
        self.reader.reset()
        self.active = self.candidate = g.NONE
        self.active_since = self.candidate_since = 0.0
        self.is_new = False              # True for the first picture of a gesture
        self.done = False                # this gesture has already done its one action
        self.used, self.used_time = g.NONE, -10.0
        self.palm_progress, self.gap = 0.0, None

    # ------------------------------------------------------------------ input
    def update(self, points, size, now):
        """Call once for every camera picture. points is None when there is no hand."""
        dt = 0.033 if self.last_time is None else min(max(now - self.last_time, 0.001), 0.2)
        self.last_time = now
        if points is None:
            self._no_hand(now)
        else:
            self.last_seen = now
            hand = Hand(points)
            self._choose(self.reader.read(hand, self.mode), now)
            if self.mode == "MOUSE":
                self.text = self._mouse_mode(hand, size, now)
            else:
                self.text = self._media_mode(hand, now, dt)
        if now < self.note_until:
            self.text = self.note
        return self.text

    def switch_mode(self, now):
        """Changes between mouse and media mode (open palm or the M key)."""
        self._stop_everything()
        self.mode = "MEDIA" if self.mode == "MOUSE" else "MOUSE"
        self._say(f"{self.mode} MODE", now, 1.2)
        self.quiet_until = now + 0.5     # the hand is still closing after the palm

    def close(self):
        self._stop_everything()
        self.mouse.glide.stop()

    # ------------------------------------------------------------- which gesture
    def _choose(self, seen, now):
        """Changes the active gesture only when a new one stays for a moment."""
        if seen != self.candidate:
            self.candidate, self.candidate_since = seen, now
        if seen == self.active or now - self.candidate_since < STEADY[seen] - 0.002:
            return
        if self.active == g.LEFT_PINCH:
            self.mouse.release()
        elif self.active == g.SCROLL:
            self.mouse.stop_scroll()
        elif self.active == g.VOLUME:
            self.media.stop_volume()
            self.gap = None
        self.palm_progress = 0.0
        self.active, self.active_since, self.is_new = seen, now, True
        self.done = seen == self.used and now - self.used_time < SAME_GESTURE

    def _mark_used(self, now):
        self.done, self.used, self.used_time = True, self.active, now

    def _no_hand(self, now):
        self.text = ""
        if self.last_seen is not None and now - self.last_seen > config.LOST_HAND_GRACE:
            self._stop_everything()
            self.last_seen = None

    def _stop_everything(self):
        self.mouse.reset()
        self.media.stop_volume()
        self._start_fresh()

    def _say(self, text, now, seconds):
        self.note, self.note_until = text, now + seconds

    # ------------------------------------------------------------- what it does
    def _mouse_mode(self, hand, size, now):
        mouse = self.mouse
        mouse.look(hand, size, now)
        is_new, self.is_new = self.is_new, False
        if self.active == g.LEFT_PINCH:
            if is_new:
                mouse.press()
            return "DRAGGING" if mouse.hold() else "LEFT CLICK"
        if self.candidate != self.active:
            return self.text             # the hand is changing: keep the cursor still
        if self.active == g.RIGHT_PINCH:
            if is_new:
                mouse.right_click()
            return "RIGHT CLICK"
        if self.active == g.SCROLL:
            return {1: "SCROLLING UP", -1: "SCROLLING DOWN", 0: "SCROLL READY"}[mouse.scroll()]
        if self.active == g.MOVE:
            mouse.move()
            return "CURSOR MOVING"
        return self._open_palm(now) if self.active == g.PALM else ""

    def _media_mode(self, hand, now, dt):
        if self.active == g.PALM:
            return self._open_palm(now)
        if self.active == g.VOLUME:
            if self.candidate != g.VOLUME:
                return self.text
            self.gap = hand.index_gap
            return {1: "VOLUME UP", -1: "VOLUME DOWN", 0: "VOLUME STAYS"}[self.media.volume(self.gap, dt)]
        if self.active in MEDIA_KEYS:
            action, label = MEDIA_KEYS[self.active]
            held = now - self.active_since + STEADY[self.active]
            if not self.done and held >= config.MEDIA_HOLD and now >= self.quiet_until:
                getattr(self.media, action)()
                self._say(label, now, 0.8)
                self.done = True
            if self.done:
                self._mark_used(now)
                return label
        return ""

    def _open_palm(self, now):
        if self.done:                    # mode has changed: wait until the palm is taken away
            self._mark_used(now)
            return f"{self.mode} MODE"
        self.palm_progress = min(1.0, (now - self.active_since) / config.PALM_HOLD)
        if self.palm_progress < 1.0:
            return "HOLD PALM TO SWITCH MODE"
        self.switch_mode(now)
        self.active = self.candidate = g.PALM
        self._mark_used(now)
        return self.note
