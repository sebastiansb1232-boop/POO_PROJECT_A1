import { $, el, featureName } from "./dom.js";

const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

/** Grafico de lineas sobre <canvas>. Se configura con datos y se redibuja solo al cambiar el tamano. */
export class LineChart {
  constructor(canvas, { compact = false, xLabel = "", yLabel = "", onHover = null } = {}) {
    this.canvas = canvas;
    this.compact = compact;
    this.xLabel = xLabel;
    this.yLabel = yLabel;
    this.data = { series: [], hlines: [], bands: [], vlines: [], yMin: null, yMax: null };
    this.hover = null;
    this.onHover = onHover;
    new ResizeObserver(() => this.draw()).observe(canvas);
    if (onHover) {
      canvas.addEventListener("pointermove", (e) => this._pointer(e));
      canvas.addEventListener("pointerleave", () => { this.hover = null; this.draw(); });
    }
  }

  set(data) { this.data = { series: [], hlines: [], bands: [], vlines: [], yMin: null, yMax: null, ...data }; this.draw(); }

  _bounds() {
    const xs = this.data.series.flatMap((s) => s.points.map((p) => p[0]));
    const ys = this.data.series.flatMap((s) => s.points.map((p) => p[1])).concat(this.data.hlines.map((h) => h.y));
    const x0 = this.data.xMin ?? Math.min(...xs, 0), x1 = Math.max(this.data.xMax ?? Math.max(...xs, 1), x0 + 1);
    const lo = this.data.yMin ?? Math.min(0, ...ys), hi = this.data.yMax ?? Math.max(...ys, 1) * 1.08;
    return { x0, x1, y0: lo, y1: Math.max(hi, lo + 1) };
  }

  _layout(width, height) {
    const pad = this.compact ? { l: 4, r: 4, t: 4, b: 4 } : { l: 40, r: 10, t: 10, b: 26 };
    return { ...pad, w: width - pad.l - pad.r, h: height - pad.t - pad.b };
  }

  _pointer(event) {
    const rect = this.canvas.getBoundingClientRect();
    const b = this._bounds(), L = this._layout(rect.width, rect.height);
    const x = b.x0 + ((event.clientX - rect.left - L.l) / L.w) * (b.x1 - b.x0);
    this.hover = Math.round(Math.min(Math.max(x, b.x0), b.x1));
    this.draw();
  }

