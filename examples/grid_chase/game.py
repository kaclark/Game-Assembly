"""A tiny deterministic game that runs unchanged in Python and Pyodide."""

from game_assembly.runtime import Transition


class GridChase:
    def __init__(self):
        self.player = [0, 0]
        self.target = [4, 4]
        self.score = 0
        self.revision = 0
        self.auto = False

    def snapshot(self):
        return {"player": self.player[:], "target": self.target[:],
                "score": self.score, "revision": self.revision,
                "message": "Use the arrows to reach the gold square."}

    def handle(self, request):
        command = request["command"]
        if command == "reset":
            self.__init__()
        elif command == "demo":
            self.player = [0, 0]
            self.auto = True
        elif command == "stop":
            self.auto = False
        elif command in ("move", "tick"):
            if command == "move":
                self.auto = False
            direction = request.get("direction") if command == "move" else (
                "right" if self.player[0] < self.target[0] else "down")
            if direction not in ("up", "down", "left", "right"):
                raise ValueError("Choose up, down, left, or right.")
            dx, dy = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}[direction]
            self.player = [max(0, min(4, self.player[0] + dx)),
                           max(0, min(4, self.player[1] + dy))]
            if self.player == self.target:
                self.score += 1
                self.target = [(self.target[0] + 2) % 5, (self.target[1] + 3) % 5]
                self.auto = False
            self.revision += 1
        elif command != "state":
            raise ValueError(f"Unknown command: {command}")
        return Transition(self.snapshot(), {"command": "tick"} if self.auto else None,
                          120 if self.auto else 0)


def create_game(assets):
    return GridChase()
