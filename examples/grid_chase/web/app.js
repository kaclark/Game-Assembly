import { GameClient } from "./_game_assembly/client.js";
import { CanvasStage, StateView } from "./_game_assembly/render.js";

const client = new GameClient();
const stage = new CanvasStage(document.querySelector("#board"), 300, 300);
const view = new StateView().bind("#score", "score").bind("#status", "message");
const buttons = document.querySelectorAll("button");

client.on("loading", message => { document.querySelector("#status").textContent = message; });
client.on("error", error => {
  const notice = document.querySelector("#error");
  notice.hidden = false;
  notice.textContent = error.message;
});
client.on("state", state => {
  view.render(state);
  stage.clear("#17242a").grid(Array.from({ length: 5 }, () => Array(5).fill(0)), {}, 60);
  stage.rect(state.target[0] * 60 + 8, state.target[1] * 60 + 8, 44, 44, "#d9b86e");
  stage.circle(state.player[0] * 60 + 30, state.player[1] * 60 + 30, 18, "#69d9bc");
  buttons.forEach(button => { button.disabled = false; });
});

document.querySelectorAll("[data-direction]").forEach(button => {
  button.addEventListener("click", () => client.command({ command: "move", direction: button.dataset.direction })
    .catch(error => { document.querySelector("#error").textContent = error.message; }));
});
document.querySelector("#reset").addEventListener("click", () => client.command({ command: "reset" }));
document.querySelector("#demo").addEventListener("click", () => client.command({ command: "demo" }));
document.addEventListener("keydown", event => {
  const direction = { ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right" }[event.key];
  if (!direction || !client.state) return;
  event.preventDefault();
  client.command({ command: "move", direction });
});
