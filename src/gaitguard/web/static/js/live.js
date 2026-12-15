import { $, View, clear, clock, ctxName, download, el, featureName } from "./dom.js";
import { DivergingBars, LineChart } from "./charts.js";
import { Gauge } from "./gauge.js";

const MAX_POINTS = 90;
const LEVEL_TEXT = { normal: "Marcha normal", watch: "Vigilancia: algo cambió", alert: "Alerta: marcha muy distinta" };

/** Acumula muestras entre envios al servidor. */
class SampleBuffer {
  constructor() { this.reset(); }
  reset() { this.t = []; this.x = []; this.y = []; this.z = []; }
  push(t, x, y, z) { this.t.push(t); this.x.push(x); this.y.push(y); this.z.push(z); }
  get size() { return this.t.length; }
  /** Devuelve el lote acumulado y se vacia. */
  drain() { const batch = { t: this.t, x: this.x, y: this.y, z: this.z }; this.reset(); return batch; }
}

// ---------------------------------------------------------------- fuentes de datos (polimorfismo)
/** Contrato: ``start()`` empieza a emitir muestras con ``emit(t, x, y, z)``; ``stop()`` las detiene. */
class SensorSource {
  constructor(emit) { this.emit = emit; }
  async start() { throw new Error("start() debe implementarse en la subclase"); }
  stop() {}
}

class DeviceMotionSource extends SensorSource {
  async start() {
    if (!window.isSecureContext) throw new Error("Los sensores del navegador requieren HTTPS. Abre esta página con una URL https:// (ver README).");
    if (typeof DeviceMotionEvent === "undefined") throw new Error("Este navegador no expone el acelerómetro.");
    if (typeof DeviceMotionEvent.requestPermission === "function") {
      if ((await DeviceMotionEvent.requestPermission()) !== "granted") throw new Error("Permiso de movimiento denegado.");
    }
    this.listener = (e) => {
      const a = e.accelerationIncludingGravity;
      if (a && a.x != null) this.emit(performance.now() / 1000, a.x, a.y, a.z);
    };
    window.addEventListener("devicemotion", this.listener);
    this.wake = null;
    if (navigator.wakeLock) navigator.wakeLock.request("screen").then((l) => { this.wake = l; }).catch(() => {});
  }
  stop() {
    if (this.listener) window.removeEventListener("devicemotion", this.listener);
    this.listener = null;
    if (this.wake) this.wake.release().catch(() => {});
    this.wake = null;
  }
}

class SimulatedSource extends SensorSource {
  constructor(emit, { speed, degraded }) { super(emit); this.speed = speed; this.degraded = degraded; }
  static gauss() { let u = 0, v = 0; while (!u) u = Math.random(); while (!v) v = Math.random(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }

  async start() {
    let phase = 0, t = 0, drift = 0;
    const g = SimulatedSource.gauss;
    this.timer = setInterval(() => {
      const bad = this.degraded();
      const f = bad ? 1.55 : 1.85, amp = bad ? 2.1 : 3.0, asym = bad ? 0.14 : 0.04, jit = bad ? 0.06 : 0.02;
      for (let i = 0, n = Math.round(this.speed() * 0.25 * 50); i < n; i++) {
        drift = 0.98 * drift + 0.2 * g();
        phase += (2 * Math.PI * f * (1 + jit * drift)) / 50;
        const vert = amp * (1 + asym * Math.cos(phase / 2)) * (Math.sin(phase) + 0.35 * Math.sin(2 * phase + 0.6));
        const fwd = 1.6 * (bad ? 0.7 : 1) * (Math.cos(phase) + 0.2 * Math.sin(2 * phase));
        const lat = 0.9 * (bad ? 1.4 : 1) * Math.sin(phase / 2);
        this.emit(t, lat + 0.25 * g(), 9.81 + vert + 0.25 * g(), fwd + 0.25 * g());
        t += 1 / 50;
      }
    }, 250);
  }
  stop() { clearInterval(this.timer); this.timer = null; }
}

// ---------------------------------------------------------------- conexion
class LiveClient {
  constructor({ onMessage, onClose }) { this.onMessage = onMessage; this.onClose = onClose; this.ws = null; }
  get open() { return this.ws !== null && this.ws.readyState === WebSocket.OPEN; }

