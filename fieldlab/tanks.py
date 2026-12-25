"""Measure the inner rim shadow on a floating roof along parallel transects."""
import numpy as np
from PIL import Image


def inspect(image, cx, cy, radius, metres_px, height, elevation, bearing, threshold=90):
    # Bearing points toward the sun, clockwise from image up.
    gray = np.asarray(image, float)
    params = [cx, cy, radius, metres_px, height, elevation, bearing, threshold]
    if gray.ndim != 2 or not np.isfinite(params).all() or not 0 < elevation < 90:
        raise ValueError("Check grayscale input and sun angles")
    if min(height, metres_px) <= 0 or radius < 12 or not 0 < threshold < 255:
        raise ValueError("Invalid tank scale or threshold")
    if min(cx, cy, gray.shape[1]-1-cx, gray.shape[0]-1-cy) < radius:
        raise ValueError("Tank extends beyond image")
    a = np.deg2rad(bearing)
    sun = np.array([np.sin(a), -np.cos(a)])
    widths = []
    for offset in np.linspace(-.45*radius, .45*radius, 15):
        half = np.sqrt(radius**2 - offset**2)
        axis = np.arange(half-1, -half+1, -1)
        x, y = np.rint(np.outer(sun, axis) +
                       (np.array([cx, cy]) + offset*sun[::-1]*[1, -1])[:, None]).astype(int)
        lit = gray[y, x] >= threshold
        # Require sustained light to tolerate isolated glints.
        edges = np.flatnonzero(lit[:-2] & lit[1:-1] & lit[2:])
        if edges.size:
            widths.append(float(edges[0] + .5))
    if len(widths) < 10:
        raise ValueError("Too few visible shadow boundaries")
    width = np.median(widths)
    factor = metres_px * np.tan(np.deg2rad(elevation)) / height
    fill = 1 - width*factor
    if fill < 0:
        raise ValueError("Shadow exceeds tank height. Check geometry")
    return dict(fill=fill, pixels=width, valid=len(widths),
                mad=np.median(abs(np.array(widths)-width))*factor)


def measure(path, *geometry):
    with Image.open(path) as photo:
        return inspect(photo.convert("L"), *geometry)


def example(rng):
    y, x = np.indices((101, 101)) - 50
    depth = y + np.sqrt(np.maximum(0, 45**2-x*x))
    fills, returns = [], []
    for i in range(52):
        fraction = .55 + .24*np.sin(i*.48) + rng.uniform(-.08, .08)
        shadow = depth < (1-fraction)*40
        image = np.where(shadow, 42, 175) + rng.normal(0, 12, x.shape)
        fills.append(inspect(image, 50, 50, 45, .5, 20, 45, 0)['fill']*100)
        returns.append(-.04*(fraction*100-55) + rng.normal(0, 2))
    return fills, returns
