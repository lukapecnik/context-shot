"""Drawing highlights and comment bubbles with AppKit.

The same code draws on screen and into the saved image, so they always match.
Everything draws into the current NSGraphicsContext, which must be flipped
(origin at the top-left), in points.

NSShadow ignores the current transform, so shadow offsets and blur are given in
device units: pass shadow_scale=2 when drawing into a 2x bitmap.
"""

from typing import Any

from AppKit import (
    NSBezierPath,
    NSColor,
    NSFont,
    NSFontAttributeName,
    NSFontWeightSemibold,
    NSForegroundColorAttributeName,
    NSGradient,
    NSGraphicsContext,
    NSLineCapStyleRound,
    NSLineJoinStyleRound,
    NSShadow,
    NSStringDrawingUsesLineFragmentOrigin,
)
from Foundation import NSString

from context_shot.core.annotations import (
    BubblePlacement,
    Highlight,
    Shape,
    handle_points,
    hex_to_rgb,
    loop_points,
    place_bubble,
    place_note,
)
from context_shot.core.geometry import Point, Rect

STROKE_WIDTH = 4.0
CORNER_RADIUS = 8.0
HANDLE_RADIUS = 4.5

FONT_SIZE = 14.0
BUBBLE_MAX_TEXT_WIDTH = 260.0
BUBBLE_MIN_TEXT_WIDTH = 24.0
BUBBLE_PADDING_X = 10.0
BUBBLE_PADDING_Y = 7.0
BUBBLE_RADIUS = 10.0
BUBBLE_GAP = 12.0
BUBBLE_TAIL_HALF_WIDTH = 7.0
BUBBLE_BORDER = 2.0
PLACEHOLDER = "Add a comment"

PAPER_TOP = "#FFFFFF"
PAPER_BOTTOM = "#E4EAF7"
BRAND_BLUE = "#2B6EF2"


def ns_color(hex_value: str, alpha: float = 1.0) -> Any:
    r, g, b = hex_to_rgb(hex_value)
    return NSColor.colorWithSRGBRed_green_blue_alpha_(r, g, b, alpha)


def comment_font() -> Any:
    return NSFont.systemFontOfSize_weight_(FONT_SIZE, NSFontWeightSemibold)


def comment_attributes(hex_value: str) -> dict:
    return {
        NSFontAttributeName: comment_font(),
        NSForegroundColorAttributeName: ns_color(hex_value),
    }


def _ns_rect(r: Rect) -> tuple:
    return ((r.x, r.y), (r.width, r.height))


def _set_soft_shadow(shadow_scale: float, blur: float = 3.0, alpha: float = 0.35):
    shadow = NSShadow.alloc().init()
    # Negative height is down on screen: shadows ignore the flipped transform.
    shadow.setShadowOffset_((0, -1.0 * shadow_scale))
    shadow.setShadowBlurRadius_(blur * shadow_scale)
    shadow.setShadowColor_(NSColor.colorWithWhite_alpha_(0, alpha))
    shadow.set()


def highlight_path(h: Highlight) -> Any:
    r = h.rect
    if h.shape is Shape.RECTANGLE:
        radius = min(CORNER_RADIUS, r.width / 3, r.height / 3)
        path = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
            _ns_rect(r), radius, radius
        )
    else:
        points = loop_points(r)
        path = NSBezierPath.bezierPath()
        path.moveToPoint_((points[0].x, points[0].y))
        for p in points[1:]:
            path.lineToPoint_((p.x, p.y))
    path.setLineWidth_(STROKE_WIDTH)
    path.setLineCapStyle_(NSLineCapStyleRound)
    path.setLineJoinStyle_(NSLineJoinStyleRound)
    return path


def draw_highlight(h: Highlight, shadow_scale: float = 1.0) -> None:
    NSGraphicsContext.saveGraphicsState()
    _set_soft_shadow(shadow_scale)
    ns_color(h.color.hex).setStroke()
    highlight_path(h).stroke()
    NSGraphicsContext.restoreGraphicsState()


def draw_handles(h: Highlight) -> None:
    """Resize handles around the selected highlight (on screen only)."""
    color = ns_color(h.color.hex)
    if h.shape is Shape.CIRCLE:
        box = NSBezierPath.bezierPathWithRect_(_ns_rect(h.rect))
        box.setLineWidth_(1.0)
        box.setLineDash_count_phase_([4.0, 3.0], 2, 0)
        NSColor.colorWithWhite_alpha_(1, 0.8).setStroke()
        box.stroke()
    for p in handle_points(h.rect).values():
        d = HANDLE_RADIUS * 2
        dot = NSBezierPath.bezierPathWithOvalInRect_(
            ((p.x - HANDLE_RADIUS, p.y - HANDLE_RADIUS), (d, d))
        )
        NSColor.whiteColor().setFill()
        dot.fill()
        color.setStroke()
        dot.setLineWidth_(1.5)
        dot.stroke()


