import pygame
import sys
import os
import configparser
from threading import Thread, Lock
from datetime import datetime, timedelta
from collections import deque
import time
import random

# Add parent directory to path to import client library
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'client'))
from keyboard_client import KeyboardClient

# Initialize Pygame
pygame.init()

# Load configuration
config = configparser.ConfigParser()
config_file = 'wpm_config.ini'

# Default values
DEFAULT_CONFIG = {
    'window': {
        'width': '1000',
        'height': '400',
    },
    'colors': {
        'bg_color': '20,20,30',
        'panel_color': '30,30,40',
        'text_color': '200,200,200',
        'accent_color': '100,200,100',
        'graph_color': '80,150,220',
        'graph_bright': '120,200,255',
        'grid_color': '40,40,50',
        'warning_color': '200,100,50',
    },
    'fonts': {
        'title_font': 'Arial',
        'title_size': '48',
        'stat_font': 'Arial',
        'stat_size': '72',
        'label_font': 'Arial',
        'label_size': '28',
        'small_font': 'Arial',
        'small_size': '20',
    },
    'graph': {
        'max_height': '200',
        'line_thickness': '3',
    },
    'timing': {
        'dead_time_threshold': '0.5',
        'fps': '60',
    }
}

def parse_color(color_str):
    """Parse color string 'r,g,b' into tuple (r, g, b)"""
    try:
        parts = color_str.split(',')
        return (int(parts[0]), int(parts[1]), int(parts[2]))
    except:
        return (200, 200, 200)

def load_config():
    """Load configuration from file or create default"""
    global WIDTH, HEIGHT, BG_COLOR, PANEL_COLOR, TEXT_COLOR, ACCENT_COLOR
    global GRAPH_COLOR, GRAPH_BRIGHT, GRID_COLOR, WARNING_COLOR
    global FPS, DEAD_TIME_THRESHOLD, GRAPH_MAX_HEIGHT

    if os.path.exists(config_file):
        config.read(config_file)
        print(f"[CONFIG] Loaded {config_file}")
    else:
        # Create default config file
        for section, options in DEFAULT_CONFIG.items():
            config[section] = options
        with open(config_file, 'w') as f:
            config.write(f)
        print(f"[CONFIG] Created default {config_file}")

    # Load window settings
    WIDTH = config.getint('window', 'width', fallback=1000)
    HEIGHT = config.getint('window', 'height', fallback=400)

    # Load colors
    BG_COLOR = parse_color(config.get('colors', 'bg_color', fallback='20,20,30'))
    PANEL_COLOR = parse_color(config.get('colors', 'panel_color', fallback='30,30,40'))
    TEXT_COLOR = parse_color(config.get('colors', 'text_color', fallback='200,200,200'))
    ACCENT_COLOR = parse_color(config.get('colors', 'accent_color', fallback='100,200,100'))
    GRAPH_COLOR = parse_color(config.get('colors', 'graph_color', fallback='80,150,220'))
    GRAPH_BRIGHT = parse_color(config.get('colors', 'graph_bright', fallback='120,200,255'))
    GRID_COLOR = parse_color(config.get('colors', 'grid_color', fallback='40,40,50'))
    WARNING_COLOR = parse_color(config.get('colors', 'warning_color', fallback='200,100,50'))

    # Load graph settings
    GRAPH_MAX_HEIGHT = config.getint('graph', 'max_height', fallback=200)
    GRAPH_LINE_THICKNESS = config.getint('graph', 'line_thickness', fallback=3)

    # Load timing settings
    DEAD_TIME_THRESHOLD = config.getfloat('timing', 'dead_time_threshold', fallback=0.5)
    FPS = config.getint('timing', 'fps', fallback=60)

    return config

# Load config first
load_config()

# Constants (now loaded from config)
# These are set by load_config() above

# Setup display
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("WPM/CPM Tracker")
clock = pygame.time.Clock()

