import pygame
import sys
import os
from threading import Thread, Lock
import math
import time
from collections import deque
from datetime import datetime

# Add parent directory to path to import client library
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'client'))
from keyboard_client import KeyboardClient

# Initialize Pygame
pygame.init()

# Constants
WIDTH, HEIGHT = 900, 400
MENU_HEIGHT = 50
BG_COLOR = (20, 20, 30)
MENU_BG_COLOR = (30, 30, 40)
KEY_COLOR = (50, 50, 60)
PRESSED_COLOR = (100, 200, 100)
TEXT_COLOR = (200, 200, 200)
DROPDOWN_COLOR = (60, 60, 70)
DROPDOWN_HOVER_COLOR = (80, 80, 90)
ACCENT_COLOR = (100, 200, 100)
GRAPH_COLOR = (80, 150, 220)
FPS = 60
STEP = 15
current_layer = 0
# Setup display
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Keyboard Visualizer")
clock = pygame.time.Clock()


# Font
font = pygame.font.Font(None, 20)
menu_font = pygame.font.Font(None, 24)

# Font
font = pygame.font.Font(None, 20)
menu_font = pygame.font.Font(None, 24)
small_font = pygame.font.Font(None, 16)
word_count_font = pygame.font.Font(None, 48)


# Track pressed keys
pressed_keys = set()

# Rotary encoder states
left_knob_angle = 0
right_knob_angle = 0

# Keyboard selection - not needed for broadcast client, but kept for UI consistency
connection_status = "Disconnected"
status_color = (200, 50, 50)

# Ortholinear Split Keyboard Layout (Dvorak)
KEY_SIZE = 50
KEY_GAP = 5
SPLIT_GAP = 180

# Left half starting position (adjusted for menu)
LEFT_X = 20
LEFT_Y = MENU_HEIGHT + 20

# Right half starting position
RIGHT_X = LEFT_X + (6 * (KEY_SIZE + KEY_GAP)) + SPLIT_GAP
RIGHT_Y = LEFT_Y

