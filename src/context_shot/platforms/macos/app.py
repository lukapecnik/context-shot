"""The macOS app: menu bar item, global shortcut and the capture flow."""

import traceback
from datetime import datetime
from pathlib import Path
from typing import Any

import objc
from AppKit import (
    NSAlert,
    NSAlertFirstButtonReturn,
    NSApplication,
    NSApplicationActivationPolicyAccessory,
    NSImage,
    NSMenu,
    NSMenuItem,
)
from Foundation import NSObject
from PyObjCTools import AppHelper

from context_shot import __version__
from context_shot.core.annotations import Color, Shape
from context_shot.core.naming import capture_filename, unique_path
from context_shot.core.settings import Settings, SettingsStore, Shortcut
from context_shot.platforms.macos import export, keys, system, thumbnail
from context_shot.platforms.macos.capture import DisplayShot, capture_displays
from context_shot.platforms.macos.hotkey import HOTKEY_EXISTS, HotKey
from context_shot.platforms.macos.menubar import MenuBar
from context_shot.platforms.macos.overlay import CaptureResult, CaptureSession
from context_shot.platforms.macos.settings_window import SettingsWindow

SETTINGS_PATH = Path.home() / "Library/Application Support/Context Shot/settings.json"
DEFAULT_SAVE_DIR = Path.home() / "Desktop"


class ContextShotApp:
    def __init__(self) -> None:
        self.store = SettingsStore(SETTINGS_PATH, DEFAULT_SAVE_DIR)
        self.first_run = not self.store.exists()
        self.settings: Settings = self.store.load()
        self.hotkey_error: str | None = None
        self.session: CaptureSession | None = None
        self._capturing = False
        self._asked_for_access = False
        self.menubar: MenuBar | None = None
        self.settings_window: SettingsWindow | None = None
        self.hotkey = HotKey(self.capture)

    def start(self) -> None:
        _install_main_menu()
        self.menubar = MenuBar(self)
        self._register_hotkey()
        if self.first_run:
            self.store.save(self.settings)
            self.show_settings()

    # Settings

    def update_settings(self, **changes: Any) -> None:
        self.settings = self.settings.with_changes(**changes)
        self.store.save(self.settings)

    def set_shortcut(self, shortcut: Shortcut) -> None:
        self.update_settings(shortcut=shortcut)
        self._register_hotkey()
        if self.settings_window is not None:
            self.settings_window.refresh()

    def set_hotkey_suspended(self, suspended: bool) -> None:
        """Turned off while recording a new shortcut, so the old one can be typed."""
        if suspended:
            self.hotkey.unregister()
        else:
            self._register_hotkey()

    def _register_hotkey(self) -> None:
        s = self.settings.shortcut
        status = self.hotkey.register(
            keys.KEY_CODES[s.key], keys.carbon_flags(s.modifiers)
        )
        if status == 0:
            self.hotkey_error = None
        elif status == HOTKEY_EXISTS:
            self.hotkey_error = "Another app already uses this shortcut."
        else:
            self.hotkey_error = f"Could not register this shortcut (error {status})."
        if self.menubar is not None:
            self.menubar.set_shortcut(s)

    # Capture

    def capture(self) -> None:
        if self.session is not None or self._capturing:
            return
        if not system.has_screen_recording_access():
            if self._asked_for_access:
                self._explain_screen_recording()
            else:
                self._asked_for_access = True
                system.request_screen_recording_access()
            return
        self._capturing = True
        capture_displays(self._on_shots)

    def _on_shots(self, shots: list[DisplayShot], error: Any) -> None:
        self._capturing = False
        if not shots:
            if error is not None:
                self.show_error(
                    "Could not capture the screen", str(error.localizedDescription())
                )
            return
        self.session = CaptureSession(
            shots,
            self.settings.shape,
            self.settings.color,
            self._on_style_change,
            self._on_session_finished,
        )
        self.menubar.set_active(True)
        self.session.show()

    def _on_style_change(self, shape: Shape, color: Color) -> None:
        if (shape, color) != (self.settings.shape, self.settings.color):
            self.update_settings(shape=shape, color=color)

    def _on_session_finished(self, result: CaptureResult | None) -> None:
        self.session = None
        self.menubar.set_active(False)
        if result is not None:
            # Let the overlay disappear before encoding, which can take a moment.
            AppHelper.callAfter(self._save, result)

    def _save(self, result: CaptureResult) -> None:
        s = self.settings
        try:
            image = export.render(
                result.shot.image,
                result.shot.scale,
                result.selection,
                result.highlights,
            )
            s.save_dir.mkdir(parents=True, exist_ok=True)
            name = capture_filename(datetime.now(), s.file_format.extension)
            path = unique_path(s.save_dir, name)
            export.write(image, path, s.file_format, s.jpeg_quality, result.shot.scale)
        except Exception as e:
            traceback.print_exc()
            self.show_error("Could not save the capture", str(e))
            return
        thumbnail.show(result.shot.screen, image, path)

    def _explain_screen_recording(self) -> None:
        alert = NSAlert.alloc().init()
        alert.setMessageText_("Context Shot needs Screen Recording access")
        alert.setInformativeText_(
            "Turn on Context Shot in System Settings → Privacy & Security → "
            "Screen & System Audio Recording, then try again. You may need to "
            "quit and reopen Context Shot afterwards."
        )
        alert.addButtonWithTitle_("Open System Settings")
        alert.addButtonWithTitle_("Cancel")
        system.activate_app()
        if alert.runModal() == NSAlertFirstButtonReturn:
            system.open_url(system.SCREEN_RECORDING_SETTINGS)

    # Menu

    def show_settings(self) -> None:
        if self.settings_window is None:
            self.settings_window = SettingsWindow(self)
        self.settings_window.show()

    def show_about(self) -> None:
        system.activate_app()
        icon = NSImage.alloc().initWithContentsOfFile_(
            str(system.resources_dir() / "AppIcon.icns")
        )
        options = {
            "ApplicationName": "Context Shot",
            "ApplicationVersion": __version__,
            "Version": "",
        }
        if icon is not None:
            options["ApplicationIcon"] = icon
        NSApplication.sharedApplication().orderFrontStandardAboutPanelWithOptions_(
            options
        )

    def show_error(self, title: str, message: str) -> None:
        alert = NSAlert.alloc().init()
        alert.setMessageText_(title)
        alert.setInformativeText_(message)
        system.activate_app()
        alert.runModal()

    def quit(self) -> None:
        self.hotkey.unregister()
        NSApplication.sharedApplication().terminate_(None)


