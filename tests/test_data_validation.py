import numpy as np
import pandas as pd
import pytest

from data_validation import nonnegative_numeric


def test_valid_numeric_and_missing():
    result = nonnegative_numeric(pd.Series(["12.5", 0, None, np.nan]))
    assert result.iloc[:2].tolist() == [12.5, 0]
    assert result.iloc[2:].isna().all()


@pytest.mark.parametrize("value", ["bad", "12 GPUs", "", -1, "-0.5", np.inf, -np.inf, "NaN"])
def test_invalid_numeric(value):
    with pytest.raises(ValueError, match="capacity"):
        nonnegative_numeric(pd.Series([value]), field="capacity")
