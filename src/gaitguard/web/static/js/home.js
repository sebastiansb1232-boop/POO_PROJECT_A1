import { $, View, clear, el, request } from "./dom.js";
import { LineChart } from "./charts.js";
import { icon } from "./icons.js";

/** Los objetivos especificos del proyecto (docs/01) y la pestana donde se comprueba cada uno. */
const GOALS = [
  { title: "Extraer la marcha de la señal", text: "10 medidas con sentido físico a partir del acelerómetro a 50 Hz.", where: "live", whereText: "En vivo › Perfil de la marcha" },
  { title: "Comparar contra la propia persona", text: "Doble línea base: ancla congelada y rápida que se reentrena cada día.", where: "sim", whereText: "Simulación" },
  { title: "Separar por contexto", text: "Bolsillo, mano o bolso; plano o escaleras, detectados solos.", where: "live", whereText: "En vivo › Contexto" },
  { title: "Explicar cada alerta", text: "Qué medidas cambiaron y cuántas desviaciones estándar.", where: "sim", whereText: "Simulación › Alertas emitidas" },
  { title: "Comparar modelos de IA", text: "PCA, Isolation Forest, autoencoder y ensamble con la misma interfaz.", where: "sim", whereText: "Simulación › Modelo" },
  { title: "Procesar en paralelo", text: "Cola acotada y multiprocesamiento: ×1.75 con resultados idénticos.", where: "arch", whereText: "Arquitectura › StreamEngine" },
  { title: "Probarlo en un celular real", text: "Página web con WebSocket: no hay que instalar nada.", where: "live", whereText: "En vivo › Usar sensores" },
  { title: "POO como eje del diseño", text: "Clases abstractas, herencia, polimorfismo y 11 patrones de diseño.", where: "arch", whereText: "Arquitectura POO" },
];

export class HomeView extends View {
  /** @param {(tab:string) => void} go cambia de pestana */
  constructor(panel, go) {
    super(panel);
    this.go = go;
    this.chart = new LineChart($("#hero-chart"), { onHover: (day) => this.tooltip(day) });
    this.renderGoals();
  }

  async onFirstShow() {
    await Promise.allSettled([this.loadNumbers(), this.loadHeroChart()]);
  }

  renderGoals() {
    clear($("#goals")).append(...GOALS.map((goal, i) => el("article", { class: "goal" },
      el("span", { class: "goal-num", text: String(i + 1).padStart(2, "0") }),
      el("div", { class: "goal-body" },
        el("h3", { text: goal.title }),
        el("p", { text: goal.text }),
        el("button", { class: "link", onclick: () => this.go(goal.where) }, icon("eye", { size: 16 }), " ", goal.whereText)),
      el("span", { class: "goal-state", title: "Objetivo cumplido" }, icon("check", { size: 18 }), " Cumplido"))));
  }

  async loadNumbers() {
    let stats = { classes: 86, abstract: 7, modules: 49 };
    try { stats = (await request("/api/architecture")).stats; } catch { /* se quedan las cifras conocidas */ }
    const numbers = [
      [stats.classes, "clases"], [stats.abstract, "clases abstractas"], [11, "patrones de diseño"],
      [4, "modelos de IA"], [79, "pruebas automáticas"], ["97 %", "de cobertura"],
    ];
    clear($("#home-numbers")).append(...numbers.map(([n, label]) =>
      el("div", { class: "number" }, el("b", { text: String(n) }), el("small", { text: label }))));
  }

  async loadHeroChart() {
    try {
      this.result = await request("/api/simulate", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}),
      });
    } catch {
      $("#hero-slow").textContent = "no disponible"; $("#hero-fast").textContent = "no disponible";
      return;
    }
    const r = this.result;
    // el contexto con mas dias analizados es el mas representativo
    const [, rows] = Object.entries(r.series).sort((a, b) => b[1].length - a[1].length)[0];
    this.rows = rows;
    const pts = (key) => rows.filter((d) => d[key] != null).map((d) => [d.day, d[key]]);
    const alertRow = rows.find((d) => d.severity === "ALERT");
    this.chart.set({
      series: [
        { color: "--fast", points: pts("fast_index"), width: 2.6 },
        { color: "--accent", points: pts("drift_index"), width: 3.4 },
      ],
      hlines: [{ y: r.thresholds.alert, color: "--alert" }],
      bands: [{ x0: r.request.drift_start, x1: r.request.drift_end }],
      markers: alertRow ? [{ x: alertRow.day, y: alertRow.drift_index, color: "--alert" }] : [],
      xMin: 0, xMax: r.request.n_days - 1,
    });
    const slow = r.first_alert_day, fast = r.first_fast_alert_day;
    $("#hero-slow").textContent = slow == null ? "no alertó" : `alerta el día ${slow}`;
    $("#hero-fast").textContent = fast == null ? "nunca alerta" : `alerta el día ${fast}`;
  }

  tooltip(day) {
    const d = (this.rows || []).find((row) => row.day === day);
    if (!d || d.drift_index == null) return [`día ${day}`];
    return [`día ${day}`, `ancla: ${d.drift_index.toFixed(2)}`, `rápida: ${d.fast_index.toFixed(2)}`];
  }
}
