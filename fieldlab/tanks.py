"""Measure the inner rim shadow on a floating roof along parallel transects."""

import numpy as np
from PIL import Image


def shadow(image, cx, cy, radius, bearing, threshold=90):
    # Bearing points toward the sun, clockwise from image up.
    gray = np.asarray(image, float)
    params = [cx, cy, radius, bearing, threshold]
    if gray.ndim != 2 or not np.isfinite(params).all():
        raise ValueError("Check grayscale input and sun angles")
    if radius < 12 or not 0 < threshold < 255:
        raise ValueError("Invalid tank scale or threshold")
    if min(cx, cy, gray.shape[1] - 1 - cx, gray.shape[0] - 1 - cy) < radius:
        raise ValueError("Tank extends beyond image")
    a = np.deg2rad(bearing)
    sun = np.array([np.sin(a), -np.cos(a)])
    widths = []
    for offset in np.linspace(-0.45 * radius, 0.45 * radius, 15):
        half = np.sqrt(radius**2 - offset**2)
        axis = np.arange(half - 1, -half + 1, -1)
        x, y = np.rint(
            np.outer(sun, axis)
            + (np.array([cx, cy]) + offset * sun[::-1] * [1, -1])[:, None]
        ).astype(int)
        lit = gray[y, x] >= threshold
        # Require sustained light to tolerate isolated glints.
        edges = np.flatnonzero(lit[:-2] & lit[1:-1] & lit[2:])
        if edges.size:
            widths.append(float(edges[0] + 0.5))
    if len(widths) < 10:
        raise ValueError("Too few visible shadow boundaries")
    width = np.median(widths)
    return dict(
        pixels=width, valid=len(widths), mad_px=np.median(abs(np.array(widths) - width))
    )


def inspect(image, cx, cy, radius, metres_px, height, elevation, bearing, threshold=90):
    if (
        not np.isfinite([metres_px, height, elevation]).all()
        or min(height, metres_px) <= 0
        or not 0 < elevation < 90
    ):
        raise ValueError("Invalid sun elevation or dimensions")
    result = shadow(image, cx, cy, radius, bearing, threshold)
    width = result["pixels"]
    factor = metres_px * np.tan(np.deg2rad(elevation)) / height
    fill = 1 - width * factor
    if fill < 0:
        raise ValueError("Shadow exceeds tank height. Check geometry")
    return dict(**result, fill=fill, mad=result["mad_px"] * factor)


def cushing():
    import base64
    import io
    from pathlib import Path

    encoded = "".join((Path(__file__).parent / "data/aerial.b64").read_text().split())
    photo = Image.open(io.BytesIO(base64.b64decode(encoded))).convert("L")
    profiles = [
        [shadow(photo, x, y, 51, 100, t)["pixels"] for t in (150, 175, 200)]
        for x, y in [(258, 142), (128, 242)]
    ]
    return dict(photo=encoded, profiles=profiles)


def measure(path, *geometry):
    with Image.open(path) as photo:
        return inspect(photo.convert("L"), *geometry)


def example(rng):
    y, x = np.indices((101, 101)) - 50
    depth = y + np.sqrt(np.maximum(0, 45**2 - x * x))
    fills, returns = [], []
    for i in range(52):
        fraction = 0.55 + 0.24 * np.sin(i * 0.48) + rng.uniform(-0.08, 0.08)
        shadow = depth < (1 - fraction) * 40
        image = np.where(shadow, 42, 175) + rng.normal(0, 12, x.shape)
        fills.append(inspect(image, 50, 50, 45, 0.5, 20, 45, 0)["fill"] * 100)
        returns.append(-0.04 * (fraction * 100 - 55) + rng.normal(0, 2))
    return fills, returns
