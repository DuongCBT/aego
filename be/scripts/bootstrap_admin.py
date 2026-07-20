"""Create the first System Administrator account.

Passwords are Argon2id-hashed at the application layer, which is why this is a
script and not a seed migration (docs/05-database/05-migrations.md: seed data
never includes business data or credentials).

Usage (from be/, after `alembic upgrade head`):

    python scripts/bootstrap_admin.py --email admin@example.com \
        [--username admin] [--full-name "AEGO Administrator"] [--password ...]

The password can also come from the AEGO_ADMIN_PASSWORD environment variable;
if neither is given, the script prompts without echo. Idempotent: exits
cleanly if the email already exists.
"""

import argparse
import asyncio
import getpass
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from domain.entities.audit_log import AuditLog  # noqa: E402
from infrastructure.database.postgres.models import RoleModel, UserModel, WorkspaceModel  # noqa: E402
from infrastructure.database.postgres.session import async_session_factory  # noqa: E402
from infrastructure.repositories.postgres_audit_log_repository import (  # noqa: E402
    PostgresAuditLogRepository,
)
from infrastructure.security.password_hasher import hash_password  # noqa: E402

MIN_PASSWORD_LENGTH = 12  # docs/02-requirements/02-non-functional-requirements.md


async def bootstrap(email: str, username: str, full_name: str, password: str) -> int:
    async with async_session_factory() as session:
        existing = (
            await session.execute(select(UserModel).where(UserModel.email == email))
        ).scalar_one_or_none()
        if existing is not None:
            print(f"User {email} already exists - nothing to do.")
            return 0

        workspace = (
            await session.execute(
                select(WorkspaceModel).where(WorkspaceModel.name == "Default Workspace")
            )
        ).scalar_one_or_none()
        if workspace is None:
            print("Default Workspace not found. Run migrations first: alembic upgrade head")
            return 1

        role = (
            await session.execute(
                select(RoleModel).where(RoleModel.name == "System Administrator")
            )
        ).scalar_one_or_none()
        if role is None:
            print("Role 'System Administrator' not found. Run migrations first.")
            return 1

        user = UserModel(
            workspace_id=workspace.id,
            username=username,
            email=email,
            full_name=full_name,
            password_hash=hash_password(password),
            status="ACTIVE",
        )
        user.roles.append(role)
        session.add(user)
        await session.flush()

        await PostgresAuditLogRepository(session).add(
            AuditLog.record(user.id, "User", user.id, "USER_CREATED", {"bootstrap": True})
        )
        await session.commit()

        print(f"Created System Administrator {email} (workspace: {workspace.name})")
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Create the first AEGO administrator")
    parser.add_argument("--email", required=True)
    parser.add_argument("--username", default=None, help="defaults to the email local part")
    parser.add_argument("--full-name", default="AEGO Administrator")
    parser.add_argument("--password", default=None, help="or set AEGO_ADMIN_PASSWORD; prompted if absent")
    args = parser.parse_args()

    password = args.password or os.environ.get("AEGO_ADMIN_PASSWORD")
    if not password:
        password = getpass.getpass(f"Password for {args.email} (min {MIN_PASSWORD_LENGTH} chars): ")
    if len(password) < MIN_PASSWORD_LENGTH:
        print(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
        return 1

    username = args.username or args.email.split("@")[0]
    return asyncio.run(bootstrap(args.email, username, args.full_name, password))


if __name__ == "__main__":
    raise SystemExit(main())
