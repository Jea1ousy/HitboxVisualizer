import pygame
import sys
import keyboard  # 用于键盘监听
import math

# 初始化 Pygame
pygame.init()
pygame.joystick.init()

# --- 配置常量 ---
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
PANEL_WIDTH = 700
PANEL_HEIGHT = 400

# 颜色定义
COLOR_BG_DEFAULT = (26, 26, 26)
COLOR_BG_CHROMA = (0, 255, 0)
COLOR_PANEL = (45, 55, 72)
COLOR_BUTTON = (229, 62, 62)
COLOR_BUTTON_ACTIVE = (255, 255, 255)
COLOR_RIM = (116, 42, 42)
COLOR_SCREW = (156, 163, 175)
COLOR_SCREW_SLOT = (75, 85, 99)

# 摇杆特定颜色
COLOR_STICK_BASE_HOLE = (30, 35, 45) # 摇杆底座黑洞
COLOR_DUST_WASHER = (20, 20, 20)     # 防尘盖黑色
COLOR_STICK_SHAFT = (180, 180, 180)  # 金属杆身

OUTLINE_WIDTH = 4

# 设置屏幕
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("Hitbox Visualizer (Arcade Stick Edition)")

# 字体
try:
    font = pygame.font.Font(None, 24)
    debug_font = pygame.font.Font(None, 20)
except:
    font = pygame.font.SysFont('arial', 24)
    debug_font = pygame.font.SysFont('arial', 20)

# --- 手柄管理 ---
joysticks = {}

def refresh_joysticks():
    # 简单的热插拔处理
    for i in range(pygame.joystick.get_count()):
        joy = pygame.joystick.Joystick(i)
        joy.init()
        if joy.get_instance_id() not in joysticks:
            joysticks[joy.get_instance_id()] = joy
            print(f"Detected Joystick: {joy.get_name()}")

refresh_joysticks()

