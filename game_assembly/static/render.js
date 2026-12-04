/** Read a nested state field without executing game-controlled strings. */
export function field(state, path) {
  return path.split(".").reduce((value, key) => value?.[key], state);
}

/** Declarative text, visibility, and disabled-state bindings. */
export class StateView {
  constructor(root = document) {
    this.root = root;
    this.bindings = [];
  }

  bind(selector, path, property = "textContent", format = value => value ?? "") {
    const element = this.root.querySelector(selector);
    if (!element) throw new Error(`Missing view element: ${selector}`);
    if (!["textContent", "hidden", "disabled", "value"].includes(property)) {
      throw new Error(`Unsupported view property: ${property}`);
    }
    this.bindings.push({ element, path, property, format });
    return this;
  }

  render(state) {
    for (const { element, path, property, format } of this.bindings) {
      element[property] = format(field(state, path), state);
    }
  }
}

/** Resolution-independent Canvas drawing for boards, pieces, and overlays. */
export class CanvasStage {
  constructor(canvas, width, height) {
    this.canvas = canvas;
    this.width = width;
    this.height = height;
    this.ctx = canvas.getContext("2d");
    if (!this.ctx) throw new Error("Canvas 2D context is unavailable.");
    this.resize();
  }

  resize() {
    const scale = Math.max(1, globalThis.devicePixelRatio || 1);
    this.canvas.width = Math.round(this.width * scale);
    this.canvas.height = Math.round(this.height * scale);
    this.canvas.style.aspectRatio = `${this.width} / ${this.height}`;
    this.ctx.setTransform(scale, 0, 0, scale, 0, 0);
  }

  clear(color) {
    this.ctx.clearRect(0, 0, this.width, this.height);
    if (color) this.rect(0, 0, this.width, this.height, color);
    return this;
  }

  rect(x, y, width, height, color) {
    this.ctx.fillStyle = color;
    this.ctx.fillRect(x, y, width, height);
    return this;
  }

  circle(x, y, radius, color) {
    this.ctx.beginPath();
    this.ctx.arc(x, y, radius, 0, Math.PI * 2);
    this.ctx.fillStyle = color;
    this.ctx.fill();
    return this;
  }

  line(x1, y1, x2, y2, color, width = 1) {
    this.ctx.beginPath();
    this.ctx.moveTo(x1, y1);
    this.ctx.lineTo(x2, y2);
    this.ctx.strokeStyle = color;
    this.ctx.lineWidth = width;
    this.ctx.stroke();
    return this;
  }

  text(value, x, y, color, font = "16px sans-serif", align = "left") {
    this.ctx.fillStyle = color;
    this.ctx.font = font;
    this.ctx.textAlign = align;
    this.ctx.fillText(String(value), x, y);
    return this;
  }

  grid(cells, palette, cellSize, { x = 0, y = 0, gap = 1, empty = "#17242a" } = {}) {
    cells.forEach((row, rowIndex) => row.forEach((cell, columnIndex) => {
      const color = palette[cell] ?? empty;
      this.rect(x + columnIndex * cellSize + gap, y + rowIndex * cellSize + gap,
        cellSize - gap * 2, cellSize - gap * 2, color);
    }));
    return this;
  }
}

/** Accessible playing cards for poker and blackjack style UIs. */
export class CardList {
  constructor(element) {
    this.element = element;
  }

  render(cards) {
    const suits = ["♣", "♦", "♥", "♠"];
    const names = ["clubs", "diamonds", "hearts", "spades"];
    this.element.replaceChildren(...cards.map(card => {
      const node = document.createElement("span");
      node.className = "ga-card";
      if (card == null) {
        node.classList.add("ga-card-back");
        node.setAttribute("aria-label", "Hidden card");
      } else {
        const rank = Array.isArray(card) ? card[0] : card.rank;
        const suit = Array.isArray(card) ? card[1] : card.suit;
        const index = typeof suit === "number" ? suit : names.indexOf(String(suit).toLowerCase());
        if (index < 0 || index > 3) throw new Error(`Unknown card suit: ${suit}`);
        const symbol = suits[index];
        const label = ({ 11: "J", 12: "Q", 13: "K", 14: "A" })[rank] || String(rank);
        node.textContent = `${label}${symbol}`;
        node.classList.toggle("ga-card-red", index === 1 || index === 2);
        node.setAttribute("aria-label", `${label} of ${names[index]}`);
      }
      return node;
    }));
  }
}
