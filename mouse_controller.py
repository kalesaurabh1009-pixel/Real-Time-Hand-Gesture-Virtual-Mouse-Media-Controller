"""
High-Performance Mouse Controller Module.
Implements Windows Native SetCursorPos for zero-latency pointer glide,
velocity-adaptive smoothing to eliminate lag while preventing hand tremors,
and non-blocking click / drag / scroll dispatchers.
"""

import sys
import time
import math
import numpy as np
import pyautogui
import config

# Configure PyAutoGUI for maximum speed
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.0

# Detect Windows platform for ultra-fast native cursor positioning
IS_WINDOWS = sys.platform.startswith("win")
if IS_WINDOWS:
    import ctypes
    user32 = ctypes.windll.user32


class MouseController:
    """
    Translates hand coordinates and gestures into OS-level mouse commands
    with zero-latency native cursor dispatch and velocity-adaptive smoothing.
    """

    def __init__(self):
        self.screen_w = config.SCREEN_WIDTH
        self.screen_h = config.SCREEN_HEIGHT
        self.margin_x = getattr(config, "FRAME_REDUCTION_X", 65)
        self.margin_y = getattr(config, "FRAME_REDUCTION_Y", 50)
        self.cam_w = config.CAM_WIDTH
        self.cam_h = config.CAM_HEIGHT

        # Position tracking for adaptive smoothing
        self.prev_x = self.screen_w // 2
        self.prev_y = self.screen_h // 2
        self.curr_x = self.prev_x
        self.curr_y = self.prev_y

        # Timing and state trackers
        self.last_left_click = 0.0
        self.last_right_click = 0.0
        self.last_scroll_time = 0.0
        self.pinch_start_time = 0.0
        self.is_dragging = False
        self.prev_scroll_y = None

    def move_cursor(self, raw_x, raw_y):
        """
        Maps camera coordinates to monitor resolution using asymmetric margin interpolation
        and applies velocity-adaptive smoothing for instant tracking without lag.

        :param raw_x: X coordinate of index fingertip in camera frame
        :param raw_y: Y coordinate of index fingertip in camera frame
        :return: (screen_x, screen_y) mapped screen coordinates
        """
        # Interpolate from active camera rectangle to monitor resolution
        target_x = np.interp(
            raw_x,
            (self.margin_x, self.cam_w - self.margin_x),
            (0, self.screen_w),
        )
        target_y = np.interp(
            raw_y,
            (self.margin_y, self.cam_h - self.margin_y),
            (0, self.screen_h),
        )

        # Calculate movement distance in this frame
        dx = target_x - self.prev_x
        dy = target_y - self.prev_y
        dist = math.hypot(dx, dy)

        # Velocity-Adaptive Smoothing:
        # Fast hand movement -> Low smoothing (1.3) = Zero lag, moves freely across screen
        # Slow hand movement -> Higher smoothing (3.2) = Steady precision for targeting
        if dist > 35:
            smooth_factor = config.SMOOTHING_FAST
        elif dist > 12:
            t = (dist - 12) / (35 - 12)
            smooth_factor = config.SMOOTHING_SLOW - t * (config.SMOOTHING_SLOW - config.SMOOTHING_FAST)
        else:
            smooth_factor = config.SMOOTHING_SLOW

        # Smooth position
        new_x = self.prev_x + dx / smooth_factor
        new_y = self.prev_y + dy / smooth_factor

        self.curr_x = new_x
        self.curr_y = new_y
        self.prev_x = new_x
        self.prev_y = new_y

        # Clamp safely within monitor boundaries
        clamped_x = int(np.clip(self.curr_x, 0, self.screen_w - 1))
        clamped_y = int(np.clip(self.curr_y, 0, self.screen_h - 1))

        # Use native Windows SetCursorPos for zero-latency hardware cursor placement
        if IS_WINDOWS:
            user32.SetCursorPos(clamped_x, clamped_y)
        else:
            pyautogui.moveTo(clamped_x, clamped_y)

        return clamped_x, clamped_y

    def left_click(self):
        """
        Triggers an OS-level Left Click if cooldown has elapsed.
        :return: True if click was triggered, False otherwise
        """
        now = time.time()
        if now - self.last_left_click >= config.CLICK_COOLDOWN:
            pyautogui.click(button="left")
            self.last_left_click = now
            return True
        return False

    def right_click(self):
        """
        Triggers an OS-level Right Click if cooldown has elapsed.
        :return: True if click was triggered, False otherwise
        """
        now = time.time()
        if now - self.last_right_click >= config.CLICK_COOLDOWN:
            pyautogui.rightClick()
            self.last_right_click = now
            return True
        return False

    def double_click(self):
        """
        Triggers an OS-level Double Click if cooldown has elapsed.
        :return: True if double click triggered, False otherwise
        """
        now = time.time()
        if now - self.last_left_click >= config.CLICK_COOLDOWN:
            pyautogui.doubleClick()
            self.last_left_click = now
            return True
        return False

    def update_drag_state(self, is_pinched):
        """
        Manages drag-and-drop state. If pinch is held longer than DRAG_HOLD_DELAY,
        mouse down is triggered until the pinch is released.

        :param is_pinched: Boolean indicating if thumb & index are pinched
        :return: Current drag state (True if currently dragging)
        """
        now = time.time()

        if is_pinched:
            if self.pinch_start_time == 0.0:
                self.pinch_start_time = now
            elif now - self.pinch_start_time >= config.DRAG_HOLD_DELAY and not self.is_dragging:
                pyautogui.mouseDown()
                self.is_dragging = True
        else:
            if self.is_dragging:
                pyautogui.mouseUp()
                self.is_dragging = False
            self.pinch_start_time = 0.0

        return self.is_dragging

    def scroll(self, current_y):
        """
        Performs continuous window scrolling based on vertical hand movement.

        :param current_y: Current vertical coordinate of fingers
        :return: Integer direction (1 for UP, -1 for DOWN, 0 for idle)
        """
        now = time.time()
        if self.prev_scroll_y is None:
            self.prev_scroll_y = current_y
            return 0

        dy = self.prev_scroll_y - current_y  # Inverted: moving hand UP means positive dy
        direction = 0

        if now - self.last_scroll_time >= config.SCROLL_COOLDOWN:
            if dy > config.SCROLL_SENSITIVITY:  # Hand moved UP -> Scroll UP
                pyautogui.scroll(config.SCROLL_SPEED_MULTIPLIER)
                self.last_scroll_time = now
                self.prev_scroll_y = current_y
                direction = 1
            elif dy < -config.SCROLL_SENSITIVITY:  # Hand moved DOWN -> Scroll DOWN
                pyautogui.scroll(-config.SCROLL_SPEED_MULTIPLIER)
                self.last_scroll_time = now
                self.prev_scroll_y = current_y
                direction = -1

        return direction

    def reset_scroll(self):
        """Resets scroll reference position when exiting scroll mode."""
        self.prev_scroll_y = None
