"""Points and rectangles in a top-left origin coordinate system (y grows down)."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Point:
    x: float
    y: float

    def offset(self, dx: float, dy: float) -> Point:
        return Point(self.x + dx, self.y + dy)


@dataclass(frozen=True, slots=True)
class Rect:
    x: float
    y: float
    width: float
    height: float

    @classmethod
    def from_points(cls, a: Point, b: Point) -> Rect:
        """The rectangle spanned by two corners, in any order."""
        return cls(min(a.x, b.x), min(a.y, b.y), abs(a.x - b.x), abs(a.y - b.y))

    @classmethod
    def from_edges(cls, left: float, top: float, right: float, bottom: float) -> Rect:
        return cls.from_points(Point(left, top), Point(right, bottom))

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def bottom(self) -> float:
        return self.y + self.height

    @property
    def center(self) -> Point:
        return Point(self.x + self.width / 2, self.y + self.height / 2)

    def contains(self, p: Point) -> bool:
        return self.x <= p.x <= self.right and self.y <= p.y <= self.bottom

    def inset(self, dx: float, dy: float) -> Rect:
        """Shrink by dx and dy on each side; negative values grow the rectangle."""
        return Rect(self.x + dx, self.y + dy, self.width - 2 * dx, self.height - 2 * dy)

    def offset(self, dx: float, dy: float) -> Rect:
        return Rect(self.x + dx, self.y + dy, self.width, self.height)

    def moved_inside(self, bounds: Rect) -> Rect:
        """Move without resizing so it lies inside bounds, as far as it fits."""
        x = min(max(self.x, bounds.x), bounds.right - self.width)
        y = min(max(self.y, bounds.y), bounds.bottom - self.height)
        return Rect(max(x, bounds.x), max(y, bounds.y), self.width, self.height)

    def clipped_to(self, bounds: Rect) -> Rect:
        """The part inside bounds (zero-sized if they do not overlap)."""
        left = min(max(self.x, bounds.x), bounds.right)
        top = min(max(self.y, bounds.y), bounds.bottom)
        right = min(max(self.right, bounds.x), bounds.right)
        bottom = min(max(self.bottom, bounds.y), bounds.bottom)
        return Rect(left, top, right - left, bottom - top)


def clamp_point(p: Point, bounds: Rect) -> Point:
    return Point(
        min(max(p.x, bounds.x), bounds.right), min(max(p.y, bounds.y), bounds.bottom)
    )
