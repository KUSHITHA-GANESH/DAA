"""
Game Engine - Manages game sessions, scoring, and step validation.
Supports: Learn Mode, Challenge Mode, Time Attack Mode, Puzzle Mode.
"""

import random
import time
import uuid
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field, asdict
from enum import Enum

from algorithms import get_algorithm


class GameMode(str, Enum):
    LEARN = "learn"
    CHALLENGE = "challenge"
    TIME_ATTACK = "time_attack"
    PUZZLE = "puzzle"


class GameStatus(str, Enum):
    WAITING = "waiting"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETE = "complete"
    FAILED = "failed"


@dataclass
class ScoreRecord:
    algorithm: str
    mode: str
    score: int
    time_taken: float
    steps_correct: int
    steps_wrong: int
    timestamp: float = field(default_factory=time.time)


@dataclass
class GameSession:
    session_id: str
    algorithm: str
    mode: GameMode
    original_array: List[int]
    current_array: List[int]
    steps: List[Dict[str, Any]]
    current_step_index: int = 0
    score: int = 0
    status: GameStatus = GameStatus.WAITING
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    time_limit: Optional[float] = None  # seconds, for time attack
    steps_correct: int = 0
    steps_wrong: int = 0
    hints_used: int = 0
    selected_indices: List[int] = field(default_factory=list)
    puzzle_start_step: int = 0  # For puzzle mode
    speed: float = 1.0  # Playback speed multiplier
    paused_at_step: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "algorithm": self.algorithm,
            "mode": self.mode,
            "current_array": self.current_array,
            "original_array": self.original_array,
            "current_step_index": self.current_step_index,
            "total_steps": len(self.steps),
            "score": self.score,
            "status": self.status,
            "start_time": self.start_time,
            "time_limit": self.time_limit,
            "steps_correct": self.steps_correct,
            "steps_wrong": self.steps_wrong,
            "hints_used": self.hints_used,
            "elapsed_time": (time.time() - self.start_time) if self.start_time else 0,
            "time_remaining": (
                max(0, self.time_limit - (time.time() - self.start_time))
                if self.time_limit and self.start_time else None
            ),
            "progress_percent": round(
                (self.current_step_index / max(len(self.steps), 1)) * 100, 1
            )
        }


