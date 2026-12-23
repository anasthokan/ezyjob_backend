"""Shared DRF mixins for envelope responses and user-owned records."""

from __future__ import annotations

from rest_framework import status
from rest_framework.exceptions import NotFound

from apps.core.responses import created_response, success_response


class EnvelopeMixin:
    list_message = "Records retrieved successfully."
    retrieve_message = "Record retrieved successfully."
    create_message = "Resource created successfully."
    update_message = "Resource updated successfully."
    delete_message = "Resource deleted successfully."

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page if page is not None else queryset, many=True)
        if page is not None:
            return self.get_paginated_response(serializer.data, message=self.list_message)
        return success_response(data=serializer.data, message=self.list_message)

    def retrieve(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.get_object())
        return success_response(data=serializer.data, message=self.retrieve_message)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return created_response(data=serializer.data, message=self.create_message)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        serializer = self.get_serializer(self.get_object(), data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return success_response(data=serializer.data, message=self.update_message)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.perform_destroy(instance)
        return success_response(data={}, message=self.delete_message)


class OwnedQuerySetMixin:
    """Limit a queryset to the authenticated user."""

    owner_field = "user"
    lookup_field = "public_id"
    lookup_url_kwarg = "public_id"

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.filter(**{self.owner_field: self.request.user})


class PublicIdLookupMixin:
    lookup_field = "public_id"
    lookup_url_kwarg = "public_id"

    def get_object(self):
        queryset = self.filter_queryset(self.get_queryset())
        lookup_url_kwarg = self.lookup_url_kwarg or self.lookup_field
        lookup_value = self.kwargs.get(lookup_url_kwarg)
        try:
            return queryset.get(**{self.lookup_field: lookup_value})
        except queryset.model.DoesNotExist as exc:
            raise NotFound() from exc


def ok(data=None, message="Operation completed successfully.", http_status=status.HTTP_200_OK):
    return success_response(data=data, message=message, http_status=http_status)
