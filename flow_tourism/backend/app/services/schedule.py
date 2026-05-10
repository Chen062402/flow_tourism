from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.forecast import Forecast
from app.services.realtime import get_heat_snapshot


async def generate_schedule() -> dict:
    snapshot = await get_heat_snapshot()
    overall = snapshot["overall"]
    items = []
    async with SessionLocal() as session:
        result = await session.execute(
            select(Forecast).order_by(Forecast.target_date.desc()).limit(1)
        )
        latest = result.scalar_one_or_none()
        if latest and latest.predicted_visitors > 0:
            items.append({
                "title": "预测结果提醒",
                "desc": "预测已生成，建议结合实时客流动态调整资源配置",
                "priority": "中",
                "effect": "提升调度决策响应"}
            )
    # 核心规则：整体饱和度达到阈值时，优先扩展入口能力
    if overall >= 75:
        items.append({
            "title": "增开入口通道",
            "desc": "高峰时段新增2个检票口，提升入园效率",
            "priority": "高",
            "effect": "入口排队缩短约18%"
        })
    # 核心规则：无论高峰与否，关键动线保持引导与餐饮支撑
    items.append({
        "title": "增加引导员",
        "desc": "观景台与主入口增派5名引导员",
        "priority": "中",
        "effect": "分流效率提升12%"
    })
    items.append({
        "title": "餐饮备货调整",
        "desc": "午间餐饮区准备额外30%库存",
        "priority": "中",
        "effect": "减少排队拥堵"
    })
    return {"items": items}
