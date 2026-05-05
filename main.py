import argparse
import pygame
import sys

from core import (
    WINDOW_WIDTH, WINDOW_HEIGHT, PANEL_WIDTH, PANEL_HEIGHT,
    COLOR_BG_DEFAULT, COLOR_BG_CHROMA, COLOR_PANEL, COLOR_RIM,
    OUTLINE_WIDTH,
    enable_true_transparency, get_hwnd, move_window, get_window_rect,
    get_active_gamepad_ids,
)
from components import draw_screw
from layouts import create_layout

LAYOUTS = ['stick', 'buttons']


def parse_args():
    parser = argparse.ArgumentParser(description='Hitbox Visualizer')
    parser.add_argument('-l', '--layout', choices=LAYOUTS, default='stick',
                        help='Layout mode (default: stick)')
    parser.add_argument('-d', '--device', type=int, default=1,
                        help='XInput device index (default: 1)')
    parser.add_argument('-f', '--fps', type=int, default=60, choices=[60, 120],
                        help='Target FPS (default: 60)')
    return parser.parse_args()


def main():
    args = parse_args()

    import core
    core.XINPUT_DEVICE_INDEX = args.device

    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.NOFRAME)
    pygame.display.set_caption("Hitbox Visualizer")

    wm_info = pygame.display.get_wm_info()
    hwnd = get_hwnd(wm_info)
    if hwnd:
        enable_true_transparency(hwnd, COLOR_BG_CHROMA)

    buttons, stick = create_layout(args.layout)

    panel_x = (WINDOW_WIDTH - PANEL_WIDTH) // 2
    panel_y = (WINDOW_HEIGHT - PANEL_HEIGHT) // 2

    running = True
    clock = pygame.time.Clock()
    use_chroma = True
    dragging = False
    drag_offset = (0, 0)
    target_fps = args.fps

    while running:
        dt = clock.tick(target_fps) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F1:
                    use_chroma = not use_chroma
                elif event.key == pygame.K_ESCAPE:
                    running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mouse_pos = pygame.mouse.get_pos()
                if hwnd:
                    drag_offset = (mouse_pos[0], mouse_pos[1])
                    dragging = True
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                dragging = False
            elif event.type == pygame.MOUSEMOTION and dragging:
                if hwnd:
                    rect = get_window_rect(hwnd)
                    mouse_pos = pygame.mouse.get_pos()
                    new_x = rect.left + (mouse_pos[0] - drag_offset[0])
                    new_y = rect.top + (mouse_pos[1] - drag_offset[1])
                    move_window(hwnd, new_x, new_y)

        pressed_keys = pygame.key.get_pressed()
        active_ids = get_active_gamepad_ids()

        if stick:
            stick.update(pressed_keys, active_ids, dt)
        for btn in buttons:
            btn.update(pressed_keys, active_ids, dt)

        if use_chroma:
            screen.fill(COLOR_BG_CHROMA)
        else:
            screen.fill(COLOR_BG_DEFAULT)
            for i in range(0, WINDOW_WIDTH, 20):
                pygame.draw.line(screen, (35, 35, 35), (i, 0), (i, WINDOW_HEIGHT))
            for i in range(0, WINDOW_HEIGHT, 20):
                pygame.draw.line(screen, (35, 35, 35), (0, i), (WINDOW_WIDTH, i))

        panel_rect = pygame.Rect(panel_x, panel_y, PANEL_WIDTH, PANEL_HEIGHT)
        shadow_rect = panel_rect.copy()
        shadow_rect.y += 10
        pygame.draw.rect(screen, (0, 0, 0, 100), shadow_rect, border_radius=24)
        pygame.draw.rect(screen, COLOR_PANEL, panel_rect, border_radius=24)
        pygame.draw.rect(screen, COLOR_RIM, panel_rect, width=OUTLINE_WIDTH, border_radius=24)

        draw_screw(screen, panel_x + 15, panel_y + 15)
        draw_screw(screen, panel_x + PANEL_WIDTH - 15, panel_y + 15)
        draw_screw(screen, panel_x + 15, panel_y + PANEL_HEIGHT - 15)
        draw_screw(screen, panel_x + PANEL_WIDTH - 15, panel_y + PANEL_HEIGHT - 15)

        if stick:
            stick.draw(screen, panel_x, panel_y)
        for btn in buttons:
            btn.draw(screen, panel_x, panel_y)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == '__main__':
    main()
