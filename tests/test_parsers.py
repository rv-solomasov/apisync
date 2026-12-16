import pandas as pd
import pytest

from apisync.parsers.parsers import PandasParser, create_parser


def test_pandas_parser_returns_dataframe():
    data = [{"id": 1, "name": "a"}, {"id": 2, "name": "b"}]

    result = PandasParser().parse(data)

    assert isinstance(result, pd.DataFrame)
    assert list(result.columns) == ["id", "name"]
    assert len(result) == 2


def test_create_parser_unknown_type_raises():
    with pytest.raises(ValueError, match="Unknown parser type"):
        create_parser(parser_type="nope")
