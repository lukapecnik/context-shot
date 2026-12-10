"""A thumbnail of the saved capture in the bottom-right corner, like the native
screenshot tool. Drag it into another app to drop the file there, or click it to
open the file. It slides away by itself, but not while the pointer is over it.
"""

from pathlib import Path
from typing import Any

import objc
from AppKit import (
    NSAnimationContext,
    NSBackingStoreBuffered,
    NSBezierPath,
    NSColor,
    NSCompositingOperationSourceOver,
    NSDraggingItem,
    NSDragOperationCopy,
    NSDragOperationNone,
    NSGraphicsContext,
    NSImage,
    NSPanel,
    NSStatusWindowLevel,
    NSTrackingActiveAlways,
    NSTrackingArea,
    NSTrackingInVisibleRect,
    NSTrackingMouseEnteredAndExited,
    NSView,
    NSWindowAnimationBehaviorNone,
    NSWindowCollectionBehaviorCanJoinAllSpaces,
    NSWindowCollectionBehaviorFullScreenAuxiliary,
    NSWindowStyleMaskBorderless,
    NSWindowStyleMaskNonactivatingPanel,
    NSWorkspace,
    NSZeroRect,
)
from Foundation import NSURL
from PyObjCTools import AppHelper
from Quartz import CGImageGetHeight, CGImageGetWidth

MAX_WIDTH = 220.0
MAX_HEIGHT = 160.0
MIN_SIDE = 48.0
MARGIN = 20.0
CORNER_RADIUS = 8.0
BORDER = 3.0
VISIBLE_SECONDS = 6.0
AFTER_HOVER_SECONDS = 2.5
DRAG_DISTANCE = 3.0

_current: Thumbnail | None = None


def thumbnail_size(width: float, height: float) -> tuple[float, float]:
    """Fit width x height inside MAX_WIDTH x MAX_HEIGHT, keeping its shape."""
    scale = min(MAX_WIDTH / width, MAX_HEIGHT / height, 1.0)
    return max(width * scale, MIN_SIDE), max(height * scale, MIN_SIDE)


class _ThumbnailView(NSView, protocols=[objc.protocolNamed("NSDraggingSource")]):
    @objc.python_method
    def setup(self, owner: Thumbnail, image: Any) -> None:
        self.owner = owner
        self.preview = image
        self.down_at = None
        self.dragging = False
        area = NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(
            NSZeroRect,
            NSTrackingMouseEnteredAndExited
            | NSTrackingActiveAlways
            | NSTrackingInVisibleRect,
            self,
            None,
        )
        self.addTrackingArea_(area)

    def acceptsFirstMouse_(self, event):
        return True

    def mouseDownCanMoveWindow(self):
        return False

    def drawRect_(self, dirty):
        bounds = self.bounds()
        inner = (
            (BORDER, BORDER),
            (bounds.size.width - 2 * BORDER, bounds.size.height - 2 * BORDER),
        )
        outer = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
            bounds, CORNER_RADIUS, CORNER_RADIUS
        )
        NSColor.colorWithWhite_alpha_(1, 0.95).setFill()
        outer.fill()
        NSGraphicsContext.saveGraphicsState()
        NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
            inner, CORNER_RADIUS - BORDER, CORNER_RADIUS - BORDER
        ).addClip()
        self.preview.drawInRect_fromRect_operation_fraction_(
            inner, NSZeroRect, NSCompositingOperationSourceOver, 1.0
        )
        NSGraphicsContext.restoreGraphicsState()
        NSColor.colorWithWhite_alpha_(0, 0.18).setStroke()
        outer.setLineWidth_(0.5)
        outer.stroke()

    def mouseEntered_(self, event):
        self.owner.hovering(True)

    def mouseExited_(self, event):
        self.owner.hovering(False)

    def mouseDown_(self, event):
        self.down_at = event.locationInWindow()
        self.dragging = False

    def mouseDragged_(self, event):
        if self.dragging or self.down_at is None:
            return
        p = event.locationInWindow()
        if max(abs(p.x - self.down_at.x), abs(p.y - self.down_at.y)) < DRAG_DISTANCE:
            return
        self.dragging = True
        url = NSURL.fileURLWithPath_(str(self.owner.path))
        item = NSDraggingItem.alloc().initWithPasteboardWriter_(url)
        item.setDraggingFrame_contents_(self.bounds(), self.preview)
        self.beginDraggingSessionWithItems_event_source_([item], event, self)

    def mouseUp_(self, event):
        if not self.dragging and self.down_at is not None:
            self.owner.open()
        self.down_at = None

    def draggingSession_sourceOperationMaskForDraggingContext_(self, session, context):
        return NSDragOperationCopy

    def draggingSession_endedAtPoint_operation_(self, session, point, operation):
        self.dragging = False
        self.down_at = None
        if operation != NSDragOperationNone:
            # Dropped somewhere: done with it, like the native thumbnail.
            self.owner.hide()


