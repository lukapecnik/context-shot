"""The Settings window."""

from pathlib import Path
from typing import Any

import objc
from AppKit import (
    NSBackingStoreBuffered,
    NSBeep,
    NSButton,
    NSColor,
    NSControlStateValueOff,
    NSControlStateValueOn,
    NSFont,
    NSGridCell,
    NSGridCellPlacementTrailing,
    NSGridRowAlignmentFirstBaseline,
    NSGridView,
    NSModalResponseOK,
    NSOpenPanel,
    NSPopUpButton,
    NSSlider,
    NSStackView,
    NSTextField,
    NSUserInterfaceLayoutOrientationHorizontal,
    NSUserInterfaceLayoutOrientationVertical,
    NSView,
    NSWindow,
    NSWindowStyleMaskClosable,
    NSWindowStyleMaskTitled,
)
from Foundation import NSURL, NSObject

from context_shot.core.settings import FileFormat, Settings, Shortcut
from context_shot.platforms.macos import keys, system
from context_shot.platforms.macos.toolbar import TOOLS, tool_icon

FORMATS = [FileFormat.PNG, FileFormat.JPEG]
CONTENT_WIDTH = 300.0


def _abbreviate(path: Path) -> str:
    home = Path.home()
    try:
        return "~/" + str(path.relative_to(home))
    except ValueError:
        return str(path)


def _note(text: str = "") -> Any:
    label = NSTextField.wrappingLabelWithString_(text)
    label.setFont_(NSFont.systemFontOfSize_(NSFont.smallSystemFontSize()))
    label.setTextColor_(NSColor.secondaryLabelColor())
    label.setPreferredMaxLayoutWidth_(CONTENT_WIDTH)
    return label


def _row(*views: Any) -> Any:
    stack = NSStackView.stackViewWithViews_(list(views))
    stack.setOrientation_(NSUserInterfaceLayoutOrientationHorizontal)
    stack.setSpacing_(8)
    return stack


class ShortcutRecorder(NSButton):
    """A button that records the next key combination after it is clicked."""

    @objc.python_method
    def setup(self, on_record, on_recording) -> None:
        self.on_record = on_record
        self.on_recording = on_recording
        self.recording = False
        self.shortcut = None

    @objc.python_method
    def show(self, shortcut: Shortcut) -> None:
        self.shortcut = shortcut
        self.setTitle_(keys.display(shortcut))

    @objc.python_method
    def start(self) -> None:
        self.recording = True
        self.setTitle_("Type shortcut…")
        self.window().makeFirstResponder_(self)
        self.on_recording(True)

    @objc.python_method
    def stop(self) -> None:
        if not self.recording:
            return
        self.recording = False
        self.show(self.shortcut)
        self.on_recording(False)

    @objc.python_method
    def record(self, event) -> None:
        key = keys.KEY_NAMES.get(event.keyCode())
        mods = keys.modifiers_from_event_flags(event.modifierFlags())
        if key == "Escape" and not mods:
            self.stop()
            return
        if key is None:
            NSBeep()
            return
        shortcut = Shortcut(key, mods)
        if not keys.is_valid_shortcut(shortcut):
            self.setTitle_("Add ⌘, ⌃ or ⌥")
            return
        self.shortcut = shortcut
        self.stop()
        self.on_record(shortcut)

    def acceptsFirstResponder(self):
        return True

    def performKeyEquivalent_(self, event):
        if self.recording:
            self.record(event)
            return True
        return objc.super(ShortcutRecorder, self).performKeyEquivalent_(event)

    def keyDown_(self, event):
        if self.recording:
            self.record(event)
        else:
            objc.super(ShortcutRecorder, self).keyDown_(event)

    def resignFirstResponder(self):
        self.stop()
        return objc.super(ShortcutRecorder, self).resignFirstResponder()


class _SettingsTarget(NSObject):
    def initWithOwner_(self, owner):
        self = objc.super(_SettingsTarget, self).init()
        if self is None:
            return None
        self.owner = owner
        return self

    def chooseFolder_(self, sender):
        self.owner.choose_folder()

    def formatChanged_(self, sender):
        self.owner.format_changed()

    def toolChanged_(self, sender):
        self.owner.tool_changed()

    def qualityChanged_(self, sender):
        self.owner.quality_changed()

    def recordShortcut_(self, sender):
        self.owner.recorder.start()

    def openKeyboardSettings_(self, sender):
        system.open_url(system.KEYBOARD_SETTINGS)

    def loginChanged_(self, sender):
        self.owner.login_changed()

    def windowDidBecomeKey_(self, notification):
        self.owner.refresh()

    def windowWillClose_(self, notification):
        self.owner.recorder.stop()


