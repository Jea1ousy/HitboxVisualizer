import pygame
import sys
import time
import ctypes
from ctypes import wintypes

# 初始化 Pygame
pygame.init()

# 尝试使用 XInput (Windows 后台读取)
XINPUT_AVAILABLE = False
_xinput = None
xinput_active_index = None
xinput_last_packet = None
xinput_last_change_ts = 0.0
XINPUT_DEVICE_INDEX = 1
try:
    for _dll in ("xinput1_4.dll", "xinput9_1_0.dll", "xinput1_3.dll"):
        try:
            _xinput = ctypes.WinDLL(_dll)
            break
        except Exception:
            _xinput = None
    if _xinput is not None:
        XINPUT_AVAILABLE = True
except Exception:
    XINPUT_AVAILABLE = False

# --- 配置常量 ---
WINDOW_WIDTH = 650
WINDOW_HEIGHT = 400
PANEL_WIDTH = 650
PANEL_HEIGHT = 400

# 颜色定义 (RGB)
COLOR_BG_DEFAULT = (26, 26, 26)      # 深灰背景
COLOR_BG_CHROMA = (0, 255, 0)        # 绿幕背景 (用于OBS)
COLOR_PANEL = (45, 55, 72)           # 面板颜色 #2d3748
COLOR_BUTTON = (229, 62, 62)         # 按钮红色 #e53e3e
COLOR_BUTTON_ACTIVE = (255, 255, 255)# 激活白色 #ffffff
COLOR_RIM = (116, 42, 42)            # 边框深红 #742a2a
COLOR_SCREW = (156, 163, 175)        # 螺丝灰
COLOR_SCREW_SLOT = (75, 85, 99)      # 螺丝槽深灰

OUTLINE_WIDTH = 4

# 设置屏幕
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.NOFRAME)
pygame.display.set_caption("Hitbox Visualizer (Pygame Edition)")

# 启用真实透明窗口 (Windows, 通过颜色键抠透明)
def enable_true_transparency(colorkey_rgb):
    try:
        hwnd = pygame.display.get_wm_info().get("window")
        if not hwnd:
            return False
        GWL_EXSTYLE = -20
        WS_EX_LAYERED = 0x00080000
        LWA_COLORKEY = 0x00000001
        r, g, b = colorkey_rgb
        colorkey = r | (g << 8) | (b << 16)

        user32 = ctypes.windll.user32
        current_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, current_style | WS_EX_LAYERED)
        user32.SetLayeredWindowAttributes(hwnd, colorkey, 0, LWA_COLORKEY)
        return True
    except Exception:
        return False

enable_true_transparency(COLOR_BG_CHROMA)

# 窗口拖动支持
def get_hwnd():
    return pygame.display.get_wm_info().get("window")

def move_window(x, y):
    hwnd = get_hwnd()
    if not hwnd:
        return
    user32 = ctypes.windll.user32
    user32.SetWindowPos(hwnd, 0, int(x), int(y), 0, 0, 0x0001 | 0x0004)

# 字体用于显示提示 (优先使用中文字体，避免乱码)
font = None
for font_name in ("Microsoft YaHei", "SimHei", "SimSun", "Arial Unicode MS", "arial"):
    try:
        font = pygame.font.SysFont(font_name, 24)
        break
    except:
        font = None
if font is None:
    font = pygame.font.Font(None, 24)

# XInput 映射 (Windows)
XINPUT_BUTTON_MAP = {
    0x0001: 'l_up_top',  # DPAD_UP
    0x0002: 'down',      # DPAD_DOWN
    0x0004: 'left',      # DPAD_LEFT
    0x0008: 'right',     # DPAD_RIGHT
    0x1000: 'k1',        # A
    0x2000: 'k2',        # B
    0x4000: 'k3',        # X
    0x8000: 'k4',        # Y
    0x0100: 'k5',        # LB
    0x0200: 'k6',        # RB
    0x0400: 'k7',        # BACK
    0x0800: 'k8',        # START
    0x0040: 'thumb_l',   # LSTICK
}
XINPUT_BUTTON_LABELS = {
    0x0001: 'DPAD_UP',
    0x0002: 'DPAD_DOWN',
    0x0004: 'DPAD_LEFT',
    0x0008: 'DPAD_RIGHT',
    0x0010: 'START',
    0x0020: 'BACK',
    0x0040: 'LSTICK',
    0x0080: 'RSTICK',
    0x0100: 'LB',
    0x0200: 'RB',
    0x1000: 'A',
    0x2000: 'B',
    0x4000: 'X',
    0x8000: 'Y',
}
XINPUT_TRIGGER_MAP = {
    'LT': 'thumb_r',     # 对应你轴4的映射
    'RT': 'k7',          # 对应你轴5的映射
}
XINPUT_TRIGGER_THRESHOLD = 30
XINPUT_AXIS_MAP = {
    # 'LX': ('left', 'right'),
    # 'LY': ('l_up_top', 'down'),
}
XINPUT_AXIS_THRESHOLD = 16000

