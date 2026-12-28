# Hand Gesture Virtual Mouse and Media Controller

Control your mouse, volume and music with hand gestures and a normal webcam. Built in Python with OpenCV, MediaPipe and PyAutoGUI.

## Gestures

Hold an open palm for about a second to switch between the two modes.

**Mouse mode**

| Gesture | Action |
|---|---|
| Point with index finger | Move the cursor |
| Pinch index finger and thumb | Left click, or hold to drag |
| Pinch middle finger and thumb | Right click |
| Index and middle fingers together | Scroll |

**Media mode**

| Gesture | Action |
|---|---|
| Change the thumb and index finger distance | Volume |
| Fist | Play or pause |
| Only little finger up | Mute or unmute |
| Three fingers up | Next track |

## How it works

1. OpenCV reads the webcam.
2. MediaPipe finds 21 points on the hand.
3. The code checks which fingers are up and how far apart they are.
4. PyAutoGUI sends the mouse or media action to the computer.

Cursor movement is smoothed so it doesn't shake.

## Run it

On Windows, run `install.bat` once, then `run.bat`. Or use the terminal:

```bash
pip install -r requirements.txt
python main.py
```

Keys: `M` switches mode, `H` shows help, `Q` or `Esc` quits. Speed and sensitivity settings are in `config.py`.

## Credits

`hand_landmarker.task` is Google's pre-trained MediaPipe hand model.

## How this was made

The idea is mine. I built the app with help from AI tools and made my own changes to the code.
