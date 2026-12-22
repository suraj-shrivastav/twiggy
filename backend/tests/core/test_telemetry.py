import json
import logging

from app.core.telemetry import JsonFormatter, trace_id_var


def render(**fields):
    record = logging.makeLogRecord({"msg": "event", "levelname": "INFO", "fields": fields})
    return json.loads(JsonFormatter().format(record))


def test_log_line_carries_the_trace_id():
    token = trace_id_var.set("trace-abc")
    try:
        assert render()["trace_id"] == "trace-abc"
    finally:
        trace_id_var.reset(token)


def test_secrets_and_personal_fields_are_redacted_at_any_depth():
    line = render(
        authorization="Bearer abc",
        password="p",
        address="12 Road",
        allergens=["egg"],
        nested={"confirmation_id": "c", "high_value_challenge": "h", "token": "t"},
        status_code=200,
    )
    assert "abc" not in json.dumps(line) and "12 Road" not in json.dumps(line)
    assert line["nested"] == {
        "confirmation_id": "[redacted]",
        "high_value_challenge": "[redacted]",
        "token": "[redacted]",
    }
    assert line["allergens"] == "[redacted]"
    assert line["status_code"] == 200