# XInput 结构与接口
if XINPUT_AVAILABLE:
    class XINPUT_GAMEPAD(ctypes.Structure):
        _fields_ = [
            ("wButtons", wintypes.WORD),
            ("bLeftTrigger", wintypes.BYTE),
            ("bRightTrigger", wintypes.BYTE),
            ("sThumbLX", ctypes.c_short),
            ("sThumbLY", ctypes.c_short),
            ("sThumbRX", ctypes.c_short),
            ("sThumbRY", ctypes.c_short),
        ]

    class XINPUT_STATE(ctypes.Structure):
        _fields_ = [
            ("dwPacketNumber", wintypes.DWORD),
            ("Gamepad", XINPUT_GAMEPAD),
        ]

    _xinput.XInputGetState.argtypes = [wintypes.DWORD, ctypes.POINTER(XINPUT_STATE)]
    _xinput.XInputGetState.restype = wintypes.DWORD

def get_xinput_state():
    if not XINPUT_AVAILABLE:
        return None
    global xinput_active_index, xinput_last_packet, xinput_last_change_ts
    state = XINPUT_STATE()
    if XINPUT_DEVICE_INDEX is not None:
        if _xinput.XInputGetState(XINPUT_DEVICE_INDEX, ctypes.byref(state)) == 0:
            xinput_active_index = XINPUT_DEVICE_INDEX
            if xinput_last_packet != state.dwPacketNumber:
                xinput_last_packet = state.dwPacketNumber
                xinput_last_change_ts = time.time()
            return state
    # 先尝试上次有效索引
    if xinput_active_index is not None:
        if _xinput.XInputGetState(xinput_active_index, ctypes.byref(state)) == 0:
            if xinput_last_packet != state.dwPacketNumber:
                xinput_last_packet = state.dwPacketNumber
                xinput_last_change_ts = time.time()
            return state
        xinput_active_index = None

    # 查找可用设备，优先选择有活动的
    fallback_state = None
    fallback_idx = None
    for idx in range(4):
        if _xinput.XInputGetState(idx, ctypes.byref(state)) == 0:
            if fallback_state is None:
                fallback_state = XINPUT_STATE()
                ctypes.memmove(ctypes.byref(fallback_state), ctypes.byref(state), ctypes.sizeof(state))
                fallback_idx = idx
            buttons = state.Gamepad.wButtons
            lt = state.Gamepad.bLeftTrigger
            rt = state.Gamepad.bRightTrigger
            lx = state.Gamepad.sThumbLX
            ly = state.Gamepad.sThumbLY
            rx = state.Gamepad.sThumbRX
            ry = state.Gamepad.sThumbRY
            if buttons or lt > 5 or rt > 5 or abs(lx) > 8000 or abs(ly) > 8000 or abs(rx) > 8000 or abs(ry) > 8000:
                xinput_active_index = idx
                if xinput_last_packet != state.dwPacketNumber:
                    xinput_last_packet = state.dwPacketNumber
                    xinput_last_change_ts = time.time()
                return state
    if fallback_state is not None:
        xinput_active_index = fallback_idx
        if xinput_last_packet != fallback_state.dwPacketNumber:
            xinput_last_packet = fallback_state.dwPacketNumber
            xinput_last_change_ts = time.time()
        return fallback_state
    return None

