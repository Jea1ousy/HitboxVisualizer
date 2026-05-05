import pygame
from components import Button, JoystickVisual

RIGHT_HAND_BUTTONS = [
    {'id': 'thumb_r', 'x': 387, 'y': 285, 'size': 'small', 'keys': [pygame.K_n]},
    {'id': 'thumb_l', 'x': 335, 'y': 20,  'size': 'small', 'keys': [pygame.K_y]},
    {'id': 'k3',      'x': 335, 'y': 100, 'size': 'small', 'keys': [pygame.K_u]},
    {'id': 'k4',      'x': 405, 'y': 80,  'size': 'small', 'keys': [pygame.K_i]},
    {'id': 'k6',      'x': 475, 'y': 80,  'size': 'small', 'keys': [pygame.K_o]},
    {'id': 'k5',      'x': 545, 'y': 100, 'size': 'small', 'keys': [pygame.K_p]},
    {'id': 'k1',      'x': 345, 'y': 170, 'size': 'small', 'keys': [pygame.K_j]},
    {'id': 'k2',      'x': 415, 'y': 150, 'size': 'small', 'keys': [pygame.K_k]},
    {'id': 'k7',      'x': 485, 'y': 150, 'size': 'small', 'keys': [pygame.K_l]},
    {'id': 'k8',      'x': 555, 'y': 170, 'size': 'small', 'keys': [pygame.K_SEMICOLON]},
]

LEFT_BUTTONS = [
    {'id': 'left',    'x': 60,  'y': 155, 'size': 'small', 'keys': [pygame.K_a]},
    {'id': 'down',    'x': 150, 'y': 155, 'size': 'small', 'keys': [pygame.K_s]},
    {'id': 'right',   'x': 230, 'y': 185, 'size': 'small', 'keys': [pygame.K_d]},
    {'id': 'l_up_top','x': 160, 'y': 80,  'size': 'small', 'keys': [pygame.K_w]},
]

JOYSTICK_POS = (160, 150)


def create_layout(layout_type='stick'):
    buttons = []
    stick = None

    if layout_type == 'buttons':
        for b in LEFT_BUTTONS + RIGHT_HAND_BUTTONS:
            buttons.append(Button(b['id'], b['x'], b['y'], b['size'], b['keys']))
    elif layout_type == 'stick':
        stick = JoystickVisual(JOYSTICK_POS[0], JOYSTICK_POS[1])
        for b in RIGHT_HAND_BUTTONS:
            buttons.append(Button(b['id'], b['x'], b['y'], b['size'], b['keys']))
    else:
        raise ValueError(f"Unknown layout type: {layout_type}")

    return buttons, stick
