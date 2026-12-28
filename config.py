"""
Configuration module for Real-Time Hand Gesture Virtual Mouse & Media Controller.
Centralizes all system parameters, camera settings, thresholds, and HUD styling.
"""

import pyautogui

# ==============================================================================
# 1. CAMERA & RESOLUTION SETTINGS
# ==============================================================================
CAMERA_INDEX = 0          # Primary webcam (change to 1 or 2 for external USB cameras)
CAM_WIDTH = 640           # Webcam capture width (pixels)
CAM_HEIGHT = 480          # Webcam capture height (pixels)
FLIP_HORIZONTAL = True    # Flip frame horizontally to act like a mirror

# ==============================================================================
# 2. SCREEN & ACTIVE REGION
# ==============================================================================
# Get primary monitor screen dimensions
SCREEN_WIDTH, SCREEN_HEIGHT = pyautogui.size()

# Active Region Margins (Frame Reduction):
# Asymmetric horizontal and vertical margins allow reaching all 4 screen corners
# naturally on widescreen monitors without straining or moving out of camera view.
FRAME_REDUCTION_X = 65    # Horizontal deadzone margin (pixels)
FRAME_REDUCTION_Y = 50    # Vertical deadzone margin (pixels)
FRAME_REDUCTION = 60      # Legacy fallback

# ==============================================================================
# 3. HIGH-SPEED ADAPTIVE SMOOTHING & MOTION
# ==============================================================================
# Velocity-Adaptive Smoothing:
# Fast hand movement -> Low smoothing (1.3) = Zero perceptible lag, instant tracking
# Slow movement -> Higher smoothing (3.2) = Eliminates hand tremors for clicking precision
SMOOTHING_FAST = 1.3
SMOOTHING_SLOW = 3.2
SMOOTHING = 2.0           # Default reference

# Micro-movement deadzone (set very low so pointer moves freely to every pixel)
DEADZONE_PIXELS = 0.5

# ==============================================================================
# 4. GESTURE DETECTION THRESHOLDS (PIXELS & TIMING)
# ==============================================================================
# Pinch distance thresholds (Euclidean distance between fingertip landmarks)
LEFT_CLICK_DISTANCE = 32         # Index Tip (8) to Thumb Tip (4)
RIGHT_CLICK_DISTANCE = 34        # Middle Tip (12) to Thumb Tip (4)
DRAG_HOLD_DELAY = 0.40           # Seconds to hold pinch before initiating mouse drag
CLICK_COOLDOWN = 0.28            # Minimum seconds between consecutive clicks

# Scroll Settings
SCROLL_INDEX_MIDDLE_DIST = 45    # Max distance between index & middle to engage scroll mode
SCROLL_SENSITIVITY = 15          # Pixels of vertical hand movement per scroll tick
SCROLL_SPEED_MULTIPLIER = 140    # Scroll units per tick
SCROLL_COOLDOWN = 0.05           # Minimum seconds between scroll increments

# Media Controller Settings
VOLUME_STEP = 2                  # Volume steps to increment/decrement
VOLUME_COOLDOWN = 0.10           # Seconds between volume adjustments
MEDIA_ACTION_COOLDOWN = 0.60     # Seconds cooldown for play/pause and mute triggers

# Mode Toggle Cooldown
MODE_TOGGLE_COOLDOWN = 1.0       # Cooldown in seconds for gesture-based mode toggle

# ==============================================================================
# 5. VISUAL HUD & THEME COLORS (BGR Format for OpenCV)
# ==============================================================================
COLOR_PRIMARY = (255, 180, 50)     # Neon Cyan / Sky Blue
COLOR_SECONDARY = (230, 80, 160)   # Vivid Purple / Magenta
COLOR_ACCENT = (0, 220, 255)       # Amber Gold
COLOR_SUCCESS = (80, 220, 100)     # Lime Green
COLOR_WARNING = (0, 140, 255)      # Orange
COLOR_DANGER = (60, 60, 255)       # Crimson Red
COLOR_TEXT = (255, 255, 255)        # Pure White
COLOR_DARK = (25, 25, 25)          # Dark Charcoal Background
COLOR_ACTIVE_BOX = (0, 255, 200)   # Cyan / Mint border for active region

# HUD Display Toggles
SHOW_FPS = True
SHOW_LANDMARKS = True
SHOW_ACTIVE_BOX = True
SHOW_HELP_OVERLAY = True
