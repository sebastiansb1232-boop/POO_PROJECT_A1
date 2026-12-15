import { $, SEVERITY_LABEL, View, clear, ctxName, el, featureName, request } from "./dom.js";
import { LineChart } from "./charts.js";

const FIELDS = ["n_days", "drift_start", "drift_end", "max_deterioration", "mix_variation"];

export class SimulationView extends View {
  constructor(panel) {
    super(panel);
    this.form = $("#sim-form");
    this.chart = new LineChart($("#sim-chart"), {
      xLabel: "día", onHover: (day) => this.tooltip(day),
    });
    this.result = null;
    this.showDaily = false;
    this.form.addEventListener("submit", (e) => { e.preventDefault(); this.run(); });
    this.form.addEventListener("input", () => this.syncOutputs());
    $("#sim-context").addEventListener("change", () => this.draw());
    this.syncOutputs();
  }

  syncOutputs() {
    for (const name of FIELDS) $(`#o-${name}`).textContent = this.form.elements[name].value;
  }

  body() {
    const f = this.form.elements;
    return {
      n_days: +f.n_days.value, drift_start: +f.drift_start.value, drift_end: +f.drift_end.value,
      max_deterioration: +f.max_deterioration.value, mix_variation: +f.mix_variation.value,
      acute_day: f.acute.checked ? +f.acute_day.value : null, seed: +f.seed.value, use_context: f.use_context.checked,
      model: f.model.value,
    };
  }

  async run() {
    const button = $("#sim-run"), error = $("#sim-error");
    error.textContent = ""; button.disabled = true; button.textContent = "Simulando…";
    try {
      this.result = await request("/api/simulate", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(this.body()),
      });
      this.show_result();
    } catch (e) { error.textContent = e.message; }
    finally { button.disabled = false; button.textContent = "Simular"; }
  }

  show_result() {
    const r = this.result;
    $("#sim-empty").hidden = true; $("#sim-result").hidden = false;
    const kpi = (label, value, cls = "") => el("div", { class: "stat" }, el("small", { text: label }), el("b", { class: cls, text: value }));
    const day = (d) => (d == null ? "no detecta" : `día ${d}`);
    clear($("#sim-kpis")).append(
      kpi("Alerta (doble base)", day(r.first_alert_day), r.first_alert_day == null ? "bad" : "good"),
      kpi("Solo adaptativo", day(r.first_fast_alert_day), r.first_fast_alert_day == null ? "bad" : ""),
      kpi("Falsas vigilancias", String(r.false_watch_days), r.false_watch_days ? "bad" : "good"),
      kpi("Cómputo", r.elapsed_s + " s"));
    const select = clear($("#sim-context"));
    Object.keys(r.series).forEach((ctx) => select.append(el("option", { value: ctx, text: ctxName(ctx) })));
    this.verdict();
    this.draw();
    this.table();
    this.story();
  }

  draw() {
    const r = this.result, rows = r.series[$("#sim-context").value] || [];
    const pts = (key) => rows.filter((d) => d[key] != null).map((d) => [d.day, d[key]]);
    const req = r.request;
    const alertDay = rows.find((d) => d.severity === "ALERT");
    this.rows = rows;
    this.chart.set({
      series: [
        { color: "--fast", points: pts("fast_index"), width: 2.4 },
        { color: "--accent", points: pts("drift_index"), width: 3 },
      ],
      hlines: [{ y: r.thresholds.watch, color: "--watch" }, { y: r.thresholds.alert, color: "--alert" }],
      bands: [{ x0: req.drift_start, x1: req.drift_end }],
      vlines: req.acute_day == null ? [] : [{ x: req.acute_day, color: "--muted" }],
      markers: alertDay ? [{ x: alertDay.day, y: alertDay.drift_index, color: "--alert" }] : [],
      xMin: 0, xMax: req.n_days - 1,
    });
    clear($("#sim-legend")).append(
      el("span", { class: "key slow", text: "línea base lenta (ancla)" }),
      el("span", { class: "key fast", text: "línea base rápida (se adapta)" }),
      el("span", { class: "key watch dash", text: "vigilancia" }), el("span", { class: "key alert dash", text: "alerta" }),
      el("span", { text: "zona sombreada: la marcha se deteriora · línea punteada vertical: día anómalo aislado" }));
  }

  tooltip(day) {
    const d = (this.rows || []).find((row) => row.day === day);
    if (!d || d.drift_index == null) return [`día ${day}`];
    return [`día ${day} · ${SEVERITY_LABEL[d.severity]}`, `lenta: ${d.drift_index.toFixed(2)}`, `rápida: ${d.fast_index.toFixed(2)}`];
  }

  table() {
    const body = $("#sim-alerts tbody"), alerts = this.result.alerts;
    clear(body).append(...(alerts.length ? alerts.map((a) => el("tr", {},
      el("td", { text: a.day }), el("td", { text: ctxName(a.context) }),
      el("td", {}, el("span", { class: `tag ${a.severity}`, text: SEVERITY_LABEL[a.severity] })),
      el("td", { text: this.causes(a.message) }))) :
      [el("tr", {}, el("td", { colspan: 4, class: "muted", text: "Sin alertas." }))]));
  }

  /** "jerk_rms -5.5 sd" -> "brusquedad ↓5.5 σ" */
  causes(message) {
    const text = message.split("causas: ")[1] || message;
    return text.replace(/([a-z_]+) ([+-]\d+(?:\.\d+)?) sd/g, (_, name, v) =>
      `${featureName(name)} ${+v >= 0 ? "↑" : "↓"}${Math.abs(v)} σ`);
  }

  /** Lo que hay que mirar primero: cuantos dias antes avisa GaitGuard frente a un detector tradicional. */
  verdict() {
    const r = this.result, start = r.request.drift_start, slow = r.first_alert_day, fast = r.first_fast_alert_day;
    const item = (cls, label, value) => el("div", { class: "vb-item " + cls }, el("small", { text: label }), el("b", { text: value }));
    const after = slow == null ? "no detectó" : `día ${slow}`;
    let message;
    if (slow != null && fast == null) message = ["GaitGuard detectó el deterioro ", `${slow - start} días después de que empezó`, ". El detector tradicional no lo detectó nunca: se acostumbró al cambio."];
    else if (slow != null && fast != null && slow < fast) message = ["GaitGuard avisó ", `${fast - slow} días antes`, " que el detector tradicional."];
    else if (slow != null) message = ["Los dos detectores alertaron. Con un deterioro ", "rápido", " ambos lo notan; la ventaja aparece cuando el cambio es lento."];
    else message = ["Con estos parámetros el cambio es ", "demasiado pequeño", " para alertar."];
    clear($("#sim-verdict")).append(
      item("", "La marcha empieza a deteriorarse", `día ${start}`),
      item("win", "GaitGuard (línea base ancla)", after),
      item("lose", "Detector tradicional (solo se adapta)", fast == null ? "nunca" : `día ${fast}`),
      el("p", { class: "vb-text" }, message[0], el("b", { text: message[1] }), message[2]));
  }

  story() {
    const r = this.result, slow = r.first_alert_day, fast = r.first_fast_alert_day;
    let text = `La deriva empieza el día ${r.request.drift_start}. `;
    text += slow == null ? "La línea base lenta no llegó a alertar. " : `La línea base lenta alerta el día ${slow}. `;
    text += fast == null
      ? "El detector que solo se adapta nunca alerta: cada día toma como normal el deterioro de los días anteriores."
      : `El detector que solo se adapta alerta el día ${fast}.`;
    $("#sim-story").textContent = text;
  }
}
