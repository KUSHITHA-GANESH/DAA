"""
WebSocket Handler - Real-time communication for live game updates.
Manages per-connection state and broadcasts steps via FastAPI WebSockets.
"""

import asyncio
import json
import logging
from typing import Dict, Any, Optional
from fastapi import WebSocket, WebSocketDisconnect

from game_engine import GameEngine

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages all active WebSocket connections."""

    def __init__(self):
        # Map session_id -> WebSocket
        self.active: Dict[str, WebSocket] = {}

    async def connect(self, session_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active[session_id] = websocket
        logger.info(f"WS connected: {session_id}")

    def disconnect(self, session_id: str):
        self.active.pop(session_id, None)
        logger.info(f"WS disconnected: {session_id}")

    async def send(self, session_id: str, data: Dict[str, Any]):
        ws = self.active.get(session_id)
        if ws:
            try:
                await ws.send_json(data)
            except Exception as e:
                logger.warning(f"Failed to send to {session_id}: {e}")
                self.disconnect(session_id)

    async def broadcast(self, data: Dict[str, Any]):
        dead = []
        for sid, ws in self.active.items():
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(sid)
        for sid in dead:
            self.disconnect(sid)


class AutoPlayTask:
    """Manages auto-play tasks that stream steps at a given speed."""

    def __init__(self):
        self._tasks: Dict[str, asyncio.Task] = {}

    def start(self, session_id: str, coro):
        self.stop(session_id)
        self._tasks[session_id] = asyncio.create_task(coro)

    def stop(self, session_id: str):
        task = self._tasks.pop(session_id, None)
        if task and not task.done():
            task.cancel()

    def is_running(self, session_id: str) -> bool:
        task = self._tasks.get(session_id)
        return task is not None and not task.done()


manager = ConnectionManager()
auto_play = AutoPlayTask()


async def handle_websocket(
    websocket: WebSocket,
    session_id: str,
    engine: GameEngine,
):
    """
    Main WebSocket handler.
    Receives JSON commands from client, dispatches to game engine, sends back updates.

    Client → Server messages:
        { "action": "start" }
        { "action": "next_step" }
        { "action": "prev_step" }
        { "action": "goto_step", "step_index": N }
        { "action": "auto_play", "speed": 1.0 }
        { "action": "stop_auto_play" }
        { "action": "pause" }
        { "action": "resume" }
        { "action": "submit_action", "action_type": "compare|swap", "indices": [i, j] }
        { "action": "hint" }
        { "action": "ping" }

    Server → Client messages:
        { "event": "step", "data": {...} }
        { "event": "feedback", "data": {...} }
        { "event": "complete", "data": {...} }
        { "event": "error", "message": "..." }
        { "event": "pong" }
    """
    await manager.connect(session_id, websocket)

    try:
        # Send initial session state
        try:
            session = engine.sessions.get(session_id)
            if session:
                await manager.send(session_id, {
                    "event": "connected",
                    "data": session.to_dict(),
                    "message": "Connected to game session"
                })
        except Exception as e:
            await manager.send(session_id, {"event": "error", "message": str(e)})

        while True:
            try:
                raw = await websocket.receive_text()
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await manager.send(session_id, {"event": "error", "message": "Invalid JSON"})
                continue

            action = msg.get("action", "")

            if action == "ping":
                await manager.send(session_id, {"event": "pong"})

            elif action == "start":
                try:
                    data = engine.start_session(session_id)
                    await manager.send(session_id, {"event": "step", "data": data})
                except Exception as e:
                    await manager.send(session_id, {"event": "error", "message": str(e)})

            elif action == "next_step":
                try:
                    auto_play.stop(session_id)
                    data = engine.next_step(session_id)
                    await manager.send(session_id, {"event": "step", "data": data})
                except Exception as e:
                    await manager.send(session_id, {"event": "error", "message": str(e)})

            elif action == "prev_step":
                try:
                    auto_play.stop(session_id)
                    data = engine.prev_step(session_id)
                    await manager.send(session_id, {"event": "step", "data": data})
                except Exception as e:
                    await manager.send(session_id, {"event": "error", "message": str(e)})

            elif action == "goto_step":
                try:
                    auto_play.stop(session_id)
                    step_index = int(msg.get("step_index", 0))
                    data = engine.get_step(session_id, step_index)
                    await manager.send(session_id, {"event": "step", "data": data})
                except Exception as e:
                    await manager.send(session_id, {"event": "error", "message": str(e)})

            elif action == "auto_play":
                speed = float(msg.get("speed", 1.0))
                speed = max(0.1, min(speed, 10.0))
                base_delay = 1.2 / speed  # seconds between steps

                async def _stream(sid=session_id, delay=base_delay):
                    try:
                        session = engine.sessions.get(sid)
                        if not session:
                            return
                        if session.status != GameEngine:
                            engine.start_session(sid)

                        while True:
                            session = engine.sessions.get(sid)
                            if not session:
                                break
                            idx = session.current_step_index
                            if idx >= len(session.steps) - 1:
                                data = engine.get_step(sid, idx)
                                await manager.send(sid, {"event": "step", "data": data})
                                await manager.send(sid, {"event": "auto_play_done"})
                                break
                            data = engine.next_step(sid)
                            await manager.send(sid, {"event": "step", "data": data})
                            await asyncio.sleep(delay)
                    except asyncio.CancelledError:
                        pass
                    except Exception as e:
                        await manager.send(sid, {"event": "error", "message": str(e)})

                auto_play.start(session_id, _stream())

            elif action == "stop_auto_play":
                auto_play.stop(session_id)
                await manager.send(session_id, {"event": "auto_play_stopped"})

            elif action == "pause":
                try:
                    auto_play.stop(session_id)
                    data = engine.pause_session(session_id)
                    await manager.send(session_id, {"event": "paused", "data": data})
                except Exception as e:
                    await manager.send(session_id, {"event": "error", "message": str(e)})

            elif action == "resume":
                try:
                    data = engine.resume_session(session_id)
                    await manager.send(session_id, {"event": "resumed", "data": data})
                except Exception as e:
                    await manager.send(session_id, {"event": "error", "message": str(e)})

            elif action == "submit_action":
                try:
                    action_type = msg.get("action_type", "")
                    indices = msg.get("indices", [])
                    data = engine.submit_action(session_id, action_type, indices)
                    event = data.get("feedback", "feedback")
                    if event == "complete":
                        await manager.send(session_id, {"event": "complete", "data": data})
                    else:
                        await manager.send(session_id, {"event": "feedback", "data": data})
                except Exception as e:
                    await manager.send(session_id, {"event": "error", "message": str(e)})

            elif action == "hint":
                try:
                    data = engine.use_hint(session_id)
                    await manager.send(session_id, {"event": "hint", "data": data})
                except Exception as e:
                    await manager.send(session_id, {"event": "error", "message": str(e)})

            else:
                await manager.send(session_id, {
                    "event": "error",
                    "message": f"Unknown action: {action}"
                })

    except WebSocketDisconnect:
        auto_play.stop(session_id)
        manager.disconnect(session_id)
    except Exception as e:
        logger.exception(f"WebSocket error for {session_id}: {e}")
        auto_play.stop(session_id)
        manager.disconnect(session_id)
