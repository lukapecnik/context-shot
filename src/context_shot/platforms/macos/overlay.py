"""The capture overlay: select an area, then highlight and comment on it.

One borderless window covers each display and shows the screenshot taken when
the shortcut was pressed, so what you select is exactly what gets saved. After
a selection the other displays' windows close, and that window switches to
annotation mode with a toolbar next to the selection.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import objc
from AppKit import (
    NSApplicationDidBecomeActiveNotification,
    NSBackingStoreBuffered,
    NSBezierPath,
    NSColor,
    NSCompositingOperationCopy,
    NSCursor,
    NSEvent,
    NSEventModifierFlagCommand,
    NSEventModifierFlagControl,
    NSEventModifierFlagShift,
    NSFont,
    NSFontAttributeName,
    NSForegroundColorAttributeName,
    NSGraphicsContext,
    NSImage,
    NSLineBreakByWordWrapping,
    NSScreenSaverWindowLevel,
    NSTextField,
    NSTrackingActiveAlways,
    NSTrackingArea,
    NSTrackingInVisibleRect,
    NSTrackingMouseMoved,
    NSView,
    NSWindow,
    NSWindowAnimationBehaviorNone,
    NSWindowCollectionBehaviorCanJoinAllSpaces,
    NSWindowCollectionBehaviorFullScreenAuxiliary,
    NSWindowCollectionBehaviorIgnoresCycle,
    NSWindowCollectionBehaviorStationary,
    NSWindowDidBecomeKeyNotification,
    NSWindowStyleMaskBorderless,
    NSZeroRect,
)
from Foundation import (
    NSAffineTransform,
    NSMakeRect,
    NSNotificationCenter,
    NSObject,
    NSString,
)
from PyObjCTools import AppHelper

from context_shot.core.annotations import (
    Color,
    Highlight,
    Shape,
    Tool,
    hit_handle,
    hit_outline,
    resize,
)
from context_shot.core.geometry import Point, Rect, clamp_point
from context_shot.platforms.macos import keys, system
from context_shot.platforms.macos.capture import DisplayShot
from context_shot.platforms.macos.drawing import (
    HANDLE_RADIUS,
    PLACEHOLDER,
    bubble_placement,
    bubble_text_rect,
    comment_font,
    draw_annotations,
    draw_dashed_outline,
    draw_handles,
    ns_color,
)
from context_shot.platforms.macos.toolbar import Toolbar

MIN_SELECTION = 5.0  # smaller drags are treated as a click and ignored
MIN_HIGHLIGHT = 8.0
OUTLINE_TOLERANCE = 7.0
SELECTING_DIM = 0.15  # while choosing an area
ANNOTATING_DIM = 0.45  # outside the selection while annotating


@dataclass
class CaptureResult:
    shot: DisplayShot
    selection: Rect  # points, relative to the display's top-left corner
    highlights: list[Highlight]  # relative to the selection


def _ns_rect(r: Rect) -> Any:
    return NSMakeRect(r.x, r.y, r.width, r.height)


def _event_point(view: Any, event: Any) -> Point:
    p = view.convertPoint_fromView_(event.locationInWindow(), None)
    return Point(float(p.x), float(p.y))


def _selector_name(sel: Any) -> str:
    return sel.decode() if isinstance(sel, bytes) else str(sel)


class OverlayWindow(NSWindow):
    def canBecomeKeyWindow(self):
        return True

    def canBecomeMainWindow(self):
        return True


class OverlayView(NSView):
    """Draws one display's overlay and passes events to the CaptureSession."""

    @objc.python_method
    def setup(self, session: CaptureSession, shot: DisplayShot) -> None:
        self.session = session
        self.shot = shot
        self.screenshot = NSImage.alloc().initWithCGImage_size_(
            shot.image, self.bounds().size
        )
        area = NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(
            NSZeroRect,
            NSTrackingMouseMoved | NSTrackingActiveAlways | NSTrackingInVisibleRect,
            self,
            None,
        )
        self.addTrackingArea_(area)

    def isFlipped(self):
        return True

    def acceptsFirstResponder(self):
        return True

    def acceptsFirstMouse_(self, event):
        return True

    def resetCursorRects(self):
        # AppKit applies these itself when the window becomes key, so the
        # crosshair shows without waiting for the mouse to move.
        if self.session.state == "selecting":
            self.addCursorRect_cursor_(self.bounds(), NSCursor.crosshairCursor())

    def drawRect_(self, dirty):
        self.screenshot.drawInRect_fromRect_operation_fraction_respectFlipped_hints_(
            self.bounds(), NSZeroRect, NSCompositingOperationCopy, 1.0, True, None
        )
        self.session.draw(self)

    def mouseDown_(self, event):
        self.session.mouse_down(self, event)

    def mouseDragged_(self, event):
        self.session.mouse_dragged(self, event)

    def mouseUp_(self, event):
        self.session.mouse_up(self, event)

    def mouseMoved_(self, event):
        self.session.mouse_moved(self, event)

    def keyDown_(self, event):
        if not self.session.key_down(event):
            objc.super(OverlayView, self).keyDown_(event)

    def cancelOperation_(self, sender):
        self.session.cancel()


