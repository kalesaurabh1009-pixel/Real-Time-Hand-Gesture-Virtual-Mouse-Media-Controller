"""
Settings for the Hand Gesture Virtual Mouse & Media Controller.

Every distance marked "palm" is measured in palm lengths, not in pixels, so the
gestures work the same whether the hand is near the camera or far from it.
"""

# ------------------------------------------------------------------------------
# 1. CAMERA
# ------------------------------------------------------------------------------
CAMERA_INDEX = 0           # 0 = built-in webcam. Use 1 or 2 for a USB camera.
CAM_WIDTH = 640
CAM_HEIGHT = 480
CAM_FPS = 30
FLIP_HORIZONTAL = True     # Show the picture like a mirror

# ------------------------------------------------------------------------------
# 2. ACTIVE ZONE: the part of the picture that covers the whole screen (0.0 - 1.0)
# ------------------------------------------------------------------------------
# The bottom edge is at 66% on purpose. Lower than that, the palm leaves the
# picture and the camera loses the hand before the cursor reaches the taskbar.
ZONE_LEFT = 0.15
ZONE_RIGHT = 0.85
ZONE_TOP = 0.12
ZONE_BOTTOM = 0.66

# ------------------------------------------------------------------------------
# 3. CURSOR FEEL
# ------------------------------------------------------------------------------
SMOOTH_MIN_CUTOFF = 0.8    # Lower = steadier when the hand is still
SMOOTH_BETA = 0.006       # Higher = less lag when the hand moves fast
SMOOTH_SPEED_CUTOFF = 10.0  # How quickly a change of speed is noticed
CURSOR_AHEAD = 0.022       # Seconds the cursor looks ahead while the hand moves
CURSOR_RATE = 120          # Cursor updates per second (the camera only gives 30)
CURSOR_GLIDE = 0.010       # Seconds used to glide between two camera pictures

# ------------------------------------------------------------------------------
# 4. CLICK, DRAG AND SCROLL
# ------------------------------------------------------------------------------
PINCH_ON = 0.30            # palm: thumb and finger closer than this = pinch
PINCH_OFF = 0.42           # palm: must open wider than this to let go
DRAG_START = 0.13          # palm: move this far while pinching to start a drag
DOUBLE_CLICK_TIME = 0.60   # Two pinches within this time click on the same spot
SCROLL_TOGETHER = 0.33     # palm: index and middle closer than this = scroll
SCROLL_STEP = 0.10         # palm: hand movement for one wheel step

# ------------------------------------------------------------------------------
# 5. MEDIA
# ------------------------------------------------------------------------------
VOLUME_LOW_GAP = 0.50      # palm: thumb-index gap below this = volume down
VOLUME_HIGH_GAP = 0.90     # palm: gap above this = volume up, in between = stay
VOLUME_SLOWEST = 4         # Volume steps per second just outside the middle
VOLUME_FASTEST = 14        # Volume steps per second at full stretch

# ------------------------------------------------------------------------------
# 6. HOLD TIMES (seconds)
# ------------------------------------------------------------------------------
PALM_HOLD = 0.75           # Open palm this long = switch mode
MEDIA_HOLD = 0.25          # Fist, little finger or three fingers this long = act once
LOST_HAND_GRACE = 0.25     # Hand may vanish this long without dropping a drag

# ------------------------------------------------------------------------------
# 7. ON-SCREEN DISPLAY (colours are in BGR order)
# ------------------------------------------------------------------------------
COLOR_PRIMARY = (255, 180, 50)
COLOR_SECONDARY = (230, 80, 160)
COLOR_ACCENT = (0, 220, 255)
COLOR_SUCCESS = (80, 220, 100)
COLOR_WARNING = (0, 140, 255)
COLOR_DANGER = (60, 60, 255)
COLOR_TEXT = (255, 255, 255)
COLOR_DARK = (25, 25, 25)
COLOR_ACTIVE_BOX = (0, 255, 200)

SHOW_FPS = True
SHOW_LANDMARKS = True
SHOW_ACTIVE_BOX = True
SHOW_HELP_OVERLAY = True
