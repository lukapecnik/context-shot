"""The annotation toolbar: tool, color, Cancel and Save."""

from collections.abc import Callable
from typing import Any

import objc
from AppKit import (
    NSAppearance,
    NSAppearanceNameDarkAqua,
    NSBezierPath,
    NSBox,
    NSBoxSeparator,
    NSButton,
    NSColor,
    NSFont,
    NSFontAttributeName,
    NSForegroundColorAttributeName,
    NSImage,
    NSSegmentedControl,
    NSSegmentSwitchTrackingSelectOne,
    NSStackView,
    NSUserInterfaceLayoutOrientationHorizontal,
    NSVisualEffectBlendingModeWithinWindow,
    NSVisualEffectMaterialHUDWindow,
    NSVisualEffectStateActive,
    NSVisualEffectView,
)
from Foundation import NSObject, NSString

from context_shot.core.annotations import Color, Shape, Tool
from context_shot.core.geometry import Rect
from context_shot.platforms.macos.drawing import BRAND_BLUE, ns_color

TOOLS = [Tool.RECTANGLE_COMMENT, Tool.CIRCLE_COMMENT, Tool.RECTANGLE, Tool.CIRCLE]
COLORS = [Color.RED, Color.GREEN, Color.BLUE]
TOOL_KEYS = {
    Tool.RECTANGLE_COMMENT: "R",
    Tool.CIRCLE_COMMENT: "O",
    Tool.RECTANGLE: "⇧R",
    Tool.CIRCLE: "⇧O",
}
MARGIN = 10.0


def tool_icon(tool: Tool, size: float = 18.0) -> Any:
    """A rectangle or circle outline; comment tools show "abc" inside it.
    A template image, so it follows the control's light or dark text color."""
    width = size * 1.35 if tool.shape is Shape.RECTANGLE else size

    def draw(rect):
        NSColor.blackColor().set()
        box = ((1, 1), (width - 2, size - 2))
        if tool.shape is Shape.RECTANGLE:
            path = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
                box, 2.5, 2.5
            )
        else:
            path = NSBezierPath.bezierPathWithOvalInRect_(box)
        path.setLineWidth_(1.6)
        path.stroke()
        if tool.with_comment:
            text_scale = 0.4 if tool.shape is Shape.RECTANGLE else 0.34
            font = NSFont.systemFontOfSize_weight_(size * text_scale, 0.3)
            attrs = {
                NSFontAttributeName: font,
                NSForegroundColorAttributeName: NSColor.blackColor(),
            }
            text = NSString.stringWithString_("abc")
            tw, th = text.sizeWithAttributes_(attrs)
            text.drawAtPoint_withAttributes_(
                ((width - tw) / 2, (size - th) / 2 + 0.5), attrs
            )
        return True

    image = NSImage.imageWithSize_flipped_drawingHandler_((width, size), False, draw)
    image.setTemplate_(True)
    image.setAccessibilityDescription_(tool.label)
    return image


def _color_dot(color: Color) -> Any:
    def draw(rect):
        ns_color(color.hex).setFill()
        NSBezierPath.bezierPathWithOvalInRect_(((1, 1), (14, 14))).fill()
        return True

    image = NSImage.imageWithSize_flipped_drawingHandler_((16, 16), False, draw)
    image.setAccessibilityDescription_(color.value.capitalize())
    return image


class _ToolbarTarget(NSObject):
    def initWithToolbar_(self, toolbar):
        self = objc.super(_ToolbarTarget, self).init()
        if self is None:
            return None
        self.toolbar = toolbar
        return self

    def toolChanged_(self, sender):
        self.toolbar.on_tool(TOOLS[sender.selectedSegment()])

    def colorChanged_(self, sender):
        self.toolbar.on_color(COLORS[sender.selectedSegment()])

    def cancel_(self, sender):
        self.toolbar.on_cancel()

    def save_(self, sender):
        self.toolbar.on_save()


