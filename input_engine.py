from __future__ import annotations

import ctypes
import os
from ctypes import wintypes
from typing import Callable, Optional

# Windows virtual-key and SendInput / RegisterHotKey constants.
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312

INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_SCANCODE = 0x0008

MAPVK_VK_TO_VSC = 0
MAPVK_VK_TO_VSC_EX = 4

VK_SHIFT = 0x10
VK_CONTROL = 0x11
VK_MENU = 0x12
VK_LSHIFT = 0xA0
VK_RSHIFT = 0xA1
VK_LCONTROL = 0xA2
VK_RCONTROL = 0xA3
VK_LMENU = 0xA4
VK_RMENU = 0xA5
VK_LWIN = 0x5B
VK_RWIN = 0x5C
VK_RETURN = 0x0D
VK_V = 0x56

EXTENDED_VKS = {
    0x21,  # PageUp
    0x22,  # PageDown
    0x23,  # End
    0x24,  # Home
    0x25,  # Left
    0x26,  # Up
    0x27,  # Right
    0x28,  # Down
    0x2C,  # PrintScreen
    0x2D,  # Insert
    0x2E,  # Delete
    0x5B,  # LWin
    0x5C,  # RWin
    0x5D,  # Apps
    0x6F,  # Numpad Divide
    0x90,  # NumLock
    0xA3,  # RControl
    0xA5,  # RAlt (AltGr)
}

INPUT_MODES = ("hybrid", "scancode", "vk")

KEY_ALIASES = {
    "enter": 0x0D, "return": 0x0D, "numenter": 0x0D,
    "esc": 0x1B, "escape": 0x1B,
    "space": 0x20, "spacebar": 0x20,
    "tab": 0x09, "backtab": 0x09, "backspace": 0x08,
    "delete": 0x2E, "del": 0x2E,
    "insert": 0x2D, "ins": 0x2D,
    "home": 0x24, "end": 0x23,
    "pageup": 0x21, "pgup": 0x21,
    "pagedown": 0x22, "pgdn": 0x22,
    "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "capslock": 0x14, "numlock": 0x90, "scrolllock": 0x91,
    "pause": 0x13, "printscreen": 0x2C, "print": 0x2C,
    "minus": 0xBD, "equals": 0xBB,
    "comma": 0xBC, "period": 0xBE,
    "slash": 0xBF, "backslash": 0xDC,
    "semicolon": 0xBA, "apostrophe": 0xDE,
    "leftbracket": 0xDB, "rightbracket": 0xDD,
    "grave": 0xC0,
    "numpad0": 0x60, "numpad1": 0x61, "numpad2": 0x62,
    "numpad3": 0x63, "numpad4": 0x64, "numpad5": 0x65,
    "numpad6": 0x66, "numpad7": 0x67, "numpad8": 0x68,
    "numpad9": 0x69, "multiply": 0x6A, "add": 0x6B,
    "subtract": 0x6D, "decimal": 0x6E, "divide": 0x6F,
}

PUNCTUATION_VK = {
    ";": 0xBA, "=": 0xBB, ",": 0xBC, "-": 0xBD,
    ".": 0xBE, "/": 0xBF, "`": 0xC0,
    "[": 0xDB, "\\": 0xDC, "]": 0xDD, "'": 0xDE,
    "!": 0x31, "@": 0x32, "#": 0x33, "$": 0x34, "%": 0x35,
    "^": 0x36, "&": 0x37, "*": 0x38, "(": 0x39, ")": 0x30,
    "_": 0xBD, "<": 0xBC, ">": 0xBE, "?": 0xBF, ":": 0xBA,
    '"': 0xDE, "{": 0xDB, "|": 0xDC, "}": 0xDD, "~": 0xC0,
}