class SettingsWindow:
    """Changes are applied and saved immediately; there is no OK button."""

    def __init__(self, app: Any) -> None:
        self.app = app
        self._target = _SettingsTarget.alloc().initWithOwner_(self)

        self.folder_label = NSTextField.labelWithString_("")
        self.folder_label.setLineBreakMode_(4)  # truncate middle
        choose = NSButton.buttonWithTitle_target_action_(
            "Choose…", self._target, "chooseFolder:"
        )

        self.format_popup = NSPopUpButton.alloc().initWithFrame_pullsDown_(
            ((0, 0), (100, 25)), False
        )
        self.format_popup.addItemsWithTitles_(["PNG", "JPEG"])
        self.format_popup.setTarget_(self._target)
        self.format_popup.setAction_("formatChanged:")

        self.tool_popup = NSPopUpButton.alloc().initWithFrame_pullsDown_(
            ((0, 0), (220, 25)), False
        )
        for tool in TOOLS:
            self.tool_popup.addItemWithTitle_(tool.label)
            self.tool_popup.lastItem().setImage_(tool_icon(tool, 14))
        self.tool_popup.setTarget_(self._target)
        self.tool_popup.setAction_("toolChanged:")

        self.quality_slider = NSSlider.sliderWithValue_minValue_maxValue_target_action_(
            85, 10, 100, self._target, "qualityChanged:"
        )
        self.quality_slider.setContinuous_(True)
        self.quality_slider.widthAnchor().constraintEqualToConstant_(200).setActive_(
            True
        )
        self.quality_label = NSTextField.labelWithString_("85%")
        self.quality_label.setFont_(
            NSFont.monospacedDigitSystemFontOfSize_weight_(13, 0)
        )

        self.recorder = ShortcutRecorder.buttonWithTitle_target_action_(
            "", self._target, "recordShortcut:"
        )
        self.recorder.setup(self.app.set_shortcut, self.app.set_hotkey_suspended)
        self.recorder.widthAnchor().constraintGreaterThanOrEqualToConstant_(
            120
        ).setActive_(True)

        self.conflict_note = _note(
            "macOS uses this shortcut for its own screenshots, so Context Shot "
            "never receives it. Turn off the screenshot shortcuts in Keyboard "
            "Shortcuts → Screenshots, or record a different shortcut."
        )
        open_keyboard = NSButton.buttonWithTitle_target_action_(
            "Open Keyboard Shortcuts…", self._target, "openKeyboardSettings:"
        )
        self.conflict_box = NSStackView.stackViewWithViews_(
            [self.conflict_note, open_keyboard]
        )
        self.conflict_box.setOrientation_(NSUserInterfaceLayoutOrientationVertical)
        self.conflict_box.setAlignment_(1)  # leading
        self.conflict_box.setSpacing_(6)
        self.hotkey_error = _note()
        self.hotkey_error.setTextColor_(NSColor.systemRedColor())

        self.login_checkbox = NSButton.checkboxWithTitle_target_action_(
            "Launch at login", self._target, "loginChanged:"
        )
        self.login_note = _note()

        empty = NSGridCell.emptyContentView
        grid = NSGridView.gridViewWithViews_(
            [
                [
                    NSTextField.labelWithString_("Save to:"),
                    _row(self.folder_label, choose),
                ],
                [NSTextField.labelWithString_("Format:"), self.format_popup],
                [
                    NSTextField.labelWithString_("JPEG quality:"),
                    _row(self.quality_slider, self.quality_label),
                ],
                [NSTextField.labelWithString_("Default tool:"), self.tool_popup],
                [NSTextField.labelWithString_("Capture shortcut:"), self.recorder],
                [empty(), self.conflict_box],
                [empty(), self.hotkey_error],
                [empty(), self.login_checkbox],
                [empty(), self.login_note],
            ]
        )
        grid.setRowSpacing_(10)
        grid.setColumnSpacing_(8)
        grid.columnAtIndex_(0).setXPlacement_(NSGridCellPlacementTrailing)
        grid.setRowAlignment_(NSGridRowAlignmentFirstBaseline)
        grid.rowAtIndex_(7).setTopPadding_(8)
        self.grid = grid
        grid.setTranslatesAutoresizingMaskIntoConstraints_(False)

        content = NSView.alloc().initWithFrame_(((0, 0), (480, 300)))
        content.addSubview_(grid)
        for a, b, c in (
            (grid.leadingAnchor(), content.leadingAnchor(), 24),
            (grid.topAnchor(), content.topAnchor(), 20),
        ):
            a.constraintEqualToAnchor_constant_(b, c).setActive_(True)
        content.trailingAnchor().constraintEqualToAnchor_constant_(
            grid.trailingAnchor(), 24
        ).setActive_(True)
        content.bottomAnchor().constraintEqualToAnchor_constant_(
            grid.bottomAnchor(), 20
        ).setActive_(True)

        self.window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            ((0, 0), (480, 300)),
            NSWindowStyleMaskTitled | NSWindowStyleMaskClosable,
            NSBackingStoreBuffered,
            False,
        )
        self.window.setTitle_("Context Shot Settings")
        self.window.setReleasedWhenClosed_(False)
        self.window.setContentView_(content)
        self.window.setDelegate_(self._target)

    # Showing

    def show(self) -> None:
        self.refresh()
        system.activate_app()
        if not self.window.isVisible():
            self.window.center()
        self.window.makeKeyAndOrderFront_(None)

    def refresh(self) -> None:
        """Update every control from the current settings and system state."""
        s: Settings = self.app.settings
        self.folder_label.setStringValue_(_abbreviate(s.save_dir))
        self.folder_label.setToolTip_(str(s.save_dir))
        self.format_popup.selectItemAtIndex_(FORMATS.index(s.file_format))
        self.tool_popup.selectItemAtIndex_(TOOLS.index(s.default_tool))
        self.quality_slider.setIntValue_(s.jpeg_quality)
        self.quality_label.setStringValue_(f"{s.jpeg_quality}%")
        jpeg = s.file_format is FileFormat.JPEG
        self.quality_slider.setEnabled_(jpeg)
        self.quality_label.setTextColor_(
            NSColor.labelColor() if jpeg else NSColor.disabledControlTextColor()
        )
        if not self.recorder.recording:
            self.recorder.show(s.shortcut)

        self.grid.rowAtIndex_(5).setHidden_(
            not system.native_screenshot_conflict(s.shortcut)
        )
        error = self.app.hotkey_error
        self.hotkey_error.setStringValue_(error or "")
        self.grid.rowAtIndex_(6).setHidden_(not error)

        if system.is_bundled():
            self.login_checkbox.setEnabled_(True)
            self.login_checkbox.setState_(
                NSControlStateValueOn
                if system.login_item_enabled()
                else NSControlStateValueOff
            )
            self.grid.rowAtIndex_(8).setHidden_(True)
        else:
            self.login_checkbox.setEnabled_(False)
            self.login_note.setStringValue_(
                "Available in the installed app, not when running from source."
            )
            self.grid.rowAtIndex_(8).setHidden_(False)

    # Actions

    def choose_folder(self) -> None:
        panel = NSOpenPanel.openPanel()
        panel.setCanChooseDirectories_(True)
        panel.setCanChooseFiles_(False)
        panel.setCanCreateDirectories_(True)
        panel.setAllowsMultipleSelection_(False)
        panel.setPrompt_("Choose")
        panel.setDirectoryURL_(NSURL.fileURLWithPath_(str(self.app.settings.save_dir)))

        def done(response):
            if response == NSModalResponseOK and panel.URL() is not None:
                self.app.update_settings(save_dir=Path(panel.URL().path()))
                self.refresh()

        panel.beginSheetModalForWindow_completionHandler_(self.window, done)

    def format_changed(self) -> None:
        fmt = FORMATS[self.format_popup.indexOfSelectedItem()]
        self.app.update_settings(file_format=fmt)
        self.refresh()

    def tool_changed(self) -> None:
        tool = TOOLS[self.tool_popup.indexOfSelectedItem()]
        self.app.update_settings(default_tool=tool)

    def quality_changed(self) -> None:
        quality = int(round(self.quality_slider.doubleValue()))
        self.quality_label.setStringValue_(f"{quality}%")
        self.app.update_settings(jpeg_quality=quality)

    def login_changed(self) -> None:
        enabled = self.login_checkbox.state() == NSControlStateValueOn
        error = system.set_login_item(enabled)
        if error:
            self.app.show_error("Could not change Launch at login", error)
        self.refresh()