def _install_main_menu() -> None:
    """An invisible main menu, so ⌘C, ⌘V, ⌘A and ⌘W work in text fields and
    windows. Menu bar apps have no visible app menu."""
    main = NSMenu.alloc().init()
    app_item = NSMenuItem.alloc().init()
    main.addItem_(app_item)
    app_item.setSubmenu_(NSMenu.alloc().init())

    edit_item = NSMenuItem.alloc().init()
    main.addItem_(edit_item)
    edit = NSMenu.alloc().initWithTitle_("Edit")
    for title, action, key in (
        ("Undo", "undo:", "z"),
        ("Redo", "redo:", "Z"),
        ("Cut", "cut:", "x"),
        ("Copy", "copy:", "c"),
        ("Paste", "paste:", "v"),
        ("Select All", "selectAll:", "a"),
    ):
        edit.addItemWithTitle_action_keyEquivalent_(title, action, key)
    edit_item.setSubmenu_(edit)

    window_item = NSMenuItem.alloc().init()
    main.addItem_(window_item)
    window = NSMenu.alloc().initWithTitle_("Window")
    window.addItemWithTitle_action_keyEquivalent_("Close", "performClose:", "w")
    window_item.setSubmenu_(window)
    NSApplication.sharedApplication().setMainMenu_(main)


class _AppDelegate(NSObject):
    def initWithApp_(self, app):
        self = objc.super(_AppDelegate, self).init()
        if self is None:
            return None
        self.app = app
        return self

    def applicationDidFinishLaunching_(self, notification):
        self.app.start()


def run() -> None:
    ns_app = NSApplication.sharedApplication()
    ns_app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
    app = ContextShotApp()
    delegate = _AppDelegate.alloc().initWithApp_(app)
    ns_app.setDelegate_(delegate)
    AppHelper.runEventLoop(installInterrupt=True)