VK_DISPLAY_NAMES = {
    0x08: "Backspace", 0x09: "Tab", 0x0D: "Enter", 0x13: "Pause",
    0x14: "CapsLock", 0x1B: "Esc", 0x20: "Space",
    0x21: "PageUp", 0x22: "PageDown", 0x23: "End", 0x24: "Home",
    0x25: "Left", 0x26: "Up", 0x27: "Right", 0x28: "Down",
    0x2C: "PrintScreen", 0x2D: "Insert", 0x2E: "Delete",
    0x60: "Numpad0", 0x61: "Numpad1", 0x62: "Numpad2", 0x63: "Numpad3",
    0x64: "Numpad4", 0x65: "Numpad5", 0x66: "Numpad6", 0x67: "Numpad7",
    0x68: "Numpad8", 0x69: "Numpad9",
    0x6A: "Multiply", 0x6B: "Add", 0x6D: "Subtract", 0x6E: "Decimal", 0x6F: "Divide",
    0x90: "NumLock", 0x91: "ScrollLock",
    0xBA: ";", 0xBB: "=", 0xBC: ",", 0xBD: "-",
    0xBE: ".", 0xBF: "/", 0xC0: "`",
    0xDB: "[", 0xDC: "\\", 0xDD: "]", 0xDE: "'",
}

# Explicit hardware scan-code fallback for keys where MapVirtualKey can return 0
# in certain layouts or virtualized sessions.
FALLBACK_SCANCODES = {
    VK_LCONTROL: 0x1D,
    VK_RCONTROL: 0x1D,
    VK_CONTROL: 0x1D,
    VK_LSHIFT: 0x2A,
    VK_RSHIFT: 0x36,
    VK_SHIFT: 0x2A,
    VK_LMENU: 0x38,
    VK_RMENU: 0x38,
    VK_MENU: 0x38,
    VK_RETURN: 0x1C,
    VK_V: 0x2F,
    VK_LWIN: 0x5B,
    VK_RWIN: 0x5C,
}

MODIFIER_VKS = (
    VK_LCONTROL, VK_RCONTROL,
    VK_LMENU, VK_RMENU,
    VK_LSHIFT, VK_RSHIFT,
    VK_LWIN, VK_RWIN,
)

# Exact Win32 SendInput structs (40 bytes on 64-bit Windows, 28 bytes on 32-bit).
ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32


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


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _anonymous_ = ("_u",)
    _fields_ = [
        ("type", wintypes.DWORD),
        ("_u", _INPUT_UNION),
    ]


_USER32 = None


def _get_user32():
    global _USER32
    if os.name != "nt":
        return None
    if _USER32 is None:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
        user32.SendInput.restype = wintypes.UINT
        user32.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]
        user32.MapVirtualKeyW.restype = wintypes.UINT
        user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
        user32.GetAsyncKeyState.restype = wintypes.SHORT
        user32.RegisterHotKey.argtypes = [wintypes.HWND, wintypes.INT, wintypes.UINT, wintypes.UINT]
        user32.RegisterHotKey.restype = wintypes.BOOL
        user32.UnregisterHotKey.argtypes = [wintypes.HWND, wintypes.INT]
        user32.UnregisterHotKey.restype = wintypes.BOOL
        _USER32 = user32
    return _USER32


def vk_to_display_name(vk: int) -> Optional[str]:
    """Convert a Windows virtual-key code into a layout-independent key name."""
    if vk in VK_DISPLAY_NAMES:
        return VK_DISPLAY_NAMES[vk]
    if 0x41 <= vk <= 0x5A:  # A-Z
        return chr(vk)
    if 0x30 <= vk <= 0x39:  # 0-9
        return chr(vk)
    if 0x70 <= vk <= 0x87:  # F1-F24
        return f"F{vk - 0x70 + 1}"
    return None


def parse_hotkey(shortcut: str) -> Optional[tuple[int, int]]:
    """Convert a display shortcut such as Shift+Enter or Ctrl+Alt+Q to (mods, vk)."""
    if not isinstance(shortcut, str) or not shortcut.strip():
        return None
    parts = [part.strip() for part in shortcut.split("+") if part.strip()]
    if not parts:
        return None
    modifiers = 0
    for part in parts[:-1]:
        p = part.lower().replace(" ", "")
        if p in ("ctrl", "control"):
            modifiers |= MOD_CONTROL
        elif p == "alt":
            modifiers |= MOD_ALT
        elif p == "shift":
            modifiers |= MOD_SHIFT
        elif p in ("win", "windows", "meta", "super"):
            modifiers |= MOD_WIN
        else:
            return None
    key = parts[-1].strip()
    low = key.lower().replace(" ", "")
    if low in KEY_ALIASES:
        vk = KEY_ALIASES[low]
    elif len(key) == 1 and key.isalpha() and key.isascii():
        vk = ord(key.upper())
    elif len(key) == 1 and key.isdigit():
        vk = ord(key)
    elif key.upper().startswith("F") and key[1:].isdigit():
        number = int(key[1:])
        if not 1 <= number <= 24:
            return None
        vk = 0x70 + number - 1
    elif key in PUNCTUATION_VK:
        vk = PUNCTUATION_VK[key]
    else:
        return None
    return modifiers, vk


