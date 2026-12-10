"""macOS system integration: permissions, System Settings, login item."""

import sys
from pathlib import Path

from AppKit import NSApplication, NSWorkspace
from CoreFoundation import CFPreferencesAppSynchronize, CFPreferencesCopyAppValue
from Foundation import NSURL
from Quartz import CGPreflightScreenCaptureAccess, CGRequestScreenCaptureAccess

from context_shot.core.settings import Shortcut
from context_shot.platforms.macos import keys

SCREEN_RECORDING_SETTINGS = (
    "x-apple.systempreferences:com.apple.preference.security?Privacy_ScreenCapture"
)
KEYBOARD_SETTINGS = "x-apple.systempreferences:com.apple.Keyboard-Settings.extension"


def resources_dir() -> Path:
    return Path(__file__).parent / "resources"


def is_bundled() -> bool:
    """Running from the built Context Shot.app, not from source."""
    return bool(getattr(sys, "frozen", False))


def activate_app() -> None:
    """Bring the app to the front, for the overlay and the Settings window."""
    app = NSApplication.sharedApplication()
    if app.respondsToSelector_("activate"):
        app.activate()
    else:
        app.activateIgnoringOtherApps_(True)


def open_url(url: str) -> None:
    NSWorkspace.sharedWorkspace().openURL_(NSURL.URLWithString_(url))


def reveal_in_finder(path: Path) -> None:
    NSWorkspace.sharedWorkspace().activateFileViewerSelectingURLs_(
        [NSURL.fileURLWithPath_(str(path))]
    )


def has_screen_recording_access() -> bool:
    return bool(CGPreflightScreenCaptureAccess())


def request_screen_recording_access() -> bool:
    """Shows the system prompt the first time; later it only returns False."""
    return bool(CGRequestScreenCaptureAccess())


# macOS's own screenshot shortcuts (IDs in com.apple.symbolichotkeys) and their
# default key combination.
_SCREENSHOT_HOTKEYS = {
    28: Shortcut("3", frozenset({"shift", "command"})),
    29: Shortcut("3", frozenset({"control", "shift", "command"})),
    30: Shortcut("4", frozenset({"shift", "command"})),
    31: Shortcut("4", frozenset({"control", "shift", "command"})),
    184: Shortcut("5", frozenset({"shift", "command"})),
}


def native_screenshot_conflict(shortcut: Shortcut) -> bool:
    """Whether one of macOS's screenshot shortcuts is on and uses this combination.

    macOS handles its own shortcuts first, so Context Shot never sees the key.
    """
    domain = "com.apple.symbolichotkeys"
    CFPreferencesAppSynchronize(domain)
    hotkeys = CFPreferencesCopyAppValue("AppleSymbolicHotKeys", domain) or {}
    want = (keys.KEY_CODES.get(shortcut.key), keys.event_flags(shortcut.modifiers))
    for hotkey_id, default in _SCREENSHOT_HOTKEYS.items():
        entry = hotkeys.get(str(hotkey_id))
        if entry is None:
            enabled = True
            combo = (keys.KEY_CODES[default.key], keys.event_flags(default.modifiers))
        else:
            enabled = bool(entry.get("enabled", True))
            try:
                params = entry["value"]["parameters"]
                combo = (int(params[1]), int(params[2]))
            except KeyError, IndexError, TypeError, ValueError:
                combo = (
                    keys.KEY_CODES[default.key],
                    keys.event_flags(default.modifiers),
                )
        if enabled and combo == want:
            return True
    return False


def login_item_enabled() -> bool:
    from ServiceManagement import SMAppService, SMAppServiceStatusEnabled

    return SMAppService.mainAppService().status() == SMAppServiceStatusEnabled


def set_login_item(enabled: bool) -> str | None:
    """Turn launch at login on or off. Returns an error message, or None."""
    from ServiceManagement import SMAppService

    service = SMAppService.mainAppService()
    if enabled:
        ok, error = service.registerAndReturnError_(None)
    else:
        ok, error = service.unregisterAndReturnError_(None)
    if ok:
        return None
    return str(error.localizedDescription()) if error else "Unknown error"
