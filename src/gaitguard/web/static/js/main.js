import { $ } from "./dom.js";
import { ArchitectureView } from "./architecture.js";
import { HistoryView } from "./history.js";
import { HomeView } from "./home.js";
import { hydrateIcons } from "./icons.js";
import { LiveView } from "./live.js";
import { SimulationView } from "./simulation.js";

/** Conecta cada pestana con su vista. Las vistas se crean al cargar y se activan al mostrarse. */
class App {
  constructor() {
    hydrateIcons();
    const connection = (on) => { $("#dot").classList.toggle("on", on); $("#conn").textContent = on ? "conectado" : "desconectado"; };
    const go = (name) => { this.select(name); window.scrollTo({ top: 0, behavior: "smooth" }); };
    this.views = {
      home: new HomeView($("#panel-home"), go),
      live: new LiveView($("#panel-live"), connection),
      sim: new SimulationView($("#panel-sim")),
      arch: new ArchitectureView($("#panel-arch")),
      history: new HistoryView($("#panel-history")),
    };
    for (const name of Object.keys(this.views)) $(`#tab-${name}`).addEventListener("click", () => this.select(name));
    for (const button of document.querySelectorAll("[data-goto]")) button.addEventListener("click", () => go(button.dataset.goto));
    $(".tabs").addEventListener("keydown", (e) => this.arrows(e));
    this.revealer = new Revealer();
    window.addEventListener("hashchange", () => {
      const name = location.hash.slice(1);
      if (name in this.views) this.select(name);
    });
    const start = location.hash.slice(1);
    this.select(start in this.views ? start : "home");
  }

  select(name) {
    for (const [key, view] of Object.entries(this.views)) {
      const active = key === name;
      view.panel.hidden = !active;
      $(`#tab-${key}`).setAttribute("aria-selected", active);
      $(`#tab-${key}`).tabIndex = active ? 0 : -1;
    }
    history.replaceState(null, "", "#" + name);
    this.views[name].show();
    this.revealer.watch(this.views[name].panel);
  }

  arrows(event) {
    const names = Object.keys(this.views), now = names.findIndex((n) => $(`#tab-${n}`).getAttribute("aria-selected") === "true");
    const next = { ArrowRight: now + 1, ArrowLeft: now - 1 }[event.key];
    if (next == null) return;
    const name = names[(next + names.length) % names.length];
    this.select(name); $(`#tab-${name}`).focus();
  }
}

/** Hace aparecer suavemente los bloques ``.reveal`` cuando entran en pantalla. */
class Revealer {
  constructor() {
    this.observer = "IntersectionObserver" in window
      ? new IntersectionObserver((entries) => entries.forEach((e) => {
        if (e.isIntersecting) { e.target.classList.add("shown"); this.observer.unobserve(e.target); }
      }), { threshold: 0.12 })
      : null;
  }

  watch(panel) {
    for (const node of panel.querySelectorAll(".reveal:not(.shown)")) {
      if (this.observer) this.observer.observe(node); else node.classList.add("shown");
    }
  }
}

new App();
