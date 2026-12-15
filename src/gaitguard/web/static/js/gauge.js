// Medidor semicircular de la desviacion z, con zonas normal / vigilancia / alerta.
const NS = "http://www.w3.org/2000/svg";
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

export class Gauge {
  /**
   * @param {Element} container donde se dibuja
   * @param {{max:number, watch:number, alert:number}} scale escala y umbrales
   */
  constructor(container, { max = 8, watch = 2.5, alert = 4 } = {}) {
    this.container = container;
    this.max = max;
    this.watch = watch;
    this.alert = alert;
    this.value = null;
    this.svg = document.createElementNS(NS, "svg");
    this.svg.setAttribute("viewBox", "0 0 220 128");
    this.svg.setAttribute("role", "img");
    this.svg.setAttribute("class", "gauge-svg");
    container.replaceChildren(this.svg);
    this.draw();
  }

  setScale({ watch, alert }) {
    this.watch = watch;
    this.alert = alert;
    this.max = Math.max(this.max, alert * 2);
    this.draw();
  }

  set(value) {
    this.value = value;
    this.draw();
  }

  // angulo de 180 (izquierda) a 0 (derecha)
  _point(v, r) {
    const t = Math.min(Math.max(v, 0), this.max) / this.max;
    const a = Math.PI * (1 - t);
    return [110 + r * Math.cos(a), 112 - r * Math.sin(a)];
  }

  _arc(from, to, color) {
    const [x0, y0] = this._point(from, 90), [x1, y1] = this._point(to, 90);
    const path = document.createElementNS(NS, "path");
    path.setAttribute("d", `M${x0} ${y0} A90 90 0 0 1 ${x1} ${y1}`);
    path.setAttribute("stroke", color);
    path.setAttribute("stroke-width", "16");
    path.setAttribute("fill", "none");
    return path;
  }

  draw() {
    const svg = this.svg;
    svg.replaceChildren(
      this._arc(0, this.watch, css("--ok")),
      this._arc(this.watch, this.alert, css("--watch")),
      this._arc(this.alert, this.max, css("--alert")),
    );
    const level = this.value == null ? "sin datos" : this.value >= this.alert ? "alerta" : this.value >= this.watch ? "vigilancia" : "normal";
    svg.setAttribute("aria-label", `Medidor de desviación: ${this.value == null ? "sin datos" : this.value.toFixed(1)} (${level})`);
    if (this.value != null) {
      const [x, y] = this._point(this.value, 72);
      const needle = document.createElementNS(NS, "line");
      Object.entries({ x1: 110, y1: 112, x2: x, y2: y, stroke: css("--ink"), "stroke-width": 4, "stroke-linecap": "round" })
        .forEach(([k, v]) => needle.setAttribute(k, v));
      needle.setAttribute("class", "needle");
      const hub = document.createElementNS(NS, "circle");
      Object.entries({ cx: 110, cy: 112, r: 7, fill: css("--ink") }).forEach(([k, v]) => hub.setAttribute(k, v));
      svg.append(needle, hub);
    }
  }
}