  draw() {
    const c = this.canvas, dpr = window.devicePixelRatio || 1;
    const width = c.clientWidth, height = c.clientHeight;
    if (!width || !height) return;
    c.width = width * dpr; c.height = height * dpr;
    const g = c.getContext("2d"); g.scale(dpr, dpr);
    const b = this._bounds(), L = this._layout(width, height);
    const X = (x) => L.l + ((x - b.x0) / (b.x1 - b.x0)) * L.w;
    const Y = (y) => L.t + L.h - ((y - b.y0) / (b.y1 - b.y0)) * L.h;
    g.clearRect(0, 0, width, height);
    g.font = "12px system-ui, sans-serif";

    for (const band of this.data.bands) {
      g.fillStyle = css(band.color || "--band");
      g.fillRect(X(band.x0), L.t, Math.max(X(band.x1) - X(band.x0), 1), L.h);
    }
    if (!this.compact) this._axes(g, b, L, X, Y);
    for (const h of this.data.hlines) {
      g.strokeStyle = css(h.color); g.lineWidth = 1; g.setLineDash([5, 4]);
      g.beginPath(); g.moveTo(L.l, Y(h.y)); g.lineTo(L.l + L.w, Y(h.y)); g.stroke();
    }
    for (const v of this.data.vlines) {
      g.strokeStyle = css(v.color); g.lineWidth = 1.5; g.setLineDash([2, 3]);
      g.beginPath(); g.moveTo(X(v.x), L.t); g.lineTo(X(v.x), L.t + L.h); g.stroke();
    }
    g.setLineDash([]); g.lineJoin = "round";
    for (const s of this.data.series) {
      g.strokeStyle = css(s.color); g.lineWidth = s.width || (this.compact ? 1.8 : 2.4);
      g.setLineDash(s.dash || []); g.globalAlpha = s.alpha ?? 1;
      g.beginPath();
      s.points.forEach(([x, y], i) => (i ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y))));
      g.stroke();
    }
    g.setLineDash([]); g.globalAlpha = 1;
    for (const m of this.data.markers || []) {
      g.fillStyle = css(m.color); g.beginPath(); g.arc(X(m.x), Y(m.y), 5, 0, 7); g.fill();
    }
    if (this.hover != null && this.onHover) this._tooltip(g, b, L, X, width);
  }

  _axes(g, b, L, X, Y) {
    g.strokeStyle = css("--line"); g.fillStyle = css("--muted"); g.lineWidth = 1; g.setLineDash([]);
    g.textAlign = "right"; g.textBaseline = "middle";
    const raw = (b.y1 - b.y0) / 4, mag = 10 ** Math.floor(Math.log10(raw));
    const ystep = [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= raw);
    for (let y = Math.ceil(b.y0 / ystep) * ystep; y <= b.y1 + 1e-9; y += ystep) {
      g.beginPath(); g.moveTo(L.l, Y(y)); g.lineTo(L.l + L.w, Y(y)); g.stroke();
      g.fillText(Math.abs(y) < 1e-9 ? "0" : y.toFixed(ystep >= 1 ? 0 : 1), L.l - 6, Y(y));
    }
    g.textAlign = "center"; g.textBaseline = "top";
    const step = Math.max(1, Math.round((b.x1 - b.x0) / 6 / 5) * 5) || 1;
    for (let x = Math.ceil(b.x0 / step) * step; x <= b.x1; x += step) g.fillText(String(x), X(x), L.t + L.h + 6);
  }

  _tooltip(g, b, L, X, width) {
    const lines = this.onHover(this.hover);
    if (!lines || !lines.length) return;
    g.strokeStyle = css("--muted"); g.lineWidth = 1; g.setLineDash([]);
    g.beginPath(); g.moveTo(X(this.hover), L.t); g.lineTo(X(this.hover), L.t + L.h); g.stroke();
    g.font = "12px system-ui, sans-serif";
    const w = Math.max(...lines.map((t) => g.measureText(t).width)) + 16, h = lines.length * 16 + 10;
    const x = Math.min(Math.max(X(this.hover) + 10, L.l), width - w - 4);
    g.fillStyle = css("--card"); g.strokeStyle = css("--line");
    g.beginPath(); g.roundRect(x, L.t + 4, w, h, 8); g.fill(); g.stroke();
    g.fillStyle = css("--ink"); g.textAlign = "left"; g.textBaseline = "top";
    lines.forEach((t, i) => g.fillText(t, x + 8, L.t + 10 + i * 16));
  }
}

/** Barras horizontales centradas en 0 (desviacion de cada caracteristica, en sigmas). */
export class DivergingBars {
  constructor(container, { limit = 6, hot = 3 } = {}) {
    this.container = container; this.limit = limit; this.hot = hot;
  }

  render(items) {
    this.container.replaceChildren(...items.map(({ name, shift }) => {
      const share = Math.min(Math.abs(shift) / this.limit, 1) * 50;       // % de medio ancho
      const fill = el("span", { class: "fill" + (Math.abs(shift) >= this.hot ? " hot" : "") });
      fill.style.left = (shift >= 0 ? 50 : 50 - share) + "%";
      fill.style.width = share + "%";
      return el("div", { class: "bar-row" },
        el("span", { class: "lab", text: featureName(name), title: name }),
        el("span", { class: "track" }, fill),
        el("span", { class: "val", text: (shift >= 0 ? "+" : "−") + Math.abs(shift).toFixed(1) }));
    }));
  }
}

export const chartById = (id, options) => new LineChart($(id), options);
