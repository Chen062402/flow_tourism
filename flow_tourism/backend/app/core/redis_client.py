import redis.asyncio as redis

from app.core.config import settings


async def get_redis():
    client = redis.Redis(host=settings.redis_host, port=settings.redis_port, db=settings.redis_db)
    try:
        yield client
    finally:
        await client.close()
