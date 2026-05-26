import ctypes
import os
import time
from ctypes import wintypes

# Focus the window/control under the mouse cursor, then send Ctrl+V.
# Intended to be launched by AutoHotkey with pythonw.exe.

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

LOG_FILE = r"C:\Users\paul\Documents\.projects\autohotkey\logs\paste_at_cursor.log"

GA_ROOT = 2
SW_RESTORE = 9
VK_CONTROL = 0x11
VK_V = 0x56
VK_MENU = 0x12
INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004

ULONG_PTR = wintypes.WPARAM


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("union", INPUT_UNION)]


user32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
user32.GetCursorPos.restype = wintypes.BOOL
user32.WindowFromPoint.argtypes = [POINT]
user32.WindowFromPoint.restype = wintypes.HWND
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetAncestor.restype = wintypes.HWND
user32.GetForegroundWindow.argtypes = []
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
user32.AttachThreadInput.restype = wintypes.BOOL
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.SetForegroundWindow.restype = wintypes.BOOL
user32.BringWindowToTop.argtypes = [wintypes.HWND]
user32.BringWindowToTop.restype = wintypes.BOOL
user32.SetFocus.argtypes = [wintypes.HWND]
user32.SetFocus.restype = wintypes.HWND
user32.SetActiveWindow.argtypes = [wintypes.HWND]
user32.SetActiveWindow.restype = wintypes.HWND
user32.IsIconic.argtypes = [wintypes.HWND]
user32.IsIconic.restype = wintypes.BOOL
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.ShowWindow.restype = wintypes.BOOL
user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wintypes.UINT
kernel32.GetCurrentThreadId.argtypes = []
kernel32.GetCurrentThreadId.restype = wintypes.DWORD


def log(message: str) -> None:
    try:
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {message}\n")
    except Exception:
        pass


def make_key(vk: int, flags: int = 0) -> INPUT:
    item = INPUT()
    item.type = INPUT_KEYBOARD
    item.union.ki = KEYBDINPUT(vk, 0, flags, 0, 0)
    return item


def make_mouse(flags: int) -> INPUT:
    item = INPUT()
    item.type = INPUT_MOUSE
    item.union.mi = MOUSEINPUT(0, 0, 0, flags, 0, 0)
    return item


def send_inputs(items: list[INPUT]) -> bool:
    arr = (INPUT * len(items))(*items)
    sent = user32.SendInput(len(items), arr, ctypes.sizeof(INPUT))
    if sent != len(items):
        log(f"SendInput sent {sent}/{len(items)}, error={ctypes.get_last_error()}")
        return False
    return True


def tap_alt_to_unlock_foreground() -> None:
    # Windows often allows SetForegroundWindow after a real/user-like Alt key event.
    send_inputs([make_key(VK_MENU), make_key(VK_MENU, KEYEVENTF_KEYUP)])


def focus_window_under_cursor() -> tuple[int, int, int]:
    pt = POINT()
    if not user32.GetCursorPos(ctypes.byref(pt)):
        log(f"GetCursorPos failed, error={ctypes.get_last_error()}")
        return (0, 0, 0)

    child_hwnd = user32.WindowFromPoint(pt)
    root_hwnd = user32.GetAncestor(child_hwnd, GA_ROOT) if child_hwnd else 0
    target_hwnd = root_hwnd or child_hwnd

    if not target_hwnd:
        log(f"No window found at cursor ({pt.x}, {pt.y})")
        return (0, pt.x, pt.y)

    try:
        if user32.IsIconic(target_hwnd):
            user32.ShowWindow(target_hwnd, SW_RESTORE)
    except Exception:
        pass

    current_thread = kernel32.GetCurrentThreadId()
    foreground = user32.GetForegroundWindow()
    fg_thread = user32.GetWindowThreadProcessId(foreground, None) if foreground else 0
    target_thread = user32.GetWindowThreadProcessId(target_hwnd, None)

    attached_fg = False
    attached_target = False
    try:
        if fg_thread and fg_thread != current_thread:
            attached_fg = bool(user32.AttachThreadInput(current_thread, fg_thread, True))
        if target_thread and target_thread != current_thread:
            attached_target = bool(user32.AttachThreadInput(current_thread, target_thread, True))

        tap_alt_to_unlock_foreground()
        user32.BringWindowToTop(target_hwnd)
        user32.SetActiveWindow(target_hwnd)
        ok = user32.SetForegroundWindow(target_hwnd)
        user32.SetFocus(child_hwnd or target_hwnd)
        log(f"Focus attempt hwnd={target_hwnd}, child={child_hwnd}, ok={bool(ok)}, pos=({pt.x},{pt.y})")
    finally:
        if attached_target:
            user32.AttachThreadInput(current_thread, target_thread, False)
        if attached_fg:
            user32.AttachThreadInput(current_thread, fg_thread, False)

    return (target_hwnd, pt.x, pt.y)


def click_at_current_cursor() -> None:
    # Gives the exact control/text field under the cursor keyboard focus.
    send_inputs([
        make_mouse(MOUSEEVENTF_LEFTDOWN),
        make_mouse(MOUSEEVENTF_LEFTUP),
    ])


def send_ctrl_v() -> None:
    send_inputs([
        make_key(VK_CONTROL),
        make_key(VK_V),
        make_key(VK_V, KEYEVENTF_KEYUP),
        make_key(VK_CONTROL, KEYEVENTF_KEYUP),
    ])


def main() -> int:
    # Make cursor/window coordinates match high-DPI displays.
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

    focus_window_under_cursor()
    time.sleep(0.05)
    click_at_current_cursor()
    time.sleep(0.05)
    send_ctrl_v()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
