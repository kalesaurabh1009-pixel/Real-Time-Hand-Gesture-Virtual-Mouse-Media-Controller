"""
Hand Gesture Virtual Mouse & Media Controller.

Start with:  python main.py      (or double-click run.bat on Windows)

For every camera picture: find the hand -> read the gesture -> move, click or
press a media key -> draw the window. The camera and the cursor have their own
threads, so a slow moment in the window does not make the cursor lag.
"""

import sys
import time

import cv2
import numpy as np

import config
from camera import Camera
from gesture_controller import GestureController
from hand_detector import HandDetector
from ui_hud import UIHud

WINDOW = "Hand Gesture Virtual Controller"


def read_key():
    """Reads a key without waiting. Old OpenCV versions have only waitKey."""
    key = cv2.pollKey() if hasattr(cv2, "pollKey") else cv2.waitKey(1)
    return key & 0xFF if key != -1 else -1


def window_closed(seen):
    """Returns (closed, seen). The window counts as closed only after it was visible once."""
    try:
        visible = cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) > 0
    except cv2.error:
        visible = False
    return seen and not visible, seen or visible


def main():
    print("Hand Gesture Virtual Mouse & Media Controller")
    print("Starting the camera and the hand model. This can take a few seconds...")

    camera = Camera().start()
    detector = control = None
    try:
        detector = HandDetector()
        control = GestureController()
        control.mouse.start()
        hud = UIHud()

        if not camera.wait_for_picture(seconds=30):
            print("[ERROR] No picture from the webcam.")
            print("  - Is a camera connected, and is its cover open?")
            print("  - Close other apps that use the camera (Zoom, Teams, browser).")
            print("  - Windows: Settings > Privacy & security > Camera > let desktop apps use it.")
            print("  - USB camera: try CAMERA_INDEX = 1 in config.py.")
            return 1

        print("Ready. Keys in the window: [M] mode   [H] help   [Q] or [Esc] exit")
        cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(WINDOW, config.CAM_WIDTH, config.CAM_HEIGHT)

        fps, number, seen, before = 0.0, 0, False, time.perf_counter()
        while True:
            number, frame = camera.read(number)
            now = time.perf_counter()
            if frame is not None:
                if config.FLIP_HORIZONTAL:
                    frame = cv2.flip(frame, 1)
                points, name = detector.find(frame)
                control.update(points, (frame.shape[1], frame.shape[0]), now)   # acts at once

                # The window comes last, so drawing never delays the cursor.
                speed = 1.0 / max(now - before, 0.001)
                fps = speed if fps == 0 else 0.92 * fps + 0.08 * speed
                before = now
                warning = ""
                if number > 60 and camera.fps < 18:
                    warning = f"Camera gives only {camera.fps:.0f} pictures a second. More light helps."
                hud.draw(frame, control, points, name, fps, warning)
                cv2.imshow(WINDOW, frame)
            elif now - before > 1.0:
                control.update(None, None, now)
                blank = np.zeros((config.CAM_HEIGHT, config.CAM_WIDTH, 3), np.uint8)
                hud.draw(blank, control, None, "", 0, "Camera stopped. Trying to connect again...")
                cv2.imshow(WINDOW, blank)

            key = read_key()
            closed, seen = window_closed(seen)
            if closed or key in (ord("q"), ord("Q"), 27):
                break
            if key in (ord("m"), ord("M")):
                control.switch_mode(now)
            elif key in (ord("h"), ord("H")):
                hud.toggle_help()
    except KeyboardInterrupt:
        pass
    except RuntimeError as error:
        print(f"[ERROR] {error}")
        return 1
    finally:
        # Always let go of the mouse button, the cursor and the camera.
        if control is not None:
            control.close()
        camera.stop()
        if detector is not None:
            detector.close()
        cv2.destroyAllWindows()
    print("Closed. Goodbye!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
