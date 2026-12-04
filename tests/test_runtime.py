"""Protocol tests that also run with the example game under native Python."""

import json
from pathlib import Path
import sys
import unittest

from game_assembly.runtime import LegacyAdapter, Runtime, Transition

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "grid_chase"
sys.path.insert(0, str(EXAMPLE))
from game import create_game  # noqa: E402


class RuntimeTests(unittest.TestCase):
    def test_example_commands_and_state(self):
        runtime = Runtime(create_game({}))
        first = json.loads(runtime.command('{"command":"state"}'))["state"]
        self.assertEqual(first["player"], [0, 0])
        for direction in ["right"] * 4 + ["down"] * 4:
            result = json.loads(runtime.command(json.dumps({"command": "move", "direction": direction})))
        self.assertEqual(result["state"]["score"], 1)
        self.assertEqual(result["state"]["target"], [1, 2])
        self.assertEqual(json.loads(runtime.command('{"command":"reset"}'))["state"]["score"], 0)

    def test_rejects_bad_command_and_transition(self):
        runtime = Runtime(create_game({}))
        with self.assertRaises(ValueError):
            runtime.command('{"move":"right"}')
        with self.assertRaises(ValueError):
            runtime.command('{"command":"move","direction":"diagonal"}')
        class BadGame:
            def handle(self, command):
                return Transition({"value": float("nan")})
        with self.assertRaises(ValueError):
            Runtime(BadGame()).command('{"command":"state"}')

    def test_example_automatic_steps(self):
        runtime = Runtime(create_game({}))
        result = json.loads(runtime.command('{"command":"demo"}'))
        self.assertEqual(result["next_command"], {"command": "tick"})
        for _ in range(8):
            result = json.loads(runtime.command(json.dumps(result["next_command"])))
        self.assertEqual(result["state"]["score"], 1)
        self.assertIsNone(result["next_command"])

    def test_legacy_adapter_schedules_existing_step_protocol(self):
        class OldGame:
            def command(self, request):
                return json.dumps({"state": {"phase": "playing"}, "delay": 250})
        result = json.loads(Runtime(LegacyAdapter(OldGame())).command('{"command":"state"}'))
        self.assertEqual(result["next_command"], {"command": "step"})
        self.assertEqual(result["delay_ms"], 250)

    def test_legacy_adapter_can_normalize_nullable_state(self):
        class OldGame:
            def command(self, request):
                return '{"state":null,"model":"sample"}'
        adapter = LegacyAdapter(OldGame(), state_transform=lambda result: {
            "game": result["state"], "model": result["model"]})
        result = json.loads(Runtime(adapter).command('{"command":"state"}'))
        self.assertEqual(result["state"], {"game": None, "model": "sample"})


if __name__ == "__main__":
    unittest.main()