# --- 按键类 ---
class Button:
    def __init__(self, id_name, x, y, size_type, keys):
        self.id = id_name
        self.x = x
        self.y = y
        self.size_type = size_type
        # 定义半径: HTML中 small=56px(r=28), large=80px(r=40)
        self.radius = 40 if size_type == 'large' else 32
        self.keys = keys # 对应的 pygame key code 列表
        
        self.is_pressed = False     # 键盘按下状态
        self.is_locked = False      # 鼠标点击锁定状态 (已禁用)
        
        # 动画相关
        self.current_color = list(COLOR_BUTTON)
        self.target_color = list(COLOR_BUTTON)
        self.scale = 1.0

    def update(self, pressed_keys, active_ids):
        # 检查键盘状态
        key_active = False
        for k in self.keys:
            if pressed_keys[k]:
                key_active = True
                break
        
        self.is_pressed = key_active or (self.id in active_ids)
        
        # 确定目标状态
        active = self.is_pressed or self.is_locked
        
        if active:
            self.target_color = list(COLOR_BUTTON_ACTIVE)
            self.scale = 0.95
        else:
            self.target_color = list(COLOR_BUTTON)
            self.scale = 1.0
            
        # 简单的颜色渐变逻辑 (Lerp)
        for i in range(3):
            self.current_color[i] += (self.target_color[i] - self.current_color[i]) * 0.2

    def draw(self, surface, offset_x, offset_y):
        # 计算实际中心位置
        center_x = offset_x + self.x + self.radius
        center_y = offset_y + self.y + self.radius
        
        # 应用缩放
        current_radius = int(self.radius * self.scale)
        
        # 1. 绘制阴影 (简单模拟)
        if not (self.is_pressed or self.is_locked):
            pygame.draw.circle(surface, (0, 0, 0, 50), (center_x, center_y + 5), current_radius)

        # 2. 绘制按钮主体
        pygame.draw.circle(surface, self.current_color, (center_x, center_y), current_radius)
        
        # 3. 绘制边框 (Rim)
        pygame.draw.circle(surface, COLOR_RIM, (center_x, center_y), current_radius, OUTLINE_WIDTH)
        
        # 4. 绘制卡通高光 (内部圆环)
        highlight_radius = int(current_radius * 0.8)
        pygame.draw.circle(surface, (255, 255, 255, 60), (center_x, center_y), highlight_radius, 2)

    def check_click(self, mouse_pos, offset_x, offset_y):
        # 简单的圆形碰撞检测 (锁定已禁用，仅用于检测点击)
        center_x = offset_x + self.x + self.radius
        center_y = offset_y + self.y + self.radius
        dx = mouse_pos[0] - center_x
        dy = mouse_pos[1] - center_y
        if dx*dx + dy*dy <= self.radius * self.radius:
            return True
        return False

# --- 初始化布局数据 ---
# 坐标直接沿用 HTML 版本的 panel 相对坐标

buttons_data = [
    # 左手 (偏移+35px)
    {'id': 'left',    'x': 60, 'y': 155, 'size': 'small', 'keys': [pygame.K_a]},
    {'id': 'down',    'x': 150, 'y': 155, 'size': 'small', 'keys': [pygame.K_s]},
    {'id': 'right',   'x': 230, 'y': 185, 'size': 'small', 'keys': [pygame.K_d]},
    {'id': 'l_up_top','x': 160, 'y': 80,  'size': 'small', 'keys': [pygame.K_w]},
    
    # 拇指区 (居中)
    {'id': 'thumb_r', 'x': 387, 'y': 285, 'size': 'small', 'keys': [pygame.K_n]},
    
    # 右手 (偏移-15px)
    {'id': 'thumb_l', 'x': 335, 'y': 20,  'size': 'small', 'keys': [pygame.K_y]},
    {'id': 'k3',      'x': 335, 'y': 100,  'size': 'small', 'keys': [pygame.K_u]},
    {'id': 'k4',      'x': 405, 'y': 80,  'size': 'small', 'keys': [pygame.K_i]},
    {'id': 'k6',      'x': 475, 'y': 80,  'size': 'small', 'keys': [pygame.K_o]},
    {'id': 'k5',      'x': 545, 'y': 100,  'size': 'small', 'keys': [pygame.K_p]},
    {'id': 'k1',      'x': 345, 'y': 170, 'size': 'small', 'keys': [pygame.K_j]},
    {'id': 'k2',      'x': 415, 'y': 150, 'size': 'small', 'keys': [pygame.K_k]},
    {'id': 'k7',      'x': 485, 'y': 150, 'size': 'small', 'keys': [pygame.K_l]},
    {'id': 'k8',      'x': 555, 'y': 170, 'size': 'small', 'keys': [pygame.K_SEMICOLON]},
]

buttons = []
for b in buttons_data:
    buttons.append(Button(b['id'], b['x'], b['y'], b['size'], b['keys']))

