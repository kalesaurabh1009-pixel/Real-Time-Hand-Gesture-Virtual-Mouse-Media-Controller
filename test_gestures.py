"""
Checks the gesture rules without a camera and without moving your real mouse.

Run:  python test_gestures.py
Each hand below is made of the same 21 points that MediaPipe gives.
"""

import math
import sys
import types

LOG = []
CURSOR = [960, 540]


def _record(name):
    def action(*args, **options):
        if name == "moveTo":
            CURSOR[:] = args[:2]
        else:
            LOG.append(args[0] if name == "press" else name)
    return action


# A stand-in for PyAutoGUI, so nothing is really clicked.
fake = types.ModuleType("pyautogui")
fake.size = lambda: (1920, 1080)
fake.position = lambda: tuple(CURSOR)
for _name in ("click", "mouseDown", "mouseUp", "press", "scroll", "moveTo"):
    setattr(fake, _name, _record(_name))
sys.modules["pyautogui"] = fake

import mouse_controller  # noqa: E402

mouse_controller.set_cursor = lambda x, y: CURSOR.__setitem__(slice(None), (x, y))

from gesture_controller import GestureController  # noqa: E402

KNUCKLES = {"index": (-28, -92), "middle": (-4, -98), "ring": (19, -92), "little": (40, -78)}
UP = {
    "index": [(-34, -132), (-37, -156), (-39, -177)],
    "middle": [(-4, -142), (-4, -169), (-4, -192)],
    "ring": [(24, -133), (27, -158), (29, -179)],
    "little": [(50, -108), (56, -127), (60, -144)],
}
DOWN = {
    "index": [(-31, -113), (-27, -92), (-24, -75)],
    "middle": [(-5, -121), (-3, -98), (-2, -79)],
    "ring": [(20, -113), (20, -91), (19, -74)],
    "little": [(42, -97), (41, -78), (39, -63)],
}
THUMB_OPEN = [(-30, -18), (-54, -42), (-74, -62), (-91, -81)]
THUMB_IN = [(-28, -18), (-44, -43), (-27, -60), (-4, -64)]


def hand(up=(), thumb=THUMB_IN, size=1.1, tilt=0, mirror=False, x=320, y=300, **bent):
    points = [(0, 0), *thumb]
    for finger, knuckle in KNUCKLES.items():
        points += [knuckle, *bent.get(finger, (UP if finger in up else DOWN)[finger])]
    cos, sin = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    side = -1 if mirror else 1
    return [(x + size * (side * a * cos - b * sin), y + size * (side * a * sin + b * cos)) for a, b in points]


def pinch(**look):
    return hand(("middle", "ring", "little"), [(-30, -18), (-53, -43), (-66, -70), (-66, -97)],
                index=[(-44, -129), (-60, -123), (-67, -106)], **look)


def right_pinch(**look):
    return hand(("index", "ring", "little"), [(-30, -18), (-50, -44), (-56, -74), (-45, -101)],
                middle=[(-14, -107), (-27, -116), (-39, -116)], **look)


def point(**look):
    return hand(("index",), **look)


def palm(**look):
    return hand(("index", "middle", "ring", "little"), THUMB_OPEN, **look)


def play(*scenes, mode="MOUSE"):
    """Shows scenes of (seconds, hand) at 30 pictures a second. Returns (actions, controller)."""
    LOG.clear()
    control, now = GestureController(), 1.0
    control.mode = mode
    for seconds, shape in scenes:
        for _ in range(round(seconds * 30)):
            now += 1 / 30
            control.update(shape, (640, 480), now)
            control.mouse.glide.step(1 / 30)
    return list(LOG), control


LOOKS = [dict(size=s, tilt=t, mirror=m) for s in (0.7, 1.1, 1.6) for t in (-20, 0, 20) for m in (False, True)]


def test_one_pinch_is_one_click():
    for look in LOOKS:
        assert play((0.4, point(**look)), (2.0, pinch(**look)), (0.4, point(**look)))[0] == ["mouseDown", "mouseUp"]


def test_right_click_once():
    for look in LOOKS:
        assert play((0.4, point(**look)), (1.0, right_pinch(**look)), (0.4, point(**look)))[0] == ["click"]


def test_fist_never_clicks():
    for look in LOOKS:
        assert play((0.4, point(**look)), (2.0, hand(**look)))[0] == []


def test_media_keys_act_once_even_when_held():
    for look in LOOKS:
        for shape, key in (
            (hand(**look), "playpause"),
            (hand(("little",), **look), "volumemute"),
            (hand(("index", "middle", "ring"), **look), "nexttrack"),
        ):
            assert play((3.0, shape), mode="MEDIA")[0] == [key]


def test_fist_works_again_after_opening():
    fist, finger = hand(), point()
    assert play((1, fist), (0.5, finger), (1, fist), mode="MEDIA")[0] == ["playpause"] * 2


def test_palm_changes_mode_only_once():
    for look in LOOKS:
        assert play((4.0, palm(**look)))[1].mode == "MEDIA"


def test_volume_follows_the_gap():
    wide = hand(("index",), THUMB_OPEN)
    near = hand((), [(-30, -18), (-54, -42), (-74, -66), (-78, -94)], index=[(-44, -132), (-64, -130), (-76, -112)])
    assert set(play((1.5, wide), mode="MEDIA")[0]) == {"volumeup"}
    assert set(play((1.5, near), mode="MEDIA")[0]) == {"volumedown"}


def test_button_is_released_when_the_hand_disappears():
    log, control = play((0.4, point()), (0.5, pinch()), (0.6, None))
    assert log == ["mouseDown", "mouseUp"] and not control.mouse.holding


def test_scroll_goes_both_ways():
    two = dict(up=("index", "middle"), index=[(-26, -133), (-23, -157), (-21, -178)])
    log, control = play((0.3, hand(**two)), *[(1 / 30, hand(y=300 - 6 * i, **two)) for i in range(15)])
    assert log.count("scroll") >= 4 and control.text.startswith("SCROLL")


if __name__ == "__main__":
    tests = [(name, test) for name, test in globals().items() if name.startswith("test_")]
    for name, test in tests:
        test()
        print("ok  ", name[5:].replace("_", " "))
    print(f"\nAll {len(tests)} checks passed.")
