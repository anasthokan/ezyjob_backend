import pytest
from django.contrib.auth import get_user_model

User = get_user_model()


@pytest.mark.django_db
def test_create_user_hashes_password_and_normalizes_email():
    user = User.objects.create_user(
        email="  Admin@Example.COM ", password="StrongPass123"
    )
    user.refresh_from_db()
    assert user.email == "admin@example.com"
    assert user.check_password("StrongPass123")
    assert user.password != "StrongPass123"
    assert user.is_staff is False
    assert user.is_superuser is False
    assert user.public_id is not None


@pytest.mark.django_db
def test_create_superuser_flags():
    admin = User.objects.create_superuser(
        email="ops@example.com", password="StrongPass123"
    )
    assert admin.is_staff is True
    assert admin.is_superuser is True
