"""Volume, play/pause, mute and next track, sent as the normal media keys."""

import pyautogui

import config


class MediaController:
    def __init__(self):
        self._steps = 0.0
        self._pushing = 0.0      # how long the volume has been moving, for a soft start

    def play_pause(self):
        pyautogui.press("playpause")

    def mute(self):
        pyautogui.press("volumemute")

    def next_track(self):
        pyautogui.press("nexttrack")

    def volume(self, gap, dt):
        """
        Fingers wide apart: volume goes up. Close together: down. In the middle: stays.
        The farther from the middle, the faster. Returns 1 (up), -1 (down) or 0 (stays).
        """
        if gap > config.VOLUME_HIGH_GAP:
            direction, far = 1, (gap - config.VOLUME_HIGH_GAP) / 0.30
        elif gap < config.VOLUME_LOW_GAP:
            direction, far = -1, (config.VOLUME_LOW_GAP - gap) / 0.30
        else:
            self.stop_volume()
            return 0
        if self._pushing * direction < 0:        # changed direction
            self.stop_volume()
        self._pushing += direction * dt
        soft = min(1.0, abs(self._pushing) / 0.6)
        speed = config.VOLUME_SLOWEST + (config.VOLUME_FASTEST - config.VOLUME_SLOWEST) * min(1.0, far) * soft
        self._steps += speed * dt
        while self._steps >= 1:
            pyautogui.press("volumeup" if direction > 0 else "volumedown")
            self._steps -= 1
        return direction

    def stop_volume(self):
        self._steps = 0.0
        self._pushing = 0.0
