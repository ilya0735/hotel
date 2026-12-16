import pytest

from app.core.security import hash_password, verify_password


PASSWORD = "example-test-password"


@pytest.fixture(scope="module")
def hashed_password() -> str:
    return hash_password(PASSWORD)


def test_hash_password(hashed_password):
    assert isinstance(hashed_password, str)
    assert hashed_password
    assert hashed_password != PASSWORD


def test_verify_correct_password(hashed_password):
    assert verify_password(PASSWORD, hashed_password) is True


def test_verify_wrong_password(hashed_password):
    assert verify_password("wrong-test-password", hashed_password) is False
