"""Key names, macOS key codes, modifier flags and how shortcuts are shown.

Key codes are for physical key positions on an ANSI (US) keyboard, as used by
NSEvent.keyCode and the Carbon hotkey API.
"""

from context_shot.core.settings import MODIFIERS, Shortcut

KEY_CODES: dict[str, int] = {
    "A": 0, "S": 1, "D": 2, "F": 3, "H": 4, "G": 5, "Z": 6, "X": 7, "C": 8,
    "V": 9, "B": 11, "Q": 12, "W": 13, "E": 14, "R": 15, "Y": 16, "T": 17,
    "1": 18, "2": 19, "3": 20, "4": 21, "6": 22, "5": 23, "=": 24, "9": 25,
    "7": 26, "-": 27, "8": 28, "0": 29, "]": 30, "O": 31, "U": 32, "[": 33,
    "I": 34, "P": 35, "Return": 36, "L": 37, "J": 38, "'": 39, "K": 40,
    ";": 41, "\\": 42, ",": 43, "/": 44, "N": 45, "M": 46, ".": 47, "Tab": 48,
    "Space": 49, "`": 50, "Delete": 51, "Escape": 53,
    "F5": 96, "F6": 97, "F7": 98, "F3": 99, "F8": 100, "F9": 101, "F11": 103,
    "F13": 105, "F16": 106, "F14": 107, "F10": 109, "F12": 111, "F15": 113,
    "Home": 115, "PageUp": 116, "ForwardDelete": 117, "F4": 118, "End": 119,
    "F2": 120, "PageDown": 121, "F1": 122,
    "Left": 123, "Right": 124, "Down": 125, "Up": 126,
}  # fmt: skip

KEY_NAMES: dict[int, str] = {code: name for name, code in KEY_CODES.items()}

ESCAPE = KEY_CODES["Escape"]
RETURN = KEY_CODES["Return"]
ENTER = 76  # keypad Enter
DELETE = KEY_CODES["Delete"]
FORWARD_DELETE = KEY_CODES["ForwardDelete"]

# NSEvent modifier flags.
_EVENT_FLAGS = {
    "shift": 1 << 17,
    "control": 1 << 18,
    "option": 1 << 19,
    "command": 1 << 20,
}

# Carbon modifier masks, for RegisterEventHotKey.
_CARBON_FLAGS = {
    "command": 1 << 8,
    "shift": 1 << 9,
    "option": 1 << 11,
    "control": 1 << 12,
}

_SYMBOLS = {"control": "⌃", "option": "⌥", "shift": "⇧", "command": "⌘"}

_KEY_SYMBOLS = {
    "Return": "↩", "Tab": "⇥", "Space": "Space", "Delete": "⌫", "Escape": "⎋",
    "ForwardDelete": "⌦", "Home": "↖", "End": "↘", "PageUp": "⇞",
    "PageDown": "⇟", "Left": "←", "Right": "→", "Up": "↑", "Down": "↓",
}  # fmt: skip

# Characters NSMenuItem uses as key equivalents for special keys.
_MENU_KEYS = {
    "Return": "\r", "Tab": "\t", "Space": " ", "Delete": "\x08", "Escape": "\x1b",
    "Up": "", "Down": "", "Left": "", "Right": "",
    "ForwardDelete": "", "Home": "", "End": "",
    "PageUp": "", "PageDown": "",
}  # fmt: skip


def is_function_key(key: str) -> bool:
    return key.startswith("F") and key[1:].isdigit()


def event_flags(modifiers: frozenset[str]) -> int:
    flags = 0
    for m in modifiers:
        flags |= _EVENT_FLAGS[m]
    return flags


def carbon_flags(modifiers: frozenset[str]) -> int:
    flags = 0
    for m in modifiers:
        flags |= _CARBON_FLAGS[m]
    return flags


def modifiers_from_event_flags(flags: int) -> frozenset[str]:
    return frozenset(m for m, bit in _EVENT_FLAGS.items() if flags & bit)


def display(shortcut: Shortcut) -> str:
    """As macOS shows it, for example '⇧⌘4'."""
    mods = "".join(_SYMBOLS[m] for m in MODIFIERS if m in shortcut)
    return mods + _KEY_SYMBOLS.get(shortcut.key, shortcut.key)


def menu_key_equivalent(key: str) -> str:
    if key in _MENU_KEYS:
        return _MENU_KEYS[key]
    if is_function_key(key):
        return chr(0xF704 + int(key[1:]) - 1)
    return key.lower()


def is_valid_shortcut(shortcut: Shortcut) -> bool:
    """Needs Command, Control or Option, unless it is a function key, so it does
    not take over normal typing."""
    if shortcut.key not in KEY_CODES or shortcut.key == "Escape":
        return False
    if is_function_key(shortcut.key):
        return True
    return bool(shortcut.modifiers & {"command", "control", "option"})
