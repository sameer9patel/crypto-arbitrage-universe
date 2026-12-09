"""
Internal Async Event Bus & Redis Queue Abstraction
Provides decoupled publish/subscribe for market data, spread opportunities, and execution events.
"""

import asyncio
import json
from typing import Dict, List, Callable, Coroutine, Any, Optional
import redis.asyncio as aioredis
from app.core.config import settings
from app.core.logging_config import logger

class EventBus:
    def __init__(self):
        self._subscribers: Dict[str, List[Callable[[Any], Coroutine[Any, Any, None]]]] = {}
        self._redis_client: Optional[aioredis.Redis] = None
        self._use_redis = False

    async def initialize(self):
        try:
            self._redis_client = aioredis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_timeout=2.0
            )
            await self._redis_client.ping()
            self._use_redis = True
            logger.info("EventBus connected to Redis.")
        except Exception as e:
            logger.warning(f"EventBus Redis connection unavailable ({e}). Falling back to fast in-memory event bus.")
            self._use_redis = False

    def subscribe(self, topic: str, handler: Callable[[Any], Coroutine[Any, Any, None]]):
        if topic not in self._subscribers:
            self._subscribers[topic] = []
        self._subscribers[topic].append(handler)

    async def publish(self, topic: str, message: Any):
        # 1. Local async in-memory dispatch (sub-millisecond latency)
        if topic in self._subscribers:
            tasks = [asyncio.create_task(h(message)) for h in self._subscribers[topic]]
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)

        # 2. Redis publish for external workers (if connected)
        if self._use_redis and self._redis_client:
            try:
                payload = json.dumps(message) if not isinstance(message, str) else message
                await self._redis_client.publish(topic, payload)
            except Exception as e:
                logger.debug(f"Redis publish error for {topic}: {e}")

    async def close(self):
        if self._redis_client:
            await self._redis_client.aclose()

event_bus = EventBus()
