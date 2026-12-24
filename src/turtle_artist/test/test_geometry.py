import math
import pytest
from turtle_artist.geometry import vertices, wrap


@pytest.mark.parametrize('shape,n', [('square', 4), ('triangle', 3)])
def test_rotated_polygon(shape, n):
    start = (2.0, 3.0)
    points = [start] + vertices(*start, 0.7, shape, 2.5)
    assert len(points) == n + 1
    assert points[-1] == start
    assert points[1][0] == pytest.approx(2 + 2.5 * math.cos(0.7))
    for a, b in zip(points, points[1:]):
        assert math.dist(a, b) == pytest.approx(2.5)


def test_short_turn_across_pi():
    assert wrap(-math.pi + 0.1 - (math.pi - 0.1)) == pytest.approx(0.2)
