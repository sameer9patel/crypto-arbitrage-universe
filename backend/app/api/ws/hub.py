"""
WebSocket Hub - Real-time Streaming Gateway
Broadcasts market data, live net spreads, order execution events, and risk states
to connected React clients with zero polling required.
"""

import asyncio
import json
from typing import Set, Dict, Any
from fastapi import WebSocket, WebSocketDisconnect
from app.services.event_bus import event_bus
from app.core.logging_config import logger

class WebSocketHub:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
        self._listener_task: Optional[asyncio.Task] = None

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"WebSocket client connected. Total clients: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)
        logger.info(f"WebSocket client disconnected. Total clients: {len(self.active_connections)}")

    async def broadcast(self, channel: str, data: Any):
        if not self.active_connections:
            return

        message = json.dumps({"channel": channel, "data": data})
        stale_clients = set()

        for connection in list(self.active_connections):
            try:
                await connection.send_text(message)
            except Exception:
                stale_clients.add(connection)

        for stale in stale_clients:
            self.disconnect(stale)

    async def start_event_listeners(self):
        """Subscribe WebSocket hub to internal event bus channels"""
        event_bus.subscribe("spread_engine.opportunity", lambda d: self.broadcast("spreads", d))
        event_bus.subscribe("execution.pnl", lambda d: self.broadcast("executions", d))
        event_bus.subscribe("risk.kill_switch", lambda d: self.broadcast("risk_kill_switch", d))
        event_bus.subscribe("risk.circuit_breaker", lambda d: self.broadcast("risk_circuit_breaker", d))
        event_bus.subscribe("balance.update", lambda d: self.broadcast("balances", d))
        event_bus.subscribe("risk.orphan", lambda d: self.broadcast("orphans", d))
        logger.info("WebSocketHub event listeners active.")

ws_hub = WebSocketHub()
