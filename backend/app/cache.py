import os
import json
import redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)

def get_cache(key: str):
    data = redis_client.get(key)
    return json.loads(data) if data else None

def set_cache(key: str, value, ttl: int = 300):
    redis_client.setex(key, ttl, json.dumps(value, default=str))

def invalidate_cache(key: str):
    redis_client.delete(key)