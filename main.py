"""
Main Application Loop for Real-Time Hand Gesture Virtual Mouse & Media Controller.
Integrates webcam video stream, hand landmark detection, gesture classification,
mouse and media OS-level dispatchers, and high-tech visual HUD overlay.
"""

import sys
import time
import cv2
import config
from hand_detector import HandDetector
from mouse_controller import MouseController
from media_controller import MediaController
from ui_hud import UIHud


def main():
    print("=" * 70)
    print("  REAL-TIME HAND GESTURE VIRTUAL MOUSE & MEDIA CONTROLLER")
    print("=" * 70)
    print(f"[*] Monitor Resolution : {config.SCREEN_WIDTH} x {config.SCREEN_HEIGHT}")
    print(f"[*] Camera Dimensions  : {config.CAM_WIDTH} x {config.CAM_HEIGHT}")
    print(f"[*] Smoothing Factor   : {config.SMOOTHING}")
    print(f"[*] Frame Margin       : {config.FRAME_REDUCTION} px")
    print("-" * 70)
    print("Keyboard Hotkeys:")
    print("  [M] Toggle between Mouse Mode and Media Controller Mode")
    print("  [H] Toggle on-screen Help Card")
    print("  [Q] or [ESC] Quit Application")
    print("=" * 70)

    # Initialize video capture with DirectShow on Windows for zero buffer lag
    backend = cv2.CAP_DSHOW if sys.platform.startswith("win") else cv2.CAP_ANY
    cap = cv2.VideoCapture(config.CAMERA_INDEX, backend)
    if not cap.isOpened():
        cap = cv2.VideoCapture(config.CAMERA_INDEX)
    if not cap.isOpened():
        print(f"[!] Warning: Camera at index {config.CAMERA_INDEX} failed. Trying index 1...")
        cap = cv2.VideoCapture(1, backend)
        if not cap.isOpened():
            cap = cv2.VideoCapture(1)
        if not cap.isOpened():
            print("[ERROR] No accessible webcam found. Please connect a camera and try again.")
            sys.exit(1)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAM_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAM_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, 30)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    # Initialize modules with optimal tracking confidence (0.55 prevents drops on fast moves)
    detector = HandDetector(max_hands=1, detection_con=0.55, track_con=0.55)
    mouse = MouseController()
    media = MediaController()
    hud = UIHud()

    # Application state variables
    current_mode = "MOUSE"  # "MOUSE" or "MEDIA"
    prev_time = time.time()
    fps = 30.0
    action_text = ""
    palm_hold_start = 0.0
    last_mode_toggle_time = 0.0

    window_name = "Real-Time Hand Gesture Virtual Controller"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, config.CAM_WIDTH, config.CAM_HEIGHT)
    window_seen = False

    try:
        while True:
            success, frame = cap.read()
            if not success or frame is None:
                print("[!] Frame dropped or camera disconnected.")
                time.sleep(0.01)
                continue

            # Flip horizontally to behave as a mirror
            if config.FLIP_HORIZONTAL:
                frame = cv2.flip(frame, 1)

            # Compute real-time frames per second (FPS)
            curr_time = time.time()
            dt = curr_time - prev_time
            if dt > 0:
                instant_fps = 1.0 / dt
                fps = 0.85 * fps + 0.15 * instant_fps  # Smooth FPS
            prev_time = curr_time

            # ------------------------------------------------------------------
            # 1. HAND DETECTION & LANDMARK EXTRACTION
            # ------------------------------------------------------------------
            frame = detector.find_hands(frame, draw=config.SHOW_LANDMARKS)
            lm_list, bbox, hand_label = detector.find_positions(frame, draw=False)

            action_text = ""
            hand_detected = len(lm_list) >= 21

            if hand_detected:
                fingers = detector.fingers_up(lm_list, hand_label=hand_label)
                # fingers list format: [Thumb, Index, Middle, Ring, Pinky]

                # --------------------------------------------------------------
                # GESTURE: OPEN PALM (Mode Switcher)
                # --------------------------------------------------------------
                # If all 5 fingers are extended, hold for 0.75s to toggle mode
                if all(fingers):
                    if palm_hold_start == 0.0:
                        palm_hold_start = curr_time
                    elif (
                        curr_time - palm_hold_start >= 0.75
                        and (curr_time - last_mode_toggle_time >= config.MODE_TOGGLE_COOLDOWN)
                    ):
                        current_mode = "MEDIA" if current_mode == "MOUSE" else "MOUSE"
                        last_mode_toggle_time = curr_time
                        palm_hold_start = 0.0
                        action_text = f"SWITCHED TO {current_mode} MODE"
                    else:
                        action_text = "HOLD PALM TO SWITCH MODE"
                else:
                    palm_hold_start = 0.0

                # ==============================================================
                # 2. VIRTUAL MOUSE MODE
                # ==============================================================
                if current_mode == "MOUSE":
                    # Check pinch distance between Index Tip (8) and Thumb Tip (4)
                    dist_index_thumb, frame, info_it = detector.find_distance(
                        8, 4, lm_list, frame, draw=False
                    )

                    # Check pinch distance between Middle Tip (12) and Thumb Tip (4)
                    dist_middle_thumb, frame, info_mt = detector.find_distance(
                        12, 4, lm_list, frame, draw=False
                    )

                    # Check distance between Index Tip (8) and Middle Tip (12)
                    dist_index_middle, frame, info_im = detector.find_distance(
                        8, 12, lm_list, frame, draw=False
                    )

                    # --- GESTURE 1: RIGHT CLICK ---
                    # Middle Finger Tip (12) pinches Thumb Tip (4)
                    if dist_middle_thumb < config.RIGHT_CLICK_DISTANCE and fingers[2] == 1:
                        cv2.circle(
                            frame,
                            (info_mt[4], info_mt[5]),
                            12,
                            config.COLOR_SUCCESS,
                            cv2.FILLED,
                        )
                        if mouse.right_click():
                            action_text = "RIGHT CLICK"
                        else:
                            action_text = "RIGHT CLICK (HOLD)"

                    # --- GESTURE 2: LEFT CLICK & DRAG ---
                    # Index Finger Tip (8) pinches Thumb Tip (4)
                    elif dist_index_thumb < config.LEFT_CLICK_DISTANCE:
                        cv2.circle(
                            frame,
                            (info_it[4], info_it[5]),
                            12,
                            config.COLOR_SUCCESS,
                            cv2.FILLED,
                        )

                        is_dragging = mouse.update_drag_state(is_pinched=True)
                        if is_dragging:
                            action_text = "DRAGGING (DROP TO RELEASE)"
                        else:
                            if mouse.left_click():
                                action_text = "LEFT CLICK"
                            else:
                                action_text = "CLICK READY"

                        # Allow continuous cursor glide while clicking / dragging!
                        mouse.move_cursor(lm_list[8][1], lm_list[8][2])

                    # --- GESTURE 3: SCROLLING MODE ---
                    # Both Index and Middle fingers are UP AND close together (< 45px), Ring and Pinky down
                    elif (
                        fingers[1] == 1
                        and fingers[2] == 1
                        and dist_index_middle < config.SCROLL_INDEX_MIDDLE_DIST
                        and fingers[3] == 0
                    ):
                        mid_y = (lm_list[8][2] + lm_list[12][2]) // 2
                        mid_x = (lm_list[8][1] + lm_list[12][1]) // 2

                        cv2.line(
                            frame,
                            (lm_list[8][1], lm_list[8][2]),
                            (lm_list[12][1], lm_list[12][2]),
                            config.COLOR_WARNING,
                            3,
                        )
                        cv2.circle(frame, (mid_x, mid_y), 8, config.COLOR_WARNING, cv2.FILLED)

                        scroll_dir = mouse.scroll(mid_y)
                        if scroll_dir > 0:
                            action_text = "SCROLLING UP"
                        elif scroll_dir < 0:
                            action_text = "SCROLLING DOWN"
                        else:
                            action_text = "SCROLL MODE READY"

                    # --- GESTURE 4: FREE CURSOR MOVEMENT ---
                    # Whenever Index finger is pointing (fingers[1] == 1),
                    # the cursor glides freely to all monitor edges!
                    elif fingers[1] == 1:
                        mouse.update_drag_state(is_pinched=False)
                        mouse.reset_scroll()
                        x1, y1 = lm_list[8][1], lm_list[8][2]

                        # Sleek visual target reticle on index fingertip
                        cv2.circle(frame, (x1, y1), 8, config.COLOR_PRIMARY, cv2.FILLED)
                        cv2.circle(frame, (x1, y1), 16, config.COLOR_PRIMARY, 2)

                        screen_x, screen_y = mouse.move_cursor(x1, y1)
                        action_text = "CURSOR MOVING"

                    else:
                        mouse.update_drag_state(is_pinched=False)
                        mouse.reset_scroll()

                # ==============================================================
                # 3. VIRTUAL MEDIA CONTROLLER MODE
                # ==============================================================
                elif current_mode == "MEDIA":
                    # --- GESTURE A: PLAY / PAUSE (Fist - All fingers down) ---
                    if not any(fingers):
                        if media.toggle_play_pause():
                            action_text = "PLAY / PAUSE TOGGLED"
                        else:
                            action_text = "PLAY / PAUSE (COOLDOWN)"

                    # --- GESTURE B: MUTE / UNMUTE (Pinky finger extended only) ---
                    elif fingers[4] == 1 and fingers[1] == 0 and fingers[2] == 0 and fingers[3] == 0:
                        if media.toggle_mute():
                            action_text = "MUTE / UNMUTE TOGGLED"
                        else:
                            action_text = "MUTE (COOLDOWN)"

                    # --- GESTURE C: DYNAMIC VOLUME CONTROL (Thumb-Index Distance) ---
                    elif fingers[0] == 1 and fingers[1] == 1 and fingers[2] == 0:
                        dist_thumb_index, frame, line_info = detector.find_distance(
                            4, 8, lm_list, frame, draw=True, r=8, t=2
                        )
                        vol_action, vol_level = media.map_distance_to_volume(dist_thumb_index)
                        if vol_action:
                            action_text = f"VOLUME {vol_action} ({vol_level}%)"
                        else:
                            action_text = f"VOLUME LEVEL: {vol_level}%"

                    # --- GESTURE D: NEXT TRACK (Three fingers UP: Index, Middle, Ring) ---
                    elif fingers[1] == 1 and fingers[2] == 1 and fingers[3] == 1 and fingers[4] == 0:
                        if media.next_track():
                            action_text = "NEXT TRACK >>"
                        else:
                            action_text = "TRACK SKIP (COOLDOWN)"

                    else:
                        media.reset_volume_tracking()

            else:
                # No hand detected: safely reset drag & scroll states
                mouse.update_drag_state(is_pinched=False)
                mouse.reset_scroll()
                media.reset_volume_tracking()
                palm_hold_start = 0.0

            # ------------------------------------------------------------------
            # 4. RENDER UI / HUD OVERLAY
            # ------------------------------------------------------------------
            hud.draw_active_region(frame)
            hud.draw_header(frame, current_mode, fps)
            hud.draw_status_bar(
                frame,
                action_text,
                hand_detected=hand_detected,
                hand_label=hand_label if hand_detected else "None",
            )

            if current_mode == "MEDIA":
                hud.draw_volume_bar(frame, media.virtual_volume_level)

            hud.draw_help_card(frame, current_mode)

            # Display composite video frame
            cv2.imshow(window_name, frame)

            # ------------------------------------------------------------------
            # 5. KEYBOARD CONTROLS & WINDOW CLOSE CHECK
            # ------------------------------------------------------------------
            key = cv2.waitKey(1) & 0xFF
            try:
                visible = cv2.getWindowProperty(window_name, cv2.WND_PROP_VISIBLE)
                if visible > 0:
                    window_seen = True
                elif window_seen:
                    print("[*] Window closed by user.")
                    break
            except cv2.error:
                print("[*] Window closed by user.")
                break

            if key in [ord("q"), ord("Q"), 27]:  # 'q' or ESC
                print("[*] Exit requested by user.")
                break
            elif key in [ord("m"), ord("M")]:    # 'm' toggles Mode
                current_mode = "MEDIA" if current_mode == "MOUSE" else "MOUSE"
                print(f"[*] Mode switched to: {current_mode}")
            elif key in [ord("h"), ord("H")]:    # 'h' toggles Help card
                hud.toggle_help()

    except KeyboardInterrupt:
        print("\n[*] Program interrupted via terminal.")
    finally:
        # Cleanup and release hardware resources
        mouse.update_drag_state(is_pinched=False)
        cap.release()
        cv2.destroyAllWindows()
        print("[*] Camera released and windows closed. Goodbye!")


if __name__ == "__main__":
    main()