class GameEngine:
    """Central game engine managing all sessions and game logic."""

    # Scoring constants
    POINTS_CORRECT = 10
    POINTS_WRONG = -5
    POINTS_HINT = -3
    POINTS_COMPLETION_BONUS = 50
    POINTS_TIME_BONUS_PER_SECOND = 2
    POINTS_NO_MISTAKES_BONUS = 100

    # Time limits for Time Attack (seconds, by array size)
    TIME_ATTACK_LIMITS = {
        "bubble": 120,
        "selection": 120,
        "insertion": 100,
        "merge": 90,
        "quick": 90,
    }

    def __init__(self):
        self.sessions: Dict[str, GameSession] = {}
        self.leaderboard: List[ScoreRecord] = []

    # ------------------------------------------------------------------ #
    #  Session Management                                                   #
    # ------------------------------------------------------------------ #

    def create_session(
        self,
        algorithm: str,
        mode: str,
        array_size: int = 10,
        custom_array: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        """Create a new game session and generate steps."""
        algo_module = get_algorithm(algorithm)
        if not algo_module:
            raise ValueError(f"Unknown algorithm: {algorithm}")

        # Build the array
        if custom_array:
            arr = custom_array[:100]  # cap at 100
        else:
            size = max(4, min(array_size, 100))
            arr = random.sample(range(1, size * 3 + 1), size)

        steps = algo_module.generate_steps(arr)

        game_mode = GameMode(mode)
        session_id = str(uuid.uuid4())

        # For puzzle mode, skip to ~40% completion
        puzzle_start = 0
        if game_mode == GameMode.PUZZLE:
            puzzle_start = max(1, int(len(steps) * 0.4))
            # Apply steps up to puzzle start to get current array state
            if steps and puzzle_start < len(steps):
                puzzle_arr = steps[puzzle_start]["array_state"][:]
            else:
                puzzle_arr = arr[:]
        else:
            puzzle_arr = arr[:]

        session = GameSession(
            session_id=session_id,
            algorithm=algorithm,
            mode=game_mode,
            original_array=arr[:],
            current_array=puzzle_arr,
            steps=steps,
            current_step_index=puzzle_start,
            puzzle_start_step=puzzle_start,
            time_limit=(
                self.TIME_ATTACK_LIMITS.get(algorithm, 90)
                if game_mode == GameMode.TIME_ATTACK
                else None
            ),
        )

        self.sessions[session_id] = session

        response = session.to_dict()
        response["first_step"] = steps[puzzle_start] if steps else None
        response["algorithm_info"] = algo_module.get_info()
        response["total_steps"] = len(steps)
        response["puzzle_start_step"] = puzzle_start

        return response

    def start_session(self, session_id: str) -> Dict[str, Any]:
        """Mark session as running and start the clock."""
        session = self._get_session(session_id)
        session.status = GameStatus.RUNNING
        session.start_time = time.time()
        return self._current_step_response(session)

    def pause_session(self, session_id: str) -> Dict[str, Any]:
        session = self._get_session(session_id)
        if session.status == GameStatus.RUNNING:
            session.status = GameStatus.PAUSED
            session.paused_at_step = session.current_step_index
        return session.to_dict()

    def resume_session(self, session_id: str) -> Dict[str, Any]:
        session = self._get_session(session_id)
        if session.status == GameStatus.PAUSED:
            session.status = GameStatus.RUNNING
        return self._current_step_response(session)

    def reset_session(self, session_id: str) -> Dict[str, Any]:
        """Reset session back to starting state."""
        session = self._get_session(session_id)
        session.current_step_index = session.puzzle_start_step
        session.current_array = session.steps[session.puzzle_start_step]["array_state"][:]
        session.score = 0
        session.steps_correct = 0
        session.steps_wrong = 0
        session.hints_used = 0
        session.status = GameStatus.WAITING
        session.start_time = None
        session.end_time = None
        session.selected_indices = []
        return session.to_dict()

    def delete_session(self, session_id: str):
        self.sessions.pop(session_id, None)

    # ------------------------------------------------------------------ #
    #  Learn Mode                                                           #
    # ------------------------------------------------------------------ #

    def get_step(self, session_id: str, step_index: int) -> Dict[str, Any]:
        """Get a specific step for Learn mode."""
        session = self._get_session(session_id)
        if step_index < 0 or step_index >= len(session.steps):
            raise IndexError(f"Step {step_index} out of range (0-{len(session.steps)-1})")
        session.current_step_index = step_index
        return self._step_response(session, step_index)

    def next_step(self, session_id: str) -> Dict[str, Any]:
        session = self._get_session(session_id)
        idx = min(session.current_step_index + 1, len(session.steps) - 1)
        session.current_step_index = idx
        return self._step_response(session, idx)

    def prev_step(self, session_id: str) -> Dict[str, Any]:
        session = self._get_session(session_id)
        idx = max(session.current_step_index - 1, 0)
        session.current_step_index = idx
        return self._step_response(session, idx)

    # ------------------------------------------------------------------ #
    #  Challenge / Puzzle / Time Attack Mode                                #
    # ------------------------------------------------------------------ #

    def submit_action(
        self,
        session_id: str,
        action_type: str,
        indices: List[int],
    ) -> Dict[str, Any]:
        """
        Validate a user action against the expected step.
        Returns feedback (correct/incorrect), updated score, and next step info.
        """
        session = self._get_session(session_id)

        if session.status != GameStatus.RUNNING:
            return {"error": "Session not running", "status": session.status}

        # Check time limit
        if session.time_limit and session.start_time:
            elapsed = time.time() - session.start_time
            if elapsed > session.time_limit:
                return self._handle_timeout(session)

        # Skip non-interactive steps (init, info steps)
        while session.current_step_index < len(session.steps):
            step = session.steps[session.current_step_index]
            if step["type"] in ("compare", "swap", "insert", "shift", "pivot_select", "place"):
                break
            session.current_step_index += 1

        if session.current_step_index >= len(session.steps):
            return self._handle_completion(session)

        expected_step = session.steps[session.current_step_index]
        expected_type = expected_step["type"]
        expected_indices = sorted(expected_step["indices"])
        user_indices = sorted(indices)

        # Validate
        type_matches = (action_type == expected_type) or (
            action_type in ("compare", "swap") and expected_type in ("compare", "swap")
        )
        indices_match = user_indices == expected_indices

        if type_matches and indices_match:
            # Correct!
            session.steps_correct += 1
            points = self.POINTS_CORRECT
            session.score = max(0, session.score + points)
            session.current_array = expected_step["array_state"][:]
            session.current_step_index += 1

            # Check completion
            if session.current_step_index >= len(session.steps):
                return self._handle_completion(session)

            # Advance past non-interactive steps
            while session.current_step_index < len(session.steps):
                next_step = session.steps[session.current_step_index]
                if next_step["type"] in ("compare", "swap", "insert", "shift", "pivot_select", "place"):
                    break
                session.current_array = next_step["array_state"][:]
                session.current_step_index += 1

            response = session.to_dict()
            response["feedback"] = "correct"
            response["points_earned"] = points
            response["message"] = f"✅ Correct! +{points} points"
            response["explanation"] = expected_step["explanation"]
            response["step_just_done"] = expected_step

            if session.current_step_index < len(session.steps):
                response["next_step"] = self._sanitize_step_for_challenge(
                    session.steps[session.current_step_index]
                )
            else:
                response["next_step"] = None

            return response

        else:
            # Incorrect
            session.steps_wrong += 1
            session.score = max(0, session.score + self.POINTS_WRONG)

            hints = self._generate_hint(expected_step, action_type, indices)

            response = session.to_dict()
            response["feedback"] = "incorrect"
            response["points_earned"] = self.POINTS_WRONG
            response["message"] = f"❌ Incorrect! {self.POINTS_WRONG} points"
            response["hint"] = hints
            response["expected_type"] = expected_type
            response["current_step"] = self._sanitize_step_for_challenge(expected_step)

            return response

    def use_hint(self, session_id: str) -> Dict[str, Any]:
        """Reveal the next expected action."""
        session = self._get_session(session_id)

        # Advance past non-interactive steps
        while session.current_step_index < len(session.steps):
            step = session.steps[session.current_step_index]
            if step["type"] in ("compare", "swap", "insert", "shift", "pivot_select", "place"):
                break
            session.current_step_index += 1

        if session.current_step_index >= len(session.steps):
            return {"error": "No more steps"}

        session.hints_used += 1
        session.score = max(0, session.score + self.POINTS_HINT)

        expected = session.steps[session.current_step_index]
        response = session.to_dict()
        response["hint_revealed"] = True
        response["hint_type"] = expected["type"]
        response["hint_indices"] = expected["indices"]
        response["hint_explanation"] = expected["explanation"]
        response["points_earned"] = self.POINTS_HINT

        return response

    # ------------------------------------------------------------------ #
    #  Leaderboard                                                          #
    # ------------------------------------------------------------------ #

    def submit_score(self, session_id: str) -> Dict[str, Any]:
        session = self._get_session(session_id)
        elapsed = (
            (session.end_time or time.time()) - session.start_time
            if session.start_time
            else 0
        )
        record = ScoreRecord(
            algorithm=session.algorithm,
            mode=session.mode,
            score=session.score,
            time_taken=elapsed,
            steps_correct=session.steps_correct,
            steps_wrong=session.steps_wrong,
        )
        self.leaderboard.append(record)
        self.leaderboard.sort(key=lambda r: r.score, reverse=True)
        self.leaderboard = self.leaderboard[:100]  # keep top 100

        return {
            "submitted": True,
            "rank": next(
                (i + 1 for i, r in enumerate(self.leaderboard) if r is record), None
            ),
            "record": asdict(record),
        }

    def get_leaderboard(self) -> List[Dict]:
        return [asdict(r) for r in self.leaderboard[:20]]

    # ------------------------------------------------------------------ #
    #  Internal Helpers                                                     #
    # ------------------------------------------------------------------ #

    def _get_session(self, session_id: str) -> GameSession:
        session = self.sessions.get(session_id)
        if not session:
            raise KeyError(f"Session {session_id} not found")
        return session

    def _current_step_response(self, session: GameSession) -> Dict[str, Any]:
        return self._step_response(session, session.current_step_index)

    def _step_response(self, session: GameSession, idx: int) -> Dict[str, Any]:
        step = session.steps[idx]
        response = session.to_dict()
        response["step"] = step
        response["step_index"] = idx
        response["is_last_step"] = idx == len(session.steps) - 1
        response["is_first_step"] = idx == 0
        return response

    def _sanitize_step_for_challenge(self, step: Dict) -> Dict:
        """Remove spoiler info from step for challenge mode."""
        return {
            "type": step["type"],
            "array_state": step["array_state"],
            "sorted_indices": step.get("sorted_indices", []),
        }

    def _generate_hint(
        self, expected_step: Dict, user_type: str, user_indices: List[int]
    ) -> str:
        exp_type = expected_step["type"]
        exp_idx = expected_step["indices"]

        if user_type != exp_type:
            hints_map = {
                "compare": "💡 Hint: You need to COMPARE two elements, not swap yet.",
                "swap": "💡 Hint: The algorithm requires a SWAP at this step.",
                "insert": "💡 Hint: It's time to INSERT an element into position.",
                "shift": "💡 Hint: An element needs to be SHIFTED right to make room.",
                "pivot_select": "💡 Hint: Select the pivot element first.",
                "place": "💡 Hint: Place the element in its merged position.",
            }
            return hints_map.get(exp_type, f"💡 Hint: Expected action type is '{exp_type}'")

        if sorted(user_indices) != sorted(exp_idx):
            if len(exp_idx) == 2:
                return f"💡 Hint: The correct indices are in positions {exp_idx[0]} and {exp_idx[1]}. Look for elements that need attention there."
            elif len(exp_idx) == 1:
                return f"💡 Hint: Focus on index {exp_idx[0]}."

        return f"💡 Hint: {expected_step['explanation']}"

    def _handle_completion(self, session: GameSession) -> Dict[str, Any]:
        session.status = GameStatus.COMPLETE
        session.end_time = time.time()
        elapsed = session.end_time - (session.start_time or session.end_time)

        # Bonus points
        completion_bonus = self.POINTS_COMPLETION_BONUS
        session.score += completion_bonus

        no_mistake_bonus = 0
        if session.steps_wrong == 0:
            no_mistake_bonus = self.POINTS_NO_MISTAKES_BONUS
            session.score += no_mistake_bonus

        time_bonus = 0
        if session.time_limit and session.mode == GameMode.TIME_ATTACK:
            remaining = max(0, session.time_limit - elapsed)
            time_bonus = int(remaining * self.POINTS_TIME_BONUS_PER_SECOND)
            session.score += time_bonus

        # Accuracy
        total_actions = session.steps_correct + session.steps_wrong
        accuracy = (
            round((session.steps_correct / total_actions) * 100, 1)
            if total_actions > 0
            else 100.0
        )

        response = session.to_dict()
        response["feedback"] = "complete"
        response["message"] = "🎉 Algorithm Complete! Outstanding work!"
        response["completion_bonus"] = completion_bonus
        response["no_mistake_bonus"] = no_mistake_bonus
        response["time_bonus"] = time_bonus
        response["accuracy"] = accuracy
        response["elapsed_time"] = elapsed
        response["final_score"] = session.score
        response["final_array"] = session.current_array

        return response

    def _handle_timeout(self, session: GameSession) -> Dict[str, Any]:
        session.status = GameStatus.FAILED
        session.end_time = time.time()
        response = session.to_dict()
        response["feedback"] = "timeout"
        response["message"] = "⏰ Time's up! Better luck next time."
        return response