  connect(useContext) {
    return new Promise((resolve, reject) => {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      const ws = new WebSocket(`${proto}://${location.host}/ws?context=${useContext ? "on" : "off"}`);
      ws.onopen = () => { this.ws = ws; resolve(); };
      ws.onmessage = (e) => this.onMessage(JSON.parse(e.data));
      ws.onerror = () => reject(new Error("No se pudo conectar con el servidor."));
      ws.onclose = () => { this.ws = null; this.onClose(); };
    });
  }
  send(message) { if (this.open) this.ws.send(JSON.stringify(message)); }
  close() { if (this.ws) this.ws.close(); }
}

// ---------------------------------------------------------------- estadisticas de la sesion
class SessionStats {
  constructor(hop = 2) { this.hop = hop; this.reset(); }
  reset() { this.rows = []; this.peak = 0; this.seconds = { normal: 0, watch: 0, alert: 0 }; }
  add(result) {
    const t = (this.rows.length + 1) * this.hop;
    this.rows.push({ t, ...result });
    if (result.status === "scoring") {
      this.seconds[result.level] += this.hop;
      this.peak = Math.max(this.peak, result.z_smooth);
    }
  }
  get duration() { return this.rows.length * this.hop; }
  share(level) {
    const total = this.seconds.normal + this.seconds.watch + this.seconds.alert;
    return total ? Math.round((100 * this.seconds[level]) / total) : 0;
  }
  csv() {
    const head = "segundo,estado,contexto,cadencia_hz,z,z_suavizado,nivel";
    const cell = (v) => (v == null ? "" : v);
    const lines = this.rows.map((r) => [r.t, r.status, r.context, r.cadence_hz, r.z, r.z_smooth, r.level].map(cell).join(","));
    return [head, ...lines].join("\n");
  }
}

// ---------------------------------------------------------------- vista
export class LiveView extends View {
  constructor(panel, onConnection) {
    super(panel);
    this.onConnection = onConnection;
    this.cfg = { watch_z: 2.5, alert_z: 4, hop_s: 2 };
    this.points = [];
    this.stats = new SessionStats();
    this.buffer = new SampleBuffer();
    this.source = null;
    this.lastLevel = null;
    this.client = new LiveClient({ onMessage: (m) => this.handle(m), onClose: () => this.closed() });
    this.chart = new LineChart($("#chart"), { compact: true });
    this.bars = new DivergingBars($("#profile"));
    this.gauge = new Gauge($("#gauge"), { max: 8, watch: this.cfg.watch_z, alert: this.cfg.alert_z });
    this.bind();
    this.drawChart();
  }

  bind() {
    $("#btn-sensors").onclick = () => this.start(() => new DeviceMotionSource((...s) => this.buffer.push(...s)));
    $("#btn-sim").onclick = () => this.start(() => new SimulatedSource((...s) => this.buffer.push(...s), {
      speed: () => +$("#speed").value, degraded: () => $("#degrade").checked,
    }));
    $("#btn-stop").onclick = () => this.stop();
    $("#btn-reset").onclick = () => this.resetSession();
    $("#btn-csv").onclick = () => download("gaitguard_sesion.csv", this.stats.csv());
  }

  // --- ciclo de vida -------------------------------------------------
  async start(makeSource) {
    this.say("");
    try {
      const source = makeSource();
      if (source instanceof DeviceMotionSource) await source.start();    // pide permisos antes de conectar
      await this.client.connect($("#useContext").checked);
      if (!(source instanceof DeviceMotionSource)) await source.start();
      this.source = source;
    } catch (error) { this.client.close(); return this.say(error.message); }
    this.flushTimer = setInterval(() => this.flush(), 250);
    this.running(true);
    this.onConnection(true);
    this.hint(this.source instanceof DeviceMotionSource
      ? "Camina con normalidad con el celular en el bolsillo o en la mano (pantalla encendida)."
      : "Simulación: marcha sintética. Espera la calibración y luego marca «Simular marcha deteriorada».");
  }

  flush() { if (this.buffer.size && this.client.open) this.client.send(this.buffer.drain()); }

  async stop() {
    this.halt();
    if (this.client.open) {
      const saved = new Promise((resolve) => { this.onSaved = resolve; setTimeout(() => resolve(null), 1500); });
      this.client.send({ type: "finish" });
      const id = await saved;
      if (id) this.hint(`Sesión guardada en el historial (#${id}).`);
    }
    this.client.close();
  }

  halt() {
    clearInterval(this.flushTimer);
    if (this.source) this.source.stop();
    this.source = null; this.buffer.reset();
  }

  closed() { this.halt(); this.running(false); this.onConnection(false); }

