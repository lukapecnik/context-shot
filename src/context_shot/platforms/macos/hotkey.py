"""A global keyboard shortcut, using Carbon's RegisterEventHotKey through ctypes.

Unlike an event tap, a Carbon hotkey needs no Accessibility permission. It still
works in Cocoa apps: the hotkey event arrives on the main thread while the
NSApplication run loop is running.
"""

import ctypes
from collections.abc import Callable

_carbon = ctypes.CDLL("/System/Library/Frameworks/Carbon.framework/Carbon")


def _fourcc(code: str) -> int:
    return int.from_bytes(code.encode("ascii"), "big")


class _EventTypeSpec(ctypes.Structure):
    _fields_ = [("eventClass", ctypes.c_uint32), ("eventKind", ctypes.c_uint32)]


class _EventHotKeyID(ctypes.Structure):
    _fields_ = [("signature", ctypes.c_uint32), ("id", ctypes.c_uint32)]


_EventHandlerProc = ctypes.CFUNCTYPE(
    ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p
)

_carbon.GetApplicationEventTarget.restype = ctypes.c_void_p
_carbon.GetApplicationEventTarget.argtypes = []
_carbon.InstallEventHandler.restype = ctypes.c_int32
_carbon.InstallEventHandler.argtypes = [
    ctypes.c_void_p,
    _EventHandlerProc,
    ctypes.c_ulong,
    ctypes.POINTER(_EventTypeSpec),
    ctypes.c_void_p,
    ctypes.POINTER(ctypes.c_void_p),
]
_carbon.RegisterEventHotKey.restype = ctypes.c_int32
_carbon.RegisterEventHotKey.argtypes = [
    ctypes.c_uint32,
    ctypes.c_uint32,
    _EventHotKeyID,
    ctypes.c_void_p,
    ctypes.c_uint32,
    ctypes.POINTER(ctypes.c_void_p),
]
_carbon.UnregisterEventHotKey.restype = ctypes.c_int32
_carbon.UnregisterEventHotKey.argtypes = [ctypes.c_void_p]

_K_EVENT_CLASS_KEYBOARD = _fourcc("keyb")
_K_EVENT_HOT_KEY_PRESSED = 5
_SIGNATURE = _fourcc("CtxS")

# OSStatus returned when another app already registered the same combination.
HOTKEY_EXISTS = -9878


class HotKey:
    """One global shortcut that calls a function when pressed."""

    def __init__(self, on_press: Callable[[], None]) -> None:
        self._on_press = on_press
        self._ref: ctypes.c_void_p | None = None
        # Keep a reference so the C callback is not garbage collected.
        self._handler = _EventHandlerProc(self._handle)
        spec = _EventTypeSpec(_K_EVENT_CLASS_KEYBOARD, _K_EVENT_HOT_KEY_PRESSED)
        handler_ref = ctypes.c_void_p()
        status = _carbon.InstallEventHandler(
            _carbon.GetApplicationEventTarget(),
            self._handler,
            1,
            ctypes.byref(spec),
            None,
            ctypes.byref(handler_ref),
        )
        if status != 0:
            raise OSError(f"InstallEventHandler failed: {status}")

    def _handle(self, _call_ref, _event, _user_data) -> int:
        try:
            self._on_press()
        except Exception:
            import traceback

            traceback.print_exc()
        return 0

    def register(self, key_code: int, carbon_modifiers: int) -> int:
        """Replace the current shortcut. Returns the OSStatus, 0 on success."""
        self.unregister()
        ref = ctypes.c_void_p()
        status = _carbon.RegisterEventHotKey(
            key_code,
            carbon_modifiers,
            _EventHotKeyID(_SIGNATURE, 1),
            _carbon.GetApplicationEventTarget(),
            0,
            ctypes.byref(ref),
        )
        if status == 0:
            self._ref = ref
        return status

    def unregister(self) -> None:
        if self._ref is not None:
            _carbon.UnregisterEventHotKey(self._ref)
            self._ref = None