def shortcut_parts(shortcut: str) -> list[str]:
    """Split a shortcut string into clean display tokens for keycap badges."""
    if not isinstance(shortcut, str) or not shortcut.strip():
        return []
    return [part.strip() for part in shortcut.split("+") if part.strip()]


def shortcut_signature(shortcut: str) -> Optional[tuple[int, int]]:
    return parse_hotkey(shortcut)


def _vk_scan_and_extended(vk: int) -> tuple[int, bool]:
    user32 = _get_user32()
    extended = vk in EXTENDED_VKS
    scan_code = 0
    if user32 is not None:
        sc_ex = int(user32.MapVirtualKeyW(vk, MAPVK_VK_TO_VSC_EX))
        if sc_ex:
            if sc_ex & 0xFF00:
                extended = True
            scan_code = sc_ex & 0xFF
        if not scan_code:
            scan_code = int(user32.MapVirtualKeyW(vk, MAPVK_VK_TO_VSC)) & 0xFF
    if not scan_code:
        scan_code = FALLBACK_SCANCODES.get(vk, 0)
    return scan_code, extended


def build_key_input(vk: int, key_up: bool = False, mode: str = "hybrid") -> INPUT:
    """Build a Win32 INPUT struct for a keyboard event."""
    if mode not in INPUT_MODES:
        mode = "hybrid"
    scan_code, extended = _vk_scan_and_extended(vk)
    flags = 0
    if key_up:
        flags |= KEYEVENTF_KEYUP
    if extended:
        flags |= KEYEVENTF_EXTENDEDKEY

    if mode == "scancode" and scan_code:
        # Pure scan-code path for DirectInput / raw-input games.
        w_vk = 0
        w_scan = scan_code
        flags |= KEYEVENTF_SCANCODE
    elif mode == "vk":
        # Pure virtual-key path for standard desktop apps.
        w_vk = vk
        w_scan = 0
    else:
        # Hybrid (recommended for Valorant, UE4/5, CS2, Unity, desktop apps):
        # sends BOTH wVk and hardware wScan without dropping VK state.
        w_vk = vk
        w_scan = scan_code

    inp = INPUT()
    inp.type = INPUT_KEYBOARD
    inp.ki = KEYBDINPUT(wVk=w_vk, wScan=w_scan, dwFlags=flags, time=0, dwExtraInfo=0)
    return inp


def send_key_event(vk: int, key_up: bool = False, mode: str = "hybrid") -> bool:
    """Send a single key press/release via Win32 SendInput."""
    user32 = _get_user32()
    if user32 is None:
        return False
    inp = build_key_input(vk, key_up=key_up, mode=mode)
    sent = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    return sent == 1


def held_modifiers() -> list[int]:
    """Return modifier VK codes currently reported as physically held down."""
    user32 = _get_user32()
    if user32 is None:
        return []
    held = []
    for vk in MODIFIER_VKS:
        state = user32.GetAsyncKeyState(vk)
        if state & 0x8000:
            held.append(vk)
    return held


def release_modifiers(vks: Optional[list[int]] = None, mode: str = "hybrid") -> None:
    """Release held modifier keys so stale hotkey modifiers do not leak into chat."""
    targets = vks if vks is not None else held_modifiers()
    for vk in targets:
        send_key_event(vk, key_up=True, mode=mode)


def modifier_vks_for_flags(modifiers: int) -> list[int]:
    keys = []
    if modifiers & MOD_CONTROL:
        keys.append(VK_LCONTROL)
    if modifiers & MOD_ALT:
        keys.append(VK_LMENU)
    if modifiers & MOD_SHIFT:
        keys.append(VK_LSHIFT)
    if modifiers & MOD_WIN:
        keys.append(VK_LWIN)
    return keys