def draw_screw(surface, x, y):
    # 绘制装饰用螺丝
    pygame.draw.circle(surface, COLOR_SCREW, (x, y), 8)
    pygame.draw.circle(surface, COLOR_SCREW_SLOT, (x, y), 8, 1)
    # 十字槽
    rect1 = pygame.Rect(0, 0, 10, 2)
    rect2 = pygame.Rect(0, 0, 10, 2)
    rect1.center = (x, y)
    rect2.center = (x, y)
    
    # 旋转矩形需要创建新的surface (Pygame绘图略繁琐，这里简化画线)
    # 模拟45度交叉线
    start1 = (x - 3, y - 3)
    end1 = (x + 3, y + 3)
    start2 = (x + 3, y - 3)
    end2 = (x - 3, y + 3)
    pygame.draw.line(surface, COLOR_SCREW_SLOT, start1, end1, 2)
    pygame.draw.line(surface, COLOR_SCREW_SLOT, start2, end2, 2)

# --- 主循环 ---
running = True
clock = pygame.time.Clock()
use_chroma_key = True
dragging = False
drag_offset = (0, 0)

# 计算面板在窗口中的居中位置
panel_x = (WINDOW_WIDTH - PANEL_WIDTH) // 2
panel_y = (WINDOW_HEIGHT - PANEL_HEIGHT) // 2

def get_active_gamepad_ids():
    active = set()
    state = get_xinput_state()
    if state is not None:
        buttons = state.Gamepad.wButtons
        for bit, btn_id in XINPUT_BUTTON_MAP.items():
            if buttons & bit:
                active.add(btn_id)

        # 扳机映射
        if state.Gamepad.bLeftTrigger >= XINPUT_TRIGGER_THRESHOLD:
            mapped = XINPUT_TRIGGER_MAP.get('LT')
            if mapped:
                active.add(mapped)
        if state.Gamepad.bRightTrigger >= XINPUT_TRIGGER_THRESHOLD:
            mapped = XINPUT_TRIGGER_MAP.get('RT')
            if mapped:
                active.add(mapped)

        # 轴映射
        for axis_name, (neg_id, pos_id) in XINPUT_AXIS_MAP.items():
            val = 0
            if axis_name == 'LX':
                val = state.Gamepad.sThumbLX
            elif axis_name == 'LY':
                val = state.Gamepad.sThumbLY
            elif axis_name == 'RX':
                val = state.Gamepad.sThumbRX
            elif axis_name == 'RY':
                val = state.Gamepad.sThumbRY
            if val <= -XINPUT_AXIS_THRESHOLD:
                active.add(neg_id)
            elif val >= XINPUT_AXIS_THRESHOLD:
                active.add(pos_id)

        return active

    return active

def get_pressed_button_indices():
    state = get_xinput_state()
    if state is not None:
        buttons = state.Gamepad.wButtons
        labels = []
        for bit, name in XINPUT_BUTTON_LABELS.items():
            if buttons & bit:
                labels.append(name)
        if state.Gamepad.bLeftTrigger >= XINPUT_TRIGGER_THRESHOLD:
            labels.append(f"LT:{state.Gamepad.bLeftTrigger}")
        if state.Gamepad.bRightTrigger >= XINPUT_TRIGGER_THRESHOLD:
            labels.append(f"RT:{state.Gamepad.bRightTrigger}")
        return labels
    return []

def get_hat_state():
    state = get_xinput_state()
    if state is not None:
        hat_x = 0
        hat_y = 0
        if state.Gamepad.wButtons & 0x0004:
            hat_x = -1
        elif state.Gamepad.wButtons & 0x0008:
            hat_x = 1
        if state.Gamepad.wButtons & 0x0001:
            hat_y = 1
        elif state.Gamepad.wButtons & 0x0002:
            hat_y = -1
        return (hat_x, hat_y)
    return None

def get_active_axes():
    state = get_xinput_state()
    if state is not None:
        active = []
        active.append(("LX", state.Gamepad.sThumbLX))
        active.append(("LY", state.Gamepad.sThumbLY))
        active.append(("RX", state.Gamepad.sThumbRX))
        active.append(("RY", state.Gamepad.sThumbRY))
        active.append(("LT", state.Gamepad.bLeftTrigger))
        active.append(("RT", state.Gamepad.bRightTrigger))
        return active
    return []

def get_xinput_status():
    if not XINPUT_AVAILABLE:
        return "xinput: 不可用"
    state = get_xinput_state()
    if state is None:
        return "xinput: 未检测到设备"
    idx = xinput_active_index if xinput_active_index is not None else -1
    fixed = f" 固定={XINPUT_DEVICE_INDEX}" if XINPUT_DEVICE_INDEX is not None else ""
    if xinput_last_change_ts > 0:
        age = time.time() - xinput_last_change_ts
        return f"xinput: 已连接 idx={idx}{fixed} packet={state.dwPacketNumber} 改变{age:.1f}s前"
    return f"xinput: 已连接 idx={idx}{fixed} packet={state.dwPacketNumber}"

