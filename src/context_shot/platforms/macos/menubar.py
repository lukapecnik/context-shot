"""The menu bar icon and its menu."""

from typing import Any

import objc
from AppKit import (
    NSImage,
    NSMenu,
    NSMenuItem,
    NSStatusBar,
    NSVariableStatusItemLength,
)
from Foundation import NSObject

from context_shot.core.settings import Shortcut
from context_shot.platforms.macos import keys
from context_shot.platforms.macos.system import resources_dir


def _template_icon(name: str) -> Any:
    image = NSImage.alloc().initWithContentsOfFile_(str(resources_dir() / name))
    image.setTemplate_(True)
    image.setSize_((18, 18))
    return image


class _MenuTarget(NSObject):
    def initWithApp_(self, app):
        self = objc.super(_MenuTarget, self).init()
        if self is None:
            return None
        self.app = app
        return self

    def captureArea_(self, sender):
        self.app.capture()

    def openSettings_(self, sender):
        self.app.show_settings()

    def showAbout_(self, sender):
        self.app.show_about()

    def quit_(self, sender):
        self.app.quit()


class MenuBar:
    """Capture Area, Settings…, About and Quit, as listed in the PRD."""

    def __init__(self, app: Any) -> None:
        self._target = _MenuTarget.alloc().initWithApp_(app)
        self._icon = _template_icon("MenuBarIconTemplate.pdf")
        self._active_icon = _template_icon("MenuBarIconActiveTemplate.pdf")

        self.item = NSStatusBar.systemStatusBar().statusItemWithLength_(
            NSVariableStatusItemLength
        )
        button = self.item.button()
        button.setImage_(self._icon)
        button.setToolTip_("Context Shot")

        menu = NSMenu.alloc().init()
        self.capture_item = self._add(menu, "Capture Area", "captureArea:")
        menu.addItem_(NSMenuItem.separatorItem())
        self._add(menu, "Settings…", "openSettings:", ",")
        self._add(menu, "About Context Shot", "showAbout:")
        menu.addItem_(NSMenuItem.separatorItem())
        self._add(menu, "Quit Context Shot", "quit:", "q")
        self.item.setMenu_(menu)

    def _add(self, menu: Any, title: str, action: str, key: str = "") -> Any:
        item = menu.addItemWithTitle_action_keyEquivalent_(title, action, key)
        item.setTarget_(self._target)
        return item

    def set_shortcut(self, shortcut: Shortcut) -> None:
        """Show the capture shortcut next to Capture Area."""
        self.capture_item.setKeyEquivalent_(keys.menu_key_equivalent(shortcut.key))
        self.capture_item.setKeyEquivalentModifierMask_(
            keys.event_flags(shortcut.modifiers)
        )

    def set_active(self, active: bool) -> None:
        """The filled icon while a capture is being annotated (DESIGN.md)."""
        self.item.button().setImage_(self._active_icon if active else self._icon)