def build_chord_steps(
    shortcut: str,
    mode: str = "hybrid",
    mod_settle_ms: int = 45,
    key_hold_ms: int = 28,
    mod_release_ms: int = 28,
) -> Optional[list[tuple[int, Callable[[], bool]]]]:
    """Build a non-blocking sequence of (delay_after_ms, action) steps for a hotkey."""
    parsed = parse_hotkey(shortcut)
    if not parsed:
        return None
    modifiers, vk = parsed
    mod_vks = modifier_vks_for_flags(modifiers)
    steps: list[tuple[int, Callable[[], bool]]] = []

    if mod_vks:
        for i, mvk in enumerate(mod_vks):
            delay = mod_settle_ms if i == len(mod_vks) - 1 else 6
            steps.append((delay, lambda k=mvk, m=mode: send_key_event(k, False, m)))
        steps.append((key_hold_ms, lambda k=vk, m=mode: send_key_event(k, False, m)))
        steps.append((mod_release_ms, lambda k=vk, m=mode: send_key_event(k, True, m)))
        for i, mvk in enumerate(reversed(mod_vks)):
            delay = 0 if i == len(mod_vks) - 1 else 6
            steps.append((delay, lambda k=mvk, m=mode: send_key_event(k, True, m)))
    else:
        steps.append((key_hold_ms, lambda k=vk, m=mode: send_key_event(k, False, m)))
        steps.append((0, lambda k=vk, m=mode: send_key_event(k, True, m)))
    return steps


def build_paste_steps(mode: str = "hybrid") -> list[tuple[int, Callable[[], bool]]]:
    """Build a reliable, timing-spaced Ctrl+V sequence (works on EN & RU layouts)."""
    return [
        (30, lambda m=mode: send_key_event(VK_LCONTROL, False, m)),
        (24, lambda m=mode: send_key_event(VK_V, False, m)),
        (24, lambda m=mode: send_key_event(VK_V, True, m)),
        (0, lambda m=mode: send_key_event(VK_LCONTROL, True, m)),
    ]


def send_unicode_char(ch: str) -> bool:
    """Send a single Unicode character via SendInput KEYEVENTF_UNICODE (works in any layout)."""
    user32 = _get_user32()
    if user32 is None or not ch:
        return False
    code = ord(ch)
    if code == 0x0A:  # newline -> Shift+Enter or Enter handled by caller; skip raw LF
        return True
    down = INPUT()
    down.type = INPUT_KEYBOARD
    down.ki = KEYBDINPUT(wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE, time=0, dwExtraInfo=0)
    up = INPUT()
    up.type = INPUT_KEYBOARD
    up.ki = KEYBDINPUT(wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, time=0, dwExtraInfo=0)
    arr = (INPUT * 2)(down, up)
    return user32.SendInput(2, arr, ctypes.sizeof(INPUT)) == 2


def build_typewriter_steps(text: str, char_delay_ms: int = 8) -> list[tuple[int, Callable[[], bool]]]:
    """Build non-blocking character-by-character Unicode SendInput steps."""
    steps: list[tuple[int, Callable[[], bool]]] = []
    delay = max(0, min(40, int(char_delay_ms)))
    for i, ch in enumerate(text):
        d = delay if i < len(text) - 1 else 0
        steps.append((d, lambda c=ch: send_unicode_char(c)))
    return steps


def expand_phrase_variables(
    text: str,
    clipboard_text: str = "",
    counter_value: int = 1,
) -> tuple[str, bool]:
    """Expand {time}, {date}, {clip}, {rand:a|b|c}, and {n} placeholders.

    Returns (expanded_text, used_counter).
    """
    import datetime
    import random
    import re

    now = datetime.datetime.now()
    used_counter = False

    def _replace_rand(match: re.Match) -> str:
        opts = [o.strip() for o in match.group(1).split("|") if o.strip()]
        return random.choice(opts) if opts else ""

    out = re.sub(r"\{rand:([^}]+)\}", _replace_rand, text, flags=re.IGNORECASE)
    out = re.sub(r"\{time\}", now.strftime("%H:%M"), out, flags=re.IGNORECASE)
    out = re.sub(r"\{date\}", now.strftime("%d.%m.%Y"), out, flags=re.IGNORECASE)
    out = re.sub(r"\{clip(?:board)?\}", clipboard_text, out, flags=re.IGNORECASE)
    if re.search(r"\{(?:n|count)\}", out, flags=re.IGNORECASE):
        used_counter = True
        out = re.sub(r"\{(?:n|count)\}", str(counter_value), out, flags=re.IGNORECASE)
    return out, used_counter


def is_process_elevated() -> bool:
    """Return True if the current Windows process is running as Administrator."""
    if os.name != "nt":
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False
