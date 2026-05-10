from datetime import datetime, timedelta
import base64
from io import BytesIO

import qrcode
from sqlalchemy import select, text

from app.core.database import SessionLocal
from app.models.entry import Entrance
from app.models.qrcode import QrCodeRecord


def _build_qr_content(entrance_id: int, entrance_name: str, generated_at: datetime) -> str:
    timestamp = generated_at.strftime("%Y%m%d%H%M%S")
    return f"https://yourdomain.com/scan?e={entrance_id}&t={timestamp}"


def _build_qr_data_url(content: str) -> str:
    img = qrcode.make(content)
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    b64 = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


async def _ensure_qr_columns(session) -> None:
    try:
        if session.bind.dialect.name != "mysql":
            return
        result = await session.execute(text("SHOW COLUMNS FROM entrance"))
        columns = {row[0] for row in result.fetchall()}
        if "qr_code_url" not in columns:
            await session.execute(text("ALTER TABLE entrance ADD COLUMN qr_code_url TEXT DEFAULT NULL"))
        if "qr_code_content" not in columns:
            await session.execute(text("ALTER TABLE entrance ADD COLUMN qr_code_content TEXT DEFAULT NULL"))
        if "qr_code_generated_at" not in columns:
            await session.execute(text("ALTER TABLE entrance ADD COLUMN qr_code_generated_at DATETIME DEFAULT NULL"))
    except Exception:
        return


async def generate_qrcode(entrance_id: int) -> dict:
    async with SessionLocal() as session:
        await _ensure_qr_columns(session)
        entry = await session.get(Entrance, entrance_id)
        if not entry:
            return {}
        if entry.status == "停用":
            return {"error": "入口已停用"}
        generated_at = datetime.utcnow()
        expire_time = generated_at + timedelta(hours=24)
        payload = _build_qr_content(entry.entrance_id, entry.entrance_name, generated_at)
        exists = await session.execute(select(QrCodeRecord).where(QrCodeRecord.payload == payload))
        if exists.scalar_one_or_none():
            generated_at = datetime.utcnow()
            expire_time = generated_at + timedelta(hours=24)
            payload = _build_qr_content(entry.entrance_id, entry.entrance_name, generated_at)
        qr_url = _build_qr_data_url(payload)
        entry.qr_code_content = payload
        entry.qr_code_url = qr_url
        entry.qr_code_generated_at = generated_at
        session.add(
            QrCodeRecord(
                entrance_id=entry.entrance_id,
                entrance_code=entry.entrance_name,
                payload=payload,
                expire_time=expire_time
            )
        )
        await session.commit()
        return {
            "payload": payload,
            "entrance_id": entry.entrance_id,
            "entrance_code": entry.entrance_name,
            "entrance_name": entry.entrance_name,
            "expire_time": expire_time.isoformat(),
            "qr_code_url": qr_url,
            "qr_code_content": payload,
            "qr_code_generated_at": generated_at.isoformat()
        }