  resetSession() {
    this.client.send({ type: "reset" });
    this.points = []; this.stats.reset(); this.lastLevel = null;
    $("#bar").style.width = "0"; $("#z").textContent = "—"; $("#gauge-value").textContent = "—"; this.gauge.set(null);
    this.setStatus("Calibrando…", ""); clear($("#events")).append(el("li", { class: "muted", text: "Sin eventos todavía." }));
    this.updateSummary(); this.drawChart();
  }

  running(on) {
    for (const id of ["#btn-sensors", "#btn-sim"]) $(id).disabled = on;
    for (const id of ["#btn-stop", "#btn-reset"]) $(id).disabled = !on;
  }

  // --- mensajes ------------------------------------------------------
  handle(message) {
    if (message.type === "hello") { this.cfg = message; this.gauge.setScale({ watch: message.watch_z, alert: message.alert_z }); }
    else if (message.type === "result") this.render(message);
    else if (message.type === "event") this.addEvent(message);
    else if (message.type === "saved") { if (this.onSaved) this.onSaved(message.id); }
    else if (message.type === "error") this.say(message.message);
  }

  render(r) {
    this.stats.hop = this.cfg.hop_s;
    this.stats.add(r);
    $("#btn-csv").disabled = false;
    $("#context").textContent = ctxName(r.context);
    $("#cadence").textContent = r.cadence_hz == null ? "—" : r.cadence_hz.toFixed(2) + " /s";
    if (r.status === "idle") {
      this.setStatus("Sin caminar", ""); this.hint("Empieza a caminar para analizar tu marcha.");
    } else if (r.status === "calibrating") {
      const pct = Math.round(r.progress * 100);
      $("#barwrap").style.display = "";
      $("#bar").style.width = pct + "%";
      $("#barwrap").setAttribute("aria-valuenow", pct);
      this.setStatus("Calibrando…", "");
      this.hint(`Camina con normalidad: ${pct} % de la referencia para «${ctxName(r.context)}».`);
    } else {
      $("#barwrap").style.display = "none";
      this.setStatus(LEVEL_TEXT[r.level], r.level);
      this.hint("Comparado con tu referencia de este contexto.");
      $("#z").textContent = r.z_smooth.toFixed(1);
      this.gauge.set(Math.max(0, r.z_smooth));
      $("#gauge-value").textContent = r.z_smooth.toFixed(1);
      this.points.push(r.z_smooth); if (this.points.length > MAX_POINTS) this.points.shift();
      this.drawChart();
      clear($("#drivers")).append(...(r.drivers.length ? r.drivers.map((d) =>
        el("li", { text: `${featureName(d.name)} ${d.shift >= 0 ? "↑" : "↓"} ${Math.abs(d.shift).toFixed(1)} σ` })) : [el("li", { text: "—" })]));
      this.bars.render(r.profile);
      if (r.level === "alert" && this.lastLevel !== "alert" && $("#vibrate").checked && navigator.vibrate) navigator.vibrate([200, 100, 200]);
      this.lastLevel = r.level;
    }
    this.updateSummary();
  }

  addEvent(e) {
    const list = $("#events");
    if (list.firstChild && list.firstChild.classList.contains("muted")) clear(list);
    list.prepend(el("li", {}, el("span", { class: `pip ${e.level}` }), el("time", { text: clock(e.at_s) }), el("span", { text: e.text })));
  }

  updateSummary() {
    const set = (k, v) => { $(`#summary [data-k=${k}]`).textContent = v; };
    set("time", clock(this.stats.duration));
    set("peak", this.stats.peak ? this.stats.peak.toFixed(1) : "—");
    set("watch", this.stats.share("watch") + " %");
    set("alert", this.stats.share("alert") + " %");
  }

  // --- pantalla ------------------------------------------------------
  setStatus(text, level) {
    const s = $("#status"); s.textContent = text; s.className = "status " + level;
    $("#status-card").className = "card status-card " + level;
  }
  hint(text) { $("#hint").textContent = text; }
  say(text) { $("#message").textContent = text || ""; }

  drawChart() {
    const n = this.points.length, first = MAX_POINTS - n;
    this.chart.set({
      series: [{ color: "--accent", points: this.points.map((z, i) => [first + i, z]) }],
      hlines: [{ y: this.cfg.watch_z, color: "--watch" }, { y: this.cfg.alert_z, color: "--alert" }],
      xMin: 0, xMax: MAX_POINTS - 1, yMin: Math.min(-1, ...this.points), yMax: Math.max(this.cfg.alert_z * 1.5, ...this.points, 6),
    });
  }
}
