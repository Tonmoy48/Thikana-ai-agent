"""Promote a registered user to admin.

Usage: uv run python -m scripts.make_admin <email>
"""

import asyncio
import sys

from sqlalchemy import update

from app.db.session import SessionLocal, engine
from app.modules.users.models import Role, User


async def main(email: str) -> None:
    async with SessionLocal() as session:
        result = await session.execute(
            update(User)
            .where(User.email == email.strip().lower())
            .values(role=Role.ADMIN)
        )
        await session.commit()

    if result.rowcount:
        print(f"{email} is now an admin.")
    else:
        print(f"No user with email {email}. Register first.")

    await engine.dispose()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m scripts.make_admin <email>")
        sys.exit(1)
    asyncio.run(main(sys.argv[1]))