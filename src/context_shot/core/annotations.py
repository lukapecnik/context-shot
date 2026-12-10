"""Highlights and comments, and the geometry to draw and edit them.

Coordinates are in points with the origin at the top-left of the capture.
"""

import math
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

from context_shot.core.geometry import Point, Rect


class Shape(StrEnum):
    RECTANGLE = "rectangle"
    CIRCLE = "circle"


class Tool(StrEnum):
    """What a drag draws: a shape, and whether typing a comment starts after it."""

    RECTANGLE_COMMENT = "rectangle-comment"
    CIRCLE_COMMENT = "circle-comment"
    RECTANGLE = "rectangle"
    CIRCLE = "circle"

    @property
    def shape(self) -> Shape:
        if self in (Tool.RECTANGLE, Tool.RECTANGLE_COMMENT):
            return Shape.RECTANGLE
        return Shape.CIRCLE

    @property
    def with_comment(self) -> bool:
        return self in (Tool.RECTANGLE_COMMENT, Tool.CIRCLE_COMMENT)

    @property
    def label(self) -> str:
        name = self.shape.value.capitalize()
        return f"{name} with comment" if self.with_comment else name

    @classmethod
    def of(cls, shape: Shape, with_comment: bool) -> Tool:
        if shape is Shape.RECTANGLE:
            return cls.RECTANGLE_COMMENT if with_comment else cls.RECTANGLE
        return cls.CIRCLE_COMMENT if with_comment else cls.CIRCLE


class Color(StrEnum):
    RED = "red"
    GREEN = "green"
    BLUE = "blue"

    @property
    def hex(self) -> str:
        """The value from DESIGN.md, used on screen and in the saved image."""
        return _COLOR_HEX[self]


_COLOR_HEX = {
    Color.RED: "#F0342A",
    Color.GREEN: "#2FBF71",
    Color.BLUE: "#2B6EF2",
}


def hex_to_rgb(value: str) -> tuple[float, float, float]:
    """'#RRGGBB' as red, green and blue from 0 to 1."""
    value = value.lstrip("#")
    r, g, b = (int(value[i : i + 2], 16) / 255 for i in (0, 2, 4))
    return r, g, b


@dataclass
class Highlight:
    """A highlight with an optional comment, or a standalone comment (a note).

    A note has no shape on screen: only its comment bubble is drawn, with its
    top-left corner at rect's origin. Its rect has no size.
    """

    shape: Shape
    color: Color
    rect: Rect
    comment: str = ""
    note: bool = False


# Handles for resizing, named by compass direction.
HANDLES = ("nw", "n", "ne", "e", "se", "s", "sw", "w")


def handle_points(rect: Rect) -> dict[str, Point]:
    cx, cy = rect.center.x, rect.center.y
    return {
        "nw": Point(rect.x, rect.y),
        "n": Point(cx, rect.y),
        "ne": Point(rect.right, rect.y),
        "e": Point(rect.right, cy),
        "se": Point(rect.right, rect.bottom),
        "s": Point(cx, rect.bottom),
        "sw": Point(rect.x, rect.bottom),
        "w": Point(rect.x, cy),
    }


def hit_handle(rect: Rect, p: Point, radius: float) -> str | None:
    """The handle within radius of p, if any."""
    for name, h in handle_points(rect).items():
        if math.hypot(h.x - p.x, h.y - p.y) <= radius:
            return name
    return None


def hit_outline(shape: Shape, rect: Rect, p: Point, tolerance: float) -> bool:
    """Whether p is on the highlight's stroke, give or take tolerance."""
    if shape is Shape.RECTANGLE:
        outer = rect.inset(-tolerance, -tolerance)
        inner = rect.inset(tolerance, tolerance)
        inside_inner = inner.width > 0 and inner.height > 0 and inner.contains(p)
        return outer.contains(p) and not inside_inner
    rx, ry = rect.width / 2, rect.height / 2
    if rx <= 0 or ry <= 0:
        return False
    c = rect.center
    d = math.hypot((p.x - c.x) / rx, (p.y - c.y) / ry)
    return abs(d - 1) * min(rx, ry) <= tolerance


def resize(rect: Rect, handle: str, dx: float, dy: float) -> Rect:
    """Drag one handle by dx, dy. Dragging past the opposite edge flips the rect."""
    left, top, right, bottom = rect.x, rect.y, rect.right, rect.bottom
    if "w" in handle:
        left += dx
    if "e" in handle:
        right += dx
    if "n" in handle:
        top += dy
    if "s" in handle:
        bottom += dy
    return Rect.from_edges(left, top, right, bottom)