def get_xinput_debug():
    state = get_xinput_state()
    if state is None:
        return "xinput: 无数据"
    btn_hex = f"0x{state.Gamepad.wButtons:04X}"
    lt = state.Gamepad.bLeftTrigger
    rt = state.Gamepad.bRightTrigger
    lx = state.Gamepad.sThumbLX
    ly = state.Gamepad.sThumbLY
    rx = state.Gamepad.sThumbRX
    ry = state.Gamepad.sThumbRY
    return f"xinput原始: {btn_hex} LT:{lt} RT:{rt} LX:{lx} LY:{ly} RX:{rx} RY:{ry}"

def get_xinput_debug_all():
    if not XINPUT_AVAILABLE:
        return ["xinput: 不可用"]
    lines = []
    state = XINPUT_STATE()
    for idx in range(4):
        if _xinput.XInputGetState(idx, ctypes.byref(state)) == 0:
            btn_hex = f"0x{state.Gamepad.wButtons:04X}"
            lt = state.Gamepad.bLeftTrigger
            rt = state.Gamepad.bRightTrigger
            lx = state.Gamepad.sThumbLX
            ly = state.Gamepad.sThumbLY
            rx = state.Gamepad.sThumbRX
            ry = state.Gamepad.sThumbRY
            lines.append(f"xinput{idx}: {btn_hex} LT:{lt} RT:{rt} LX:{lx} LY:{ly} RX:{rx} RY:{ry}")
    if not lines:
        return ["xinput: 未检测到设备"]
    return lines

while running:
    # 1. 事件处理
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F1:
                use_chroma_key = not use_chroma_key
            if event.key == pygame.K_ESCAPE:
                running = False
        
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1: # 左键
                mouse_pos = pygame.mouse.get_pos()
                for btn in buttons:
                    btn.check_click(mouse_pos, panel_x, panel_y)
                # 开始拖动窗口
                hwnd = get_hwnd()
                if hwnd:
                    rect = wintypes.RECT()
                    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
                    drag_offset = (mouse_pos[0], mouse_pos[1])
                    dragging = True
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                dragging = False
        elif event.type == pygame.MOUSEMOTION:
            if dragging:
                mouse_pos = pygame.mouse.get_pos()
                hwnd = get_hwnd()
                if hwnd:
                    rect = wintypes.RECT()
                    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
                    new_x = rect.left + (mouse_pos[0] - drag_offset[0])
                    new_y = rect.top + (mouse_pos[1] - drag_offset[1])
                    move_window(new_x, new_y)

    # 2. 状态更新
    pressed_keys = pygame.key.get_pressed()
    active_ids = get_active_gamepad_ids()
    pressed_btn_indices = get_pressed_button_indices()
    hat_state = get_hat_state()
    active_axes = get_active_axes()
    for btn in buttons:
        btn.update(pressed_keys, active_ids)

    # 3. 绘制
    # 填充背景
    if use_chroma_key:
        screen.fill(COLOR_BG_CHROMA)
    else:
        screen.fill(COLOR_BG_DEFAULT)
        # 绘制背景网格 (仅在默认模式下)
        for i in range(0, WINDOW_WIDTH, 20):
            pygame.draw.line(screen, (35, 35, 35), (i, 0), (i, WINDOW_HEIGHT))
        for i in range(0, WINDOW_HEIGHT, 20):
            pygame.draw.line(screen, (35, 35, 35), (0, i), (WINDOW_WIDTH, i))

    # 绘制面板主体
    panel_rect = pygame.Rect(panel_x, panel_y, PANEL_WIDTH, PANEL_HEIGHT)
    
    # 阴影
    shadow_rect = panel_rect.copy()
    shadow_rect.y += 10
    pygame.draw.rect(screen, (0, 0, 0, 100), shadow_rect, border_radius=24)
    
    # 面板
    pygame.draw.rect(screen, COLOR_PANEL, panel_rect, border_radius=24)
    pygame.draw.rect(screen, COLOR_RIM, panel_rect, width=OUTLINE_WIDTH, border_radius=24)

    # 绘制螺丝
    draw_screw(screen, panel_x + 15, panel_y + 15)
    draw_screw(screen, panel_x + PANEL_WIDTH - 15, panel_y + 15)
    draw_screw(screen, panel_x + 15, panel_y + PANEL_HEIGHT - 15)
    draw_screw(screen, panel_x + PANEL_WIDTH - 15, panel_y + PANEL_HEIGHT - 15)

    # 绘制按钮
    for btn in buttons:
        btn.draw(screen, panel_x, panel_y)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()