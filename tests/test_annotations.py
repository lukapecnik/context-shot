import math

from context_shot.core.annotations import (
    Color,
    Shape,
    Tool,
    box_points,
    hex_to_rgb,
    hit_handle,
    hit_outline,
    loop_points,
    place_bubble,
    place_note,
    resize,
)
from context_shot.core.geometry import Point, Rect

RECT = Rect(100, 100, 200, 100)


def test_colors_match_design():
    assert Color.RED.hex == "#F0342A"
    assert Color.GREEN.hex == "#2FBF71"
    assert Color.BLUE.hex == "#2B6EF2"
    assert hex_to_rgb("#FF0080") == (1.0, 0.0, 128 / 255)


def test_hit_handle():
    assert hit_handle(RECT, Point(101, 99), 5) == "nw"
    assert hit_handle(RECT, Point(200, 200), 5) == "s"
    assert hit_handle(RECT, Point(200, 150), 5) is None


def test_hit_outline_rectangle_is_the_stroke_not_the_inside():
    assert hit_outline(Shape.RECTANGLE, RECT, Point(103, 150), 6)
    assert hit_outline(Shape.RECTANGLE, RECT, Point(200, 96), 6)
    assert not hit_outline(Shape.RECTANGLE, RECT, Point(200, 150), 6)
    assert not hit_outline(Shape.RECTANGLE, RECT, Point(50, 50), 6)


def test_hit_outline_circle():
    assert hit_outline(Shape.CIRCLE, RECT, Point(300, 150), 6)  # right edge
    assert hit_outline(Shape.CIRCLE, RECT, Point(200, 102), 6)  # top edge
    assert not hit_outline(Shape.CIRCLE, RECT, Point(200, 150), 6)  # center
    assert not hit_outline(Shape.CIRCLE, RECT, Point(102, 102), 6)  # bbox corner


def test_resize_corner_and_edge():
    assert resize(RECT, "se", 10, 20) == Rect(100, 100, 210, 120)
    assert resize(RECT, "n", 50, -10) == Rect(100, 90, 200, 110)
    assert resize(RECT, "w", 10, 0) == Rect(110, 100, 190, 100)


def test_resize_past_opposite_edge_flips():
    assert resize(RECT, "e", -250, 0) == Rect(50, 100, 50, 100)


def test_loop_overlaps_itself_and_stays_near_the_ellipse():
    points = loop_points(RECT)
    c = RECT.center
    angles = [math.atan2((p.y - c.y) / 50, (p.x - c.x) / 100) for p in points]
    total = sum(
        (b - a + math.pi) % (2 * math.pi) - math.pi
        for a, b in zip(angles, angles[1:], strict=False)
    )
    assert total > 2 * math.pi  # goes round more than once
    for p in points:
        d = math.hypot((p.x - c.x) / 100, (p.y - c.y) / 50)
        assert 0.9 < d < 1.1
    assert loop_points(RECT) == points  # deterministic


def test_bubble_below_when_it_fits():
    bounds = Rect(0, 0, 800, 600)
    placed = place_bubble(RECT, 120, 40, bounds, gap=12)
    assert placed.tail == "up"
    assert placed.rect == Rect(100, 212, 120, 40)
    assert placed.rect.x + 16 <= placed.tail_x <= placed.rect.right - 16


def test_bubble_above_when_no_room_below():
    bounds = Rect(0, 0, 800, 230)
    placed = place_bubble(RECT, 120, 40, bounds, gap=12)
    assert placed.tail == "down"
    assert placed.rect.bottom == 88


def test_bubble_inside_without_tail_when_nothing_fits():
    bounds = Rect(0, 0, 400, 220)
    placed = place_bubble(Rect(10, 10, 380, 200), 120, 40, bounds)
    assert placed.tail is None
    assert placed.rect.bottom == 220


def test_bubble_stays_inside_bounds_horizontally():
    bounds = Rect(0, 0, 400, 600)
    placed = place_bubble(Rect(350, 100, 40, 40), 200, 40, bounds)
    assert placed.rect.right == 400
    narrow = place_bubble(Rect(0, 0, 10, 10), 500, 40, Rect(0, 0, 100, 600))
    assert narrow.rect.width == 100


def test_note_bubble_starts_at_the_click():
    bounds = Rect(0, 0, 400, 300)
    placed = place_note(Point(50, 60), 120, 40, bounds)
    assert placed.rect == Rect(50, 60, 120, 40)
    assert placed.tail is None


def test_note_bubble_moves_inside_bounds():
    bounds = Rect(0, 0, 400, 300)
    assert place_note(Point(350, 290), 120, 40, bounds).rect == Rect(280, 260, 120, 40)
    assert place_note(Point(0, 0), 900, 40, bounds).rect.width == 400


def test_tools_combine_shape_and_comment():

    assert Tool.RECTANGLE_COMMENT.shape is Shape.RECTANGLE
    assert Tool.RECTANGLE_COMMENT.with_comment
    assert not Tool.CIRCLE.with_comment
    assert Tool.CIRCLE.label == "Circle"
    assert Tool.CIRCLE_COMMENT.label == "Circle with comment"
    for tool in Tool:
        assert Tool.of(tool.shape, tool.with_comment) is tool


def test_box_points_trace_the_rect_once_with_overlapping_ends():
    points = box_points(RECT)
    first, last = points[0], points[-1]
    # Both ends are on the top edge, the start just outside and the end just
    # inside, and the stroke runs on past where it started.
    assert first.y < RECT.y < last.y
    assert last.x > first.x
    for p in points:
        assert RECT.inset(-6, -6).contains(p)
        assert not RECT.inset(6, 6).contains(p)
    assert box_points(RECT) == points  # deterministic


def test_box_points_handle_tiny_rects():
    tiny = Rect(10, 10, 4, 4)
    points = box_points(tiny)
    assert all(tiny.inset(-2, -2).contains(p) for p in points)