class Thumbnail:
    def __init__(self, screen: Any, image: Any, path: Path) -> None:
        self.path = path
        self._generation = 0
        self._hovering = False
        self._closed = False

        w, h = CGImageGetWidth(image), CGImageGetHeight(image)
        scale = float(screen.backingScaleFactor())
        size = thumbnail_size(w / scale, h / scale)
        preview = NSImage.alloc().initWithCGImage_size_(image, (w / scale, h / scale))

        visible = screen.visibleFrame()
        self.frame = (
            (
                visible.origin.x + visible.size.width - size[0] - MARGIN,
                visible.origin.y + MARGIN,
            ),
            size,
        )
        self.offscreen = (
            (visible.origin.x + visible.size.width + 10, visible.origin.y + MARGIN),
            size,
        )
        self.panel = NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
            self.offscreen,
            NSWindowStyleMaskBorderless | NSWindowStyleMaskNonactivatingPanel,
            NSBackingStoreBuffered,
            False,
        )
        self.panel.setLevel_(NSStatusWindowLevel)
        self.panel.setOpaque_(False)
        self.panel.setBackgroundColor_(NSColor.clearColor())
        self.panel.setHasShadow_(True)
        self.panel.setReleasedWhenClosed_(False)
        self.panel.setHidesOnDeactivate_(False)
        self.panel.setAnimationBehavior_(NSWindowAnimationBehaviorNone)
        self.panel.setCollectionBehavior_(
            NSWindowCollectionBehaviorCanJoinAllSpaces
            | NSWindowCollectionBehaviorFullScreenAuxiliary
        )
        view = _ThumbnailView.alloc().initWithFrame_(((0, 0), size))
        view.setup(self, preview)
        view.setToolTip_(f"{path.name}\nDrag into an app, or click to open")
        self.panel.setContentView_(view)

    def show(self) -> None:
        self.panel.setAlphaValue_(0)
        self.panel.orderFrontRegardless()
        _animate(self.panel, self.frame, 1.0, 0.25)
        self._schedule_hide(VISIBLE_SECONDS)

    def hovering(self, inside: bool) -> None:
        self._hovering = inside
        if inside:
            self._generation += 1  # cancel the pending hide
        else:
            self._schedule_hide(AFTER_HOVER_SECONDS)

    def _schedule_hide(self, seconds: float) -> None:
        self._generation += 1
        generation = self._generation

        def maybe_hide():
            if generation == self._generation and not self._hovering:
                self.hide()

        AppHelper.callLater(seconds, maybe_hide)

    def open(self) -> None:
        NSWorkspace.sharedWorkspace().openURL_(NSURL.fileURLWithPath_(str(self.path)))
        self.hide()

    def hide(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._generation += 1
        _animate(self.panel, self.offscreen, 0.0, 0.25, self.close)

    def close(self) -> None:
        global _current
        self._closed = True
        self.panel.orderOut_(None)
        if _current is self:
            _current = None


def _animate(panel: Any, frame: Any, alpha: float, duration: float, done=None) -> None:
    def changes(context):
        context.setDuration_(duration)
        panel.animator().setFrame_display_(frame, True)
        panel.animator().setAlphaValue_(alpha)

    def completion():
        if done is not None:
            done()

    NSAnimationContext.runAnimationGroup_completionHandler_(changes, completion)


def show(screen: Any, image: Any, path: Path) -> None:
    """Show a thumbnail of the capture saved at path, replacing any earlier one."""
    global _current
    if _current is not None:
        _current.close()
    _current = Thumbnail(screen, image, path)
    _current.show()
