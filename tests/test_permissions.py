import pytest
from fastapi import HTTPException

from app.db.models import User
from app.dependencies.permissions import require_admin, require_manager


def test_admin_access_allowed():
    admin = User(role="admin", is_active=True)

    assert require_admin(admin) is admin


def test_user_admin_access_denied():
    user = User(role="user", is_active=True)

    with pytest.raises(HTTPException) as error:
        require_admin(user)

    assert error.value.status_code == 403
    assert error.value.detail == "Недостаточно прав"


def test_manager_access_allowed():
    manager = User(role="manager", is_active=True)

    assert require_manager(manager) is manager
