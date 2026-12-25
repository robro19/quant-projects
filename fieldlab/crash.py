"""Replay ordered ATM implied volatility snapshots in annual percentage points."""

import numpy as np

# Stylized scenario. These are not historical quotes.
SCENARIO = [
    [48, 51, 54],
    [52, 52, 54],
    [68, 55, 55],
    [90, 65, 58],
    [108, 74, 62],
    [93, 78, 66],
    [82, 73, 67],
    [75, 68, 65],
    [66, 64, 63],
    [60, 61, 62],
    [57, 59, 61],
    [55, 58, 60],
]


def replay(rows):
    iv = np.asarray(rows, float)
    if (
        iv.ndim != 2
        or iv.shape[1] != 3
        or len(iv) < 3
        or not np.isfinite(iv).all()
        or np.any(iv <= 0)
    ):
        raise ValueError(
            "Need positive 7, 30 and 90 day IV at three or more timestamps"
        )
    peaks = np.argmax(iv, axis=0)
    spread = iv[:, 0] - iv[:, 2]
    return dict(
        iv=iv.T,
        spread=spread,
        peak_lag=peaks - peaks[0],
        move=iv.max(axis=0) - iv[0],
        inverted=int((spread > 0).sum()),
    )
