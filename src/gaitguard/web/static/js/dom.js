// Utilidades de DOM y textos en espanol. Nada de innerHTML: todo texto del servidor entra por textContent.
export const $ = (selector, root = document) => root.querySelector(selector);

export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (value !== false && value != null) node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat().filter((c) => c != null && c !== false));
  return node;
}

export const clear = (node) => { node.replaceChildren(); return node; };

export const FEATURE_LABEL = {
  cadence_hz: "cadencia", vertical_rms: "impacto vertical", horizontal_rms: "movimiento lateral",
  step_regularity: "regularidad del paso", stride_regularity: "regularidad de la zancada",
  symmetry_gap: "asimetría", harmonic_ratio: "razón armónica", spectral_entropy: "entropía espectral",
  jerk_rms: "brusquedad", step_time_cv: "variabilidad del paso",
};
const CONTEXT_LABEL = { pocket: "bolsillo", hand: "mano", bag: "bolso", flat: "plano", stairs: "escaleras" };
export const featureName = (name) => FEATURE_LABEL[name] || name;
export const ctxName = (ctx) => ctx.split("/").map((p) => CONTEXT_LABEL[p] || p).join(" · ");
export const SEVERITY_LABEL = { CALIBRATING: "calibrando", NORMAL: "normal", WATCH: "vigilancia", ALERT: "alerta" };

export function clock(seconds) {
  const s = Math.round(seconds);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

export async function request(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    let detail = response.statusText;
    try { detail = (await response.json()).detail || detail; } catch { /* sin cuerpo */ }
    throw new Error(typeof detail === "string" ? detail : "Solicitud inválida");
  }
  return response.json();
}

export function download(filename, text, type = "text/csv") {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const link = el("a", { href: url, download: filename });
  document.body.append(link); link.click(); link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// Clase base de las vistas: cada pestana es una subclase con su propio panel.
export class View {
  constructor(panel) { this.panel = panel; this.loaded = false; }
  /** Se llama la primera vez que la pestana se muestra. */
  async onFirstShow() {}
  /** Se llama cada vez que la pestana se muestra. */
  onShow() {}
  async show() {
    if (!this.loaded) { this.loaded = true; await this.onFirstShow(); }
    this.onShow();
  }
}
