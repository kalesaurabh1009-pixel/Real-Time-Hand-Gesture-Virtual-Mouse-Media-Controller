"""
UI & Heads-Up Display (HUD) Module using OpenCV.
Renders real-time visual feedback, modern dashboard badges,
interactive tracking zones, volume bars, and on-screen gesture hints.
"""

import cv2
import numpy as np
import config


class UIHud:
    """
    Renders a high-tech, modern dashboard overlay on the webcam video feed.
    """

    def __init__(self):
        self.font = cv2.FONT_HERSHEY_SIMPLEX
        self.show_help = config.SHOW_HELP_OVERLAY

    def draw_corner_brackets(self, img, pt1, pt2, color, length=20, thickness=2):
        """Draws futuristic corner brackets for a rectangular region."""
        x1, y1 = pt1
        x2, y2 = pt2

        # Top-Left
        cv2.line(img, (x1, y1), (x1 + length, y1), color, thickness)
        cv2.line(img, (x1, y1), (x1, y1 + length), color, thickness)

        # Top-Right
        cv2.line(img, (x2, y1), (x2 - length, y1), color, thickness)
        cv2.line(img, (x2, y1), (x2, y1 + length), color, thickness)

        # Bottom-Left
        cv2.line(img, (x1, y2), (x1 + length, y2), color, thickness)
        cv2.line(img, (x1, y2), (x1, y2 - length), color, thickness)

        # Bottom-Right
        cv2.line(img, (x2, y2), (x2 - length, y2), color, thickness)
        cv2.line(img, (x2, y2), (x2, y2 - length), color, thickness)

    def draw_active_region(self, img):
        """Draws the active tracking box corresponding to FRAME_REDUCTION."""
        if not config.SHOW_ACTIVE_BOX:
            return

        rx = getattr(config, "FRAME_REDUCTION_X", 65)
        ry = getattr(config, "FRAME_REDUCTION_Y", 50)
        h, w, _ = img.shape
        pt1 = (rx, ry)
        pt2 = (w - rx, h - ry)

        # Subtle dashed-look rectangle
        cv2.rectangle(img, pt1, pt2, (60, 60, 60), 1)
        # Futuristic corner brackets
        self.draw_corner_brackets(img, pt1, pt2, config.COLOR_ACTIVE_BOX, length=24, thickness=2)

        # Small label in the corner of active area
        cv2.putText(
            img,
            "ACTIVE TRACKING ZONE",
            (rx + 8, ry + 18),
            self.font,
            0.4,
            config.COLOR_ACTIVE_BOX,
            1,
            cv2.LINE_AA,
        )

    def draw_header(self, img, mode_name, fps):
        """
        Draws the top header bar with mode badge, project title, and FPS counter.
        """
        h, w, _ = img.shape

        # Semi-transparent dark header banner
        overlay = img.copy()
        cv2.rectangle(overlay, (0, 0), (w, 46), config.COLOR_DARK, cv2.FILLED)
        cv2.addWeighted(overlay, 0.75, img, 0.25, 0, img)

        # App Title
        cv2.putText(
            img,
            "GESTURE CONTROLLER",
            (14, 28),
            self.font,
            0.65,
            config.COLOR_TEXT,
            2,
            cv2.LINE_AA,
        )

        # Mode Badge
        if mode_name == "MOUSE":
            badge_text = "MODE: VIRTUAL MOUSE"
            badge_color = config.COLOR_PRIMARY
        else:
            badge_text = "MODE: MEDIA CONTROLLER"
            badge_color = config.COLOR_SECONDARY

        # Measure text for centered mode badge
        (tw, th), _ = cv2.getTextSize(badge_text, self.font, 0.5, 2)
        badge_x = (w - tw) // 2
        cv2.rectangle(
            img,
            (badge_x - 10, 8),
            (badge_x + tw + 10, 38),
            badge_color,
            cv2.FILLED,
        )
        cv2.putText(
            img,
            badge_text,
            (badge_x, 26),
            self.font,
            0.5,
            (10, 10, 10),
            2,
            cv2.LINE_AA,
        )

        # FPS Badge
        if config.SHOW_FPS:
            fps_color = (
                config.COLOR_SUCCESS if fps >= 24 else config.COLOR_WARNING if fps >= 15 else config.COLOR_DANGER
            )
            fps_str = f"FPS: {int(fps)}"
            cv2.putText(
                img,
                fps_str,
                (w - 95, 28),
                self.font,
                0.55,
                fps_color,
                2,
                cv2.LINE_AA,
            )

    def draw_status_bar(self, img, action_text, hand_detected=False, hand_label="Right"):
        """Draws the bottom status bar displaying active action and hand detection status."""
        h, w, _ = img.shape

        # Semi-transparent dark bottom banner
        overlay = img.copy()
        cv2.rectangle(overlay, (0, h - 38), (w, h), config.COLOR_DARK, cv2.FILLED)
        cv2.addWeighted(overlay, 0.75, img, 0.25, 0, img)

        # Hand Detection Status indicator dot
        dot_color = config.COLOR_SUCCESS if hand_detected else config.COLOR_DANGER
        cv2.circle(img, (20, h - 19), 6, dot_color, cv2.FILLED)

        hand_info = f"Hand: {hand_label}" if hand_detected else "Hand: None"
        cv2.putText(
            img,
            hand_info,
            (35, h - 14),
            self.font,
            0.45,
            config.COLOR_TEXT,
            1,
            cv2.LINE_AA,
        )

        # Active Action label
        if action_text:
            act_color = config.COLOR_ACCENT
            if "CLICK" in action_text or "DRAG" in action_text:
                act_color = config.COLOR_SUCCESS
            elif "VOL" in action_text or "MUTE" in action_text:
                act_color = config.COLOR_SECONDARY
            elif "SCROLL" in action_text:
                act_color = config.COLOR_WARNING

            cv2.putText(
                img,
                f"Action: {action_text}",
                (w // 2 - 80, h - 14),
                self.font,
                0.5,
                act_color,
                2,
                cv2.LINE_AA,
            )

        # Key shortcuts tip
        cv2.putText(
            img,
            "[M] Mode  [H] Help  [Q] Exit",
            (w - 180, h - 14),
            self.font,
            0.38,
            (180, 180, 180),
            1,
            cv2.LINE_AA,
        )

    def draw_volume_bar(self, img, volume_percent):
        """Draws a vertical volume level meter in Media Controller mode."""
        h, w, _ = img.shape
        bar_x = w - 45
        bar_y1 = 80
        bar_y2 = h - 60
        bar_height = bar_y2 - bar_y1

        # Background rail
        cv2.rectangle(img, (bar_x, bar_y1), (bar_x + 18, bar_y2), (40, 40, 40), cv2.FILLED)
        cv2.rectangle(img, (bar_x, bar_y1), (bar_x + 18, bar_y2), config.COLOR_SECONDARY, 1)

        # Filled volume level
        filled_height = int(bar_height * (volume_percent / 100.0))
        top_y = bar_y2 - filled_height
        cv2.rectangle(
            img,
            (bar_x + 2, top_y),
            (bar_x + 16, bar_y2 - 2),
            config.COLOR_SECONDARY,
            cv2.FILLED,
        )

        # Percentage text
        cv2.putText(
            img,
            f"{int(volume_percent)}%",
            (bar_x - 10, bar_y2 + 18),
            self.font,
            0.4,
            config.COLOR_TEXT,
            1,
            cv2.LINE_AA,
        )
        cv2.putText(
            img,
            "VOL",
            (bar_x - 2, bar_y1 - 8),
            self.font,
            0.4,
            config.COLOR_SECONDARY,
            1,
            cv2.LINE_AA,
        )

    def draw_help_card(self, img, mode_name):
        """Draws an on-screen semi-transparent cheatsheet of gestures."""
        if not self.show_help:
            return

        h, w, _ = img.shape
        card_w, card_h = 240, 175
        card_x = 12
        card_y = 55

        # Card Background
        overlay = img.copy()
        cv2.rectangle(
            overlay,
            (card_x, card_y),
            (card_x + card_w, card_y + card_h),
            (20, 20, 20),
            cv2.FILLED,
        )
        cv2.addWeighted(overlay, 0.85, img, 0.15, 0, img)
        cv2.rectangle(
            img,
            (card_x, card_y),
            (card_x + card_w, card_y + card_h),
            (80, 80, 80),
            1,
        )

        title = "MOUSE GESTURES" if mode_name == "MOUSE" else "MEDIA GESTURES"
        cv2.putText(
            img,
            title,
            (card_x + 10, card_y + 20),
            self.font,
            0.45,
            config.COLOR_ACCENT,
            1,
            cv2.LINE_AA,
        )

        if mode_name == "MOUSE":
            lines = [
                "- Index Up: Move Cursor",
                "- Index+Thumb Pinch: Left Click",
                "- Hold Pinch: Drag & Drop",
                "- Middle+Thumb Pinch: Right Click",
                "- Index+Middle Up: Scroll Window",
                "- Open Palm: Toggle Mode",
            ]
        else:
            lines = [
                "- Thumb-Index Gap: Vol Slider",
                "- Closed Fist: Play / Pause",
                "- Pinky Finger: Mute / Unmute",
                "- Open Palm: Toggle Mode",
                "- Hand Up/Down: Vol +/-",
            ]

        for idx, line in enumerate(lines):
            cv2.putText(
                img,
                line,
                (card_x + 10, card_y + 42 + (idx * 21)),
                self.font,
                0.38,
                (220, 220, 220),
                1,
                cv2.LINE_AA,
            )

    def toggle_help(self):
        """Toggles the visibility of the on-screen help card."""
        self.show_help = not self.show_help
