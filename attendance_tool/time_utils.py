from __future__ import annotations

import pandas as pd


def minutes_diff(a, b) -> int:
    ta = pd.to_datetime(a)
    tb = pd.to_datetime(b)
    delta = abs((ta - tb).total_seconds())
    return int(round(delta / 60.0))

