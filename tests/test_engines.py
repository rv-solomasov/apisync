import logging

import aiohttp
from aiohttp import ClientConnectionError

from apisync.engines.engines import MultiRestEngine, RestEngine
from apisync.outputs.outputs import ListOutput
from apisync.parsers.parsers import DummyParser

URL = "https://api.example.test/objects"


def make_engine():
    return RestEngine(
        static_url=URL,
        param_name="id",
        param_range=[1, 2, 3],
        output=ListOutput(parser=DummyParser()),
    )


def make_multi_engine():
    return MultiRestEngine(
        url_list=[f"{URL}?id={i}" for i in (1, 2, 3)],
        output=ListOutput(parser=DummyParser()),
    )


async def test_three_params_give_three_records(mock_http):
    for i in (1, 2, 3):
        mock_http.get(f"{URL}?id={i}", status=200, payload={"id": i})

    engine = make_engine()
    await engine.gather_tasks()

    records = engine.show()
    assert len(records) == 3
    assert sorted(r["id"] for r in records) == [1, 2, 3]


def test_500_response_is_skipped(mock_http):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    mock_http.get(f"{URL}?id=2", status=500, body="Internal Server Error")
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_engine()
    engine.execute()  # must not raise

    records = engine.show()
    assert sorted(r["id"] for r in records) == [1, 3]


def test_connection_error_is_skipped(mock_http):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    mock_http.get(f"{URL}?id=2", exception=ClientConnectionError("Test Connection Refused"))
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_engine()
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


def capture_session_kwargs(monkeypatch):
    """Record the keyword arguments each aiohttp.ClientSession is created with."""
    captured = []
    real_session = aiohttp.ClientSession

    def recording_session(*args, **kwargs):
        captured.append(kwargs)
        return real_session(*args, **kwargs)  # still a real session

    monkeypatch.setattr(aiohttp, "ClientSession", recording_session)
    return captured


def test_timeout_is_skipped(mock_http):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    mock_http.get(f"{URL}?id=2", exception=TimeoutError("Test Timeout"))
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_engine()
    engine.execute()  # must not raise

    records = engine.show()
    assert sorted(r["id"] for r in records) == [1, 3]


def test_default_timeout():
    engine = make_engine()  # built without the timeout argument

    assert engine.timeout == 45


def test_custom_timeout_reaches_aiohttp(mock_http, monkeypatch):
    # aioresponses replaces the layer where aiohttp's timeout clock runs, so a real
    # timeout cannot fire here: check the value handed to aiohttp instead.
    session_kwargs = capture_session_kwargs(monkeypatch)
    for i in (1, 2, 3):
        mock_http.get(f"{URL}?id={i}", status=200, payload={"id": i})

    engine = RestEngine(
        static_url=URL,
        param_name="id",
        param_range=[1, 2, 3],
        output=ListOutput(parser=DummyParser()),
        timeout=17,
    )
    engine.execute()

    assert len(session_kwargs) == 1
    assert session_kwargs[0]["timeout"] == aiohttp.ClientTimeout(total=17)
    assert sorted(r["id"] for r in engine.show()) == [1, 2, 3]


def test_timeout_is_skipped_multirest(mock_http):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    mock_http.get(f"{URL}?id=2", exception=TimeoutError("Test Timeout"))
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_multi_engine()
    engine.execute()  # must not raise

    records = engine.show()
    assert sorted(r["id"] for r in records) == [1, 3]


def test_default_timeout_multirest():
    engine = make_multi_engine()  # built without the timeout argument

    assert engine.timeout == 45


def test_custom_timeout_reaches_aiohttp_multirest(mock_http, monkeypatch):
    # aioresponses replaces the layer where aiohttp's timeout clock runs, so a real
    # timeout cannot fire here: check the value handed to aiohttp instead.
    session_kwargs = capture_session_kwargs(monkeypatch)
    for i in (1, 2, 3):
        mock_http.get(f"{URL}?id={i}", status=200, payload={"id": i})

    engine = MultiRestEngine(
        url_list=[f"{URL}?id={i}" for i in (1, 2, 3)],
        output=ListOutput(parser=DummyParser()),
        timeout=17,
    )
    engine.execute()

    assert len(session_kwargs) == 1
    assert session_kwargs[0]["timeout"] == aiohttp.ClientTimeout(total=17)
    assert sorted(r["id"] for r in engine.show()) == [1, 2, 3]


def test_non_200_response_logged(mock_http, caplog):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    mock_http.get(f"{URL}?id=2", status=500, body="Internal Server Error")
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_engine()
    engine.execute()

    records = [r for r in caplog.records if r.name == "apisync.engines.engines"]
    assert len(records) == 1  # the two successful requests stay quiet
    record = records[0]
    assert record.levelno == logging.WARNING
    message = record.getMessage()
    assert "500" in message
    assert URL in message
    assert "id=2" in message


def test_non_200_response_logged_multirest(mock_http, caplog):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    mock_http.get(f"{URL}?id=2", status=500, body="Internal Server Error")
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_multi_engine()
    engine.execute()

    records = [r for r in caplog.records if r.name == "apisync.engines.engines"]
    assert len(records) == 1  # the two successful requests stay quiet
    record = records[0]
    assert record.levelno == logging.WARNING
    message = record.getMessage()
    assert "500" in message
    assert URL in message
    assert "id=2" in message


