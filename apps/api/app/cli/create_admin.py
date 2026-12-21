from __future__ import annotations

import argparse
import getpass as getpass
import sys

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.engine import dispose_engine, get_engine
from app.db.models import User


def create_admin(session: Session, email: str, full_name: str, password: str) -> User:
    email = email.strip().lower()
    full_name = full_name.strip()

    try:
        email = validate_email(email, check_deliverability=False).normalized
    except EmailNotValidError as exc:
        raise ValueError("Enter a valid email address.") from exc
    if len(full_name) < 2:
        raise ValueError("name must contain at least 2 characters")
    if len(password) < 12:
        raise ValueError("password must be at least 12 characters")

    existing = session.execute(
        select(User).where(func.lower(User.email) == email)
    ).scalar_one_or_none()
    if existing is not None:
        raise ValueError("An account with that email already exists.")

    user = User(
        email=email,
        full_name=full_name,
        password_hash=hash_password(password),
        role="admin",
    )
    session.add(user)
    return user


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create an administrator account")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--password", dest="password")
    parser.add_argument("--password-stdin", action="store_true")
    args = parser.parse_args(argv)

    password = args.password
    if args.password_stdin:
        password = sys.stdin.readline().strip()
    elif password is None:
        first = getpass.getpass("Password: ")
        second = getpass.getpass("Confirm password: ")
        if first != second:
            print("Passwords do not match.", file=sys.stderr)
            return 1
        password = first
    if password is None:
        print("A password is required.", file=sys.stderr)
        return 1

    try:
        with Session(get_engine()) as session:
            user = create_admin(session, args.email, args.name, password)
            session.commit()
            created_email = user.email
    except (ValueError, SQLAlchemyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    finally:
        dispose_engine()

    print(f"Created admin {created_email}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