class Toolbar:
    def __init__(
        self,
        on_tool: Callable[[Tool], None],
        on_color: Callable[[Color], None],
        on_cancel: Callable[[], None],
        on_save: Callable[[], None],
    ) -> None:
        self.on_tool = on_tool
        self.on_color = on_color
        self.on_cancel = on_cancel
        self.on_save = on_save
        self._target = _ToolbarTarget.alloc().initWithToolbar_(self)

        self.tools = (
            NSSegmentedControl.segmentedControlWithImages_trackingMode_target_action_(  # noqa: E501
                [tool_icon(t) for t in TOOLS],
                NSSegmentSwitchTrackingSelectOne,
                self._target,
                "toolChanged:",
            )
        )
        for i, t in enumerate(TOOLS):
            self.tools.setToolTip_forSegment_(f"{t.label} ({TOOL_KEYS[t]})", i)

        self.colors = (
            NSSegmentedControl.segmentedControlWithImages_trackingMode_target_action_(  # noqa: E501
                [_color_dot(c) for c in COLORS],
                NSSegmentSwitchTrackingSelectOne,
                self._target,
                "colorChanged:",
            )
        )
        for i, c in enumerate(COLORS):
            self.colors.setToolTip_forSegment_(f"{c.value.capitalize()} ({i + 1})", i)

        separator = NSBox.alloc().initWithFrame_(((0, 0), (1, 20)))
        separator.setBoxType_(NSBoxSeparator)

        cancel = NSButton.buttonWithTitle_target_action_(
            "Cancel", self._target, "cancel:"
        )
        cancel.setToolTip_("Cancel (Esc)")
        save = NSButton.buttonWithTitle_target_action_("Save", self._target, "save:")
        save.setKeyEquivalent_("\r")
        save.setBezelColor_(ns_color(BRAND_BLUE))
        save.setToolTip_("Save (Return)")

        for control in (self.tools, self.colors, cancel, save):
            control.setRefusesFirstResponder_(True)

        stack = NSStackView.stackViewWithViews_(
            [self.tools, self.colors, separator, cancel, save]
        )
        stack.setOrientation_(NSUserInterfaceLayoutOrientationHorizontal)
        stack.setSpacing_(8)
        stack.setEdgeInsets_((8, 10, 8, 10))
        size = stack.fittingSize()
        stack.setFrame_(((0, 0), size))

        self.view = NSVisualEffectView.alloc().initWithFrame_(((0, 0), size))
        self.view.setMaterial_(NSVisualEffectMaterialHUDWindow)
        self.view.setBlendingMode_(NSVisualEffectBlendingModeWithinWindow)
        self.view.setState_(NSVisualEffectStateActive)
        self.view.setAppearance_(
            NSAppearance.appearanceNamed_(NSAppearanceNameDarkAqua)
        )
        self.view.setWantsLayer_(True)
        self.view.layer().setCornerRadius_(10)
        self.view.layer().setMasksToBounds_(True)
        self.view.addSubview_(stack)

    @property
    def size(self) -> tuple[float, float]:
        f = self.view.frame()
        return float(f.size.width), float(f.size.height)

    def select(self, tool: Tool, color: Color) -> None:
        self.tools.setSelectedSegment_(TOOLS.index(tool))
        self.colors.setSelectedSegment_(COLORS.index(color))

    def place(self, selection: Rect, bounds: Rect) -> None:
        """Below the selection, else above it, else inside at the bottom."""
        w, h = self.size
        if selection.bottom + MARGIN + h <= bounds.bottom - MARGIN:
            y = selection.bottom + MARGIN
        elif selection.y - MARGIN - h >= bounds.y + MARGIN:
            y = selection.y - MARGIN - h
        else:
            y = selection.bottom - MARGIN - h
        x = selection.center.x - w / 2
        x = min(max(x, bounds.x + MARGIN), bounds.right - MARGIN - w)
        self.view.setFrameOrigin_((x, y))
