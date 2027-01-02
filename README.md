# Hand Gesture Virtual Mouse and Media Controller

Control your mouse, volume and music with hand gestures and a normal webcam. Built in Python with OpenCV, MediaPipe and PyAutoGUI.

## Gestures

Hold an open palm for about a second to switch between the two modes.

**Mouse mode**

| Gesture | Action |
|---|---|
| Index finger up | Move the cursor |
| Pinch thumb and index finger | Left click |
| Pinch twice quickly | Double click |
| Pinch and move the hand | Drag, drops when you let go |
| Pinch thumb and middle finger | Right click |
| Index and middle fingers together, move the hand | Scroll |

**Media mode**

| Gesture | Action |
|---|---|
| Thumb and index finger wide apart | Volume up |
| Thumb and index finger close together | Volume down |
| Fist | Play or pause |
| Only little finger up | Mute or unmute |
| Three fingers up | Next track |

Fist, little finger and three fingers act once. To use one again, show something else first.

## Run it

On Windows, run `install.bat` once, then `run.bat`. Or use the terminal:

```bash
pip install -r requirements.txt
python main.py
```

Keys in the window: `M` switches mode, `H` shows or hides the help, `Q` or `Esc` quits.

## How it works

1. `camera.py` reads the webcam in its own thread and keeps only the newest picture.
2. `hand_detector.py` finds 21 points on the hand with MediaPipe.
3. `gestures.py` turns the points into a gesture. Distances are measured in palm lengths, so the hand can be near, far or tilted.
4. `gesture_controller.py` waits until a gesture is steady and decides what it does.
5. `mouse_controller.py` and `media_controller.py` move the cursor, click, scroll and press the media keys.
6. `ui_hud.py` draws the window.

Two details that make it comfortable to use:

- **Smooth cursor.** The camera gives about 30 pictures a second. A small thread moves the cursor 120 times a second in between, and smoothing is strong only when the hand is still.
- **Clicks that hit.** When you pinch, the fingertip moves. The program remembers where the cursor was before the finger bent and clicks there.

Settings for speed, zone and hold times are in `config.py`.

## Test it without a camera

```bash
python test_gestures.py
```

## If something does not work

- **Slow or jerky:** turn on more light. Many webcams give only 10 to 15 pictures a second in a dark room. The window tells you when this happens.
- **No picture:** close other apps that use the camera, or try `CAMERA_INDEX = 1` in `config.py`.
- **Clicks do nothing in one app:** Windows blocks this for apps that run as administrator.

## Credits

`hand_landmarker.task` is Google's pre-trained MediaPipe hand model.

## How this was made

The idea is mine. I built the app with help from AI tools and made my own changes to the code.
