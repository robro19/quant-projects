"""Estimate quarterly earnings surprises from paired Landsat scenes."""

import numpy as np
from PIL import Image


def anomaly(thermal, quality, zones, minimum=0.6):
    """Zones 1 and 2 denote plant and control. Input arrays must be co-registered."""
    dn, qa, mask = map(np.asarray, (thermal, quality, zones))
    if dn.ndim != 2 or dn.shape != qa.shape or dn.shape != mask.shape:
        raise ValueError("Expected three aligned single-band rasters")
    clear = (dn > 0) & (dn <= 65535) & ((qa.astype(int) & 63) == 0)
    values = []
    for code in (1, 2):
        region = mask == code
        valid = clear & region
        if valid.sum() < max(3, minimum * region.sum()):
            raise ValueError("Insufficient clear pixels in zone " + str(code))
        values.append(np.median(dn[valid]) * 0.00341802 + 149)
    return values[0] - values[1]


def scene(thermal, qa, mask):
    return anomaly(*(np.array(Image.open(p)) for p in (thermal, qa, mask)))


def example(rng):
    y, x = np.indices((48, 64))
    plant = (abs(x - 28) < 10) & (abs(y - 23) < 8)
    zones = np.where(plant, 1, np.where(x > 45, 2, 0))
    signals, surprises = [], []
    for i in range(36):
        activity = rng.normal()
        temp = (
            291
            + 8 * np.sin(i * np.pi / 2)
            + (4 + activity) * plant
            + rng.normal(size=x.shape)
        )
        dn = np.rint((temp - 149) / 0.00341802)
        qa = 8 * (rng.random(x.shape) < 0.15)
        signals.append(anomaly(dn, qa, zones))
        surprises.append(1.4 * activity + rng.normal(0, 3))
    return signals, surprises
