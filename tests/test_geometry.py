from context_shot.core.geometry import Point, Rect, clamp_point


def test_from_points_any_order():
    assert Rect.from_points(Point(10, 20), Point(4, 2)) == Rect(4, 2, 6, 18)


def test_moved_inside_keeps_size():
    bounds = Rect(0, 0, 100, 100)
    assert Rect(90, -5, 20, 20).moved_inside(bounds) == Rect(80, 0, 20, 20)
    assert Rect(10, 10, 20, 20).moved_inside(bounds) == Rect(10, 10, 20, 20)


def test_clipped_to():
    bounds = Rect(0, 0, 100, 100)
    assert Rect(-10, 50, 30, 80).clipped_to(bounds) == Rect(0, 50, 20, 50)
    assert Rect(200, 200, 10, 10).clipped_to(bounds).width == 0


def test_clamp_point():
    assert clamp_point(Point(-5, 150), Rect(0, 0, 100, 100)) == Point(0, 100)
