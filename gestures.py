"""
Turns the 21 hand points into one gesture name.

All distances are divided by the palm length, and "straight" is measured from the
wrist. So the hand can be near or far, tilted, left or right.
"""

import math

import config

NONE = "NONE"
MOVE = "MOVE"                # index finger up
LEFT_PINCH = "LEFT_PINCH"    # thumb and index together
RIGHT_PINCH = "RIGHT_PINCH"  # thumb and middle together
SCROLL = "SCROLL"            # index and middle up, side by side
PALM = "PALM"                # all fingers open
FIST = "FIST"                # all fingers folded
LITTLE = "LITTLE"            # only the little finger up
THREE = "THREE"              # index, middle and ring up
VOLUME = "VOLUME"            # only thumb and index used

WRIST = 0
STRAIGHT = 1.14              # fingertip this much farther from the wrist than its middle joint


class Hand:
    """Measurements of one hand, in palm lengths."""

    def __init__(self, points):
        self.points = points
        self.palm = max(
            self._pixels(0, 9), self._pixels(0, 5), 1.35 * self._pixels(5, 17), 1.0
        )
        self.index_gap = self.distance(4, 8)
        self.middle_gap = self.distance(4, 12)
        self.index, self.middle, self.ring, self.little = (
            self._straight(base) for base in (5, 9, 13, 17)
        )
        self.thumb_from_index = self.distance(4, 5)     # thumb tip to index knuckle
        self.thumb_from_little = self.distance(4, 17)   # thumb tip to little-finger knuckle

    def _pixels(self, a, b):
        (ax, ay), (bx, by) = self.points[a], self.points[b]
        return math.hypot(ax - bx, ay - by)

    def distance(self, a, b):
        return self._pixels(a, b) / self.palm

    def _straight(self, base):
        tip = self._pixels(base + 3, WRIST)
        middle_joint = max(self._pixels(base + 1, WRIST), 1.0)
        return tip / middle_joint > STRAIGHT and tip / self.palm > 1.0

    def meets_thumb(self, tip, limit, reach, lift):
        """
        True if the thumb touches this fingertip away from the palm. In a fist the
        tips are close too, but there they lie on the palm, near the knuckles:
        reach = how far the tip must be from the wrist, lift = thumb from the knuckle.
        """
        return (
            self.distance(4, tip) < limit
            and self.distance(tip, WRIST) > reach
            and self.distance(4, tip - 3) > lift
        )


class GestureReader:
    """Remembers the last gesture, so that it does not flicker at the limits."""

    def __init__(self):
        self.last = NONE

    def read(self, hand, mode):
        self.last = self._mouse(hand) if mode == "MOUSE" else self._media(hand)
        return self.last

    def reset(self):
        self.last = NONE

    @staticmethod
    def _is_palm(hand):
        return (
            hand.index and hand.middle and hand.ring and hand.little
            and hand.thumb_from_little > 0.60       # thumb not folded over the palm
            and hand.index_gap > 0.55
        )

    def _mouse(self, hand):
        # A pinch that is going on gets easier limits, so a drag does not break halfway.
        if self.last == LEFT_PINCH:
            left = hand.meets_thumb(8, config.PINCH_OFF, reach=0.95, lift=0.20)
        else:
            left = hand.meets_thumb(8, config.PINCH_ON, reach=1.12, lift=0.36)
        if self.last == RIGHT_PINCH:
            right = hand.meets_thumb(12, config.PINCH_OFF, reach=0.90, lift=0.15)
        else:
            right = hand.meets_thumb(12, config.PINCH_ON, reach=1.03, lift=0.24)
        if self.last == RIGHT_PINCH and right:
            return RIGHT_PINCH
        if left:
            return LEFT_PINCH
        if right and hand.index_gap > config.PINCH_ON + 0.06:
            return RIGHT_PINCH
        if self._is_palm(hand):
            return PALM
        if hand.index and hand.middle and not hand.ring:
            limit = config.SCROLL_TOGETHER + (0.08 if self.last == SCROLL else 0.0)
            if hand.distance(8, 12) < limit:
                return SCROLL
        if hand.index:
            return MOVE
        return NONE

    def _media(self, hand):
        if self._is_palm(hand):
            return PALM
        if not hand.middle and not hand.ring and not hand.little:
            apart = 0.30 if self.last == VOLUME else 0.42
            if hand.thumb_from_index > apart and hand.distance(8, WRIST) > 1.08:
                return VOLUME
            folded = all(hand.distance(tip, WRIST) < 1.0 for tip in (12, 16, 20))
            if folded and not hand.index and hand.thumb_from_little < 1.10:
                return FIST
        if hand.index and hand.middle and hand.ring and not hand.little:
            return THREE
        if hand.little and not hand.index and not hand.middle and not hand.ring:
            return LITTLE
        return NONE
