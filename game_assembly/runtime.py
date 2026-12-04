"""JSON boundary shared by native Python tests and the Pyodide worker."""

from dataclasses import dataclass
import json
from typing import Any, Callable, Mapping, Protocol


@dataclass(frozen=True)
class Transition:
    """A complete state after one command, with an optional automatic next step."""

    state: Mapping[str, Any]
    next_command: Mapping[str, Any] | None = None
    delay_ms: int = 0


class Game(Protocol):
    def handle(self, command: Mapping[str, Any]) -> Transition:
        """Apply a command and return the next public state."""


class Runtime:
    """Validate and serialize the engine protocol without owning game rules."""

    def __init__(self, game: Game):
        self.game = game

    def command(self, request_json: str) -> str:
        request = json.loads(request_json)
        if not isinstance(request, dict) or not isinstance(request.get("command"), str):
            raise ValueError("A command must be a JSON object with a command name.")
        result = self.game.handle(request)
        if not isinstance(result, Transition):
            raise TypeError("Game.handle must return a Transition.")
        if not isinstance(result.state, Mapping):
            raise TypeError("Transition.state must be a mapping.")
        if result.next_command is not None and (
            not isinstance(result.next_command, Mapping)
            or not isinstance(result.next_command.get("command"), str)
        ):
            raise ValueError("next_command must have a command name.")
        if type(result.delay_ms) is not int or result.delay_ms < 0:
            raise ValueError("delay_ms must be a nonnegative integer.")
        return json.dumps({
            "state": result.state,
            "next_command": result.next_command,
            "delay_ms": result.delay_ms,
        }, allow_nan=False)


class LegacyAdapter:
    """Wrap an existing game.command(JSON) engine while migrating it."""

    def __init__(self, game: Any,
                 automatic: Callable[[Mapping[str, Any]], tuple[Mapping[str, Any], int] | None] | None = None,
                 state_transform: Callable[[Mapping[str, Any]], Mapping[str, Any]] | None = None):
        self.game = game
        self.automatic = automatic
        self.state_transform = state_transform

    def handle(self, command: Mapping[str, Any]) -> Transition:
        result = self.game.command(json.dumps(command))
        if isinstance(result, str):
            result = json.loads(result)
        if not isinstance(result, dict):
            raise TypeError("Legacy game.command must return a JSON object.")
        state = self.state_transform(result) if self.state_transform else result.get("state", result)
        if not isinstance(state, Mapping):
            raise TypeError("Legacy game state must be a JSON object.")
        scheduled = self.automatic(state) if self.automatic else None
        if scheduled:
            return Transition(state, scheduled[0], scheduled[1])
        if result.get("next_command") is not None:
            return Transition(state, result["next_command"], result.get("delay_ms", result.get("delay", 0)))
        if result.get("delay") is not None and state.get("phase") == "playing":
            return Transition(state, {"command": "step"}, result["delay"])
        return Transition(state)
