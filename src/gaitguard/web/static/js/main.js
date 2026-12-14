import { $ } from "./dom.js";
import { ArchitectureView } from "./architecture.js";
import { HistoryView } from "./history.js";
import { LiveView } from "./live.js";
import { SimulationView } from "./simulation.js";

/** Conecta cada pestana con su vista. Las vistas se crean al cargar y se activan al mostrarse. */
class App {
  constructor() {
    const connection = (on) => { $("#dot").classList.toggle("on", on); $("#conn").textContent = on ? "conectado" : "desconectado"; };
    this.views = {
      live: new LiveView($("#panel-live"), connection),
      sim: new SimulationView($("#panel-sim")),
      arch: new ArchitectureView($("#panel-arch")),
      history: new HistoryView($("#panel-history")),
    };
    for (const name of Object.keys(this.views)) $(`#tab-${name}`).addEventListener("click", () => this.select(name));
    $(".tabs").addEventListener("keydown", (e) => this.arrows(e));
    this.select(location.hash.slice(1) in this.views ? location.hash.slice(1) : "live");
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
  }

  arrows(event) {
    const names = Object.keys(this.views), now = names.findIndex((n) => $(`#tab-${n}`).getAttribute("aria-selected") === "true");
    const next = { ArrowRight: now + 1, ArrowLeft: now - 1 }[event.key];
    if (next == null) return;
    const name = names[(next + names.length) % names.length];
    this.select(name); $(`#tab-${name}`).focus();
  }
}

new App();