class _CommentFieldDelegate(NSObject):
    def initWithSession_(self, session):
        self = objc.super(_CommentFieldDelegate, self).init()
        if self is None:
            return None
        self.session = session
        return self

    def controlTextDidChange_(self, notification):
        self.session.comment_changed()

    def control_textView_doCommandBySelector_(self, control, text_view, selector):
        name = _selector_name(selector)
        if name == "insertNewline:":
            self.session.save()
            return True
        if name == "cancelOperation:":
            self.session.cancel()
            return True
        if name in ("insertTab:", "insertBacktab:"):
            self.session.end_editing()
            return True
        return False


class CaptureSession:
    """One capture, from selecting an area to Save or Cancel."""

    def __init__(
        self,
        shots: list[DisplayShot],
        tool: Tool,
        color: Color,
        on_color_change: Callable[[Color], None],
        on_finish: Callable[[CaptureResult | None], None],
    ) -> None:
        self.tool = tool
        self.color = color
        self._on_color_change = on_color_change
        self._on_finish = on_finish
        self.state = "selecting"
        self.windows: list[Any] = []
        self.views: list[Any] = []
        self._observers: list[Any] = []

        # Selecting.
        self.drag_view: Any = None
        self.drag_start: Point | None = None
        self.drag_current: Point | None = None

        # Annotating.
        self.view: Any = None
        self.selection: Rect | None = None
        self.highlights: list[Highlight] = []
        self.selected: Highlight | None = None
        # True when the user clicked a highlight to select it. A just-drawn
        # highlight is selected too, but changing the shape or color then means
        # "for the next one", unless its comment is still being edited.
        self.selected_by_click = False
        # Comments of highlights switched to a plain tool, by id(highlight), so
        # switching back to a comment tool restores them.
        self._hidden_comments: dict[int, str] = {}
        self.drag: tuple | None = None
        self.click_adds_note = False
        self.editing: Highlight | None = None
        self.field: Any = None
        self._field_delegate = _CommentFieldDelegate.alloc().initWithSession_(self)
        self.toolbar: Toolbar | None = None

        for shot in shots:
            self._open_window(shot)

    # Windows

    def _open_window(self, shot: DisplayShot) -> None:
        frame = shot.screen.frame()
        window = OverlayWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            frame, NSWindowStyleMaskBorderless, NSBackingStoreBuffered, False
        )
        window.setLevel_(NSScreenSaverWindowLevel)
        window.setOpaque_(True)
        window.setHasShadow_(False)
        window.setReleasedWhenClosed_(False)
        window.setAcceptsMouseMovedEvents_(True)
        # No appear/disappear animation. macOS scales new windows in slightly,
        # which on a full-screen screenshot looks like the screen zooming out.
        window.setAnimationBehavior_(NSWindowAnimationBehaviorNone)
        window.setCollectionBehavior_(
            NSWindowCollectionBehaviorCanJoinAllSpaces
            | NSWindowCollectionBehaviorFullScreenAuxiliary
            | NSWindowCollectionBehaviorStationary
            | NSWindowCollectionBehaviorIgnoresCycle
        )
        view = OverlayView.alloc().initWithFrame_(((0, 0), frame.size))
        view.setup(self, shot)
        window.setContentView_(view)
        self.windows.append(window)
        self.views.append(view)

    def show(self) -> None:
        system.activate_app()
        mouse = NSEvent.mouseLocation()
        key_window = self.windows[0]
        for window in self.windows:
            window.orderFrontRegardless()
            f = window.frame()
            if (
                f.origin.x <= mouse.x < f.origin.x + f.size.width
                and f.origin.y <= mouse.y < f.origin.y + f.size.height
            ):
                key_window = window
        key_window.makeKeyAndOrderFront_(None)
        key_window.makeFirstResponder_(key_window.contentView())
        self._show_crosshair_when_active()

    def _show_crosshair_when_active(self) -> None:
        """Only the active app can change the cursor, and activation finishes a
        moment after the shortcut. Set the crosshair when the app becomes active
        or an overlay becomes key, and a few times early on as a fallback."""
        center = NSNotificationCenter.defaultCenter()

        def on_change(_notification):
            self._apply_crosshair()

        self._observers = [
            center.addObserverForName_object_queue_usingBlock_(
                NSApplicationDidBecomeActiveNotification, None, None, on_change
            ),
            center.addObserverForName_object_queue_usingBlock_(
                NSWindowDidBecomeKeyNotification, None, None, on_change
            ),
        ]
        self._apply_crosshair()
        for delay in (0.05, 0.15, 0.3, 0.5):
            AppHelper.callLater(delay, self._apply_crosshair)

    def _apply_crosshair(self) -> None:
        if self.state != "selecting" or not self.windows:
            return
        for window in self.windows:
            window.invalidateCursorRectsForView_(window.contentView())
        NSCursor.crosshairCursor().set()

    def _remove_observers(self) -> None:
        center = NSNotificationCenter.defaultCenter()
        for token in self._observers:
            center.removeObserver_(token)
        self._observers = []

    def _close(self) -> None:
        self._remove_observers()
        self.end_editing()
        for window in self.windows:
            window.orderOut_(None)
            window.close()
        self.windows = []
        self.views = []
        NSCursor.arrowCursor().set()

    def cancel(self) -> None:
        if not self.windows:
            return
        self._close()
        self._on_finish(None)

    def save(self) -> None:
        if self.state != "annotating" or not self.windows:
            return
        self.end_editing()
        result = CaptureResult(self.view.shot, self.selection, list(self.highlights))
        self._close()
        self._on_finish(result)

    # Drawing

    def draw(self, view: Any) -> None:
        if self.state == "selecting":
            self._draw_selecting(view)
        elif view is self.view:
            self._draw_annotating(view)

    def _draw_selecting(self, view: Any) -> None:
        """A light dim over the whole screen, so it is clear a capture has
        started. The area being selected shows at full brightness."""
        dragging = view is self.drag_view and self.drag_start is not None
        rect = (
            Rect.from_points(self.drag_start, self.drag_current) if dragging else None
        )
        dim = NSBezierPath.bezierPathWithRect_(_ns_rect(self._view_bounds(view)))
        if rect is not None:
            dim.appendBezierPathWithRect_(_ns_rect(rect))
            dim.setWindingRule_(1)  # even-odd: everything except the selection
        NSColor.colorWithWhite_alpha_(0, SELECTING_DIM).setFill()
        dim.fill()
        if rect is None:
            return
        NSColor.colorWithWhite_alpha_(1, 0.9).setStroke()
        border = NSBezierPath.bezierPathWithRect_(_ns_rect(rect.inset(0.5, 0.5)))
        border.setLineWidth_(1)
        border.stroke()
        self._draw_size_label(rect)

    def _draw_size_label(self, rect: Rect) -> None:
        """Width and height in pixels next to the cursor, like the native tool."""
        scale = self.drag_view.shot.scale
        text = f"{round(rect.width * scale)} × {round(rect.height * scale)}"
        attrs = {
            NSFontAttributeName: NSFont.monospacedDigitSystemFontOfSize_weight_(11, 0),
            NSForegroundColorAttributeName: NSColor.whiteColor(),
        }
        s = NSString.stringWithString_(text)
        size = s.sizeWithAttributes_(attrs)
        p = self.drag_current
        box = Rect(p.x + 12, p.y + 12, size.width + 12, size.height + 6)
        bounds = self._view_bounds(self.drag_view)
        box = box.moved_inside(bounds)
        NSColor.colorWithWhite_alpha_(0, 0.6).setFill()
        NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
            _ns_rect(box), 5, 5
        ).fill()
        s.drawAtPoint_withAttributes_((box.x + 6, box.y + 3), attrs)

    def _draw_annotating(self, view: Any) -> None:
        sel = self.selection
        bounds = self._view_bounds(view)
        dim = NSBezierPath.bezierPathWithRect_(_ns_rect(bounds))
        dim.appendBezierPathWithRect_(_ns_rect(sel))
        dim.setWindingRule_(1)  # even-odd: everything except the selection
        NSColor.colorWithWhite_alpha_(0, ANNOTATING_DIM).setFill()
        dim.fill()
        NSColor.colorWithWhite_alpha_(1, 0.9).setStroke()
        border = NSBezierPath.bezierPathWithRect_(_ns_rect(sel.inset(-0.5, -0.5)))
        border.setLineWidth_(1)
        border.stroke()

        NSGraphicsContext.saveGraphicsState()
        NSBezierPath.clipRect_(_ns_rect(sel))
        transform = NSAffineTransform.transform()
        transform.translateXBy_yBy_(sel.x, sel.y)
        transform.concat()
        local = Rect(0, 0, sel.width, sel.height)
        editing_text = self.field.stringValue() if self.field is not None else None
        draw_annotations(
            self.highlights, local, editing=self.editing, editing_text=editing_text
        )
        h = self.selected
        if h is not None and self.drag is None:
            if not h.note:
                draw_handles(h)
            elif h is not self.editing:
                draw_dashed_outline(bubble_placement(h, local).rect)
        NSGraphicsContext.restoreGraphicsState()

    def _view_bounds(self, view: Any) -> Rect:
        b = view.bounds()
        return Rect(0, 0, float(b.size.width), float(b.size.height))

    def _redraw(self) -> None:
        for view in self.views:
            view.setNeedsDisplay_(True)

    # Mouse

    def mouse_down(self, view: Any, event: Any) -> None:
        p = _event_point(view, event)
        if self.state == "selecting":
            self.drag_view = view
            self.drag_start = self.drag_current = p
            return
        if view is not self.view:
            return
        # A click that only ends typing or deselects should not add a comment.
        self.click_adds_note = self.selected is None and self.field is None
        self.end_editing()
        local = Point(p.x - self.selection.x, p.y - self.selection.y)
        bounds = Rect(0, 0, self.selection.width, self.selection.height)

        if self.selected is not None and not self.selected.note:
            handle = hit_handle(self.selected.rect, local, HANDLE_RADIUS + 3)
            if handle is not None:
                self.drag = ("resize", self.selected, handle, self.selected.rect, local)
                return

        for h in reversed(self.highlights):
            if h.comment and bubble_placement(h, bounds).rect.contains(local):
                self._select(h)
                if h.note:
                    # Dragging moves the note; a click edits it (in mouse_up).
                    self.drag = ("note", h, False, h.rect, local)
                else:
                    self.begin_editing(h)
                self._redraw()
                return
            if h.note:
                continue
            if hit_outline(h.shape, h.rect, local, OUTLINE_TOLERANCE):
                self._select(h)
                if event.clickCount() >= 2:
                    self.begin_editing(h)
                else:
                    self.drag = ("move", h, None, h.rect, local)
                self._redraw()
                return

        self.selected = None
        if bounds.contains(local):
            self.drag = ("draw", None, None, None, local)
        self._redraw()

    def mouse_dragged(self, view: Any, event: Any) -> None:
        p = _event_point(view, event)
        if self.state == "selecting":
            if view is self.drag_view:
                self.drag_current = clamp_point(p, self._view_bounds(view))
                view.setNeedsDisplay_(True)
            return
        if self.drag is None or view is not self.view:
            return
        kind, h, handle, start_rect, start = self.drag
        bounds = Rect(0, 0, self.selection.width, self.selection.height)
        local = clamp_point(
            Point(p.x - self.selection.x, p.y - self.selection.y), bounds
        )
        dx, dy = local.x - start.x, local.y - start.y

        if kind == "draw":
            rect = Rect.from_points(start, local)
            if h is None and max(rect.width, rect.height) > 3:
                h = Highlight(self.tool.shape, self.color, rect)
                self.highlights.append(h)
                self.selected = h
                self.selected_by_click = False
                self.drag = ("draw", h, None, None, start)
            elif h is not None:
                h.rect = rect
        elif kind == "move":
            h.rect = start_rect.offset(dx, dy).moved_inside(bounds)
        elif kind == "note":
            if handle or max(abs(dx), abs(dy)) > 3:
                h.rect = start_rect.offset(dx, dy)
                # Keep the origin where the bubble is drawn, so it never drifts
                # outside the capture while dragging.
                placed = bubble_placement(h, bounds).rect
                h.rect = Rect(placed.x, placed.y, 0, 0)
                self.drag = ("note", h, True, start_rect, start)
        elif kind == "resize":
            rect = resize(start_rect, handle, dx, dy).clipped_to(bounds)
            if rect.width >= MIN_HIGHLIGHT and rect.height >= MIN_HIGHLIGHT:
                h.rect = rect
        self._redraw()

    def mouse_up(self, view: Any, event: Any) -> None:
        if self.state == "selecting":
            if view is not self.drag_view or self.drag_start is None:
                return
            rect = Rect.from_points(self.drag_start, self.drag_current)
            self.drag_start = self.drag_current = None
            if rect.width >= MIN_SELECTION and rect.height >= MIN_SELECTION:
                self._begin_annotating(view, rect)
            else:
                view.setNeedsDisplay_(True)
            return
        if self.drag is None:
            return
        kind, h, moved, _, start = self.drag
        self.drag = None
        if kind == "draw" and h is not None:
            if h.rect.width < MIN_HIGHLIGHT or h.rect.height < MIN_HIGHLIGHT:
                self.highlights.remove(h)
                self.selected = None
            elif self.tool.with_comment:
                self.begin_editing(h)
        elif kind == "draw" and self.click_adds_note:
            self._add_note(start)
        elif kind == "note" and not moved:
            self.begin_editing(h)
        self._redraw()

    def _add_note(self, at: Point) -> None:
        """A comment without a highlight, where the user clicked."""
        h = Highlight(self.tool.shape, self.color, Rect(at.x, at.y, 0, 0), note=True)
        self.highlights.append(h)
        self.selected = h
        self.selected_by_click = False
        self.begin_editing(h)

    def mouse_moved(self, view: Any, event: Any) -> None:
        if self.state == "selecting" or view is not self.view:
            NSCursor.crosshairCursor().set()
            return
        p = _event_point(view, event)
        if self.toolbar is not None:
            f = self.toolbar.view.frame()
            if (
                f.origin.x <= p.x <= f.origin.x + f.size.width
                and f.origin.y <= p.y <= f.origin.y + f.size.height
            ):
                NSCursor.arrowCursor().set()
                return
        if self.field is not None:
            f = self.field.frame()
            if (
                f.origin.x <= p.x <= f.origin.x + f.size.width
                and f.origin.y <= p.y <= f.origin.y + f.size.height
            ):
                NSCursor.IBeamCursor().set()
                return
        local = Point(p.x - self.selection.x, p.y - self.selection.y)
        if (
            self.selected is not None
            and not self.selected.note
            and hit_handle(self.selected.rect, local, HANDLE_RADIUS + 3)
        ):
            NSCursor.crosshairCursor().set()
        elif any(self._over_movable(h, local) for h in self.highlights):
            NSCursor.openHandCursor().set()
        else:
            NSCursor.crosshairCursor().set()

    def _over_movable(self, h: Highlight, local: Point) -> bool:
        if h.note:
            bounds = Rect(0, 0, self.selection.width, self.selection.height)
            return h is not self.editing and (
                bubble_placement(h, bounds).rect.contains(local)
            )
        return hit_outline(h.shape, h.rect, local, OUTLINE_TOLERANCE)

    # Keyboard

    def key_down(self, event: Any) -> bool:
        """Handle a key press. Returns False if it was not used."""
        code = event.keyCode()
        if code == keys.ESCAPE:
            self.cancel()
            return True
        if self.state != "annotating":
            return False
        if code in (keys.RETURN, keys.ENTER):
            self.save()
            return True
        if code in (keys.DELETE, keys.FORWARD_DELETE) and self.selected is not None:
            self.highlights.remove(self.selected)
            self.selected = None
            self._redraw()
            return True
        if event.modifierFlags() & (
            NSEventModifierFlagCommand | NSEventModifierFlagControl
        ):
            return False
        char = (event.charactersIgnoringModifiers() or "").lower()
        with_comment = not event.modifierFlags() & NSEventModifierFlagShift
        if char == "r":
            self.set_tool(Tool.of(Shape.RECTANGLE, with_comment))
        elif char in ("o", "c"):
            self.set_tool(Tool.of(Shape.CIRCLE, with_comment))
        elif char in ("1", "2", "3"):
            self.set_color([Color.RED, Color.GREEN, Color.BLUE][int(char) - 1])
        else:
            return False
        return True

    # Annotating

    def _begin_annotating(self, view: Any, selection: Rect) -> None:
        self.state = "annotating"
        self.view = view
        self.selection = selection
        for window in list(self.windows):
            if window.contentView() is not view:
                window.orderOut_(None)
                window.close()
                self.windows.remove(window)
        self.views = [view]
        view.window().invalidateCursorRectsForView_(view)

        self.toolbar = Toolbar(self.set_tool, self.set_color, self.cancel, self.save)
        self.toolbar.select(self.tool, self.color)
        self.toolbar.place(selection, self._view_bounds(view))
        view.addSubview_(self.toolbar.view)
        view.window().makeFirstResponder_(view)
        view.setNeedsDisplay_(True)

    def _select(self, h: Highlight) -> None:
        self.selected = h
        self.selected_by_click = True
        self.tool = Tool.of(h.shape, h.note or bool(h.comment))
        self.color = h.color
        if self.toolbar is not None:
            self.toolbar.select(self.tool, self.color)

    def _restyle_target(self) -> Highlight | None:
        """The highlight a tool or color change applies to, if any."""
        h = self.selected
        if h is not None and (self.selected_by_click or self.editing is h):
            return h
        return None

    def set_tool(self, tool: Tool) -> None:
        """The tool for the next drag. The highlight being edited or a clicked
        one takes its shape, and gains or loses its comment to match."""
        self.tool = tool
        h = self._restyle_target()
        if h is not None and not h.note:
            h.shape = tool.shape
            # Keep it the target, so switching back applies to it too.
            self.selected_by_click = True
            if tool.with_comment and self.editing is not h:
                h.comment = h.comment or self._hidden_comments.pop(id(h), "")
                self.begin_editing(h)
            elif not tool.with_comment:
                if self.editing is h:
                    self.end_editing()
                if h.comment:
                    self._hidden_comments[id(h)] = h.comment
                h.comment = ""
        self._style_changed()

    def set_color(self, color: Color) -> None:
        self.color = color
        if (h := self._restyle_target()) is not None:
            h.color = color
            if self.field is not None and self.editing is h:
                self.field.setTextColor_(ns_color(color.hex))
        self._style_changed()
        self._on_color_change(color)

    def _style_changed(self) -> None:
        if self.toolbar is not None:
            self.toolbar.select(self.tool, self.color)
        if self.view is not None and self.field is None:
            self.view.window().makeFirstResponder_(self.view)
        self._redraw()

    # Comments

    def begin_editing(self, h: Highlight) -> None:
        self.end_editing()
        self.editing = h
        if not h.note and not self.tool.with_comment:
            self.tool = Tool.of(h.shape, True)
            if self.toolbar is not None:
                self.toolbar.select(self.tool, self.color)
        field = NSTextField.alloc().initWithFrame_(NSZeroRect)
        field.setStringValue_(h.comment)
        field.setPlaceholderString_(PLACEHOLDER)
        field.setFont_(comment_font())
        field.setTextColor_(ns_color(h.color.hex))
        field.setBezeled_(False)
        field.setBordered_(False)
        field.setDrawsBackground_(False)
        field.setFocusRingType_(1)  # none
        field.cell().setWraps_(True)
        field.cell().setLineBreakMode_(NSLineBreakByWordWrapping)
        field.cell().setScrollable_(False)
        field.setDelegate_(self._field_delegate)
        self.field = field
        self._layout_field()
        self.view.addSubview_(field)
        self.view.window().makeFirstResponder_(field)
        # Focusing selects all the text; put the caret at the end instead.
        if (editor := field.currentEditor()) is not None:
            editor.setSelectedRange_((len(field.stringValue()), 0))
        self._redraw()

    def _layout_field(self) -> None:
        h, sel = self.editing, self.selection
        bounds = Rect(0, 0, sel.width, sel.height)
        placement = bubble_placement(h, bounds, self.field.stringValue())
        text = bubble_text_rect(placement).offset(sel.x, sel.y)
        # NSTextField insets its text by about 2 points on each side.
        self.field.setFrame_(_ns_rect(text.inset(-2, 0)))

    def comment_changed(self) -> None:
        if self.editing is None or self.field is None:
            return
        self.editing.comment = self.field.stringValue()
        self._layout_field()
        self._redraw()

    def end_editing(self) -> None:
        if self.field is None:
            return
        h, field = self.editing, self.field
        h.comment = str(field.stringValue()).strip()
        if h.note and not h.comment and h in self.highlights:
            self.highlights.remove(h)
            if self.selected is h:
                self.selected = None
        self.editing = self.field = None
        field.setDelegate_(None)
        field.removeFromSuperview()
        if self.view is not None and self.view.window() is not None:
            self.view.window().makeFirstResponder_(self.view)
        self._redraw()
