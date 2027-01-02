"""
Everything drawn on top of the camera picture: top bar, bottom bar, active zone,
help card, volume meter and the open-palm ring.
"""

import cv2
import numpy as np

import config
from hand_detector import draw_hand

FONT = cv2.FONT_HERSHEY_SIMPLEX

HELP = {
    "MOUSE": (
        "MOUSE GESTURES",
        "Index finger up: move cursor",
        "Thumb + index pinch: left click",
        "Pinch and move hand: drag",
        "Two quick pinches: double click",
        "Thumb + middle pinch: right click",
        "Index + middle together: scroll",
        "Hold open palm: media mode",
    ),
    "MEDIA": (
        "MEDIA GESTURES",
        "Thumb + index wide: volume up",
        "Thumb + index close: volume down",
        "Fist: play / pause",
        "Little finger up: mute on / off",
        "Three fingers up: next track",
        "Hold open palm: mouse mode",
    ),
}


def text_width(text, scale, thick=1):
    return cv2.getTextSize(text, FONT, scale, thick)[0][0]


def write(frame, text, x, y, scale, color, thick=1):
    cv2.putText(frame, text, (int(x), int(y)), FONT, scale, color, thick, cv2.LINE_AA)


def shade(frame, x1, y1, x2, y2, strength, color=config.COLOR_DARK):
    """Darkens only this part of the picture (much cheaper than copying all of it)."""
    part = frame[y1:y2, x1:x2]
    cover = np.full_like(part, color)
    cv2.addWeighted(part, 1 - strength, cover, strength, 0, part)


