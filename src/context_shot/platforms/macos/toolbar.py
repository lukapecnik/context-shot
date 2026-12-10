"""The annotation toolbar: shape, color, Cancel and Save."""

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
from Foundation import NSObject

from context_shot.core.annotations import Color, Shape
from context_shot.core.geometry import Rect
from context_shot.platforms.macos.drawing import BRAND_BLUE, ns_color

SHAPES = [Shape.RECTANGLE, Shape.CIRCLE]
COLORS = [Color.RED, Color.GREEN, Color.BLUE]
_SHAPE_SYMBOLS = {Shape.RECTANGLE: "rectangle", Shape.CIRCLE: "circle"}
_SHAPE_HINTS = {Shape.RECTANGLE: "Rectangle (R)", Shape.CIRCLE: "Circle (O)"}
MARGIN = 10.0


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

    def shapeChanged_(self, sender):
        self.toolbar.on_shape(SHAPES[sender.selectedSegment()])

    def colorChanged_(self, sender):
        self.toolbar.on_color(COLORS[sender.selectedSegment()])

    def cancel_(self, sender):
        self.toolbar.on_cancel()

    def save_(self, sender):
        self.toolbar.on_save()


class Toolbar:
    def __init__(
        self,
        on_shape: Callable[[Shape], None],
        on_color: Callable[[Color], None],
        on_cancel: Callable[[], None],
        on_save: Callable[[], None],
    ) -> None:
        self.on_shape = on_shape
        self.on_color = on_color
        self.on_cancel = on_cancel
        self.on_save = on_save
        self._target = _ToolbarTarget.alloc().initWithToolbar_(self)

        shape_images = [
            NSImage.imageWithSystemSymbolName_accessibilityDescription_(
                _SHAPE_SYMBOLS[s], s.value.capitalize()
            )
            for s in SHAPES
        ]
        self.shapes = (
            NSSegmentedControl.segmentedControlWithImages_trackingMode_target_action_(  # noqa: E501
                shape_images,
                NSSegmentSwitchTrackingSelectOne,
                self._target,
                "shapeChanged:",
            )
        )
        for i, s in enumerate(SHAPES):
            self.shapes.setToolTip_forSegment_(_SHAPE_HINTS[s], i)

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

        for control in (self.shapes, self.colors, cancel, save):
            control.setRefusesFirstResponder_(True)

        stack = NSStackView.stackViewWithViews_(
            [self.shapes, self.colors, separator, cancel, save]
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

    def select(self, shape: Shape, color: Color) -> None:
        self.shapes.setSelectedSegment_(SHAPES.index(shape))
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
