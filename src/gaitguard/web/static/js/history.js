import { $, View, clear, clock, download, el, request } from "./dom.js";
import { LineChart } from "./charts.js";

export class HistoryView extends View {
  constructor(panel) {
    super(panel);
    $("#hist-refresh").onclick = () => this.load();
    $("#hist-clear").onclick = async () => {
      if (!confirm("¿Borrar todo el historial?")) return;
      await request("/api/sessions", { method: "DELETE" });
      this.load();
    };
  }

  onShow() { return this.load(); }

  async load() {
    const list = clear($("#hist-list"));
    let sessions;
    try { sessions = await request("/api/sessions"); }
    catch (e) { return list.append(el("p", { class: "error", text: e.message })); }
    if (!sessions.length) {
      return list.append(el("div", { class: "card" }, el("p", { class: "muted", text: "Todavía no hay sesiones. Usa la pestaña «En vivo» y pulsa «Detener y guardar»." })));
    }
    for (const s of sessions) list.append(this.card(s));
    sessions.forEach((s, i) => this.spark(list.children[i], s));
  }

  card(s) {
    const total = Math.max(1, s.seconds_by_level.normal + s.seconds_by_level.watch + s.seconds_by_level.alert);
    const part = (level) => { const i = el("i", { class: level, title: `${level}: ${s.seconds_by_level[level]} s` }); i.style.width = (100 * s.seconds_by_level[level]) / total + "%"; return i; };
    const date = new Date(s.started_at).toLocaleString("es", { dateStyle: "medium", timeStyle: "short" });
    return el("article", { class: "card session" },
      el("header", {}, el("b", { text: `Sesión #${s.id}` }), el("span", { class: "muted", text: date })),
      el("div", { class: "stats four" },
        this.stat("Duración", clock(s.duration_s)), this.stat("Ventanas", s.windows), this.stat("Pico z", s.peak_z.toFixed(1)),
        this.stat("Alertas", s.events.filter((e) => e.level === "alert").length)),
      el("div", { class: "stack-bar" }, part("normal"), part("watch"), part("alert")),
      el("canvas", { "aria-label": "Evolución de z" }),
      el("details", {}, el("summary", { text: `Eventos (${s.events.length})` }),
        el("ol", { class: "events" }, s.events.length ? s.events.map((e) => el("li", {},
          el("span", { class: `pip ${e.level}` }), el("time", { text: clock(e.at_s) }), el("span", { text: e.text }))) : [el("li", { class: "muted", text: "Sin eventos." })])),
      el("div", { class: "row" }, el("button", { text: "Exportar CSV", onclick: () => download(`sesion_${s.id}.csv`,
        "segundo,z_suavizado\n" + s.timeline.map((p) => p.join(",")).join("\n")) })));
  }

  stat(label, value) { return el("div", { class: "stat" }, el("small", { text: label }), el("b", { text: String(value) })); }

  spark(card, s) {
    new LineChart($("canvas", card), { compact: true }).set({
      series: [{ color: "--accent", points: s.timeline }],
    });
  }
}