# --- 摇杆类 (新) ---
class JoystickVisual:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.radius_hole = 55   # 面板开孔半径
        self.radius_washer = 40 # 防尘盖半径
        self.radius_ball = 35   # 球头半径
        self.travel_dist = 25   # 摇杆最大行程(像素)
        
        self.curr_x = 0.0 # -1.0 to 1.0
        self.curr_y = 0.0 # -1.0 to 1.0
        self.target_x = 0.0
        self.target_y = 0.0
        
    def update(self):
        # 1. 键盘输入
        dx, dy = 0, 0
        if keyboard.is_pressed('a') or keyboard.is_pressed('left'): dx -= 1
        if keyboard.is_pressed('d') or keyboard.is_pressed('right'): dx += 1
        if keyboard.is_pressed('w') or keyboard.is_pressed('up'): dy -= 1
        if keyboard.is_pressed('s') or keyboard.is_pressed('down'): dy += 1
        
        # 2. 手柄输入 (叠加)
        for joy in joysticks.values():
            # 十字键 (Hat)
            if joy.get_numhats() > 0:
                hat = joy.get_hat(0)
                if hat[0] == -1: dx = -1
                elif hat[0] == 1: dx = 1
                if hat[1] == 1: dy = -1   # Pygame Hat Y轴向上是1
                elif hat[1] == -1: dy = 1
            
            # 左摇杆 (Axis 0, 1) - 带死区
            if joy.get_numaxes() >= 2:
                axis_x = joy.get_axis(0)
                axis_y = joy.get_axis(1)
                if abs(axis_x) > 0.2: dx = axis_x
                if abs(axis_y) > 0.2: dy = axis_y

        # 限制范围 (虽然真实的街机方档允许(1,1)，这里为了视觉不跑太远限制一下长度)
        # 但保留方档的手感，不做圆形归一化
        self.target_x = max(-1.0, min(1.0, dx))
        self.target_y = max(-1.0, min(1.0, dy))
        
        # 动画平滑 (Lerp)
        speed = 0.4
        self.curr_x += (self.target_x - self.curr_x) * speed
        self.curr_y += (self.target_y - self.curr_y) * speed

    def draw(self, surface, offset_x, offset_y):
        cx = offset_x + self.x
        cy = offset_y + self.y
        
        # 1. 绘制底座开孔 (Panel Hole) - 它是静止的，深色
        pygame.draw.circle(surface, COLOR_STICK_BASE_HOLE, (cx, cy), self.radius_hole)
        # 开孔内阴影
        pygame.draw.circle(surface, (0,0,0), (cx, cy), self.radius_hole, 2)

        # 计算偏移量
        px = self.curr_x * self.travel_dist
        py = self.curr_y * self.travel_dist
        
        # 2. 绘制金属杆身 (Shaft) - 位于球头下方，稍微露出来一点
        # 简单的做法是在防尘盖和球头之间画一个银色小圆
        shaft_pos_x = cx + px * 0.8 # 杆身底部移动幅度稍小，模拟支点在下方
        shaft_pos_y = cy + py * 0.8
        pygame.draw.circle(surface, COLOR_STICK_SHAFT, (shaft_pos_x, shaft_pos_y), 10)

        # 3. 绘制防尘盖 (Dust Washer) - 黑色圆片，随杆身移动
        washer_x = cx + px
        washer_y = cy + py
        pygame.draw.circle(surface, (0,0,0, 100), (washer_x, washer_y + 3), self.radius_washer) # 阴影
        pygame.draw.circle(surface, COLOR_DUST_WASHER, (washer_x, washer_y), self.radius_washer)
        # 防尘盖高光细节
        pygame.draw.circle(surface, (50, 50, 50), (washer_x, washer_y), self.radius_washer, 1)
        
        # 4. 绘制球头 (Balltop)
        ball_x = cx + px
        ball_y = cy + py
        
        # 球头投影
        pygame.draw.circle(surface, (0, 0, 0, 80), (ball_x + 5, ball_y + 8), self.radius_ball)
        
        # 球头本体 (红色)
        # 为了好看，画几个层级模拟3D感
        # 底色
        pygame.draw.circle(surface, COLOR_BUTTON, (ball_x, ball_y), self.radius_ball)
        
        # 渐变层 (模拟球面光照) - 向左上偏移的亮色圆
        highlight_color = (min(255, COLOR_BUTTON[0] + 40), min(255, COLOR_BUTTON[1] + 40), min(255, COLOR_BUTTON[2] + 40))
        pygame.draw.circle(surface, highlight_color, (ball_x - 5, ball_y - 5), self.radius_ball * 0.8)
        
        # 边框 (Rim)
        pygame.draw.circle(surface, COLOR_RIM, (ball_x, ball_y), self.radius_ball, OUTLINE_WIDTH)
        
        # 高光点 (Specular Highlight) - 强烈的高光
        pygame.draw.ellipse(surface, (255, 255, 255, 180), (ball_x - 15, ball_y - 18, 12, 8))
        
        # 边缘反光 (Rim Light) - 右下角
        # pygame.draw.arc(surface, (255,100,100), (ball_x - self.radius_ball, ball_y - self.radius_ball, self.radius_ball*2, self.radius_ball*2), -1, 0, 2)


