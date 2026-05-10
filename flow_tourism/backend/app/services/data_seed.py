from sqlalchemy import select, func, text

from app.core.database import SessionLocal
from app.models.entry import Entrance

DEFAULT_ENTRANCES = [
    {"entrance_name": "东入口", "status": "启用", "device_info": "capacity=9000"},
    {"entrance_name": "西入口", "status": "停用", "device_info": "capacity=7000"},
    {"entrance_name": "南入口", "status": "启用", "device_info": "capacity=6000"}
]


async def seed_data_if_empty():
    async with SessionLocal() as session:
        result = await session.execute(text("SHOW COLUMNS FROM entrance"))
        columns = {row[0] for row in result.fetchall()}
        if "qr_code_url" not in columns:
            await session.execute(text("ALTER TABLE entrance ADD COLUMN qr_code_url TEXT DEFAULT NULL"))
        if "qr_code_content" not in columns:
            await session.execute(text("ALTER TABLE entrance ADD COLUMN qr_code_content TEXT DEFAULT NULL"))
        if "qr_code_generated_at" not in columns:
            await session.execute(text("ALTER TABLE entrance ADD COLUMN qr_code_generated_at DATETIME DEFAULT NULL"))
        entrance_count = await session.execute(select(func.count()).select_from(Entrance))
        if entrance_count.scalar_one() == 0:
            session.add_all([Entrance(**payload) for payload in DEFAULT_ENTRANCES])

        await session.commit()