# Load fonts from config
def load_font(font_name, size):
    """Load a font by name or use default"""
    try:
        if font_name.lower() == 'default' or font_name == '':
            return pygame.font.Font(None, size)
        else:
            # Try to load system font
            return pygame.font.SysFont(font_name, size)
    except:
        print(f"[FONT] Could not load '{font_name}', using default")
        return pygame.font.Font(None, size)

title_font = load_font(
    config.get('fonts', 'title_font', fallback='Arial'),
    config.getint('fonts', 'title_size', fallback=48)
)
stat_font = load_font(
    config.get('fonts', 'stat_font', fallback='Arial'),
    config.getint('fonts', 'stat_size', fallback=72)
)
label_font = load_font(
    config.get('fonts', 'label_font', fallback='Arial'),
    config.getint('fonts', 'label_size', fallback=28)
)
small_font = load_font(
    config.get('fonts', 'small_font', fallback='Arial'),
    config.getint('fonts', 'small_size', fallback=20)
)

# Statistics tracking
class TypingStats:
    def __init__(self):
        self.lock = Lock()

        # Keystroke tracking
        self.total_keystrokes = 0
        self.total_characters = 0  # Excluding backspace, modifiers, etc.
        self.total_words = 0

        # Time tracking
        self.session_start = None
        self.last_keystroke_time = None
        self.active_time = 0.0  # Total active typing time (excluding dead time)
        self.dead_time = 0.0  # Total dead time

        # High-resolution history for smooth visualization (samples at ~60Hz)
        self.keystroke_timeline = deque(maxlen=3600)  # Last 60 seconds at 60Hz
        self.last_update = time.time()
        self.current_accumulator = 0  # Running sum of keystrokes in current window
        self.last_accumulator_reset = time.time()  # Track when we last reset the accumulator
        self.accumulator_window = random.uniform(0.5, 1.0)  # Random window between 0.5-1.0 seconds

        # CSV export data - store periodic snapshots
        self.export_data = []
        self.last_export_time = time.time()

        # Current metrics
        self.current_wpm = 0
        self.current_cpm = 0
        self.average_wpm = 0
        self.average_cpm = 0

        # Peak metrics
        self.peak_wpm = 0
        self.peak_cpm = 0

        # Word tracking (simple space detection)
        self.last_was_space = False

    def update_visualization_timeline(self):
        """Update the high-resolution timeline for visualization"""
        now = time.time()

        # Check if we're in a dead period
        if self.last_keystroke_time:
            time_since_keystroke = (datetime.now() - self.last_keystroke_time).total_seconds()

            if time_since_keystroke > DEAD_TIME_THRESHOLD:
                # We're in dead time - reset accumulator and add zero
                self.current_accumulator = 0
                self.keystroke_timeline.append(0)
            else:
                # Active period - add current accumulator value
                self.keystroke_timeline.append(self.current_accumulator)
        else:
            # No typing yet - add zero
            self.keystroke_timeline.append(0)

        self.last_update = now

    def record_keystroke(self, key):
        """Record a keystroke and update statistics"""
        with self.lock:
            now = time.time()
            current_time = datetime.now()

            # Initialize session start
            if self.session_start is None:
                self.session_start = current_time
                self.last_keystroke_time = current_time
                self.last_update = now

            # Check for dead time
            if self.last_keystroke_time:
                time_since_last = (current_time - self.last_keystroke_time).total_seconds()

                if time_since_last > DEAD_TIME_THRESHOLD:
                    # This was dead time - don't count ANY of it as active
                    # The entire gap is dead time, not just the part over the threshold
                    self.dead_time += time_since_last
                else:
                    # Active typing - count the time since last keystroke
                    self.active_time += time_since_last

            self.last_keystroke_time = current_time

            # Count all keystrokes
            self.total_keystrokes += 1

            # Check if we need to reset the accumulator (random window between 0.5-1.0s)
            if now - self.last_accumulator_reset >= self.accumulator_window:
                # Reset the accumulator for the next window
                self.current_accumulator = 1  # Start with this keystroke
                self.last_accumulator_reset = now
                # Pick a new random window for next time
                self.accumulator_window = random.uniform(0.5, 1.0)
            else:
                # Add to current window accumulator
                self.current_accumulator += 1

            # Count characters (exclude modifiers, special keys)
            if self.is_character_key(key):
                self.total_characters += 1

                # Track words (simple: space = word boundary)
                if key == 'KEY_SPACE':
                    if not self.last_was_space:
                        self.total_words += 1
                        self.last_was_space = True
                else:
                    self.last_was_space = False

            # Periodically export data (every 5 seconds)
            if now - self.last_export_time >= 5.0:
                self.calculate_metrics()
                self.export_data.append({
                    'timestamp': current_time.isoformat(),
                    'current_wpm': self.current_wpm,
                    'current_cpm': self.current_cpm,
                    'average_wpm': self.average_wpm,
                    'average_cpm': self.average_cpm,
                    'total_words': self.total_words,
                    'total_characters': self.total_characters,
                    'total_keystrokes': self.total_keystrokes,
                    'active_time': self.active_time,
                    'dead_time': self.dead_time,
                })
                self.last_export_time = now

            # Calculate current metrics
            self.calculate_metrics()

    def is_character_key(self, key):
        """Check if a key produces a character"""
        # Exclude modifiers and special keys
        excluded = [
            'KEY_LEFTSHIFT', 'KEY_RIGHTSHIFT',
            'KEY_LEFTCTRL', 'KEY_RIGHTCTRL',
            'KEY_LEFTALT', 'KEY_RIGHTALT',
            'KEY_LEFTMETA', 'KEY_RIGHTMETA',
            'KEY_CAPSLOCK', 'KEY_TAB', 'KEY_ESC',
            'KEY_UP', 'KEY_DOWN', 'KEY_LEFT', 'KEY_RIGHT',
            'KEY_HOME', 'KEY_END', 'KEY_PAGEUP', 'KEY_PAGEDOWN',
            'KEY_INSERT', 'KEY_DELETE',
            'KEY_F1', 'KEY_F2', 'KEY_F3', 'KEY_F4', 'KEY_F5', 'KEY_F6',
            'KEY_F7', 'KEY_F8', 'KEY_F9', 'KEY_F10', 'KEY_F11', 'KEY_F12',
        ]
        return key not in excluded

    def calculate_metrics(self):
        """Calculate WPM and CPM metrics"""
        # Don't use lock here - this is only called from within record_keystroke which already has the lock
        # Current WPM/CPM (based on last 60 seconds of activity)
        if self.keystroke_timeline:
            # Since timeline now contains accumulated values, we need to look at the CHANGE
            # Get the total keystroke count from the current accumulator
            # This represents keystrokes in the current active session

            # For current rate, use the accumulator value and active time
            # If we've been typing for less than 60 seconds, normalize appropriately
            if self.active_time > 0:
                # Calculate based on actual active time in the session
                time_window = min(self.active_time, 60.0) / 60.0  # Convert to minutes
                if time_window > 0:
                    self.current_cpm = self.current_accumulator / time_window
                    self.current_wpm = (self.current_accumulator / 5.0) / time_window
                else:
                    self.current_cpm = 0
                    self.current_wpm = 0
            else:
                self.current_cpm = 0
                self.current_wpm = 0

            # Update peaks
            if self.current_wpm > self.peak_wpm:
                self.peak_wpm = self.current_wpm
            if self.current_cpm > self.peak_cpm:
                self.peak_cpm = self.current_cpm

        # Average WPM/CPM (based on total active time)
        if self.active_time > 0:
            minutes = self.active_time / 60.0
            self.average_cpm = self.total_characters / minutes if minutes > 0 else 0
            # WPM = actual words divided by minutes
            self.average_wpm = self.total_words / minutes if minutes > 0 else 0

    def get_stats(self):
        """Get current statistics"""
        # Use timeout to prevent deadlock
        if self.lock.acquire(timeout=0.1):
            try:
                total_time = self.active_time + self.dead_time
                return {
                    'current_wpm': self.current_wpm,
                    'current_cpm': self.current_cpm,
                    'average_wpm': self.average_wpm,
                    'average_cpm': self.average_cpm,
                    'peak_wpm': self.peak_wpm,
                    'peak_cpm': self.peak_cpm,
                    'total_keystrokes': self.total_keystrokes,
                    'total_characters': self.total_characters,
                    'total_words': self.total_words,
                    'active_time': self.active_time,
                    'dead_time': self.dead_time,
                    'total_time': total_time,
                    'keystroke_timeline': list(self.keystroke_timeline),
                }
            finally:
                self.lock.release()
        else:
            # Couldn't acquire lock, return cached/default values
            return {
                'current_wpm': 0, 'current_cpm': 0, 'average_wpm': 0, 'average_cpm': 0,
                'peak_wpm': 0, 'peak_cpm': 0, 'total_keystrokes': 0, 'total_characters': 0,
                'total_words': 0, 'active_time': 0, 'dead_time': 0, 'total_time': 0,
                'keystroke_timeline': []
            }

    def reset(self):
        """Reset all statistics"""
        if self.lock.acquire(timeout=0.5):
            try:
                self.total_keystrokes = 0
                self.total_characters = 0
                self.total_words = 0
                self.session_start = None
                self.last_keystroke_time = None
                self.active_time = 0.0
                self.dead_time = 0.0
                self.keystroke_timeline.clear()
                self.last_update = time.time()
                self.current_accumulator = 0
                self.last_accumulator_reset = time.time()
                self.accumulator_window = random.uniform(0.5, 1.0)
                self.export_data.clear()
                self.last_export_time = time.time()
                self.current_wpm = 0
                self.current_cpm = 0
                self.average_wpm = 0
                self.average_cpm = 0
                self.peak_wpm = 0
                self.peak_cpm = 0
                self.last_was_space = False
            finally:
                self.lock.release()

    def export_to_csv(self, filename=None):
        """Export session statistics to CSV"""
        if self.lock.acquire(timeout=0.5):
            try:
                import csv
                from datetime import datetime

                if filename is None:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"typing_stats_{timestamp}.csv"

                # Add final snapshot
                if self.session_start:
                    self.export_data.append({
                        'timestamp': datetime.now().isoformat(),
                        'current_wpm': self.current_wpm,
                        'current_cpm': self.current_cpm,
                        'average_wpm': self.average_wpm,
                        'average_cpm': self.average_cpm,
                        'total_words': self.total_words,
                        'total_characters': self.total_characters,
                        'total_keystrokes': self.total_keystrokes,
                        'active_time': self.active_time,
                        'dead_time': self.dead_time,
                    })

                if self.export_data:
                    with open(filename, 'w', newline='') as csvfile:
                        fieldnames = ['timestamp', 'current_wpm', 'current_cpm', 'average_wpm', 'average_cpm',
                                    'total_words', 'total_characters', 'total_keystrokes', 'active_time', 'dead_time']
                        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                        writer.writeheader()
                        writer.writerows(self.export_data)

                    return filename
                return None
            finally:
                self.lock.release()
        return None

