"""
Finds one hand and its 21 points with Google's MediaPipe.

Works with the new MediaPipe (0.10.30 and later, "Tasks") and with the old one
("solutions"). The points stay exact (not rounded to whole pixels), because one
camera pixel is about four pixels on the screen.
"""

import os
import time

import cv2
import mediapipe as mp
import numpy as np

import config

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)
MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hand_landmarker.task")

BONES = [
    (0, 1), (1, 2), (2, 3), (3, 4),            # thumb
    (0, 5), (5, 6), (6, 7), (7, 8),            # index
    (5, 9), (9, 10), (10, 11), (11, 12),       # middle
    (9, 13), (13, 14), (14, 15), (15, 16),     # ring
    (13, 17), (17, 18), (18, 19), (19, 20),    # little
    (0, 17),                                   # palm edge
]
TIPS = (4, 8, 12, 16, 20)


def ensure_model_file():
    """Downloads Google's hand model if it is missing. A half-finished download is never used."""
    if os.path.exists(MODEL_PATH) and os.path.getsize(MODEL_PATH) > 1_000_000:
        return
    import urllib.request

    print("[*] Downloading the hand model from Google (about 8 MB)...")
    part = MODEL_PATH + ".part"
    try:
        urllib.request.urlretrieve(MODEL_URL, part)
        os.replace(part, MODEL_PATH)
    except OSError as error:
        raise RuntimeError(
            f"The hand model could not be downloaded ({error}).\n"
            f"Download it yourself from:\n  {MODEL_URL}\n"
            f"and put it in this folder:\n  {os.path.dirname(MODEL_PATH)}"
        ) from error


class HandDetector:
    def __init__(self, find_limit=0.3, track_limit=0.5):
        self._last_ms = -1
        self._old = hasattr(mp, "solutions") and hasattr(mp.solutions, "hands")
        if self._old:
            self._model = mp.solutions.hands.Hands(
                static_image_mode=False,
                max_num_hands=1,
                min_detection_confidence=find_limit,
                min_tracking_confidence=track_limit,
            )
        else:
            ensure_model_file()
            from mediapipe.tasks.python import BaseOptions, vision

            # The model is given as bytes: a path with special letters can fail on Windows.
            with open(MODEL_PATH, "rb") as file:
                model = file.read()
            self._model = vision.HandLandmarker.create_from_options(
                vision.HandLandmarkerOptions(
                    base_options=BaseOptions(model_asset_buffer=model),
                    running_mode=vision.RunningMode.VIDEO,
                    num_hands=1,
                    min_hand_detection_confidence=find_limit,
                    min_hand_presence_confidence=track_limit,
                    min_tracking_confidence=track_limit,
                )
            )

    def find(self, frame):
        """
        Returns (points, name): points is a 21 x 2 array in pixels (or None if there
        is no hand), name is "Right" or "Left" as the person would say it.
        """
        height, width = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        if self._old:
            result = self._model.process(rgb)
            if not result.multi_hand_landmarks:
                return None, ""
            marks = result.multi_hand_landmarks[0].landmark
            name = result.multi_handedness[0].classification[0].label
            swap = not config.FLIP_HORIZONTAL      # the old version expects a mirrored picture
        else:
            self._last_ms = max(self._last_ms + 1, int(time.monotonic() * 1000))
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            result = self._model.detect_for_video(image, self._last_ms)
            if not result.hand_landmarks:
                return None, ""
            marks = result.hand_landmarks[0]
            name = result.handedness[0][0].category_name
            swap = config.FLIP_HORIZONTAL          # the new version expects a normal picture
        if swap:
            name = "Left" if name == "Right" else "Right"
        return np.array([(mark.x * width, mark.y * height) for mark in marks]), name

    def close(self):
        self._model.close()


def draw_hand(frame, points):
    """Draws the bones and the 21 points on the picture."""
    spots = [(int(x), int(y)) for x, y in points]
    for a, b in BONES:
        cv2.line(frame, spots[a], spots[b], config.COLOR_PRIMARY, 2, cv2.LINE_AA)
    for number, spot in enumerate(spots):
        tip = number in TIPS
        cv2.circle(frame, spot, 5 if tip else 3, (80, 255, 120) if tip else config.COLOR_ACCENT, -1, cv2.LINE_AA)
        cv2.circle(frame, spot, 7 if tip else 5, (20, 20, 20), 1, cv2.LINE_AA)
