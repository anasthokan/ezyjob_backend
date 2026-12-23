"""Serializer fields that resolve records by public_id (and optional code)."""

from __future__ import annotations

import uuid

from django.core.exceptions import ObjectDoesNotExist
from rest_framework import serializers


class PublicIdRelatedField(serializers.RelatedField):
    default_error_messages = {
        "does_not_exist": "Invalid id.",
        "incorrect_type": "Invalid id.",
    }

    def __repr__(self):
        return f"{self.__class__.__name__}()"

    def to_representation(self, value):
        return str(value.public_id)

    def to_internal_value(self, data):
        if data in (None, ""):
            if self.required:
                self.fail("does_not_exist")
            return None
        queryset = self.get_queryset()
        try:
            uuid.UUID(str(data))
        except (ValueError, TypeError, AttributeError):
            if hasattr(queryset.model, "code"):
                try:
                    return queryset.get(code__iexact=str(data))
                except ObjectDoesNotExist:
                    self.fail("does_not_exist")
            self.fail("incorrect_type")
        try:
            return queryset.get(public_id=data)
        except (ObjectDoesNotExist, ValueError, TypeError):
            self.fail("does_not_exist")