# Global stats tracker
stats = TypingStats()

# Keyboard broadcast client
client = KeyboardClient()
connection_status = "Disconnected"
status_color = (200, 50, 50)

def handle_key_press(event):
    """Handle key press events"""
    key = event.get('key')
    stats.record_keystroke(key)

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

# Setup client event handlers
client.on_key_press = handle_key_press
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
        pass
    else:
        connection_status = "Connection Failed"
        status_color = (200, 50, 50)
        print("\nERROR: Could not connect to keyboard broadcast server!")
        print("Please make sure the server is running:")
        print("  sudo python3 server/keyboard_server.py\n")

# Start connection
connection_thread = Thread(target=connect_to_server, daemon=True)
connection_thread.start()

def format_time(seconds):
    """Format seconds into HH:MM:SS"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)

    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    else:
        return f"{minutes:02d}:{secs:02d}"

def draw_waveform_visualizer(surface, x, y, width, height, data, max_height=GRAPH_MAX_HEIGHT):
    """Draw a smooth waveform visualizer showing typing activity"""
    # Draw background
    pygame.draw.rect(surface, (15, 15, 25), (x, y, width, height))
    pygame.draw.rect(surface, GRID_COLOR, (x, y, width, height), 2)

    if not data or len(data) < 2:
        # Show "Start typing..." message
        no_data_text = small_font.render("Start typing...", True, (100, 100, 100))
        text_x = x + (width - no_data_text.get_width()) // 2
        text_y = y + (height - no_data_text.get_height()) // 2
        surface.blit(no_data_text, (text_x, text_y))
        return None, None

    # Draw time grid lines (but no labels)
    for i in range(6):
        grid_x = x + (width // 5) * i
        pygame.draw.line(surface, GRID_COLOR, (grid_x, y), (grid_x, y + height), 1)

    # Data is already accumulated, just smooth it slightly for visual appeal
    window_size = 5
    smoothed_data = []

    for i in range(len(data)):
        start_idx = max(0, i - window_size // 2)
        end_idx = min(len(data), i + window_size // 2)
        window_avg = sum(data[start_idx:end_idx]) / (end_idx - start_idx)
        smoothed_data.append(window_avg)

    # Calculate max value for scaling - use the max_height parameter
    max_value = max(smoothed_data) if max(smoothed_data) > 0 else 1
    max_value = max(max_value, max_height)  # Use parameter instead of hardcoded value

    # Downsample to fit width nicely
    target_samples = width // 2
    if len(smoothed_data) > target_samples:
        display_data = smoothed_data[-target_samples:]
    else:
        display_data = smoothed_data

    # Create waveform points
    baseline_y = y + height - 10
    points = []

    for i, value in enumerate(display_data):
        px = x + (i * width / max(len(display_data) - 1, 1))
        # Scale value to height
        if value > 0:
            py = y + height - (value / max_value * (height - 20)) - 10
        else:
            py = baseline_y
        points.append((px, py))

    if len(points) > 1:
        # Draw just a simple green line (thickness from config)
        line_thickness = config.getint('graph', 'line_thickness', fallback=3)
        pygame.draw.lines(surface, ACCENT_COLOR, False, points, line_thickness)

    # Return stats for display elsewhere
    active_data = [v for v in display_data if v > 0]
    current_value = display_data[-1] if display_data else 0
    peak_value = max(active_data) if active_data else 0

    return current_value, peak_value

# UI Buttons
export_button_rect = pygame.Rect(WIDTH - 280, HEIGHT - 60, 120, 40)
reset_button_rect = pygame.Rect(WIDTH - 150, HEIGHT - 60, 130, 40)
reconnect_button_rect = pygame.Rect(20, HEIGHT - 60, 130, 40)

# Main loop
running = True
mouse_pos = (0, 0)

try:
    while running:
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    if reset_button_rect.collidepoint(event.pos):
                        stats.reset()
                        print("Statistics reset")

                    elif export_button_rect.collidepoint(event.pos):
                        filename = stats.export_to_csv()
                        if filename:
                            print(f"Statistics exported to {filename}")
                        else:
                            print("No data to export yet")

                    elif reconnect_button_rect.collidepoint(event.pos):
                        if not client.is_connected():
                            client.disconnect()
                            connection_thread = Thread(target=connect_to_server, daemon=True)
                            connection_thread.start()

        # Get current stats
        current_stats = stats.get_stats()

        # Update visualization timeline (add empty samples to keep it moving)
        stats.update_visualization_timeline()

        # Clear screen
        screen.fill(BG_COLOR)

        # Left side stats - compact label:value format
        left_margin = 20
        top_margin = 20
        line_height = 50


        # Draw the waveform visualizer - larger and centered
        graph_x = 250
        graph_y = 20
        graph_width = WIDTH - graph_x - 20
        graph_height = 280

        current_keys, peak_keys = draw_waveform_visualizer(screen, graph_x, graph_y, graph_width, graph_height,
                                                            current_stats['keystroke_timeline'])
        # Average WPM
        avg_wpm_label = label_font.render("Average WPM:", True, (150, 150, 150))
        avg_wpm_value = stat_font.render(str(int(current_stats['average_wpm'])), True, ACCENT_COLOR)
        screen.blit(avg_wpm_label, (left_margin, top_margin))
        screen.blit(avg_wpm_value, (left_margin, top_margin + 25))

        # Total Words
        total_words_label = label_font.render("Total Words:", True, (150, 150, 150))
        total_words_value = stat_font.render(str(int(current_stats['total_words'])), True, ACCENT_COLOR)
        screen.blit(total_words_label, (left_margin+600, top_margin ))
        screen.blit(total_words_value, (left_margin+700, top_margin +  50))

        # Stats below the graph
        below_graph_y = graph_y + graph_height + 10

        # Current: X keys | Active time | Total characters
        if current_keys is not None:
            current_info = small_font.render(
                f"Current: {int(current_keys)} keys  |  Active time: {format_time(current_stats['active_time'])}  |  Total characters: {current_stats['total_characters']:,}",
                True, (150, 150, 150)
            )
        else:
            current_info = small_font.render(
                f"Current: 0 keys  |  Active time: {format_time(current_stats['active_time'])}  |  Total characters: {current_stats['total_characters']:,}",
                True, (150, 150, 150)
            )
        screen.blit(current_info, (graph_x, below_graph_y))

        # Peak: X keys
        if peak_keys is not None:
            peak_info = small_font.render(f"Peak: {int(peak_keys)} keys", True, WARNING_COLOR)
        else:
            peak_info = small_font.render(f"Peak: 0 keys", True, WARNING_COLOR)
        screen.blit(peak_info, (graph_x, below_graph_y + 25))

        # Server status at bottom
        status_info = small_font.render(f"Server: {connection_status}", True, status_color)
        screen.blit(status_info, (graph_x, HEIGHT - 70))
        pygame.draw.circle(screen, status_color, (graph_x - 10, HEIGHT - 62), 4)

        # Draw buttons
        # Reconnect button
        reconnect_color = (50, 50, 70) if reconnect_button_rect.collidepoint(mouse_pos) else (40, 40, 60)
        pygame.draw.rect(screen, reconnect_color, reconnect_button_rect, border_radius=8)
        pygame.draw.rect(screen, (80, 80, 90), reconnect_button_rect, 2, border_radius=8)
        reconnect_text = label_font.render("Reconnect", True, TEXT_COLOR)
        screen.blit(reconnect_text, (reconnect_button_rect.x + 15, reconnect_button_rect.y + 8))

        # Export button
        export_color = (40, 60, 40) if export_button_rect.collidepoint(mouse_pos) else (30, 50, 30)
        pygame.draw.rect(screen, export_color, export_button_rect, border_radius=8)
        pygame.draw.rect(screen, (60, 120, 60), export_button_rect, 2, border_radius=8)
        export_text = label_font.render("Export CSV", True, (150, 255, 150))
        screen.blit(export_text, (export_button_rect.x + 10, export_button_rect.y + 8))

        # Reset button
        reset_color = (70, 40, 40) if reset_button_rect.collidepoint(mouse_pos) else (60, 30, 30)
        pygame.draw.rect(screen, reset_color, reset_button_rect, border_radius=8)
        pygame.draw.rect(screen, (120, 60, 60), reset_button_rect, 2, border_radius=8)
        reset_text = label_font.render("Reset Stats", True, (255, 150, 150))
        screen.blit(reset_text, (reset_button_rect.x + 15, reset_button_rect.y + 8))

        # Update display
        pygame.display.flip()
        clock.tick(FPS)

except KeyboardInterrupt:
    print("\nShutting down...")

# Cleanup
client.disconnect()
pygame.quit()
sys.exit()