def draw_dashed_outline(rect: Rect) -> None:
    """Marks a selected note (on screen only); notes have no resize handles."""
    path = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
        _ns_rect(rect.inset(-4, -4)), BUBBLE_RADIUS + 4, BUBBLE_RADIUS + 4
    )
    path.setLineWidth_(1.0)
    path.setLineDash_count_phase_([4.0, 3.0], 2, 0)
    NSColor.colorWithWhite_alpha_(1, 0.85).setStroke()
    path.stroke()


def measure_text(text: str) -> tuple[float, float]:
    """Size of the wrapped comment text."""
    s = NSString.stringWithString_(text or PLACEHOLDER)
    bounds = s.boundingRectWithSize_options_attributes_context_(
        (BUBBLE_MAX_TEXT_WIDTH, 10_000),
        NSStringDrawingUsesLineFragmentOrigin,
        {NSFontAttributeName: comment_font()},
        None,
    )
    width = max(min(bounds.size.width, BUBBLE_MAX_TEXT_WIDTH), BUBBLE_MIN_TEXT_WIDTH)
    return float(width) + 1, float(bounds.size.height) + 1


def bubble_placement(h: Highlight, bounds: Rect, text: str | None = None):
    """Where h's comment bubble goes inside bounds. text overrides h.comment."""
    tw, th = measure_text(h.comment if text is None else text)
    width, height = tw + 2 * BUBBLE_PADDING_X, th + 2 * BUBBLE_PADDING_Y
    if h.note:
        return place_note(Point(h.rect.x, h.rect.y), width, height, bounds)
    return place_bubble(h.rect, width, height, bounds, BUBBLE_GAP)


def bubble_text_rect(placement: BubblePlacement) -> Rect:
    return placement.rect.inset(BUBBLE_PADDING_X, BUBBLE_PADDING_Y)


def _bubble_path(placement: BubblePlacement) -> Any:
    r = placement.rect
    x, y, w, h = r.x, r.y, r.width, r.height
    radius = min(BUBBLE_RADIUS, w / 2, h / 2)
    tx = placement.tail_x
    tw = BUBBLE_TAIL_HALF_WIDTH
    th = BUBBLE_GAP - 2
    p = NSBezierPath.bezierPath()
    p.moveToPoint_((x + radius, y))
    if placement.tail == "up":
        p.lineToPoint_((tx - tw, y))
        p.lineToPoint_((tx, y - th))
        p.lineToPoint_((tx + tw, y))
    p.appendBezierPathWithArcFromPoint_toPoint_radius_(
        (x + w, y), (x + w, y + h), radius
    )
    p.appendBezierPathWithArcFromPoint_toPoint_radius_(
        (x + w, y + h), (x, y + h), radius
    )
    if placement.tail == "down":
        p.lineToPoint_((tx + tw, y + h))
        p.lineToPoint_((tx, y + h + th))
        p.lineToPoint_((tx - tw, y + h))
    p.appendBezierPathWithArcFromPoint_toPoint_radius_((x, y + h), (x, y), radius)
    p.appendBezierPathWithArcFromPoint_toPoint_radius_((x, y), (x + w, y), radius)
    p.closePath()
    p.setLineJoinStyle_(NSLineJoinStyleRound)
    p.setLineWidth_(BUBBLE_BORDER)
    return p


def draw_bubble(
    h: Highlight,
    placement: BubblePlacement,
    draw_text: bool = True,
    shadow_scale: float = 1.0,
) -> None:
    """A paper bubble in the highlight's color, connected to it by its tail."""
    path = _bubble_path(placement)
    NSGraphicsContext.saveGraphicsState()
    _set_soft_shadow(shadow_scale, blur=6.0, alpha=0.3)
    NSColor.whiteColor().setFill()
    path.fill()
    NSGraphicsContext.restoreGraphicsState()

    gradient = NSGradient.alloc().initWithStartingColor_endingColor_(
        ns_color(PAPER_TOP), ns_color(PAPER_BOTTOM)
    )
    gradient.drawInBezierPath_angle_(path, 90)
    ns_color(h.color.hex).setStroke()
    path.stroke()

    if draw_text and h.comment:
        NSString.stringWithString_(h.comment).drawWithRect_options_attributes_context_(
            _ns_rect(bubble_text_rect(placement)),
            NSStringDrawingUsesLineFragmentOrigin,
            comment_attributes(h.color.hex),
            None,
        )


def draw_annotations(
    highlights: list[Highlight],
    bounds: Rect,
    shadow_scale: float = 1.0,
    editing: Highlight | None = None,
    editing_text: str | None = None,
) -> None:
    """All highlights, then all bubbles, so no highlight covers a comment."""
    for h in highlights:
        if not h.note:
            draw_highlight(h, shadow_scale)
    for h in highlights:
        if h is editing:
            draw_bubble(
                h,
                bubble_placement(h, bounds, editing_text),
                draw_text=False,
                shadow_scale=shadow_scale,
            )
        elif h.comment:
            draw_bubble(h, bubble_placement(h, bounds), shadow_scale=shadow_scale)
