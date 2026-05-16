"""
Sofle2Plus Mouse Synthesizer
Visualizes the Sofle2Plus trackpad (2x4 key area to the left of the right half)
with an extensible animation system driven by mouse events from the keyboard
broadcast pipeline.

Mouse event JSON format expected from the broadcast server:
  {"type": "mouse_event", "x": -125, "y": 14, "axis": "REL_X", "delta": 13}
"""

import pygame
import sys
import os
import math
import time
from threading import Thread, Lock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'client'))
from keyboard_client import KeyboardClient

# ---------------------------------------------------------------------------
# Window / layout constants
# ---------------------------------------------------------------------------

WIDTH, HEIGHT = 800, 550
MENU_HEIGHT = 50
BG_COLOR = (12, 12, 20)
MENU_BG_COLOR = (22, 22, 32)
TEXT_COLOR = (200, 200, 210)
ACCENT_COLOR = (100, 200, 100)
DIM_COLOR = (40, 40, 55)
BORDER_COLOR = (60, 60, 80)

# Touchpad panel (physical representation, left side)
PAD_PANEL_X = 20
PAD_PANEL_Y = MENU_HEIGHT + 20
PAD_KEY_W = 45   # width of one key unit
PAD_KEY_H = 45   # height of one key unit
PAD_KEY_GAP = 4
# 2 cols wide, 4 rows tall
PAD_PANEL_W = 2 * PAD_KEY_W + 1 * PAD_KEY_GAP
PAD_PANEL_H = 4 * PAD_KEY_H + 3 * PAD_KEY_GAP

# Animation canvas (right side, takes most of the window)
CANVAS_X = PAD_PANEL_X + PAD_PANEL_W + 20
CANVAS_Y = MENU_HEIGHT + 10
CANVAS_W = WIDTH - CANVAS_X - 10
CANVAS_H = HEIGHT - MENU_HEIGHT - 20

FPS = 60


# ---------------------------------------------------------------------------
# Animation system
# ---------------------------------------------------------------------------

class TouchpadAnimation:
    """Base class for all touchpad animations.

    Subclass this and implement `update` and `render`.
    Register your subclass with `AnimationSystem.register`.
    """

    @property
    def name(self) -> str:
        return "Base"

    def update(self, norm_x: float, norm_y: float, dt: float):
        """
        Called every frame with the normalised mouse position.

        norm_x, norm_y are in [0.0, 1.0] relative to the touchpad area.
        dt is the time since the last frame in seconds.
        """

    def render(self, surface: pygame.Surface, rect: pygame.Rect):
        """Render the animation onto `surface` clipped to `rect`."""


class CircleAnimation(TouchpadAnimation):
    """Default: a glowing circle that follows the cursor."""

    @property
    def name(self) -> str:
        return "Circle"

    def __init__(self):
        self._nx = 0.5
        self._ny = 0.5
        self._smooth_x = 0.5
        self._smooth_y = 0.5
        self._trail: list[tuple[float, float, float]] = []  # (nx, ny, alpha)

    def update(self, norm_x: float, norm_y: float, dt: float):
        self._nx = norm_x
        self._ny = norm_y
        speed = 8.0
        self._smooth_x += (norm_x - self._smooth_x) * min(1.0, speed * dt)
        self._smooth_y += (norm_y - self._smooth_y) * min(1.0, speed * dt)
        self._trail.append((self._smooth_x, self._smooth_y, 1.0))
        # Fade and trim trail
        self._trail = [
            (tx, ty, a - dt * 2.5)
            for tx, ty, a in self._trail
            if a - dt * 2.5 > 0
        ]

    def render(self, surface: pygame.Surface, rect: pygame.Rect):
        surface.fill(BG_COLOR, rect)

        def to_px(nx, ny):
            return (
                rect.x + int(nx * rect.width),
                rect.y + int(ny * rect.height),
            )

        # Draw trail
        for nx, ny, alpha in self._trail:
            r = int(max(0, min(255, alpha * 80)))
            g = int(max(0, min(255, alpha * 160)))
            b = int(max(0, min(255, alpha * 80)))
            radius = int(6 + alpha * 8)
            cx, cy = to_px(nx, ny)
            pygame.draw.circle(surface, (r, g, b), (cx, cy), radius)

        # Draw main circle with glow layers
        cx, cy = to_px(self._smooth_x, self._smooth_y)
        for glow_r, glow_alpha in [(28, 40), (18, 90), (10, 180), (6, 255)]:
            a = glow_alpha
            pygame.draw.circle(surface, (0, a, 0), (cx, cy), glow_r)
        pygame.draw.circle(surface, ACCENT_COLOR, (cx, cy), 6)

        # Border
        pygame.draw.rect(surface, BORDER_COLOR, rect, 2, border_radius=6)


