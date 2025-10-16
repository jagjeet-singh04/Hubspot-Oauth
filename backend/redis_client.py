import os
import time
from typing import Optional

from kombu.utils.url import safequote

USE_IN_MEMORY = os.environ.get('USE_IN_MEMORY_STORE', 'false').lower() in ('1', 'true', 'yes')

_memory_store: dict[str, tuple[str, Optional[float]]] = {}
_warned_fallback = False

async def _mem_set(key: str, value: str, expire: Optional[int] = None):
    expires_at = time.time() + expire if expire else None
    _memory_store[key] = (value, expires_at)

async def _mem_get(key: str):
    item = _memory_store.get(key)
    if not item:
        return None
    value, expires_at = item
    if expires_at is not None and time.time() >= expires_at:
        try:
            del _memory_store[key]
        except KeyError:
            pass
        return None
    return value

async def _mem_del(key: str):
    try:
        del _memory_store[key]
    except KeyError:
        pass

def _warn_once():
    global _warned_fallback
    if not _warned_fallback:
        print('[redis_client] Redis not available or in-memory mode enabled; using in-memory store. Data will not persist and may not be shared across processes.')
        _warned_fallback = True

try:
    if not USE_IN_MEMORY:
        import redis.asyncio as redis  # type: ignore
        redis_host = safequote(os.environ.get('REDIS_HOST', 'localhost'))
        redis_client = redis.Redis(host=redis_host, port=6379, db=0)
    else:
        redis_client = None
except Exception:
    redis_client = None

async def add_key_value_redis(key, value, expire=None):
    if redis_client is None:
        _warn_once()
        return await _mem_set(key, value, expire)
    try:
        await redis_client.set(key, value)
        if expire:
            await redis_client.expire(key, expire)
    except Exception:
        _warn_once()
        return await _mem_set(key, value, expire)

async def get_value_redis(key):
    if redis_client is None:
        _warn_once()
        return await _mem_get(key)
    try:
        return await redis_client.get(key)
    except Exception:
        _warn_once()
        return await _mem_get(key)

async def delete_key_redis(key):
    if redis_client is None:
        _warn_once()
        return await _mem_del(key)
    try:
        await redis_client.delete(key)
    except Exception:
        _warn_once()
        return await _mem_del(key)
