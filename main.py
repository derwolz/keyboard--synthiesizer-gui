import pygame
import sys
import os
import json
import configparser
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
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED | pygame.RESIZABLE)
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
keyboard_type = 'sofle'
connected_device_name = ''

# Trackpad state (sofle2plus)
_tp_abs_x = 0.0
_tp_abs_y = 0.0
_tp_active = False
_tp_last_event = 0.0
_tp_init = False
_tp_x_min = _tp_x_max = _tp_y_min = _tp_y_max = 0.0
_FINGER_TIMEOUT = 0.15  # seconds of no events = finger lifted
_tp_cal_btn = None      # set each frame when sofle2plus is active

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

LAYOUTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'layouts')


def _load_key(item, visual_col, key_size, key_gap, base_x, y):
    """Parse a JSON key item; return ((label,x,y,w,h), next_visual_col)."""
    if isinstance(item, dict):
        label = item.get('label', '')
        wide = item.get('wide', 1)
        col = item.get('col', visual_col)
    else:
        label = str(item)
        wide = 1
        col = visual_col
    x = base_x + col * (key_size + key_gap)
    w = key_size * wide + key_gap * (wide - 1)
    return (label, x, y, w, key_size), col + wide


def load_layout(path):
    """Load a keyboard layout from a JSON config file.

    Returns (layer_maps_dict, key_positions_dict).
    """
    with open(path) as f:
        data = json.load(f)

    # Handle layout inheritance
    if 'extends' in data:
        base_path = os.path.join(os.path.dirname(os.path.abspath(path)), data['extends'])
        with open(base_path) as f:
            base = json.load(f)
        base.update({k: v for k, v in data.items() if k != 'extends'})
        data = base

    kb_type = data.get('type', 'sofle')
    key_positions = {k: tuple(v) for k, v in data.get('key_positions', {}).items()}

    layer_maps = {}
    for layer_str, layer_data in data['layers'].items():
        layer = int(layer_str)
        rows = []

        if kb_type in ('sofle', 'sofle2plus'):
            for row_idx, row_labels in enumerate(layer_data['left']):
                row = []
                visual_col = 0
                y = LEFT_Y + row_idx * (KEY_SIZE + KEY_GAP)
                for item in row_labels:
                    entry, visual_col = _load_key(item, visual_col, KEY_SIZE, KEY_GAP, LEFT_X, y)
                    row.append(entry)
                rows.append(row)
            for row_idx, row_labels in enumerate(layer_data['right']):
                row = []
                visual_col = 0
                y = RIGHT_Y + row_idx * (KEY_SIZE + KEY_GAP)
                for item in row_labels:
                    entry, visual_col = _load_key(item, visual_col, KEY_SIZE, KEY_GAP, RIGHT_X, y)
                    row.append(entry)
                rows.append(row)

        elif kb_type == 'standard':
            ks = data.get('key_size', 44)
            kg = data.get('key_gap', 3)
            sx = data.get('start_x', LEFT_X)
            sy = data.get('start_y', MENU_HEIGHT + 25)
            for row_idx, row_labels in enumerate(layer_data):
                row = []
                visual_col = 0
                y = sy + row_idx * (ks + kg)
                for item in row_labels:
                    entry, visual_col = _load_key(item, visual_col, ks, kg, sx, y)
                    row.append(entry)
                rows.append(row)

        layer_maps[layer] = rows

    return layer_maps, key_positions


sofle_layer_maps, sofle_key_positions = load_layout(os.path.join(LAYOUTS_DIR, 'sofle.json'))
sofle2plus_layer_maps, sofle2plus_key_positions = load_layout(os.path.join(LAYOUTS_DIR, 'sofle2plus.json'))
standard_layer_maps, standard_key_positions = load_layout(os.path.join(LAYOUTS_DIR, 'standard.json'))

# Active layout (switched based on connected device)
active_layer_maps = sofle_layer_maps
active_key_positions = sofle_key_positions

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
    'KEY_LEFTBRACE': '[',
    'KEY_RIGHTBRACE': ']',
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

