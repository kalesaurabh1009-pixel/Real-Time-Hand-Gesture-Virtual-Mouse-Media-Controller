"""
Hand Detector Module supporting both Legacy MediaPipe (mp.solutions)
and Modern MediaPipe Tasks API (mediapipe.tasks.python.vision.HandLandmarker).
Encapsulates real-time 21 3D hand landmark extraction, finger state identification,
bounding box computation, and Euclidean distance calculations.
"""

import os
import time
import math
import cv2
import mediapipe as mp

# Model asset URL and local file path for MediaPipe Tasks API (MediaPipe 0.10.30+)
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
MODEL_FILENAME = "hand_landmarker.task"
MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), MODEL_FILENAME)


def ensure_model_file():
    """
    Ensures that hand_landmarker.task exists locally when using MediaPipe Tasks API.
    Automatically downloads the official model from Google Storage if missing.
    """
    if not os.path.exists(MODEL_PATH):
        print("=" * 70)
        print("[*] MediaPipe 0.10.30+ detected (New Tasks API).")
        print("[*] Downloading official 'hand_landmarker.task' model from Google (~8MB)...")
        print(f"[*] Target location: {MODEL_PATH}")
        print("=" * 70)
        import urllib.request

        try:
            # Download with progress feedback
            urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
            print("[SUCCESS] 'hand_landmarker.task' downloaded successfully!\n")
        except Exception as e:
            print(f"\n[ERROR] Automatic model download failed: {e}")
            print("To fix this, you have two simple options:")
            print("  Option A (Quickest): Run 'pip install mediapipe==0.10.21'")
            print("  Option B: Manually download from the URL below and place in project folder:")
            print(f"            {MODEL_URL}\n")
            raise e