class UIHud:
    def __init__(self):
        self.show_help = config.SHOW_HELP_OVERLAY

    def toggle_help(self):
        self.show_help = not self.show_help

    def draw(self, frame, control, points, hand_name, fps, warning=""):
        height, width = frame.shape[:2]
        if config.SHOW_ACTIVE_BOX and control.mode == "MOUSE":
            self._zone(frame, width, height)
        if self.show_help:
            self._help(frame, control.mode, 0.80 if points is None else 0.55)
        if points is not None and config.SHOW_LANDMARKS:
            draw_hand(frame, points)         # on top of the help card, so the hand stays visible
        if control.mode == "MEDIA":
            self._volume(frame, width, height, control.gap)
        if control.palm_progress > 0:
            self._ring(frame, width // 2, height // 2, control.palm_progress)
        self._top(frame, width, control.mode, fps)
        self._bottom(frame, width, height, control.text, hand_name)
        if warning:
            self._warning(frame, width, height, warning)

    # ------------------------------------------------------------------ parts
    @staticmethod
    def _zone(frame, width, height):
        x1, x2 = int(config.ZONE_LEFT * width), int(config.ZONE_RIGHT * width)
        y1, y2 = int(config.ZONE_TOP * height), int(config.ZONE_BOTTOM * height)
        cv2.rectangle(frame, (x1, y1), (x2, y2), (60, 60, 60), 1)
        for x, dx in ((x1, 24), (x2, -24)):
            for y, dy in ((y1, 24), (y2, -24)):
                cv2.line(frame, (x, y), (x + dx, y), config.COLOR_ACTIVE_BOX, 2)
                cv2.line(frame, (x, y), (x, y + dy), config.COLOR_ACTIVE_BOX, 2)
        label = "FINGERTIP ZONE = WHOLE SCREEN"
        write(frame, label, x2 - text_width(label, 0.36) - 6, y2 - 8, 0.36, config.COLOR_ACTIVE_BOX)

    @staticmethod
    def _top(frame, width, mode, fps):
        shade(frame, 0, 0, width, 46, 0.75)
        title = "GESTURE CONTROLLER"
        write(frame, title, 14, 29, 0.52, config.COLOR_TEXT, 1)
        badge = f"{mode} MODE"
        x = 14 + text_width(title, 0.52) + 24
        color = config.COLOR_PRIMARY if mode == "MOUSE" else config.COLOR_SECONDARY
        cv2.rectangle(frame, (x - 10, 9), (x + text_width(badge, 0.5, 2) + 10, 37), color, -1)
        write(frame, badge, x, 28, 0.5, (10, 10, 10), 2)
        if config.SHOW_FPS:
            speed = f"FPS: {fps:.0f}"
            color = config.COLOR_SUCCESS if fps >= 24 else config.COLOR_WARNING if fps >= 15 else config.COLOR_DANGER
            write(frame, speed, width - text_width(speed, 0.52, 2) - 14, 29, 0.52, color, 2)

    @staticmethod
    def _bottom(frame, width, height, action, hand_name):
        shade(frame, 0, height - 38, width, height, 0.75)
        cv2.circle(frame, (20, height - 19), 6, config.COLOR_SUCCESS if hand_name else config.COLOR_DANGER, -1)
        write(frame, f"Hand: {hand_name or 'none'}", 35, height - 14, 0.45, config.COLOR_TEXT)
        keys = "[M] Mode  [H] Help  [Q] Exit"
        right = width - text_width(keys, 0.38) - 12
        write(frame, keys, right, height - 14, 0.38, (180, 180, 180))
        if action:
            color = config.COLOR_ACCENT
            if "CLICK" in action or "DRAG" in action:
                color = config.COLOR_SUCCESS
            elif "VOLUME" in action or "MUTE" in action:
                color = config.COLOR_SECONDARY
            elif "SCROLL" in action:
                color = config.COLOR_WARNING
            left, scale = 140, 0.55
            while text_width(action, scale, 2) > right - left - 16 and scale > 0.3:
                scale -= 0.03
            x = left + (right - left - text_width(action, scale, 2)) // 2
            write(frame, action, x, height - 13, scale, color, 2)

    @staticmethod
    def _help(frame, mode, strength):
        title, *lines = HELP[mode]
        x, y = 12, 56
        bottom = y + 34 + 21 * len(lines)
        shade(frame, x, y, x + 246, bottom, strength, (20, 20, 20))
        cv2.rectangle(frame, (x, y), (x + 246, bottom), (80, 80, 80), 1)
        write(frame, title, x + 10, y + 21, 0.45, config.COLOR_ACCENT)
        for number, line in enumerate(lines):
            write(frame, line, x + 10, y + 43 + 21 * number, 0.38, (220, 220, 220))

    @staticmethod
    def _volume(frame, width, height, gap):
        """Shows the gap between thumb and index: top part = up, middle = stays, bottom = down."""
        x, top, bottom = width - 46, 84, height - 62
        widest = config.VOLUME_HIGH_GAP + 0.35

        def level(value):
            return int(bottom - (bottom - top) * min(max(value / widest, 0), 1))

        high, low = level(config.VOLUME_HIGH_GAP), level(config.VOLUME_LOW_GAP)
        on = gap is not None
        cv2.rectangle(frame, (x, top), (x + 20, bottom), (40, 40, 40), -1)
        if on and gap > config.VOLUME_HIGH_GAP:
            cv2.rectangle(frame, (x, top), (x + 20, high), config.COLOR_SUCCESS, -1)
        elif on and gap < config.VOLUME_LOW_GAP:
            cv2.rectangle(frame, (x, low), (x + 20, bottom), config.COLOR_WARNING, -1)
        for y in (high, low):
            cv2.line(frame, (x, y), (x + 20, y), (150, 150, 150), 1)
        cv2.rectangle(frame, (x, top), (x + 20, bottom), config.COLOR_SECONDARY, 1)
        write(frame, "VOL", x - 4, top - 10, 0.42, config.COLOR_SECONDARY)
        write(frame, "+", x + 4, top + 20, 0.5, config.COLOR_TEXT)
        write(frame, "-", x + 5, bottom - 8, 0.5, config.COLOR_TEXT)
        if on:
            y = level(gap)
            cv2.line(frame, (x - 6, y), (x + 26, y), config.COLOR_TEXT, 3)

    @staticmethod
    def _ring(frame, x, y, share):
        cv2.circle(frame, (x, y), 34, (70, 70, 70), 7, cv2.LINE_AA)
        cv2.ellipse(frame, (x, y), (34, 34), -90, 0, int(360 * share), config.COLOR_ACCENT, 7, cv2.LINE_AA)

    @staticmethod
    def _warning(frame, width, height, text):
        scale = 0.5
        wide = text_width(text, scale)
        x = (width - wide) // 2
        cv2.rectangle(frame, (x - 12, height - 76), (x + wide + 12, height - 48), (30, 30, 120), -1)
        write(frame, text, x, height - 57, scale, config.COLOR_TEXT)