class RippleAnimation(TouchpadAnimation):
    """Expanding ripple rings on each movement event."""

    @property
    def name(self) -> str:
        return "Ripple"

    def __init__(self):
        self._nx = 0.5
        self._ny = 0.5
        self._ripples: list[dict] = []

    def update(self, norm_x: float, norm_y: float, dt: float):
        if abs(norm_x - self._nx) > 0.005 or abs(norm_y - self._ny) > 0.005:
            self._ripples.append({"nx": norm_x, "ny": norm_y, "r": 0.0, "a": 1.0})
        self._nx = norm_x
        self._ny = norm_y
        for rip in self._ripples:
            rip["r"] += dt * 0.35
            rip["a"] -= dt * 1.2
        self._ripples = [r for r in self._ripples if r["a"] > 0]

    def render(self, surface: pygame.Surface, rect: pygame.Rect):
        surface.fill(BG_COLOR, rect)
        for rip in self._ripples:
            cx = rect.x + int(rip["nx"] * rect.width)
            cy = rect.y + int(rip["ny"] * rect.height)
            radius = int(rip["r"] * min(rect.width, rect.height))
            a = int(max(0, min(255, rip["a"] * 200)))
            if radius > 0:
                pygame.draw.circle(surface, (0, a, a // 2), (cx, cy), radius, 2)
        # Cursor dot
        cx = rect.x + int(self._nx * rect.width)
        cy = rect.y + int(self._ny * rect.height)
        pygame.draw.circle(surface, (80, 220, 180), (cx, cy), 4)
        pygame.draw.rect(surface, BORDER_COLOR, rect, 2, border_radius=6)


class AnimationSystem:
    """Registry and runner for touchpad animations."""

    def __init__(self):
        self._animations: dict[str, TouchpadAnimation] = {}
        self._current: TouchpadAnimation | None = None

    def register(self, anim: TouchpadAnimation):
        self._animations[anim.name] = anim
        if self._current is None:
            self._current = anim

    def names(self) -> list[str]:
        return list(self._animations.keys())

    def set_current(self, name: str):
        if name in self._animations:
            self._current = self._animations[name]

    def current_name(self) -> str:
        return self._current.name if self._current else ""

    def update(self, norm_x: float, norm_y: float, dt: float):
        if self._current:
            self._current.update(norm_x, norm_y, dt)

    def render(self, surface: pygame.Surface, rect: pygame.Rect):
        if self._current:
            self._current.render(surface, rect)


# ---------------------------------------------------------------------------
# Mouse coordinate tracker
# ---------------------------------------------------------------------------

class MouseState:
    """Accumulates absolute position from delta events and normalises to [0,1]."""

    def __init__(self, x_range: float = 200.0, y_range: float = 150.0):
        self.x = 0.0
        self.y = 0.0
        # Track seen extents for auto-scaling
        self._x_min = 0.0
        self._x_max = 0.0
        self._y_min = 0.0
        self._y_max = 0.0
        self._initialized = False
        self._lock = Lock()
        self._default_x_range = x_range
        self._default_y_range = y_range

    def set_absolute(self, x: float, y: float):
        with self._lock:
            self.x = x
            self.y = y
            if not self._initialized:
                self._x_min = x - self._default_x_range / 2
                self._x_max = x + self._default_x_range / 2
                self._y_min = y - self._default_y_range / 2
                self._y_max = y + self._default_y_range / 2
                self._initialized = True
            else:
                # Expand range as needed (with 10% padding)
                pad_x = max(5.0, (self._x_max - self._x_min) * 0.05)
                pad_y = max(5.0, (self._y_max - self._y_min) * 0.05)
                if x < self._x_min:
                    self._x_min = x - pad_x
                if x > self._x_max:
                    self._x_max = x + pad_x
                if y < self._y_min:
                    self._y_min = y - pad_y
                if y > self._y_max:
                    self._y_max = y + pad_y

    def normalised(self) -> tuple[float, float]:
        with self._lock:
            if not self._initialized:
                return 0.5, 0.5
            xr = self._x_max - self._x_min
            yr = self._y_max - self._y_min
            nx = (self.x - self._x_min) / xr if xr > 0 else 0.5
            ny = (self.y - self._y_min) / yr if yr > 0 else 0.5
            return max(0.0, min(1.0, nx)), max(0.0, min(1.0, ny))


# ---------------------------------------------------------------------------
# Main synthesizer class
# ---------------------------------------------------------------------------

class Sofle2PlusSynth:

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Sofle2Plus Mouse Synthesizer")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 20)
        self.menu_font = pygame.font.Font(None, 24)

        self.connection_status = "Disconnected"
        self.status_color = (200, 50, 50)

        self.mouse_state = MouseState()
        self.animations = AnimationSystem()
        self.animations.register(CircleAnimation())
        self.animations.register(RippleAnimation())

        self._canvas_rect = pygame.Rect(CANVAS_X, CANVAS_Y, CANVAS_W, CANVAS_H)

        self._setup_client()
        self._anim_buttons: list[tuple[pygame.Rect, str]] = []

    # ------------------------------------------------------------------
    # Client setup
    # ------------------------------------------------------------------

    def _setup_client(self):
        self.client = KeyboardClient()
        self.client.on_mouse_event = self._on_mouse_event
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        Thread(target=self._connect, daemon=True).start()

    def _connect(self):
        self.connection_status = "Connecting..."
        self.status_color = (200, 200, 50)
        if not self.client.connect():
            self.connection_status = "Connection Failed"
            self.status_color = (200, 50, 50)

    def _on_connect(self):
        self.connection_status = "Connected"
        self.status_color = (50, 200, 50)

    def _on_disconnect(self):
        self.connection_status = "Disconnected"
        self.status_color = (200, 50, 50)

    def _on_mouse_event(self, event: dict):
        """Handle a mouse_event JSON message from the broadcast server.

        Expected shape:
          {"type": "mouse_event", "x": float, "y": float,
           "axis": "REL_X"|"REL_Y", "delta": int}
        """
        x = event.get("x")
        y = event.get("y")
        if x is not None and y is not None:
            self.mouse_state.set_absolute(float(x), float(y))

    # ------------------------------------------------------------------
    # Drawing helpers
    # ------------------------------------------------------------------

    def _draw_menu(self):
        pygame.draw.rect(self.screen, MENU_BG_COLOR, (0, 0, WIDTH, MENU_HEIGHT))

        # Status pill
        pill = pygame.Rect(10, 10, 220, 30)
        pygame.draw.rect(self.screen, DIM_COLOR, pill, border_radius=5)
        pygame.draw.rect(self.screen, BORDER_COLOR, pill, 2, border_radius=5)
        pygame.draw.circle(self.screen, self.status_color, (pill.x + 15, pill.centery), 6)
        txt = self.menu_font.render(f"Server: {self.connection_status}", True, TEXT_COLOR)
        self.screen.blit(txt, (pill.x + 28, pill.y + 6))

        # Animation selector buttons
        self._anim_buttons.clear()
        bx = 240
        for anim_name in self.animations.names():
            btn = pygame.Rect(bx, 10, 90, 30)
            active = anim_name == self.animations.current_name()
            color = ACCENT_COLOR if active else DIM_COLOR
            pygame.draw.rect(self.screen, color, btn, border_radius=5)
            pygame.draw.rect(self.screen, BORDER_COLOR, btn, 2, border_radius=5)
            label_color = BG_COLOR if active else TEXT_COLOR
            lbl = self.menu_font.render(anim_name, True, label_color)
            self.screen.blit(lbl, (btn.x + (btn.width - lbl.get_width()) // 2, btn.y + 6))
            self._anim_buttons.append((btn, anim_name))
            bx += 98

        # Reconnect button
        self._reconnect_btn = pygame.Rect(WIDTH - 120, 10, 110, 30)
        pygame.draw.rect(self.screen, DIM_COLOR, self._reconnect_btn, border_radius=5)
        pygame.draw.rect(self.screen, BORDER_COLOR, self._reconnect_btn, 2, border_radius=5)
        rtxt = self.menu_font.render("Reconnect", True, TEXT_COLOR)
        self.screen.blit(rtxt, (self._reconnect_btn.x + 8, self._reconnect_btn.y + 6))

    def _draw_touchpad_panel(self):
        """Draw a small schematic of the Sofle2Plus trackpad area."""
        # Panel background
        panel = pygame.Rect(PAD_PANEL_X - 5, PAD_PANEL_Y - 5,
                            PAD_PANEL_W + 10, PAD_PANEL_H + 10)
        pygame.draw.rect(self.screen, DIM_COLOR, panel, border_radius=6)
        pygame.draw.rect(self.screen, BORDER_COLOR, panel, 2, border_radius=6)

        # Label
        lbl = self.font.render("Trackpad", True, TEXT_COLOR)
        self.screen.blit(lbl, (PAD_PANEL_X + (PAD_PANEL_W - lbl.get_width()) // 2,
                               PAD_PANEL_Y - lbl.get_height() - 8 + PAD_PANEL_H // 2 - PAD_PANEL_H // 2))

        # Draw the 2x4 grid of key cells
        for row in range(4):
            for col in range(2):
                kx = PAD_PANEL_X + col * (PAD_KEY_W + PAD_KEY_GAP)
                ky = PAD_PANEL_Y + row * (PAD_KEY_H + PAD_KEY_GAP)
                pygame.draw.rect(self.screen, (30, 30, 44), (kx, ky, PAD_KEY_W, PAD_KEY_H),
                                 border_radius=4)
                pygame.draw.rect(self.screen, BORDER_COLOR, (kx, ky, PAD_KEY_W, PAD_KEY_H),
                                 1, border_radius=4)

        # Draw cursor position as a dot inside the minimap
        nx, ny = self.mouse_state.normalised()
        dot_x = PAD_PANEL_X + int(nx * PAD_PANEL_W)
        dot_y = PAD_PANEL_Y + int(ny * PAD_PANEL_H)
        dot_x = max(PAD_PANEL_X + 4, min(PAD_PANEL_X + PAD_PANEL_W - 4, dot_x))
        dot_y = max(PAD_PANEL_Y + 4, min(PAD_PANEL_Y + PAD_PANEL_H - 4, dot_y))
        pygame.draw.circle(self.screen, ACCENT_COLOR, (dot_x, dot_y), 5)

        # "Sofle2Plus" label below panel
        kb_lbl = self.font.render("Sofle2Plus", True, (120, 120, 140))
        self.screen.blit(kb_lbl, (PAD_PANEL_X + (PAD_PANEL_W - kb_lbl.get_width()) // 2,
                                  PAD_PANEL_Y + PAD_PANEL_H + 6))

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------

    def run(self):
        last_time = time.time()
        running = True

        while running:
            now = time.time()
            dt = now - last_time
            last_time = now
            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for btn_rect, anim_name in self._anim_buttons:
                        if btn_rect.collidepoint(event.pos):
                            self.animations.set_current(anim_name)
                    if hasattr(self, "_reconnect_btn") and \
                            self._reconnect_btn.collidepoint(event.pos):
                        if not self.client.is_connected():
                            self.client.disconnect()
                            Thread(target=self._connect, daemon=True).start()

            # Update animation
            nx, ny = self.mouse_state.normalised()
            self.animations.update(nx, ny, dt)

            # --- Render ---
            self.screen.fill(BG_COLOR)
            self._draw_menu()
            self._draw_touchpad_panel()
            self.animations.render(self.screen, self._canvas_rect)
            pygame.display.flip()
            self.clock.tick(FPS)

        self.client.disconnect()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Sofle2PlusSynth().run()
