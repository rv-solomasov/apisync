from apisync.outputs.outputs import ListOutput
from apisync.parsers.parsers import DummyParser


def test_flatten_list_data_nested():
    output = ListOutput(parser=DummyParser())

    result = output.flatten_list_data([1, [2, [3, [4]]], [], 5])

    assert result == [1, 2, 3, 4, 5]


def test_extract_dict_data_two_level_searchpath():
    output = ListOutput(parser=DummyParser(), json_searchpath=["data", "items"])
    payload = {"meta": {"page": 1}, "data": {"items": [{"id": 1}, {"id": 2}]}}

    result = output.extract_dict_data(payload)

    assert result == [{"id": 1}, {"id": 2}]