# --- 按键类 ---
class Button:
    def __init__(self, id_name, x, y, size_type, config):
        self.id = id_name
        self.x = x
        self.y = y
        self.radius = 40 if size_type == 'large' else 28
        
        # 输入映射配置
        self.keys = config.get('keys', [])           # 键盘按键列表
        self.joy_btn = config.get('joy_btn', None)   # 手柄按钮ID (int)
        
        self.is_pressed = False
        self.is_locked = False
        
        self.current_color = list(COLOR_BUTTON)
        self.target_color = list(COLOR_BUTTON)
        self.scale = 1.0

    def update(self):
        active = False

        # 1. 检查键盘
        for k in self.keys:
            try:
                if keyboard.is_pressed(k):
                    active = True
                    break
            except:
                pass

        # 2. 检查手柄
        if not active:
            for joy in joysticks.values():
                if self.joy_btn is not None:
                    if joy.get_numbuttons() > self.joy_btn:
                        if joy.get_button(self.joy_btn):
                            active = True
                            break

        self.is_pressed = active
        
        # 动画状态
        visual_active = self.is_pressed or self.is_locked
        if visual_active:
            self.target_color = list(COLOR_BUTTON_ACTIVE)
            self.scale = 0.95
        else:
            self.target_color = list(COLOR_BUTTON)
            self.scale = 1.0
            
        for i in range(3):
            self.current_color[i] += (self.target_color[i] - self.current_color[i]) * 0.4 

    def draw(self, surface, offset_x, offset_y):
        center_x = offset_x + self.x + self.radius
        center_y = offset_y + self.y + self.radius
        current_radius = int(self.radius * self.scale)
        
        # 阴影
        if not (self.is_pressed or self.is_locked):
            pygame.draw.circle(surface, (0, 0, 0, 50), (center_x, center_y + 5), current_radius)

        # 主体
        pygame.draw.circle(surface, self.current_color, (center_x, center_y), current_radius)
        # 边框
        pygame.draw.circle(surface, COLOR_RIM, (center_x, center_y), current_radius, OUTLINE_WIDTH)
        # 高光
        highlight_radius = int(current_radius * 0.8)
        pygame.draw.circle(surface, (255, 255, 255, 60), (center_x, center_y), highlight_radius, 2)

    def check_click(self, mouse_pos, offset_x, offset_y):
        center_x = offset_x + self.x + self.radius
        center_y = offset_y + self.y + self.radius
        dx = mouse_pos[0] - center_x
        dy = mouse_pos[1] - center_y
        if dx*dx + dy*dy <= self.radius * self.radius:
            self.is_locked = not self.is_locked
            return True
        return False

# --- 初始化布局 ---

# 1. 初始化摇杆 (位于原WASD区域中心)
# 原 S键(Down)位置 x=190, y=145。我们稍微往左一点，视觉更平衡。
stick_visual = JoystickVisual(x=170, y=145)

# 2. 初始化按键 (移除原有的WASD，保留功能键和右手键)
buttons_data = [
    # 左上角功能键 (原L_Extra) - 稍微移开一点以免和摇杆打架
    {'id': 'select', 'x': 50,  'y': 50, 'size': 'small', 'keys': ['q', 'shift'], 'joy_btn': 8}, # Select/Back/L3

    # 拇指区域 (保留跳跃/V/N)
    {'id': 'thumb_l', 'x': 257, 'y': 285, 'size': 'small', 'keys': ['v'],     'joy_btn': 6}, # Select/Back
    {'id': 'thumb_m', 'x': 322, 'y': 315, 'size': 'small', 'keys': ['space'], 'joy_btn': 11}, # Space通常是跳, 也可以映射个按钮
    {'id': 'thumb_r', 'x': 387, 'y': 285, 'size': 'small', 'keys': ['n'],     'joy_btn': 7}, # Start
    
    # 右手区域 (标准8键布局)
    {'id': 'r_extra', 'x': 345, 'y': 20,  'size': 'small', 'keys': ['y'], 'joy_btn': 10}, # Guide
    
    # 上排
    {'id': 'k1', 'x': 345, 'y': 80, 'size': 'small', 'keys': ['u'], 'joy_btn': 2}, # X
    {'id': 'k2', 'x': 415, 'y': 60, 'size': 'small', 'keys': ['i'], 'joy_btn': 3}, # Y
    {'id': 'k3', 'x': 485, 'y': 60, 'size': 'small', 'keys': ['o'], 'joy_btn': 5}, # RB
    {'id': 'k4', 'x': 555, 'y': 80, 'size': 'small', 'keys': ['p'], 'joy_btn': 4}, # LB
    
    # 下排
    {'id': 'k5', 'x': 355, 'y': 150, 'size': 'small', 'keys': ['j'], 'joy_btn': 0}, # A
    {'id': 'k6', 'x': 425, 'y': 130, 'size': 'small', 'keys': ['k'], 'joy_btn': 1}, # B
    {'id': 'k7', 'x': 495, 'y': 130, 'size': 'small', 'keys': ['l'], 'joy_btn': 7}, # RT
    {'id': 'k8', 'x': 565, 'y': 150, 'size': 'small', 'keys': [';'], 'joy_btn': 6}, # LT
]

