import math
import pygame
from core import (
    COLOR_BUTTON, COLOR_BUTTON_ACTIVE, COLOR_RIM, OUTLINE_WIDTH,
    COLOR_STICK_BASE_HOLE, COLOR_DUST_WASHER, COLOR_STICK_SHAFT,
    COLOR_SCREW, COLOR_SCREW_SLOT,
)

COLOR_LERP_SPEED = 15.0
STICK_LERP_SPEED = 30.0


def lerpf(a, b, t):
    return a + (b - a) * t


class Button:
    def __init__(self, id_name, x, y, size_type, keys):
        self.id = id_name
        self.x = x
        self.y = y
        self.size_type = size_type
        self.radius = 40 if size_type == 'large' else 32
        self.keys = keys

        self.is_pressed = False
        self.is_locked = False
        self.current_color = [float(c) for c in COLOR_BUTTON]
        self.target_color = [float(c) for c in COLOR_BUTTON]
        self.scale = 1.0

    def update(self, pressed_keys, active_ids, dt):
        key_active = any(pressed_keys[k] for k in self.keys)
        self.is_pressed = key_active or (self.id in active_ids)
        active = self.is_pressed or self.is_locked

        if active:
            self.target_color = [float(c) for c in COLOR_BUTTON_ACTIVE]
            self.scale = 0.95
        else:
            self.target_color = [float(c) for c in COLOR_BUTTON]
            self.scale = 1.0

        t = 1.0 - math.exp(-COLOR_LERP_SPEED * dt)
        for i in range(3):
            self.current_color[i] = lerpf(self.current_color[i], self.target_color[i], t)

    def draw(self, surface, offset_x, offset_y):
        cx = offset_x + self.x + self.radius
        cy = offset_y + self.y + self.radius
        r = int(self.radius * self.scale)

        if not (self.is_pressed or self.is_locked):
            pygame.draw.circle(surface, (15, 15, 15), (cx, cy + 4), r)

        pygame.draw.circle(surface, self.current_color, (cx, cy), r)
        pygame.draw.circle(surface, COLOR_RIM, (cx, cy), r, OUTLINE_WIDTH)
        pygame.draw.circle(surface, (255, 255, 255, 60), (cx, cy), int(r * 0.8), 2)

    def check_click(self, mouse_pos, offset_x, offset_y):
        cx = offset_x + self.x + self.radius
        cy = offset_y + self.y + self.radius
        dx = mouse_pos[0] - cx
        dy = mouse_pos[1] - cy
        return dx * dx + dy * dy <= self.radius * self.radius


class JoystickVisual:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.radius_hole = 50
        self.radius_washer = 38
        self.radius_ball = 30
        self.travel_dist = 36
        self.curr_x = 0.0
        self.curr_y = 0.0
        self.target_x = 0.0
        self.target_y = 0.0

    def update(self, pressed_keys, active_ids, dt):
        dx, dy = 0, 0
        if pressed_keys[pygame.K_a] or ('left' in active_ids):
            dx -= 1
        if pressed_keys[pygame.K_d] or ('right' in active_ids):
            dx += 1
        if pressed_keys[pygame.K_w] or ('l_up_top' in active_ids):
            dy -= 1
        if pressed_keys[pygame.K_s] or ('down' in active_ids):
            dy += 1

        self.target_x = max(-1.0, min(1.0, dx))
        self.target_y = max(-1.0, min(1.0, dy))

        t = 1.0 - math.exp(-STICK_LERP_SPEED * dt)
        self.curr_x = lerpf(self.curr_x, self.target_x, t)
        self.curr_y = lerpf(self.curr_y, self.target_y, t)

    def draw(self, surface, offset_x, offset_y):
        cx = offset_x + self.x
        cy = offset_y + self.y

        pygame.draw.circle(surface, COLOR_STICK_BASE_HOLE, (cx, cy), self.radius_hole)
        pygame.draw.circle(surface, (0, 0, 0), (cx, cy), self.radius_hole, 2)

        px = self.curr_x * self.travel_dist
        py = self.curr_y * self.travel_dist

        shaft_x = cx + px * 0.8
        shaft_y = cy + py * 0.8
        pygame.draw.line(surface, COLOR_STICK_SHAFT, (cx, cy), (shaft_x, shaft_y), 6)
        pygame.draw.circle(surface, COLOR_STICK_SHAFT, (shaft_x, shaft_y), 10)

        washer_x = cx + px
        washer_y = cy + py
        pygame.draw.circle(surface, (15, 15, 15), (washer_x, washer_y + 3), self.radius_washer)
        pygame.draw.circle(surface, COLOR_DUST_WASHER, (washer_x, washer_y), self.radius_washer)
        pygame.draw.circle(surface, (50, 50, 50), (washer_x, washer_y), self.radius_washer, 1)

        ball_x = cx + px
        ball_y = cy + py
        pygame.draw.circle(surface, (20, 20, 20), (ball_x + 5, ball_y + 8), self.radius_ball)
        pygame.draw.circle(surface, COLOR_BUTTON, (ball_x, ball_y), self.radius_ball)
        highlight = (
            min(255, COLOR_BUTTON[0] + 40),
            min(255, COLOR_BUTTON[1] + 40),
            min(255, COLOR_BUTTON[2] + 40),
        )
        pygame.draw.circle(surface, highlight, (ball_x - 5, ball_y - 5), int(self.radius_ball * 0.8))
        pygame.draw.circle(surface, COLOR_RIM, (ball_x, ball_y), self.radius_ball, OUTLINE_WIDTH)
        pygame.draw.ellipse(surface, (255, 255, 255, 180), (ball_x - 15, ball_y - 18, 12, 8))


def draw_screw(surface, x, y):
    pygame.draw.circle(surface, COLOR_SCREW, (x, y), 8)
    pygame.draw.circle(surface, COLOR_SCREW_SLOT, (x, y), 8, 1)
    start1, end1 = (x - 3, y - 3), (x + 3, y + 3)
    start2, end2 = (x + 3, y - 3), (x - 3, y + 3)
    pygame.draw.line(surface, COLOR_SCREW_SLOT, start1, end1, 2)
    pygame.draw.line(surface, COLOR_SCREW_SLOT, start2, end2, 2)
