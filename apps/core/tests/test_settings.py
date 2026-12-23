from datetime import timedelta

from django.conf import settings


def test_jwt_settings_are_environment_driven():
    assert settings.SIMPLE_JWT["USER_ID_FIELD"] == "public_id"
    assert settings.SIMPLE_JWT["USER_ID_CLAIM"] == "user_public_id"
    assert settings.SIMPLE_JWT["ROTATE_REFRESH_TOKENS"] is True
    assert settings.SIMPLE_JWT["BLACKLIST_AFTER_ROTATION"] is True
    assert settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"] == timedelta(minutes=15)
    assert settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"] == timedelta(days=7)


def test_rest_framework_uses_api_view_foundation():
    assert settings.REST_FRAMEWORK["EXCEPTION_HANDLER"] == (
        "apps.core.exception_handler.custom_exception_handler"
    )
    assert settings.REST_FRAMEWORK["DEFAULT_PAGINATION_CLASS"] == (
        "apps.core.pagination.StandardPageNumberPagination"
    )
    assert "JWTAuthentication" in str(
        settings.REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"]
    )
