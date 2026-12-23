from apps.core.responses import (
    build_error_payload,
    build_pagination_meta,
    build_success_payload,
)


def test_success_payload_shape():
    payload = build_success_payload(data={"service_name": "ezyjob"}, message="ok")
    assert payload["success"] is True
    assert payload["message"] == "ok"
    assert payload["data"] == {"service_name": "ezyjob"}
    assert payload["meta"] is None
    assert payload["errors"] is None
    assert "request_id" in payload


def test_error_payload_shape():
    payload = build_error_payload(
        message="Validation failed.",
        errors=[
            {"field": "email", "code": "required", "detail": "This field is required."}
        ],
    )
    assert payload["success"] is False
    assert payload["data"] is None
    assert payload["errors"][0]["field"] == "email"


def test_pagination_meta_shape():
    meta = build_pagination_meta(page=1, page_size=20, total_records=100)
    pagination = meta["pagination"]
    assert pagination == {
        "page": 1,
        "page_size": 20,
        "total_records": 100,
        "total_pages": 5,
        "has_next": True,
        "has_previous": False,
    }
