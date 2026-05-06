"""
FastAPI Main Application - Sorting Algorithm Game Lab Backend
Serves REST API and WebSocket endpoints for the game frontend.
"""

import sys
import os

# Ensure the backend directory is in path
sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI, WebSocket, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import List, Optional
import logging

from game_engine import GameEngine
from websocket_handler import handle_websocket
from algorithms import list_algorithms, get_algorithm

# ------------------------------------------------------------------ #
#  App Setup                                                           #
# ------------------------------------------------------------------ #

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Sorting Algorithm Game Lab",
    description="Gamified educational platform for learning sorting algorithms",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Singleton game engine
engine = GameEngine()

# ------------------------------------------------------------------ #
#  Static Files (Frontend)                                             #
# ------------------------------------------------------------------ #

frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
frontend_dir = os.path.abspath(frontend_dir)

if os.path.exists(frontend_dir):
    # Mount individual asset files at root level so index.html can load them
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")
    # Also serve assets directly at root path (styles.css, app.js, etc.)
    app.mount("/assets", StaticFiles(directory=frontend_dir), name="assets")

# ------------------------------------------------------------------ #
#  Request Models                                                      #
# ------------------------------------------------------------------ #

class CreateSessionRequest(BaseModel):
    algorithm: str = Field(..., description="bubble|selection|insertion|merge|quick")
    mode: str = Field(..., description="learn|challenge|time_attack|puzzle")
    array_size: int = Field(default=10, ge=4, le=100)
    custom_array: Optional[List[int]] = Field(default=None)

class SubmitActionRequest(BaseModel):
    action_type: str = Field(..., description="compare|swap|insert|shift|place")
    indices: List[int] = Field(..., description="Indices involved in the action")

class ScoreSubmitRequest(BaseModel):
    session_id: str

# ------------------------------------------------------------------ #
#  Routes                                                              #
# ------------------------------------------------------------------ #

@app.get("/")
async def root():
    index_path = os.path.join(frontend_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path, media_type="text/html")
    return {"message": "Sorting Algorithm Game Lab API", "docs": "/docs"}


@app.get("/styles.css")
async def serve_css():
    css_path = os.path.join(frontend_dir, "styles.css")
    if os.path.exists(css_path):
        return FileResponse(css_path, media_type="text/css")


@app.get("/app.js")
async def serve_js():
    js_path = os.path.join(frontend_dir, "app.js")
    if os.path.exists(js_path):
        return FileResponse(js_path, media_type="application/javascript")


@app.get("/api/algorithms")
async def get_algorithms():
    """List all available algorithms with metadata."""
    return {"algorithms": list_algorithms()}


@app.get("/api/algorithms/{algorithm}")
async def get_algorithm_info(algorithm: str):
    """Get detailed info for a specific algorithm."""
    algo = get_algorithm(algorithm)
    if not algo:
        raise HTTPException(status_code=404, detail=f"Algorithm '{algorithm}' not found")
    return algo.get_info()


@app.get("/api/algorithms/{algorithm}/steps")
async def get_all_steps(
    algorithm: str,
    size: int = Query(default=10, ge=4, le=50),
):
    """Generate and return all steps for an algorithm (Learn mode preview)."""
    algo = get_algorithm(algorithm)
    if not algo:
        raise HTTPException(status_code=404, detail=f"Algorithm '{algorithm}' not found")

    import random
    arr = random.sample(range(1, size * 3 + 1), size)
    steps = algo.generate_steps(arr)

    return {
        "algorithm": algorithm,
        "array": arr,
        "total_steps": len(steps),
        "steps": steps,
    }


@app.post("/api/sessions")
async def create_session(req: CreateSessionRequest):
    """Create a new game session."""
    try:
        session = engine.create_session(
            algorithm=req.algorithm,
            mode=req.mode,
            array_size=req.array_size,
            custom_array=req.custom_array,
        )
        return session
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Error creating session")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/sessions/{session_id}/start")
async def start_session(session_id: str):
    try:
        return engine.start_session(session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found")


@app.post("/api/sessions/{session_id}/pause")
async def pause_session(session_id: str):
    try:
        return engine.pause_session(session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found")


@app.post("/api/sessions/{session_id}/resume")
async def resume_session(session_id: str):
    try:
        return engine.resume_session(session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found")


@app.post("/api/sessions/{session_id}/reset")
async def reset_session(session_id: str):
    try:
        return engine.reset_session(session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found")


@app.delete("/api/sessions/{session_id}")
async def delete_session(session_id: str):
    engine.delete_session(session_id)
    return {"deleted": True}


@app.get("/api/sessions/{session_id}")
async def get_session(session_id: str):
    try:
        session = engine.sessions[session_id]
        return session.to_dict()
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found")


@app.get("/api/sessions/{session_id}/step/{step_index}")
async def get_step(session_id: str, step_index: int):
    try:
        return engine.get_step(session_id, step_index)
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found")
    except IndexError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/sessions/{session_id}/action")
async def submit_action(session_id: str, req: SubmitActionRequest):
    """Submit a user action in Challenge/Time Attack/Puzzle mode."""
    try:
        return engine.submit_action(session_id, req.action_type, req.indices)
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found")


@app.post("/api/sessions/{session_id}/hint")
async def use_hint(session_id: str):
    """Request a hint for the current step."""
    try:
        return engine.use_hint(session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found")


@app.post("/api/sessions/{session_id}/submit-score")
async def submit_score(session_id: str):
    """Submit final score to leaderboard."""
    try:
        return engine.submit_score(session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found")


@app.get("/api/leaderboard")
async def get_leaderboard():
    return {"leaderboard": engine.get_leaderboard()}


# ------------------------------------------------------------------ #
#  WebSocket Endpoint                                                   #
# ------------------------------------------------------------------ #

@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time game updates."""
    await handle_websocket(websocket, session_id, engine)


# ------------------------------------------------------------------ #
#  Entry Point                                                         #
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
