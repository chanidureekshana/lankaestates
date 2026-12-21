"""Create an admin account. Admins can never self-register through the API.

Interactive (asks for the password twice):

    docker compose exec api python -m app.cli.create_admin --email you@domain.com --name "Your Name"

From a secret store, with no prompt (OPS bootstrap):

    printf '%s' "$ADMIN_PASSWORD" | python -m app.cli.create_admin \\
        --email you@domain.com --name "Your Name" --password-stdin

The password is never accepted as a command-line argument, so it cannot leak into shell
history or process lists.
"""

import argparse
import getpass
import logging
import sys
from collections.abc import Sequence

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.security import hash_password
from app.db.engine import dispose_engine, get_engine
from app.db.models import User, UserRole

logger = logging.getLogger("app.cli")

MIN_PASSWORD_LENGTH = 10
MAX_PASSWORD_LENGTH = 128

_email_adapter: TypeAdapter[str] = TypeAdapter(EmailStr)


def create_admin(session: Session, email: str, full_name: str, password: str) -> User:
    """Validates and adds the admin. Flushes; the caller commits. Raises ValueError."""
    try:
        clean_email = str(_email_adapter.validate_python(email.strip())).lower()
    except ValidationError as exc:
        raise ValueError("That is not a valid email address.") from exc

    name = full_name.strip()
    if not name:
        raise ValueError("A name is required.")
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        raise ValueError(
            f"The password must be {MIN_PASSWORD_LENGTH} to {MAX_PASSWORD_LENGTH} characters long."
        )
    if session.execute(select(User.id).where(User.email == clean_email)).first() is not None:
        raise ValueError("An account with this email already exists.")

    user = User(
        email=clean_email,
        password_hash=hash_password(password),
        full_name=name,
        role=UserRole.admin.value,
    )
    session.add(user)
    session.flush()
    return user


def _read_password(from_stdin: bool) -> str:
    if from_stdin:
        return sys.stdin.readline().rstrip("\r\n")
    first = getpass.getpass("Password: ")
    if first != getpass.getpass("Repeat password: "):
        raise ValueError("The two passwords do not match.")
    return first


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create an admin account.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True, help="Full name")
    parser.add_argument(
        "--password-stdin", action="store_true", help="Read the password from standard input"
    )
    args = parser.parse_args(argv)

    configure_logging(get_settings().log_level)
    try:
        password = _read_password(args.password_stdin)
        try:
            with Session(get_engine()) as session:
                user = create_admin(session, args.email, args.name, password)
                session.commit()
                user_id = user.id
        finally:
            dispose_engine()
    except ValueError as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 1

    logger.info("admin_created", extra={"user_id": str(user_id)})
    sys.stdout.write(f"Admin created: {args.email.strip().lower()}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())