def loop_points(rect: Rect, segments: int = 120) -> list[Point]:
    """A hand-drawn loop around rect, like a quick pen stroke.

    It goes round a little more than once, starting slightly outside the ellipse
    and ending slightly inside, so the ends overlap as in the app icon. It has
    no randomness, so the same rect always gives the same loop.
    """
    c = rect.center
    rx, ry = rect.width / 2, rect.height / 2
    start = math.radians(-115)
    sweep = 2 * math.pi + math.radians(28)
    points = []
    for i in range(segments + 1):
        t = i / segments
        a = start + sweep * t
        wobble = 1 + 0.02 * math.sin(3 * a + 0.7)
        spiral = 1.04 - 0.08 * t
        r = wobble * spiral
        points.append(Point(c.x + rx * r * math.cos(a), c.y + ry * r * math.sin(a)))
    return points


def _rounded_rect_point(
    rect: Rect, radius: float, s: float
) -> tuple[float, float, float, float]:
    """The point at arc length s along a rounded rect, going clockwise (y down)
    from the top-left end of the top edge, and its outward normal."""
    x0, y0, x1, y1 = rect.x, rect.y, rect.right, rect.bottom
    r = radius
    w, h = rect.width - 2 * r, rect.height - 2 * r
    arc = math.pi * r / 2
    # Each part: straight edges as (length, start, direction, normal), corners
    # as (length, center, start angle).
    parts = [
        ("line", w, (x0 + r, y0), (1, 0), (0, -1)),
        ("arc", arc, (x1 - r, y0 + r), -math.pi / 2),
        ("line", h, (x1, y0 + r), (0, 1), (1, 0)),
        ("arc", arc, (x1 - r, y1 - r), 0.0),
        ("line", w, (x1 - r, y1), (-1, 0), (0, 1)),
        ("arc", arc, (x0 + r, y1 - r), math.pi / 2),
        ("line", h, (x0, y1 - r), (0, -1), (-1, 0)),
        ("arc", arc, (x0 + r, y0 + r), math.pi),
    ]
    total = sum(part[1] for part in parts)
    s %= total
    for part in parts:
        length = part[1]
        if s <= length or part is parts[-1]:
            if part[0] == "line":
                (sx, sy), (dx, dy), normal = part[2], part[3], part[4]
                return sx + dx * s, sy + dy * s, normal[0], normal[1]
            (cx, cy), a0 = part[2], part[3]
            a = a0 + (s / r if r else 0.0)
            nx, ny = math.cos(a), math.sin(a)
            return cx + r * nx, cy + r * ny, nx, ny
        s -= length
    raise AssertionError("unreachable")


def box_points(
    rect: Rect, corner_radius: float = 10.0, segments: int = 160
) -> list[Point]:
    """A hand-drawn box around rect, the rectangle twin of loop_points.

    One stroke goes clockwise from near the top-left corner, round the rect and
    a little past where it started. It starts slightly outside the edge and
    ends slightly inside, so the ends overlap, and it wobbles a little. It has
    no randomness, so the same rect always gives the same box.
    """
    r = max(0.0, min(corner_radius, rect.width / 3, rect.height / 3))
    perimeter = 2 * (rect.width + rect.height - 4 * r) + 2 * math.pi * r
    short = min(rect.width, rect.height)
    drift = min(4.0, 0.06 * short)  # how far outside it starts and inside it ends
    wobble = min(1.5, 0.015 * short)
    start = 0.12 * max(rect.width - 2 * r, 0)
    sweep = perimeter * 1.1
    points = []
    for i in range(segments + 1):
        t = i / segments
        x, y, nx, ny = _rounded_rect_point(rect, r, start + sweep * t)
        out = drift * (1 - 2 * t) + wobble * math.sin(2 * math.pi * 3 * t + 0.7)
        points.append(Point(x + nx * out, y + ny * out))
    return points


TailSide = Literal["up", "down"]


@dataclass(frozen=True)
class BubblePlacement:
    """Where a comment bubble goes and which way its tail points."""

    rect: Rect
    tail: TailSide | None
    tail_x: float


def place_bubble(
    anchor: Rect, width: float, height: float, bounds: Rect, gap: float = 12
) -> BubblePlacement:
    """Place a bubble below the highlight, or above it, inside bounds.

    If it fits on neither side it goes inside bounds at the bottom, without a
    tail.
    """
    width = min(width, bounds.width)
    x = min(max(anchor.x, bounds.x), bounds.right - width)
    if anchor.bottom + gap + height <= bounds.bottom:
        y, tail = anchor.bottom + gap, "up"
    elif anchor.y - gap - height >= bounds.y:
        y, tail = anchor.y - gap - height, "down"
    else:
        y, tail = max(bounds.bottom - height, bounds.y), None
    rect = Rect(x, y, width, height)
    margin = min(16, width / 2)
    tail_x = min(max(anchor.center.x, rect.x + margin), rect.right - margin)
    return BubblePlacement(rect, tail, tail_x)


def place_note(
    origin: Point, width: float, height: float, bounds: Rect
) -> BubblePlacement:
    """A standalone comment's bubble: top-left corner at origin, without a tail,
    moved inside bounds if it would stick out."""
    width, height = min(width, bounds.width), min(height, bounds.height)
    rect = Rect(origin.x, origin.y, width, height).moved_inside(bounds)
    return BubblePlacement(rect, None, rect.center.x)
