import math


def wrap(angle):
    return math.atan2(math.sin(angle), math.cos(angle))


def vertices(x, y, heading, shape, size):
    """Absolute endpoints of each side, including the starting point at the end."""
    count = {'square': 4, 'triangle': 3}[shape]
    start = (x, y)
    points = []
    for side in range(count - 1):
        angle = heading + side * math.tau / count
        x += size * math.cos(angle)
        y += size * math.sin(angle)
        points.append((x, y))
    return points + [start]