class HandDetector:
    """
    Robust wrapper around MediaPipe for real-time hand tracking,
    finger gesture classification, and distance measurement.
    Supports both legacy solutions API and the modern Tasks API seamlessly.
    """

    # Hand Skeleton Connections (21 Landmarks)
    HAND_CONNECTIONS = [
        (0, 1), (1, 2), (2, 3), (3, 4),        # Thumb
        (0, 5), (5, 6), (6, 7), (7, 8),        # Index
        (5, 9), (9, 10), (10, 11), (11, 12),   # Middle
        (9, 13), (13, 14), (14, 15), (15, 16), # Ring
        (13, 17), (17, 18), (18, 19), (19, 20),# Pinky
        (0, 17),                                # Palm Base
        (5, 9), (9, 13), (13, 17)              # Knuckle Bar
    ]

    def __init__(self, mode=False, max_hands=1, detection_con=0.7, track_con=0.7):
        """
        Initialize the HandDetector.

        :param mode: In static mode, detection runs on every image. Set False for video streams.
        :param max_hands: Maximum number of hands to detect.
        :param detection_con: Minimum detection confidence threshold (0.0 to 1.0).
        :param track_con: Minimum tracking confidence threshold (0.0 to 1.0).
        """
        self.mode = mode
        self.max_hands = max_hands
        self.detection_con = detection_con
        self.track_con = track_con

        # Landmark tip IDs for 5 fingers
        # [Thumb: 4, Index: 8, Middle: 12, Ring: 16, Pinky: 20]
        self.tip_ids = [4, 8, 12, 16, 20]
        self.results = None

        self.last_timestamp_ms = 0

        # Detect whether legacy solutions API or modern Tasks API is present
        self.use_legacy_api = hasattr(mp, "solutions") and hasattr(mp.solutions, "hands")

        if self.use_legacy_api:
            # Legacy MediaPipe pipeline (mediapipe <= 0.10.21)
            self.mp_hands = mp.solutions.hands
            self.hands = self.mp_hands.Hands(
                static_image_mode=self.mode,
                max_num_hands=self.max_hands,
                min_detection_confidence=self.detection_con,
                min_tracking_confidence=self.track_con,
            )
        else:
            # Modern MediaPipe Tasks API (mediapipe >= 0.10.30)
            ensure_model_file()
            from mediapipe.tasks import python
            from mediapipe.tasks.python import vision

            base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
            options = vision.HandLandmarkerOptions(
                base_options=base_options,
                running_mode=vision.RunningMode.VIDEO,
                num_hands=self.max_hands,
                min_hand_detection_confidence=self.detection_con,
                min_hand_presence_confidence=self.detection_con,
                min_tracking_confidence=self.track_con,
            )
            self.landmarker = vision.HandLandmarker.create_from_options(options)

    def draw_skeleton(self, img, lm_list):
        """
        Renders a modern, cyber-styled hand skeleton on the frame using OpenCV primitives.
        Works independently without relying on mp.solutions.drawing_utils.
        """
        if len(lm_list) < 21:
            return

        # 1. Draw glowing connection lines
        for p1_id, p2_id in self.HAND_CONNECTIONS:
            if p1_id < len(lm_list) and p2_id < len(lm_list):
                pt1 = (lm_list[p1_id][1], lm_list[p1_id][2])
                pt2 = (lm_list[p2_id][1], lm_list[p2_id][2])
                cv2.line(img, pt1, pt2, (255, 180, 50), 2, cv2.LINE_AA)

        # 2. Draw joint and fingertip nodes
        for lm in lm_list:
            lm_id, cx, cy = lm[0], lm[1], lm[2]
            is_tip = lm_id in self.tip_ids
            color = (0, 220, 255) if not is_tip else (80, 255, 120)
            radius = 3 if not is_tip else 5

            cv2.circle(img, (cx, cy), radius, color, cv2.FILLED, cv2.LINE_AA)
            cv2.circle(img, (cx, cy), radius + 2, (20, 20, 20), 1, cv2.LINE_AA)

    def find_hands(self, img, draw=True):
        """
        Processes an image frame to detect hands and optionally draw landmarks.

        :param img: OpenCV BGR image frame
        :param draw: Boolean indicating whether to draw landmarks on the frame
        :return: Processed image frame
        """
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        h, w, _ = img.shape

        if self.use_legacy_api:
            self.results = self.hands.process(img_rgb)
            if self.results.multi_hand_landmarks and draw:
                for hand_lms in self.results.multi_hand_landmarks:
                    pts = [
                        [i, int(lm.x * w), int(lm.y * h), lm.z]
                        for i, lm in enumerate(hand_lms.landmark)
                    ]
                    self.draw_skeleton(img, pts)
        else:
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=img_rgb)
            timestamp_ms = int(time.time() * 1000)
            if timestamp_ms <= self.last_timestamp_ms:
                timestamp_ms = self.last_timestamp_ms + 1
            self.last_timestamp_ms = timestamp_ms

            self.results = self.landmarker.detect_for_video(mp_image, timestamp_ms)
            if self.results.hand_landmarks and draw:
                for hand_lms in self.results.hand_landmarks:
                    pts = [
                        [i, int(lm.x * w), int(lm.y * h), lm.z]
                        for i, lm in enumerate(hand_lms)
                    ]
                    self.draw_skeleton(img, pts)

        return img

    def _get_hand_data(self, hand_no=0):
        """Extracts landmarks and hand label from detection results across both API versions."""
        if not self.results:
            return None, "Right"

        if self.use_legacy_api:
            if not self.results.multi_hand_landmarks or hand_no >= len(self.results.multi_hand_landmarks):
                return None, "Right"
            hand_lms = self.results.multi_hand_landmarks[hand_no].landmark
            label = "Right"
            if self.results.multi_handedness and hand_no < len(self.results.multi_handedness):
                label = self.results.multi_handedness[hand_no].classification[0].label
            return hand_lms, label
        else:
            if not self.results.hand_landmarks or hand_no >= len(self.results.hand_landmarks):
                return None, "Right"
            hand_lms = self.results.hand_landmarks[hand_no]
            label = "Right"
            if self.results.handedness and hand_no < len(self.results.handedness):
                cat = self.results.handedness[hand_no][0]
                label = getattr(cat, "category_name", None) or getattr(cat, "display_name", "Right")
            return hand_lms, label

    def find_positions(self, img, hand_no=0, draw=False):
        """
        Extracts pixel coordinates of all 21 landmarks for a specific detected hand.

        :param img: OpenCV image frame
        :param hand_no: Index of hand (default 0 for primary hand)
        :param draw: If True, draws circles at fingertip landmarks
        :return: Tuple (lm_list, bbox, hand_label)
                 - lm_list: [[id, x, y, z], ...]
                 - bbox: (xmin, ymin, xmax, ymax)
                 - hand_label: "Left" or "Right"
        """
        lm_list = []
        bbox = (0, 0, 0, 0)

        hand_lms, hand_label = self._get_hand_data(hand_no)
        if hand_lms is None:
            return lm_list, bbox, hand_label

        h, w, _ = img.shape
        x_coords = []
        y_coords = []

        for lm_id, lm in enumerate(hand_lms):
            cx, cy = int(lm.x * w), int(lm.y * h)
            x_coords.append(cx)
            y_coords.append(cy)
            lm_list.append([lm_id, cx, cy, lm.z])

            if draw and lm_id in self.tip_ids:
                cv2.circle(img, (cx, cy), 6, (0, 255, 0), cv2.FILLED)

        if x_coords and y_coords:
            xmin, xmax = min(x_coords), max(x_coords)
            ymin, ymax = min(y_coords), max(y_coords)
            padding = 18
            bbox = (
                max(0, xmin - padding),
                max(0, ymin - padding),
                min(w, xmax + padding),
                min(h, ymax + padding),
            )

        return lm_list, bbox, hand_label

    def fingers_up(self, lm_list, hand_label="Right"):
        """
        Determines which of the 5 fingers are currently extended.

        :param lm_list: 21-element landmark list from find_positions()
        :param hand_label: "Left" or "Right" hand classification
        :return: List of 5 binary integers [Thumb, Index, Middle, Ring, Pinky] (1 = UP, 0 = DOWN)
        """
        fingers = []

        if len(lm_list) < 21:
            return [0, 0, 0, 0, 0]

        # ----------------------------------------------------------------------
        # 1. THUMB DETECTION (Rotation-Invariant + Handedness Aware)
        # ----------------------------------------------------------------------
        # Thumb Tip: 4, Thumb IP: 3, Pinky MCP: 17
        dist_thumb_tip_pinky = math.hypot(
            lm_list[4][1] - lm_list[17][1], lm_list[4][2] - lm_list[17][2]
        )
        dist_thumb_ip_pinky = math.hypot(
            lm_list[3][1] - lm_list[17][1], lm_list[3][2] - lm_list[17][2]
        )

        if hand_label == "Right":
            is_thumb_open = (lm_list[4][1] < lm_list[3][1]) or (dist_thumb_tip_pinky > dist_thumb_ip_pinky * 1.15)
        else:
            is_thumb_open = (lm_list[4][1] > lm_list[3][1]) or (dist_thumb_tip_pinky > dist_thumb_ip_pinky * 1.15)

        fingers.append(1 if is_thumb_open else 0)

        # ----------------------------------------------------------------------
        # 2. FOUR FINGERS DETECTION (Index, Middle, Ring, Pinky)
        # ----------------------------------------------------------------------
        # A finger is extended when its TIP y is LESS than its PIP joint y (tip is higher up).
        for tip_id in self.tip_ids[1:]:
            pip_id = tip_id - 2
            if lm_list[tip_id][2] < lm_list[pip_id][2]:
                fingers.append(1)
            else:
                fingers.append(0)

        return fingers

    def find_distance(self, p1, p2, lm_list, img=None, draw=True, r=7, t=2):
        """
        Calculates the Euclidean distance between two landmark points.

        :param p1: Landmark ID of first point (e.g. 8 for Index tip)
        :param p2: Landmark ID of second point (e.g. 4 for Thumb tip)
        :param lm_list: 21-element landmark list
        :param img: Optional OpenCV frame to draw visualization
        :param draw: Whether to draw points and connecting line
        :param r: Radius of circles
        :param t: Thickness of connecting line
        :return: (length, img, line_info) where line_info is [x1, y1, x2, y2, cx, cy]
        """
        if len(lm_list) < 21:
            return 999.0, img, [0, 0, 0, 0, 0, 0]

        x1, y1 = lm_list[p1][1], lm_list[p1][2]
        x2, y2 = lm_list[p2][1], lm_list[p2][2]
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

        # Euclidean distance formula: sqrt((x2 - x1)^2 + (y2 - y1)^2)
        length = math.hypot(x2 - x1, y2 - y1)

        if draw and img is not None:
            cv2.line(img, (x1, y1), (x2, y2), (255, 0, 255), t)
            cv2.circle(img, (x1, y1), r, (255, 0, 0), cv2.FILLED)
            cv2.circle(img, (x2, y2), r, (255, 0, 0), cv2.FILLED)
            cv2.circle(img, (cx, cy), r - 2, (0, 255, 255), cv2.FILLED)

        return length, img, [x1, y1, x2, y2, cx, cy]
