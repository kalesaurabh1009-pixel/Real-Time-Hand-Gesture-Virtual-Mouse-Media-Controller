"""
Webcam reader that runs in its own thread.

A webcam keeps old pictures in a queue. If the program is busy for a moment, it
then works on old pictures and the cursor lags behind the hand. This thread
empties the queue all the time and keeps only the newest picture.
"""

import sys
import threading
import time

import cv2

import config


class Camera:
    def __init__(self):
        self.ok = False              # True while pictures are arriving
        self.failed = False          # True if no camera could be opened at the start
        self.fps = 0.0               # Real speed of the camera
        self._frame = None
        self._number = 0
        self._new = threading.Condition()
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)

    def start(self):
        self._thread.start()
        return self

    def read(self, last_number, timeout=0.05):
        """Waits briefly for a picture newer than last_number. Returns (number, picture or None)."""
        with self._new:
            if self._number <= last_number:
                self._new.wait(timeout)
            if self._number <= last_number:
                return last_number, None
            return self._number, self._frame

    def wait_for_picture(self, seconds):
        """True as soon as the first picture is there. False if no camera could be opened."""
        end = time.perf_counter() + seconds
        while not self.ok and not self.failed and time.perf_counter() < end:
            time.sleep(0.05)
        return self.ok

    def stop(self):
        self._running = False
        self._thread.join(timeout=2.0)

    # ------------------------------------------------------------------ inside
    @staticmethod
    def _open():
        """Tries the chosen camera first, then the next one. Returns an open camera or None."""
        backends = [cv2.CAP_DSHOW, cv2.CAP_ANY] if sys.platform.startswith("win") else [cv2.CAP_ANY]
        for index in dict.fromkeys([config.CAMERA_INDEX, 0, 1]):
            for backend in backends:
                cap = cv2.VideoCapture(index, backend)
                if cap.isOpened():
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAM_WIDTH)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAM_HEIGHT)
                    cap.set(cv2.CAP_PROP_FPS, config.CAM_FPS)
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    for _ in range(10):          # some cameras need a moment for the first picture
                        good, frame = cap.read()
                        if good and frame is not None:
                            return cap
                        time.sleep(0.05)
                cap.release()
        return None

    def _loop(self):
        cap = self._open()
        if cap is None:
            self.failed = True
            return
        last_good = previous = time.perf_counter()
        while self._running:
            good, frame = cap.read() if cap is not None else (False, None)
            now = time.perf_counter()
            if good and frame is not None:
                gap = now - previous
                previous = last_good = now
                if 0 < gap < 1:
                    self.fps = 1 / gap if self.fps == 0 else 0.95 * self.fps + 0.05 / gap
                with self._new:
                    self._frame = frame
                    self._number += 1
                    self.ok = True
                    self._new.notify_all()
                continue
            time.sleep(0.02)
            if now - last_good > 1.5:            # unplugged or taken by another app: try again
                self.ok = False
                if cap is not None:
                    cap.release()
                time.sleep(1.0)
                cap = self._open() if self._running else None
                last_good = time.perf_counter()
        if cap is not None:
            cap.release()
