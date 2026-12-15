import numpy as np
import pandas as pd


def nonnegative_numeric(series, *, field=None):
    """Preserve missing values; reject malformed, infinite or negative values."""
    label = field or series.name or "value"
    converted = pd.to_numeric(series, errors="coerce")
    invalid = series.notna() & (converted.isna() | ~np.isfinite(converted) | (converted < 0))
    if invalid.any():
        raise ValueError(f"{label}: {int(invalid.sum())} invalid numeric value(s); expected finite nonnegative numbers or missing values")
    return converted
