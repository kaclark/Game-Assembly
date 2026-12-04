# Game Assembly

A small SDK for browser games whose rules run in Python inside a Pyodide Web Worker. Game Assembly supplies the static build, Python/JavaScript command boundary, automatic timed steps, request handling, and reusable browser drawing tools. Keep rules, AI inference, controls, layout, and visual style in each game project.

The package is intended to support rewrites of Poker-AI, Blackjack-AI, Tetris-NeuroEvolution-AI, Uno-AI, and Xiangqi-AI. It does not copy their game code or trained models.

## Try the example

Requires Python 3.12+ and a browser with Web Workers. The first browser load downloads Pyodide from the URL in the manifest.

```sh
cd /home/logvoid/deploy/Game-Assembly
uv run python -m game_assembly.build build --project examples/grid_chase
uv run python -m http.server 8000 --directory examples/grid_chase/dist
```

Open `http://127.0.0.1:8000/`. Use the arrow buttons or keys to reach the gold square, or click **Watch automatic play** to exercise timed Python steps. Run `uv run python -m unittest discover -s tests -v` for native tests.

The project is independent of the existing game repositories and can become its own Git repository.

## Project contract

Create `game-assembly.json` beside the project's Python sources:

```json
{
  "web": "web",
  "sources": ["poker.py", "model_io.py", "browser_game.py", "neat.zip"],
  "assets": {"models": "models.json"},
  "entry": {"module": "browser_game", "factory": "create_game"}
}
```

`sources` are Python files and importable package ZIPs. `assets` are JSON files loaded before the game factory runs; export trained models to JSON in the game's own build step. The builder intentionally refuses pickle assets. The factory receives an asset dictionary and returns an object with `handle(command) -> Transition`. It should accept `{"command":"state"}` without changing the game. Commands and snapshots must be JSON compatible. Return `Transition(state, next_command, delay_ms)` to schedule an AI turn or a simulation tick. Return `Transition(state)` when play should wait for input. The worker sends an initial `state`, a `response` for each request, and unsolicited `state` messages for automatic steps.

```python
from game_assembly.runtime import Transition

class Game:
    def handle(self, request):
        if request["command"] == "state":
            return Transition(self.snapshot())
        if request["command"] == "step":
            self.advance()
            return Transition(self.snapshot(), {"command": "step"}, 180)
        raise ValueError("Unknown command")

def create_game(assets):
    return Game()
```

If a game already has `command(request_json)`, wrap it with `LegacyAdapter(game, automatic=..., state_transform=...)`. The adapter understands a `{"state": ..., "delay": ...}` response from Poker-AI. For Tetris-AI, supply `automatic(state)` returning `({"command":"step"}, delay_ms)` while play is active. Use `state_transform(result)` when a legacy response contains extra fields or a nullable state, as in Uno-AI; return one consistent JSON object for the UI.

## Browser API

The build copies SDK modules into `_game_assembly/`. Import them from a game page's own JS:

```js
import { GameClient } from "./_game_assembly/client.js";
import { CanvasStage, StateView, CardList } from "./_game_assembly/render.js";

const game = new GameClient();
game.on("loading", message => { status.textContent = message; });
game.on("state", state => draw(state));
game.on("error", error => { status.textContent = error.message; });
await game.ready;
await game.command({ command: "start" });
```

`GameClient` correlates request IDs and returns state snapshots from `command`. `StateView.bind(selector, path, property, format)` updates text, hidden, disabled, or value properties from dotted state paths. `CanvasStage` offers pixel-density-aware `clear`, `rect`, `circle`, `line`, `text`, and `grid` primitives; game code chooses coordinates and colors. `CardList` renders accessible rank/suit cards and hidden backs with optional `cards.css`. Games may use their own renderer alongside these helpers. Input handling stays in the game page.

## Migration map

| Existing project | Engine entry | Automatic step | View |
| --- | --- | --- | --- |
| Poker-AI | Wrap `BrowserGame` with `LegacyAdapter` | `step` while phase is `playing`, using its returned delay | `CardList` for hands and board; `StateView` for pot/status; game CSS for felt |
| Blackjack-AI | Wrap `BrowserGame` | None for solo play | `CardList` and game-specific dealer/player layout |
| Tetris-NeuroEvolution-AI | Wrap `Match` | `step` while started and not paused/finished | `CanvasStage.grid` plus custom piece/ghost drawing |
| Uno-AI | Wrap `BrowserGame` with `state_transform` to retain the nullable game state and model name | `ai` while AI owns turn, with game-defined delay | Game-specific card components, `StateView` for scores/status |
| Xiangqi-AI | Wrap `BrowserGame` | Game-defined AI turn, if any | `CanvasStage` for board and pieces; game-specific input |

For each project, keep its existing model export and validation code. Produce JSON model assets and any needed pure-Python package ZIP, list them in the manifest, and implement `create_game(assets)`. Then replace the duplicated worker and request map with SDK imports. Game Assembly's builder copies the web directory, runtime files, and SDK into `dist`. Serve the result over HTTP; `file://` cannot load workers. The game project remains responsible for its service worker, hosting, server APIs, and multiplayer logic.

## Limitations

Each browser tab owns a separate Python session. The worker serializes commands on its event loop, but the game must reject stale turns if it needs turn IDs. The SDK does not contain a physics engine, scene editor, network transport, multiplayer synchronization, or a model trainer. Importing Python packages from ZIPs works for pure Python packages; packages with native extensions need a Pyodide-compatible wheel and a game-specific loader.