# Load socket path from config
_config = configparser.ConfigParser()
_config.read(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wpm_config.ini'))
socket_path = '/run/user/1000/keyboard-broadcast.sock'
if _config.has_option('server', 'socket_path'):
    socket_path = _config.get('server', 'socket_path')

# Keyboard broadcast client
client = KeyboardClient(socket_path=socket_path)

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

        # Handle layer switching FIRST (sofle keyboards only)
        if keyboard_type in ('sofle', 'sofle2plus'):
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
            position = active_key_positions.get(key)
            print(f"Position lookup: {position}")

            if position:
                row_idx, col_idx = position
                print(f"Row: {row_idx}, Col: {col_idx}")
                # Look up what label this position has on the current layer
                if row_idx < len(active_layer_maps[current_layer]):
                    row = active_layer_maps[current_layer][row_idx]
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

        # Handle layer key releases - return to base layer (sofle keyboards only)
        if keyboard_type in ('sofle', 'sofle2plus'):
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
            position = active_key_positions.get(key)
            if position:
                row_idx, col_idx = position
                # Remove labels from all layers (since we don't know which layer it was pressed on)
                for layer in active_layer_maps.values():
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

def handle_mouse_event(event):
    """Handle mouse/trackpad events from broadcast server."""
    global _tp_abs_x, _tp_abs_y, _tp_active, _tp_last_event
    global _tp_init, _tp_x_min, _tp_x_max, _tp_y_min, _tp_y_max
    x = event.get('x')
    y = event.get('y')
    if x is None or y is None:
        return
    x, y = float(x), float(y)
    _tp_abs_x, _tp_abs_y = x, y
    _tp_active = True
    _tp_last_event = time.time()
    pad = 10.0
    if not _tp_init:
        _tp_x_min = x - 100.0
        _tp_x_max = x + 100.0
        _tp_y_min = y - 75.0
        _tp_y_max = y + 75.0
        _tp_init = True
    else:
        if x < _tp_x_min:
            _tp_x_min = x - pad
        if x > _tp_x_max:
            _tp_x_max = x + pad
        if y < _tp_y_min:
            _tp_y_min = y - pad
        if y > _tp_y_max:
            _tp_y_max = y + pad


def on_device_info(info):
    """Switch layout based on connected device name"""
    global keyboard_type, connected_device_name, active_layer_maps, active_key_positions, current_layer
    name = info.get('device_name', '')
    connected_device_name = name
    name_lower = name.lower()

    if 'sofleplus2' in name_lower or 'sofle2plus' in name_lower or 'sof leplus2' in name_lower:
        keyboard_type = 'sofle2plus'
        active_layer_maps = sofle2plus_layer_maps
        active_key_positions = sofle2plus_key_positions
    elif 'sofle' in name_lower:
        keyboard_type = 'sofle'
        active_layer_maps = sofle_layer_maps
        active_key_positions = sofle_key_positions
    else:
        keyboard_type = 'standard'
        active_layer_maps = standard_layer_maps
        active_key_positions = standard_key_positions

    current_layer = 0
    pressed_keys.clear()
    print(f"[DEVICE] Switched to '{keyboard_type}' layout for: {name}")

# Setup client event handlers
client.on_key_event = handle_key_event
client.on_connect = on_connect
client.on_disconnect = on_disconnect
client.on_device_info = on_device_info
client.on_mouse_event = handle_mouse_event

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
                # Calibrate trackpad: reset range so next slide re-learns extents
                if _tp_cal_btn is not None and _tp_cal_btn.collidepoint(event.pos):
                    _tp_init = False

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
    device_label = f" [{connected_device_name}]" if connected_device_name else ""
    status_text = menu_font.render(f"Server: {connection_status}{device_label}", True, TEXT_COLOR)
    screen.blit(status_text, (status_rect.x + 30, status_rect.y + 5))

    # Draw reconnect button
    reconnect_color = DROPDOWN_HOVER_COLOR if reconnect_button_rect.collidepoint(mouse_pos) else DROPDOWN_COLOR
    pygame.draw.rect(screen, reconnect_color, reconnect_button_rect, border_radius=5)
    pygame.draw.rect(screen, (80, 80, 90), reconnect_button_rect, 2, border_radius=5)
    reconnect_text = menu_font.render("Reconnect", True, TEXT_COLOR)
    screen.blit(reconnect_text, (reconnect_button_rect.x + 10, reconnect_button_rect.y + 5))

    # Draw keyboard
    for row in active_layer_maps[current_layer]:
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

    # Draw Sofle2Plus trackpad canvas (live finger tracking) — drawn before knobs
    # so knobs render on top where they overlap
    if keyboard_type == 'sofle2plus':
        # Position: 94px wide, flush left of right half, bottom 4px above Enter key top
        _tp_w = 94
        _tp_h = 97
        _tp_x = RIGHT_X - _tp_w - 2
        _tp_y = RIGHT_Y + 4 * (KEY_SIZE + KEY_GAP) - _tp_h - 4

        # Check finger lift timeout
        if _tp_active and time.time() - _tp_last_event > _FINGER_TIMEOUT:
            _tp_active = False

        # Canvas background
        pygame.draw.rect(screen, (20, 40, 60), (_tp_x - 4, _tp_y - 4, _tp_w + 8, _tp_h + 8), border_radius=6)
        pygame.draw.rect(screen, (40, 80, 120), (_tp_x - 4, _tp_y - 4, _tp_w + 8, _tp_h + 8), 2, border_radius=6)

        # Draw finger circle if active
        if _tp_active and _tp_init:
            xr = _tp_x_max - _tp_x_min
            yr = _tp_y_max - _tp_y_min
            nx = (_tp_abs_x - _tp_x_min) / xr if xr > 0 else 0.5
            ny = (_tp_abs_y - _tp_y_min) / yr if yr > 0 else 0.5
            nx = max(0.0, min(1.0, nx))
            ny = max(0.0, min(1.0, ny))
            cx = _tp_x + int(nx * _tp_w)
            cy = _tp_y + int(ny * _tp_h)
            cx = max(_tp_x + 9, min(_tp_x + _tp_w - 9, cx))
            cy = max(_tp_y + 9, min(_tp_y + _tp_h - 9, cy))
            pygame.draw.circle(screen, (30, 80, 140), (cx, cy), 12)
            pygame.draw.circle(screen, (80, 180, 255), (cx, cy), 8)

        # Label + calibrate button below canvas
        tp_lbl = font.render("Pad", True, (80, 140, 200))
        screen.blit(tp_lbl, (_tp_x, _tp_y + _tp_h + 4))
        cal_btn = pygame.Rect(_tp_x + _tp_w - 22, _tp_y + _tp_h + 2, 22, 14)
        cal_hover = cal_btn.collidepoint(mouse_pos)
        cal_color = (80, 160, 220) if cal_hover else (40, 80, 120)
        pygame.draw.rect(screen, cal_color, cal_btn, border_radius=3)
        cal_lbl = small_font.render("Cal", True, TEXT_COLOR)
        screen.blit(cal_lbl, (cal_btn.x + (cal_btn.width - cal_lbl.get_width()) // 2,
                               cal_btn.y + (cal_btn.height - cal_lbl.get_height()) // 2))
        _tp_cal_btn = cal_btn

    # Draw rotary encoder knobs in the middle of row 3 (drawn after trackpad so they appear on top)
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

    # Draw right knob (sofle only — sofle2plus has a trackpad there instead)
    if keyboard_type != 'sofle2plus':
        pygame.draw.circle(screen, KEY_COLOR, (right_knob_x, knob_y), knob_radius)
        pygame.draw.circle(screen, (80, 80, 90), (right_knob_x, knob_y), knob_radius, 2)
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
