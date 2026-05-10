from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.admin import AdminUser


async def ensure_default_admin():
    async with SessionLocal() as session:
        result = await session.execute(select(AdminUser).where(AdminUser.username == "admin"))
        admin = result.scalar_one_or_none()
        if admin:
            return
        admin = AdminUser(username="admin", password_hash=hash_password("admin123"), role="super")
        session.add(admin)
        await session.commit()
