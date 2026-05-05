import ctypes
import time
from ctypes import wintypes

# --- 窗口尺寸 ---
WINDOW_WIDTH = 650
WINDOW_HEIGHT = 400
PANEL_WIDTH = 650
PANEL_HEIGHT = 400

# --- 颜色常量 ---
COLOR_BG_DEFAULT = (26, 26, 26)
COLOR_BG_CHROMA = (0, 255, 0)
COLOR_PANEL = (45, 55, 72)
COLOR_BUTTON = (229, 62, 62)
COLOR_BUTTON_ACTIVE = (255, 255, 255)
COLOR_RIM = (116, 42, 42)
COLOR_SCREW = (156, 163, 175)
COLOR_SCREW_SLOT = (75, 85, 99)
COLOR_STICK_BASE_HOLE = (30, 35, 45)
COLOR_DUST_WASHER = (20, 20, 20)
COLOR_STICK_SHAFT = (180, 180, 180)

OUTLINE_WIDTH = 4

# --- XInput 管理 ---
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


if XINPUT_AVAILABLE:
    _xinput.XInputGetState.argtypes = [wintypes.DWORD, ctypes.POINTER(XINPUT_STATE)]
    _xinput.XInputGetState.restype = wintypes.DWORD


# XInput 按钮/扳机/轴映射
XINPUT_BUTTON_MAP = {
    0x0001: 'l_up_top', 0x0002: 'down', 0x0004: 'left', 0x0008: 'right',
    0x1000: 'k1', 0x2000: 'k2', 0x4000: 'k3', 0x8000: 'k4',
    0x0100: 'k5', 0x0200: 'k6', 0x0400: 'k7', 0x0800: 'k8',
    0x0040: 'thumb_l',
}
XINPUT_TRIGGER_MAP = {'LT': 'thumb_r', 'RT': 'k7'}
XINPUT_TRIGGER_THRESHOLD = 30
XINPUT_AXIS_MAP = {
    # 'LX': ('left', 'right'),
    # 'LY': ('l_up_top', 'down'),
}
XINPUT_AXIS_THRESHOLD = 16000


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
    if xinput_active_index is not None:
        if _xinput.XInputGetState(xinput_active_index, ctypes.byref(state)) == 0:
            if xinput_last_packet != state.dwPacketNumber:
                xinput_last_packet = state.dwPacketNumber
                xinput_last_change_ts = time.time()
            return state
        xinput_active_index = None

    fallback_state = None
    fallback_idx = None
    for idx in range(4):
        if _xinput.XInputGetState(idx, ctypes.byref(state)) == 0:
            if fallback_state is None:
                fallback_state = XINPUT_STATE()
                ctypes.memmove(ctypes.byref(fallback_state), ctypes.byref(state), ctypes.sizeof(state))
                fallback_idx = idx
            g = state.Gamepad
            if g.wButtons or g.bLeftTrigger > 5 or g.bRightTrigger > 5 or \
               abs(g.sThumbLX) > 8000 or abs(g.sThumbLY) > 8000 or \
               abs(g.sThumbRX) > 8000 or abs(g.sThumbRY) > 8000:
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


def get_active_gamepad_ids():
    active = set()
    state = get_xinput_state()
    if state is None:
        return active
    buttons = state.Gamepad.wButtons
    for bit, btn_id in XINPUT_BUTTON_MAP.items():
        if buttons & bit:
            active.add(btn_id)
    if state.Gamepad.bLeftTrigger >= XINPUT_TRIGGER_THRESHOLD:
        active.add(XINPUT_TRIGGER_MAP.get('LT', ''))
    if state.Gamepad.bRightTrigger >= XINPUT_TRIGGER_THRESHOLD:
        active.add(XINPUT_TRIGGER_MAP.get('RT', ''))
    for axis_name, (neg_id, pos_id) in XINPUT_AXIS_MAP.items():
        val = {
            'LX': state.Gamepad.sThumbLX, 'LY': state.Gamepad.sThumbLY,
            'RX': state.Gamepad.sThumbRX, 'RY': state.Gamepad.sThumbRY,
        }.get(axis_name, 0)
        if val <= -XINPUT_AXIS_THRESHOLD:
            active.add(neg_id)
        elif val >= XINPUT_AXIS_THRESHOLD:
            active.add(pos_id)
    return active


# --- 窗口工具 ---
def enable_true_transparency(hwnd, colorkey_rgb):
    try:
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


def get_hwnd(pygame_display_info):
    return pygame_display_info.get("window")


def move_window(hwnd, x, y):
    if not hwnd:
        return
    ctypes.windll.user32.SetWindowPos(hwnd, 0, int(x), int(y), 0, 0, 0x0001 | 0x0004)


def get_window_rect(hwnd):
    rect = wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return rect
