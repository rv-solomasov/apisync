from aiohttp import ClientConnectionError

from apisync.engines.engines import MultiRestEngine, RestEngine
from apisync.outputs.outputs import ListOutput
from apisync.parsers.parsers import DummyParser

URL = "https://api.example.test/objects"
URL_LIST = [f"{URL}?id={i}" for i in (1, 2, 3)]


def make_engine(param_range):
    return RestEngine(
        static_url=URL,
        param_name="id",
        param_range=param_range,
        output=ListOutput(parser=DummyParser()),
    )


def make_multi_engine():
    return MultiRestEngine(
        url_list=URL_LIST,
        output=ListOutput(parser=DummyParser()),
    )


async def test_three_params_give_three_records(mock_http):
    for i in (1, 2, 3):
        mock_http.get(f"{URL}?id={i}", status=200, payload={"id": i})

    engine = make_engine([1, 2, 3])
    await engine.gather_tasks()

    records = engine.show()
    assert len(records) == 3
    assert sorted(r["id"] for r in records) == [1, 2, 3]


def test_500_response_is_skipped(mock_http):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    mock_http.get(f"{URL}?id=2", status=500, body="Internal Server Error")
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_engine([1, 2, 3])
    engine.execute()  # must not raise

    records = engine.show()
    assert sorted(r["id"] for r in records) == [1, 3]


def test_connection_error_is_skipped(mock_http):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    mock_http.get(f"{URL}?id=2", exception=ClientConnectionError("Test Connection Refused"))
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_engine([1, 2, 3])
    engine.execute()  # must not raise

    records = engine.show()
    assert sorted(r["id"] for r in records) == [1, 3]


async def test_three_urls_give_three_records_multirest(mock_http):
    for i in (1, 2, 3):
        mock_http.get(f"{URL}?id={i}", status=200, payload={"id": i})

    engine = make_multi_engine()
    await engine.gather_tasks()

    records = engine.show()
    assert len(records) == 3
    assert sorted(r["id"] for r in records) == [1, 2, 3]


def test_500_response_is_skipped_multirest(mock_http):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    mock_http.get(f"{URL}?id=2", status=500, body="Internal Server Error")
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_multi_engine()
    engine.execute()  # must not raise

    records = engine.show()
    assert sorted(r["id"] for r in records) == [1, 3]


def test_connection_error_is_skipped_multirest(mock_http):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    mock_http.get(f"{URL}?id=2", exception=ClientConnectionError("Test Connection Refused"))
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_multi_engine()
    engine.execute()  # must not raise

    records = engine.show()
    assert sorted(r["id"] for r in records) == [1, 3]
