import pytest
from pydantic import ValidationError

from api.models import RegisterRequest, ResetPasswordRequest


def test_registration_rejects_weak_or_invalid_credentials():
    with pytest.raises(ValidationError):
        RegisterRequest(email="not-an-email", name="User", password="short")
    with pytest.raises(ValidationError):
        RegisterRequest(email="user@example.com", name="   ", password="StrongPass123!")


def test_password_reset_rejects_short_passwords_and_tokens():
    with pytest.raises(ValidationError):
        ResetPasswordRequest(token="short", password="short")