def test_timeout_logged(mock_http, caplog):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    mock_http.get(f"{URL}?id=2", exception=TimeoutError("Test Timeout"))
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_engine()
    engine.execute()  # must not raise

    records = [r for r in caplog.records if r.name == "apisync.engines.engines"]
    assert len(records) == 1  # the two successful requests stay quiet
    record = records[0]
    assert record.levelno == logging.WARNING
    message = record.getMessage()
    assert "TimeoutError" in message
    assert URL in message
    assert "id=2" in message


def test_timeout_logged_multirest(mock_http, caplog):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    mock_http.get(f"{URL}?id=2", exception=TimeoutError("Test Timeout"))
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_multi_engine()
    engine.execute()  # must not raise

    records = [r for r in caplog.records if r.name == "apisync.engines.engines"]
    assert len(records) == 1  # the two successful requests stay quiet
    record = records[0]
    assert record.levelno == logging.WARNING
    message = record.getMessage()
    assert "TimeoutError" in message
    assert URL in message
    assert "id=2" in message


def test_timeout_without_message_logged(mock_http, caplog):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    # a real aiohttp total timeout carries no message
    mock_http.get(f"{URL}?id=2", exception=TimeoutError())
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_engine()
    engine.execute()  # must not raise

    records = [r for r in caplog.records if r.name == "apisync.engines.engines"]
    assert len(records) == 1  # the two successful requests stay quiet
    record = records[0]
    assert record.levelno == logging.WARNING
    message = record.getMessage()
    assert "TimeoutError" in message
    assert "\n" not in message
    assert URL in message
    assert "id=2" in message


def test_timeout_without_message_logged_multirest(mock_http, caplog):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    # a real aiohttp total timeout carries no message
    mock_http.get(f"{URL}?id=2", exception=TimeoutError())
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_multi_engine()
    engine.execute()  # must not raise

    records = [r for r in caplog.records if r.name == "apisync.engines.engines"]
    assert len(records) == 1  # the two successful requests stay quiet
    record = records[0]
    assert record.levelno == logging.WARNING
    message = record.getMessage()
    assert "TimeoutError" in message
    assert "\n" not in message
    assert URL in message
    assert "id=2" in message


def test_connection_error_logged(mock_http, caplog):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    mock_http.get(f"{URL}?id=2", exception=ClientConnectionError("Test Connection Refused"))
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_engine()
    engine.execute()  # must not raise

    records = [r for r in caplog.records if r.name == "apisync.engines.engines"]
    assert len(records) == 1  # the two successful requests stay quiet
    record = records[0]
    assert record.levelno == logging.WARNING
    message = record.getMessage()
    assert "ClientConnectionError" in message
    assert "Test Connection Refused" in message
    assert URL in message
    assert "id=2" in message


def test_connection_error_logged_multirest(mock_http, caplog):
    mock_http.get(f"{URL}?id=1", status=200, payload={"id": 1})
    mock_http.get(f"{URL}?id=2", exception=ClientConnectionError("Test Connection Refused"))
    mock_http.get(f"{URL}?id=3", status=200, payload={"id": 3})

    engine = make_multi_engine()
    engine.execute()  # must not raise

    records = [r for r in caplog.records if r.name == "apisync.engines.engines"]
    assert len(records) == 1  # the two successful requests stay quiet
    record = records[0]
    assert record.levelno == logging.WARNING
    message = record.getMessage()
    assert "ClientConnectionError" in message
    assert "Test Connection Refused" in message
    assert URL in message
    assert "id=2" in message


async def test_check_auth_failure_logged(mock_http, caplog):
    mock_http.get(URL, status=401)

    engine = make_engine()
    async with aiohttp.ClientSession() as session:
        result = await engine.check_auth(session)

    assert result is False
    records = [r for r in caplog.records if r.name == "apisync.engines.engines"]
    assert len(records) == 1
    record = records[0]
    assert record.levelno == logging.WARNING
    message = record.getMessage()
    assert "401" in message
    assert URL in message


async def test_check_auth_success_is_quiet(mock_http, caplog):
    mock_http.get(URL, status=200, payload={})

    engine = make_engine()
    async with aiohttp.ClientSession() as session:
        result = await engine.check_auth(session)

    assert result is True
    assert [r for r in caplog.records if r.name == "apisync.engines.engines"] == []


async def test_check_auth_failure_logged_multirest(mock_http, caplog):
    mock_http.get(f"{URL}?id=1", status=401)

    engine = make_multi_engine()
    async with aiohttp.ClientSession() as session:
        result = await engine.check_auth(session)

    assert result is False
    records = [r for r in caplog.records if r.name == "apisync.engines.engines"]
    assert len(records) == 1
    record = records[0]
    assert record.levelno == logging.WARNING
    message = record.getMessage()
    assert "401" in message
    assert URL in message
    assert "id=1" in message


async def test_check_auth_success_is_quiet_multirest(mock_http, caplog):
    mock_http.get(f"{URL}?id=1", status=200, payload={})

    engine = make_multi_engine()
    async with aiohttp.ClientSession() as session:
        result = await engine.check_auth(session)

    assert result is True
    assert [r for r in caplog.records if r.name == "apisync.engines.engines"] == []


def test_request_kwargs_not_logged_multirest(mock_http, caplog):
    secret = "test-secret-token"
    mock_http.get(f"{URL}?id=1", status=500, body="Internal Server Error")

    engine = MultiRestEngine(
        url_list=[f"{URL}?id=1"],
        output=ListOutput(parser=DummyParser()),
        request_kwargs={"headers": {"Authorization": f"Bearer {secret}"}},
    )
    engine.execute()

    records = [r for r in caplog.records if r.name == "apisync.engines.engines"]
    assert len(records) == 1
    assert secret not in records[0].getMessage()
