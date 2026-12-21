import io
import sys
from typing import cast

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.cli import create_admin as cli
from app.cli.create_admin import create_admin
from app.core.security import verify_password
from tests.auth_helpers import API, new_email

pytestmark = pytest.mark.integration

GOOD_PASSWORD = "an-admin-password-1"


def _count(engine: Engine, email: str) -> int:
    with engine.connect() as connection:
        return cast(
            int,
            connection.execute(
                text("SELECT COUNT(*) FROM users WHERE email = :e AND role = 'admin'"), {"e": email}
            ).scalar_one(),
        )


def test_create_admin_builds_a_proper_admin(db_session: Session) -> None:
    email = new_email()
    user = create_admin(db_session, f"  {email.upper()} ", "  Ada Admin ", GOOD_PASSWORD)

    assert user.email == email
    assert user.full_name == "Ada Admin"
    assert user.role == "admin"
    assert user.password_hash.startswith("$argon2id$")
    assert verify_password(user.password_hash, GOOD_PASSWORD)


def test_duplicate_email_is_refused_ignoring_case(db_session: Session) -> None:
    email = new_email()
    create_admin(db_session, email, "First", GOOD_PASSWORD)
    with pytest.raises(ValueError, match="already exists"):
        create_admin(db_session, email.upper(), "Second", GOOD_PASSWORD)


def test_weak_input_is_refused(db_session: Session) -> None:
    with pytest.raises(ValueError, match="password"):
        create_admin(db_session, new_email(), "Admin", "short")
    with pytest.raises(ValueError, match="valid email"):
        create_admin(db_session, "not-an-email", "Admin", GOOD_PASSWORD)
    with pytest.raises(ValueError, match="name"):
        create_admin(db_session, new_email(), "   ", GOOD_PASSWORD)


def test_admin_can_sign_in(api: TestClient, db_engine: Engine) -> None:
    email = new_email()
    with Session(db_engine) as session:
        create_admin(session, email, "Ada Admin", GOOD_PASSWORD)
        session.commit()

    response = api.post(f"{API}/auth/login", json={"email": email, "password": GOOD_PASSWORD})
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "admin"


def test_command_reads_the_password_from_stdin(
    api: TestClient, db_engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    email = new_email()
    monkeypatch.setattr(sys, "stdin", io.StringIO(GOOD_PASSWORD + "\n"))

    code = cli.main(["--email", email, "--name", "Ada Admin", "--password-stdin"])

    assert code == 0
    assert _count(db_engine, email) == 1


def test_command_reports_errors_without_a_traceback(
    api: TestClient,
    db_engine: Engine,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("short\n"))
    code = cli.main(["--email", new_email(), "--name", "Ada", "--password-stdin"])

    assert code == 1
    assert "password" in capsys.readouterr().err


def test_command_refuses_mismatched_passwords(
    api: TestClient,
    db_engine: Engine,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    answers = iter([GOOD_PASSWORD, "something-else-entirely"])
    monkeypatch.setattr(cli.getpass, "getpass", lambda _prompt="": next(answers))
    email = new_email()

    code = cli.main(["--email", email, "--name", "Ada"])

    assert code == 1
    assert "do not match" in capsys.readouterr().err
    assert _count(db_engine, email) == 0