layer_maps = {
    0: [
        # LEFT HALF
        # Row 1 - Number row left
        [
            ('Esc', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('1', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('2', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('3', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('4', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('5', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 2 - Top letter row left
        [
            ('`', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ("'", LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            (',', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('.', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('P', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('Y', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 3 - Home row left
        [
            ('Tab', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('A', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('O', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('E', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('U', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('I', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 4 - Bottom letter row left
        [
            ('Caps', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            (';', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('Q', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('J', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('K', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('X', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 5 - Thumb cluster left
        [
            ('Win', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('Alt', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('Ctrl', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('Shift', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('Space', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE*2 + KEY_GAP, KEY_SIZE),
        ],

        # RIGHT HALF
        # Row 1 - Number row right
        [
            ('6', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('7', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('8', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('9', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('0', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('Back', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 2 - Top letter row right
        [
            ('F', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('G', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('C', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('R', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('L', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('/', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 3 - Home row right
        [
            ('D', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('H', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('T', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('N', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('S', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('-', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 4 - Bottom letter row right
        [
            ('B', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('M', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('W', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('V', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('Z', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('=', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 5 - Thumb cluster right
        [
            ('Enter', RIGHT_X - 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE*2 + KEY_GAP, KEY_SIZE),
            ('LU', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('LD', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('|', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('BT', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
    ],

    1: [
        # LEFT HALF
        # Row 1 - Function keys left
        [
            ('', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('F1', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('F2', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('F3', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('F4', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('F5', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 2 - Top row left
        [
            ('', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('å', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('ö', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 3 - Home row left
        [
            ('', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('ä', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('ö', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('ß', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('ü', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 4 - Bottom row left
        [
            ('', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 5 - Thumb cluster left
        [
            ('', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE*2 + KEY_GAP, KEY_SIZE),
        ],

        # RIGHT HALF
        # Row 1 - Function keys right
        [
            ('F6', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('F7', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('F8', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('F9', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('F10', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('F11', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 2 - Top row right
        [
            ('Ins', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('Home', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('PrtSc', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('(', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            (')', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('F12', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 3 - Home row right
        [
            ('Del', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('End', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('ScrLk', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('{', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('}', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('—', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 4 - Bottom row right
        [
            ('Cut', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('Copy', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('Paste', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('[', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            (']', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 5 - Thumb cluster right
        [
            ('', RIGHT_X - 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE*2 + KEY_GAP, KEY_SIZE),
            ('LU', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
    ],

    2: [
        # LEFT HALF
        # Row 1 - Top row left
        [
            ('Esc', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('1', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('NmLk', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('F3', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('4', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('5', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 2 - Second row left
        [
            ('`', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ("'", LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP7', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP8', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP9', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('Y', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 3 - Home row left
        [
            ('Tab', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP0', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP4', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP5', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP6', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('I', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 4 - Bottom row left
        [
            ('Ins', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP1', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP2', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP3', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('X', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 5 - Thumb cluster left
        [
            ('', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE*2 + KEY_GAP, KEY_SIZE),
        ],

        # RIGHT HALF
        # Row 1 - Top row right
        [
            ('ܼ', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('п', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('ф', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('ц', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('ч', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('щ', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 2 - Second row right
        [
            ('†', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP7', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP8', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP9', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('ܪ', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('ܩ', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 3 - Home row right
        [
            ('ъ', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP4', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP5', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP6', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP0', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('NmLk', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 4 - Bottom row right
        [
            ('₽', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP1', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP2', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('KP3', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('ж', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('и', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 5 - Thumb cluster right
        [
            ('', RIGHT_X - 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE*2 + KEY_GAP, KEY_SIZE),
            ('', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('LD', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
    ],

    3: [
        # LEFT HALF
        # Row 1 - Bluetooth row left
        [
            ('BTCLR', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('BT0', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('BT1', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('BT2', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('BT3', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('BT4', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 2 - Settings row left
        [
            ('EPWR', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('UNLK', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 3 - Empty row left
        [
            ('', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 4 - Bottom row left
        [
            ('BTclr', LEFT_X + 0*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('CAPS', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 5 - Thumb cluster left
        [
            ('', LEFT_X + 1*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 2*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 3*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 4*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', LEFT_X + 5*(KEY_SIZE+KEY_GAP), LEFT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE*2 + KEY_GAP, KEY_SIZE),
        ],

        # RIGHT HALF
        # Row 1 - Empty row right
        [
            ('', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 0*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 2 - Empty row right
        [
            ('', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 1*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 3 - Empty row right
        [
            ('', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 2*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 4 - Empty row right
        [
            ('', RIGHT_X + 0*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 5*(KEY_SIZE+KEY_GAP), RIGHT_Y + 3*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
        # Row 5 - Thumb cluster right
        [
            ('', RIGHT_X - 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE*2 + KEY_GAP, KEY_SIZE),
            ('', RIGHT_X + 1*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 2*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('', RIGHT_X + 3*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
            ('BT', RIGHT_X + 4*(KEY_SIZE+KEY_GAP), RIGHT_Y + 4*(KEY_SIZE+KEY_GAP), KEY_SIZE, KEY_SIZE),
        ],
    ],
}
# Map physical keys to their keyboard positions (row, col)
# This allows us to find which key label to highlight on any layer
physical_key_to_position = {
    # Left half
    'KEY_ESC': (0, 0), 'KEY_1': (0, 1), 'KEY_2': (0, 2), 'KEY_3': (0, 3), 'KEY_4': (0, 4), 'KEY_5': (0, 5),
    'KEY_GRAVE': (1, 0), 'KEY_APOSTROPHE': (1, 1), 'KEY_COMMA': (1, 2), 'KEY_DOT': (1, 3), 'KEY_P': (1, 4), 'KEY_Y': (1, 5),
    'KEY_TAB': (2, 0), 'KEY_A': (2, 1), 'KEY_O': (2, 2), 'KEY_E': (2, 3), 'KEY_U': (2, 4), 'KEY_I': (2, 5),
    'KEY_CAPSLOCK': (3, 0), 'KEY_SEMICOLON': (3, 1), 'KEY_Q': (3, 2), 'KEY_J': (3, 3), 'KEY_K': (3, 4), 'KEY_X': (3, 5),
    'KEY_LEFTMETA': (4, 0), 'KEY_LEFTALT': (4, 1), 'KEY_LEFTCTRL': (4, 2), 'KEY_LEFTSHIFT': (4, 3), 'KEY_SPACE': (4, 4),

    # Right half
    'KEY_6': (5, 0), 'KEY_7': (5, 1), 'KEY_8': (5, 2), 'KEY_9': (5, 3), 'KEY_0': (5, 4), 'KEY_BACKSPACE': (5, 5),
    'KEY_F': (6, 0), 'KEY_G': (6, 1), 'KEY_C': (6, 2), 'KEY_R': (6, 3), 'KEY_L': (6, 4), 'KEY_SLASH': (6, 5),
    'KEY_D': (7, 0), 'KEY_H': (7, 1), 'KEY_T': (7, 2), 'KEY_N': (7, 3), 'KEY_S': (7, 4), 'KEY_MINUS': (7, 5),
    'KEY_B': (8, 0), 'KEY_M': (8, 1), 'KEY_W': (8, 2), 'KEY_V': (8, 3), 'KEY_Z': (8, 4), 'KEY_EQUAL': (8, 5),
    'KEY_ENTER': (9, 0), 'KEY_F24': (9, 1), 'KEY_F23': (9, 2), 'KEY_BACKSLASH': (9, 3), 'KEY_F22': (9, 4),
}
# Broadcast server keycode to display name mapping
broadcast_key_map = {
    'KEY_F22': 'F22',
    'KEY_F23': 'F23',
    'KEY_F24': 'F24',
    'KEY_ESC': 'Esc',
    'KEY_BACKSPACE': 'Back',
    'KEY_TAB': 'Tab',
    'KEY_CAPSLOCK': 'Caps',
    'KEY_ENTER': 'Enter',
    'KEY_LEFTSHIFT': 'Shift',
    'KEY_RIGHTSHIFT': 'Shift',
    'KEY_LEFTCTRL': 'Ctrl',
    'KEY_RIGHTCTRL': 'Ctrl',
    'KEY_LEFTALT': 'Alt',
    'KEY_RIGHTALT': 'Alt',
    'KEY_LEFTMETA': 'Win',
    'KEY_RIGHTMETA': 'Win',
    'KEY_SPACE': 'Space',
    'KEY_UP': 'Up',
    'KEY_DOWN': 'Down',
    'KEY_LEFT': 'Left',
    'KEY_RIGHT': 'Right',
    'KEY_GRAVE': '`',
    'KEY_APOSTROPHE': "'",
    'KEY_COMMA': ',',
    'KEY_DOT': '.',
    'KEY_SEMICOLON': ';',
    'KEY_SLASH': '/',
    'KEY_MINUS': '-',
    'KEY_EQUAL': '=',
    'KEY_BACKSLASH': '|',
    # Numbers
    'KEY_1': '1', 'KEY_2': '2', 'KEY_3': '3', 'KEY_4': '4', 'KEY_5': '5',
    'KEY_6': '6', 'KEY_7': '7', 'KEY_8': '8', 'KEY_9': '9', 'KEY_0': '0',
    # Letters
    'KEY_A': 'A', 'KEY_B': 'B', 'KEY_C': 'C', 'KEY_D': 'D', 'KEY_E': 'E',
    'KEY_F': 'F', 'KEY_G': 'G', 'KEY_H': 'H', 'KEY_I': 'I', 'KEY_J': 'J',
    'KEY_K': 'K', 'KEY_L': 'L', 'KEY_M': 'M', 'KEY_N': 'N', 'KEY_O': 'O',
    'KEY_P': 'P', 'KEY_Q': 'Q', 'KEY_R': 'R', 'KEY_S': 'S', 'KEY_T': 'T',
    'KEY_U': 'U', 'KEY_V': 'V', 'KEY_W': 'W', 'KEY_X': 'X', 'KEY_Y': 'Y',
    'KEY_Z': 'Z',
}

# WPM Tracking System
class TypingStats:
    def __init__(self):
        self.lock = Lock()
        self.total_words = 0
        self.total_characters = 0
        self.session_start = None
        self.last_keystroke_time = None
        self.active_time = 0.0
        self.dead_time = 0.0
        self.dead_time_threshold = 0.5
        self.target_wpm = 0.0
        self.current_wpm = 0.0
        self.decay_rate = 0.90   # higher = slower decay (0.85–0.95 is good)
        self.decay_per_second = 23.0  # tune this (WPM/sec)

        # WPM timeline (store WPM values over time)
        self.wpm_timeline = deque(maxlen=180)  # 3 seconds at 60Hz
        self.last_update = time.time()
        self.current_wpm = 0

        # For calculating WPM
        self.last_was_space = False
        self.keystroke_buffer = deque(maxlen=300)  # Last 5 seconds of keystrokes

    def is_character_key(self, key):
        """Check if a key produces a character"""
        excluded = [
            'KEY_LEFTSHIFT', 'KEY_RIGHTSHIFT',
            'KEY_LEFTCTRL', 'KEY_RIGHTCTRL',
            'KEY_LEFTALT', 'KEY_RIGHTALT',
            'KEY_LEFTMETA', 'KEY_RIGHTMETA',
            'KEY_CAPSLOCK', 'KEY_TAB', 'KEY_ESC',
            'KEY_UP', 'KEY_DOWN', 'KEY_LEFT', 'KEY_RIGHT',
        ]
        return key not in excluded

    def record_keystroke(self, key):
        """Record a keystroke and update statistics"""
        with self.lock:
            now = time.time()
            current_time = datetime.now()

            if self.session_start is None:
                self.session_start = current_time
                self.last_keystroke_time = current_time

            # Update active/dead time
            if self.last_keystroke_time:
                time_since_last = (current_time - self.last_keystroke_time).total_seconds()
                if time_since_last > self.dead_time_threshold:
                    self.dead_time += time_since_last
                else:
                    self.active_time += time_since_last

            self.last_keystroke_time = current_time

            # Count characters and words
            if self.is_character_key(key):
                self.total_characters += 1
                self.keystroke_buffer.append(now)
                self.current_wpm += 5   # one char ≈ 2.4 WPM impulse

                if key == 'KEY_SPACE' or key =='KEY_ENTER':
                    if not self.last_was_space:
                        self.total_words += 1
                        self.last_was_space = True
                else:
                    self.last_was_space = False

            # Calculate current WPM (based on last 5 seconds)
            self.calculate_wpm()

    def calculate_wpm(self):
        now = time.time()
        cutoff = now - 5.0

        while self.keystroke_buffer and self.keystroke_buffer[0] < cutoff:
            self.keystroke_buffer.popleft()

        # 5 chars = 1 word
        self.target_wpm = (len(self.keystroke_buffer) / 5.0) * 12

    def update_timeline(self):
        now = time.time()
        dt = now - self.last_update
        self.last_update = now

        # Time-based decay
        self.current_wpm -= self.decay_per_second * dt
        if self.current_wpm < 0:
            self.current_wpm = 0

        # Push to graph at 60Hz
        self.wpm_timeline.append(self.current_wpm)

    def get_stats(self):
        """Get current statistics"""
        with self.lock:
            return {
                'total_words': self.total_words,
                'total_characters': self.total_characters,
                'current_wpm': self.current_wpm,
                'wpm_timeline': list(self.wpm_timeline),
                'active_time': self.active_time,
            }

    def reset(self):
        """Reset all statistics"""
        with self.lock:
            self.total_words = 0
            self.total_characters = 0
            self.session_start = None
            self.last_keystroke_time = None
            self.active_time = 0.0
            self.dead_time = 0.0
            self.wpm_timeline.clear()
            self.keystroke_buffer.clear()
            self.current_wpm = 0
            self.last_was_space = False

# Global stats tracker
stats = TypingStats()

# Keyboard broadcast client
client = KeyboardClient()

def handle_key_event(event):
    """Handle keyboard events from broadcast server"""
    global left_knob_angle, right_knob_angle, pressed_keys, current_layer

    action = event.get('action')
    key = event.get('key')

    # Map the key to our display name
    display_key = broadcast_key_map.get(key, None)

    if action == 'press':
        print(f"\n=== KEY PRESS ===")
        print(f"Physical key: {key}")
        print(f"Display key: {display_key}")
        print(f"Current layer: {current_layer}")

        # Handle layer switching FIRST
        if key == 'KEY_F24':
            current_layer = 1
            pressed_keys.add('LU')
            print(f"Switched to layer 1")
        elif key == 'KEY_F23':
            current_layer = 2
            pressed_keys.add('LD')
            print(f"Switched to layer 2")
        elif key == 'KEY_F22':
            current_layer = 3
            pressed_keys.add('BT')
            print(f"Switched to layer 3")

        # Now handle the key press visualization
        if display_key:
            # Find the position of this physical key
            position = physical_key_to_position.get(key)
            print(f"Position lookup: {position}")

            if position:
                row_idx, col_idx = position
                print(f"Row: {row_idx}, Col: {col_idx}")
                # Look up what label this position has on the current layer
                if row_idx < len(layer_maps[current_layer]):
                    row = layer_maps[current_layer][row_idx]
                    if col_idx < len(row):
                        key_label = row[col_idx][0]  # Get the label from (label, x, y, w, h)
                        print(f"Key label on layer {current_layer}: '{key_label}'")
                        if key_label:  # Only add non-empty labels
                            pressed_keys.add(key_label)
                            print(f"Added '{key_label}' to pressed_keys")
                    else:
                        print(f"Col index {col_idx} out of range for row {row_idx}")
                else:
                    print(f"Row index {row_idx} out of range")
            else:
                print(f"No position mapping for {key}")

            # Also add the base display key for backwards compatibility
            pressed_keys.add(display_key)

            print(f"pressed_keys now: {pressed_keys}")

            # Record keystroke for stats (not for layer keys)
            if key not in ['KEY_F24', 'KEY_F23', 'KEY_F22']:
                stats.record_keystroke(key)

            # Handle arrow keys for knob rotation
            if key == 'KEY_LEFT':
                left_knob_angle -= STEP
            elif key == 'KEY_RIGHT':
                left_knob_angle += STEP
            elif key == 'KEY_UP':
                right_knob_angle -= STEP
            elif key == 'KEY_DOWN':
                right_knob_angle += STEP

    elif action == 'release':
        print(f"\n=== KEY RELEASE ===")
        print(f"Physical key: {key}")
        print(f"Current layer before release: {current_layer}")

        # Handle layer key releases - return to base layer
        if key == 'KEY_F24':
            current_layer = 0
            pressed_keys.discard('LU')
            print(f"Released layer key, back to layer 0")
        elif key == 'KEY_F23':
            current_layer = 0
            pressed_keys.discard('LD')
            print(f"Released layer key, back to layer 0")
        elif key == 'KEY_F22':
            current_layer = 0
            pressed_keys.discard('BT')
            print(f"Released layer key, back to layer 0")

        # Remove ALL possible labels for this key position
        if display_key:
            pressed_keys.discard(display_key)

            # Also remove the layer-specific label
            position = physical_key_to_position.get(key)
            if position:
                row_idx, col_idx = position
                # Remove labels from all layers (since we don't know which layer it was pressed on)
                for layer in layer_maps.values():
                    if row_idx < len(layer):
                        row = layer[row_idx]
                        if col_idx < len(row):
                            key_label = row[col_idx][0]
                            pressed_keys.discard(key_label)

        print(f"pressed_keys after release: {pressed_keys}")

def on_connect():
    """Called when connected to broadcast server"""
    global connection_status, status_color
    connection_status = "Connected"
    status_color = (50, 200, 50)
    print("Connected to keyboard broadcast server")

def on_disconnect():
    """Called when disconnected from broadcast server"""
    global connection_status, status_color
    connection_status = "Disconnected"
    status_color = (200, 50, 50)
    print("Disconnected from keyboard broadcast server")
    pressed_keys.clear()

# Setup client event handlers
client.on_key_event = handle_key_event
client.on_connect = on_connect
client.on_disconnect = on_disconnect

# Connect to broadcast server
def connect_to_server():
    """Attempt to connect to the keyboard broadcast server"""
    global connection_status, status_color

    print("Attempting to connect to keyboard broadcast server...")
    connection_status = "Connecting..."
    status_color = (200, 200, 50)

    if client.connect():
        # Connection successful - handlers will be called
        pass
    else:
        connection_status = "Connection Failed"
        status_color = (200, 50, 50)
        print("\nERROR: Could not connect to keyboard broadcast server!")
        print("Please make sure the server is running:")
        print("  sudo python3 server/keyboard_server.py")
        print("\nYou can still use this program, but it won't show keypresses.")
        print("Click 'Reconnect' to try again.\n")

# Start connection in a thread so it doesn't block
connection_thread = Thread(target=connect_to_server, daemon=True)
connection_thread.start()

def draw_wpm_graph(surface, x, y, width, height, data, total_words):
    """Draw WPM graph visualizer with word count in background"""
    # Draw background panel
    pygame.draw.rect(surface, (15, 15, 25), (x, y, width, height))
    pygame.draw.rect(surface, (40, 40, 50), (x, y, width, height), 2)

    # Draw large word count in background
    word_text = word_count_font.render(str(total_words), True, (40, 40, 50))
    word_x = x + (width - word_text.get_width()) // 2
    word_y = y + (height - word_text.get_height()) // 2
    surface.blit(word_text, (word_x, word_y))

    # Calculate max value for scaling (minimum of 60 WPM for scale)
    max_value = max(max(data), 80) if data else 80

    # Create waveform points
    points = []
    for i, value in enumerate(data):
        px = x + (i * width / max(len(data) - 1, 1))
        py = y + height - (value / max_value * (height - 20)) -3
        points.append((px, py))

    if len(points) > 1:
        # Draw smooth line
        pygame.draw.lines(surface, ACCENT_COLOR, False, points, 2)



# Reconnect button
reconnect_button_rect = pygame.Rect(WIDTH - 130, 10, 110, 30)

# Main loop
running = True
mouse_pos = (0, 0)

while running:
    mouse_pos = pygame.mouse.get_pos()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:  # Left click
                # Check if clicked on reconnect button
                if reconnect_button_rect.collidepoint(event.pos):
                    if not client.is_connected():
                        # Disconnect old client
                        client.disconnect()
                        # Start new connection attempt
                        connection_thread = Thread(target=connect_to_server, daemon=True)
                        connection_thread.start()

    # Update WPM timeline
    stats.update_timeline()
    current_stats = stats.get_stats()

    # Clear screen
    screen.fill(BG_COLOR)

    # Draw menu bar
    pygame.draw.rect(screen, MENU_BG_COLOR, (0, 0, WIDTH, MENU_HEIGHT))

    # Draw connection status
    status_rect = pygame.Rect(20, 10, 400, 30)
    pygame.draw.rect(screen, DROPDOWN_COLOR, status_rect, border_radius=5)
    pygame.draw.rect(screen, (80, 80, 90), status_rect, 2, border_radius=5)

    # Status indicator dot
    dot_x = status_rect.x + 15
    dot_y = status_rect.y + status_rect.h // 2
    pygame.draw.circle(screen, status_color, (dot_x, dot_y), 6)

    # Status text
    status_text = menu_font.render(f"Server: {connection_status}", True, TEXT_COLOR)
    screen.blit(status_text, (status_rect.x + 30, status_rect.y + 5))

    # Draw reconnect button
    reconnect_color = DROPDOWN_HOVER_COLOR if reconnect_button_rect.collidepoint(mouse_pos) else DROPDOWN_COLOR
    pygame.draw.rect(screen, reconnect_color, reconnect_button_rect, border_radius=5)
    pygame.draw.rect(screen, (80, 80, 90), reconnect_button_rect, 2, border_radius=5)
    reconnect_text = menu_font.render("Reconnect", True, TEXT_COLOR)
    screen.blit(reconnect_text, (reconnect_button_rect.x + 10, reconnect_button_rect.y + 5))

    # Draw keyboard
    for row in layer_maps[current_layer]:
        for key_info in row:
            key_name, x, y, w, h = key_info

            # Check if key is pressed
            is_pressed = key_name in pressed_keys or key_name.upper() in pressed_keys

            color = PRESSED_COLOR if is_pressed else KEY_COLOR

            # Draw key
            pygame.draw.rect(screen, color, (x, y, w, h), border_radius=5)
            pygame.draw.rect(screen, (80, 80, 90), (x, y, w, h), 2, border_radius=5)

            # Draw key label
            label = font.render(key_name, True, TEXT_COLOR)
            label_x = x + (w - label.get_width()) // 2
            label_y = y + (h - label.get_height()) // 2
            screen.blit(label, (label_x, label_y))

        # Calculate positions for WPM graph (above the rotary encoders)
        graph_width = 160
        graph_height = 60
        center_x = LEFT_X + 6*(KEY_SIZE+KEY_GAP) + SPLIT_GAP // 2
        graph_x = center_x - graph_width // 2
        graph_y = 1*(KEY_SIZE+KEY_GAP) + KEY_SIZE - 10

        # Draw WPM graph above the rotary encoders
        draw_wpm_graph(screen, graph_x, graph_y, graph_width, graph_height,
                      current_stats['wpm_timeline'], current_stats['total_words'])

    # Draw rotary encoder knobs in the middle of row 3
    knob_radius = 25
    knob_y = LEFT_Y + 2*(KEY_SIZE+KEY_GAP) + KEY_SIZE // 2

    # Left knob position (between left and right halves)
    left_knob_x = LEFT_X + 6*(KEY_SIZE+KEY_GAP) + SPLIT_GAP // 2 - 40

    # Right knob position
    right_knob_x = LEFT_X + 6*(KEY_SIZE+KEY_GAP) + SPLIT_GAP // 2 + 40

    # Draw left knob
    pygame.draw.circle(screen, KEY_COLOR, (left_knob_x, knob_y), knob_radius)
    pygame.draw.circle(screen, (80, 80, 90), (left_knob_x, knob_y), knob_radius, 2)
    # Draw marker line on left knob
    marker_length = knob_radius - 5
    marker_x = left_knob_x + int(marker_length * math.cos(math.radians(left_knob_angle)))
    marker_y = knob_y + int(marker_length * math.sin(math.radians(left_knob_angle)))
    pygame.draw.line(screen, PRESSED_COLOR, (left_knob_x, knob_y), (marker_x, marker_y), 3)
    pygame.draw.circle(screen, PRESSED_COLOR, (marker_x, marker_y), 4)

    # Draw right knob
    pygame.draw.circle(screen, KEY_COLOR, (right_knob_x, knob_y), knob_radius)
    pygame.draw.circle(screen, (80, 80, 90), (right_knob_x, knob_y), knob_radius, 2)
    # Draw marker line on right knob
    marker_x = right_knob_x + int(marker_length * math.cos(math.radians(right_knob_angle)))
    marker_y = knob_y + int(marker_length * math.sin(math.radians(right_knob_angle)))
    pygame.draw.line(screen, PRESSED_COLOR, (right_knob_x, knob_y), (marker_x, marker_y), 3)
    pygame.draw.circle(screen, PRESSED_COLOR, (marker_x, marker_y), 4)

    # Update display
    pygame.display.flip()
    clock.tick(FPS)

# Cleanup
client.disconnect()
pygame.quit()
sys.exit()