buttons = []
for b in buttons_data:
    buttons.append(Button(b['id'], b['x'], b['y'], b['size'], b))

def draw_screw(surface, x, y):
    pygame.draw.circle(surface, COLOR_SCREW, (x, y), 8)
    pygame.draw.circle(surface, COLOR_SCREW_SLOT, (x, y), 8, 1)
    start1, end1 = (x - 3, y - 3), (x + 3, y + 3)
    start2, end2 = (x + 3, y - 3), (x - 3, y + 3)
    pygame.draw.line(surface, COLOR_SCREW_SLOT, start1, end1, 2)
    pygame.draw.line(surface, COLOR_SCREW_SLOT, start2, end2, 2)

# --- 主循环 ---
running = True
clock = pygame.time.Clock()
use_chroma_key = False
panel_x = (WINDOW_WIDTH - PANEL_WIDTH) // 2
panel_y = (WINDOW_HEIGHT - PANEL_HEIGHT) // 2

DETECT_EVENT = pygame.USEREVENT + 1
pygame.time.set_timer(DETECT_EVENT, 1000)

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F1: use_chroma_key = not use_chroma_key
            if event.key == pygame.K_ESCAPE: running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                mouse_pos = pygame.mouse.get_pos()
                for btn in buttons: btn.check_click(mouse_pos, panel_x, panel_y)
        elif event.type == DETECT_EVENT:
            refresh_joysticks()

    # 更新状态
    stick_visual.update() # 更新摇杆
    for btn in buttons: btn.update() # 更新按钮

    # 绘制
    if use_chroma_key:
        screen.fill(COLOR_BG_CHROMA)
    else:
        screen.fill(COLOR_BG_DEFAULT)
        for i in range(0, WINDOW_WIDTH, 20):
            pygame.draw.line(screen, (35, 35, 35), (i, 0), (i, WINDOW_HEIGHT))
        for i in range(0, WINDOW_HEIGHT, 20):
            pygame.draw.line(screen, (35, 35, 35), (0, i), (WINDOW_WIDTH, i))

    # 面板
    panel_rect = pygame.Rect(panel_x, panel_y, PANEL_WIDTH, PANEL_HEIGHT)
    shadow_rect = panel_rect.copy()
    shadow_rect.y += 10
    pygame.draw.rect(screen, (0, 0, 0, 100), shadow_rect, border_radius=24)
    pygame.draw.rect(screen, COLOR_PANEL, panel_rect, border_radius=24)
    pygame.draw.rect(screen, COLOR_RIM, panel_rect, width=OUTLINE_WIDTH, border_radius=24)

    # 螺丝
    draw_screw(screen, panel_x + 15, panel_y + 15)
    draw_screw(screen, panel_x + PANEL_WIDTH - 15, panel_y + 15)
    draw_screw(screen, panel_x + 15, panel_y + PANEL_HEIGHT - 15)
    draw_screw(screen, panel_x + PANEL_WIDTH - 15, panel_y + PANEL_HEIGHT - 15)

    # 绘制摇杆 (先画摇杆，再画按钮，或者反过来都行，互不遮挡)
    stick_visual.draw(screen, panel_x, panel_y)

    # 绘制按钮
    for btn in buttons: btn.draw(screen, panel_x, panel_y)

    # UI 信息
    if not use_chroma_key:
        joy_names = [j.get_name() for j in joysticks.values()]
        status_text = f"Connected: {', '.join(joy_names)}" if joy_names else "No Joystick Detected"
        text_surf = font.render(status_text, True, (0, 255, 0) if joy_names else (255, 100, 100))
        screen.blit(text_surf, (20, WINDOW_HEIGHT - 30))
        
        info_surf = font.render("F1: Green Screen | Stick: WASD/Arrows | Buttons: Global Input", True, (100, 100, 100))
        screen.blit(info_surf, (20, 10))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()