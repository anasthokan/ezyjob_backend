from apps.core.pagination import StandardPageNumberPagination
from apps.core.responses import build_pagination_meta


def test_default_and_max_page_size():
    pagination = StandardPageNumberPagination()
    assert pagination.page_size == 20
    assert pagination.max_page_size == 100
    assert pagination.page_size_query_param == "page_size"


def test_empty_result_pagination_meta():
    meta = build_pagination_meta(page=1, page_size=20, total_records=0)
    pagination = meta["pagination"]
    assert pagination["total_pages"] == 0
    assert pagination["has_next"] is False
    assert pagination["has_previous"] is False
