"""
Media Controller Module using PyAutoGUI.
Handles multimedia actions: Volume Up/Down, Mute/Unmute, Play/Pause,
and Next/Previous Track with cooldown protection.
"""

import time
import numpy as np
import pyautogui
import config


class MediaController:
    """
    Translates hand gestures into OS-level multimedia controls.
    """

    def __init__(self):
        self.last_volume_time = 0.0
        self.last_media_action_time = 0.0
        self.last_distance = None
        self.virtual_volume_level = 50  # 0 to 100% representation for visual HUD

    def change_volume(self, direction):
        """
        Adjusts system audio volume up or down.

        :param direction: +1 for Volume Up, -1 for Volume Down
        :return: True if volume key was pressed, False otherwise
        """
        now = time.time()
        if now - self.last_volume_time >= config.VOLUME_COOLDOWN:
            if direction > 0:
                pyautogui.press("volumeup")
                self.virtual_volume_level = min(100, self.virtual_volume_level + 2)
            elif direction < 0:
                pyautogui.press("volumedown")
                self.virtual_volume_level = max(0, self.virtual_volume_level - 2)
            self.last_volume_time = now
            return True
        return False

    def map_distance_to_volume(self, length, min_dist=30, max_dist=180):
        """
        Maps Euclidean pinch distance between thumb and index finger to continuous volume adjustments.

        :param length: Current Euclidean distance between thumb and index tips
        :param min_dist: Minimum distance threshold (corresponds to ~0% volume)
        :param max_dist: Maximum distance threshold (corresponds to ~100% volume)
        :return: (action_name, volume_percentage)
        """
        clamped_length = np.clip(length, min_dist, max_dist)
        target_vol = int(np.interp(clamped_length, [min_dist, max_dist], [0, 100]))
        self.virtual_volume_level = target_vol

        now = time.time()
        action = None

        if self.last_distance is not None and (now - self.last_volume_time >= config.VOLUME_COOLDOWN):
            delta = length - self.last_distance
            if delta > 4:  # Expanding fingers -> Volume Up
                pyautogui.press("volumeup")
                self.last_volume_time = now
                action = "VOL +"
            elif delta < -4:  # Pinching closer -> Volume Down
                pyautogui.press("volumedown")
                self.last_volume_time = now
                action = "VOL -"

        self.last_distance = length
        return action, self.virtual_volume_level

    def reset_volume_tracking(self):
        """Resets distance tracking when fingers are not in volume pinch gesture."""
        self.last_distance = None

    def toggle_play_pause(self):
        """
        Triggers Play / Pause media toggle.
        :return: True if triggered, False if on cooldown
        """
        now = time.time()
        if now - self.last_media_action_time >= config.MEDIA_ACTION_COOLDOWN:
            pyautogui.press("playpause")
            self.last_media_action_time = now
            return True
        return False

    def toggle_mute(self):
        """
        Triggers Mute / Unmute audio toggle.
        :return: True if triggered, False if on cooldown
        """
        now = time.time()
        if now - self.last_media_action_time >= config.MEDIA_ACTION_COOLDOWN:
            pyautogui.press("volumemute")
            self.last_media_action_time = now
            return True
        return False

    def next_track(self):
        """
        Skips to Next Track.
        :return: True if triggered, False if on cooldown
        """
        now = time.time()
        if now - self.last_media_action_time >= config.MEDIA_ACTION_COOLDOWN:
            pyautogui.press("nexttrack")
            self.last_media_action_time = now
            return True
        return False

    def prev_track(self):
        """
        Skips to Previous Track.
        :return: True if triggered, False if on cooldown
        """
        now = time.time()
        if now - self.last_media_action_time >= config.MEDIA_ACTION_COOLDOWN:
            pyautogui.press("prevtrack")
            self.last_media_action_time = now
            return True
        return False
