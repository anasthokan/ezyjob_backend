"""Reusable page-number pagination with a stable meta contract."""

from rest_framework.pagination import PageNumberPagination
from rest_framework.request import Request

from apps.core.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from apps.core.responses import build_pagination_meta, paginated_response


class StandardPageNumberPagination(PageNumberPagination):
    page_size = DEFAULT_PAGE_SIZE
    page_query_param = "page"
    page_size_query_param = "page_size"
    max_page_size = MAX_PAGE_SIZE

    def get_page_size(self, request):
        raw = request.query_params.get(self.page_size_query_param)
        if raw is None:
            raw = request.query_params.get("pageSize")
        if raw is not None:
            try:
                return min(max(int(raw), 1), self.max_page_size)
            except (TypeError, ValueError):
                pass
        return self.page_size

    def get_pagination_meta(self) -> dict:
        page_size = self.get_page_size(self.request) or self.page_size
        return build_pagination_meta(
            page=self.page.number,
            page_size=page_size,
            total_records=self.page.paginator.count,
        )

    def get_paginated_response(
        self, data, message: str = "Records retrieved successfully."
    ):
        meta = self.get_pagination_meta()
        pagination = meta["pagination"]
        return paginated_response(
            data=data,
            page=pagination["page"],
            page_size=pagination["page_size"],
            total_records=pagination["total_records"],
            message=message,
        )

    def paginate_queryset(self, queryset, request: Request, view=None):
        return super().paginate_queryset(queryset, request, view=view)
