"""Abstract model contracts."""

from apps.core.models import (
    PublicIdModel,
    SoftDeleteModel,
    TimeStampedModel,
    UserTrackingModel,
)


def test_base_models_are_abstract():
    assert TimeStampedModel._meta.abstract
    assert PublicIdModel._meta.abstract
    assert UserTrackingModel._meta.abstract
    assert SoftDeleteModel._meta.abstract
