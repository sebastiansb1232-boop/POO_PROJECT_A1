// Iconos de trazo (24x24) dibujados a mano para la pagina. Se insertan como SVG, nunca con innerHTML de datos.
const PATHS = {
  steps: "M7 3c1.7 0 3 1.8 3 4.5S8.7 12 7 12 4 10.2 4 7.5 5.3 3 7 3zM5 14h4l-.5 3.5a1.5 1.5 0 0 1-3 0L5 14zM17 7c1.7 0 3 1.8 3 4.5S18.7 16 17 16s-3-1.8-3-4.5S15.3 7 17 7zM15 18h4l-.5 2.5a1.5 1.5 0 0 1-3 0L15 18z",
  anchor: "M12 7a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM12 7v14M5 12H2a10 10 0 0 0 20 0h-3M8 11h8",
  refresh: "M20 11a8 8 0 0 0-14.6-4.5L3 9M3 4v5h5M4 13a8 8 0 0 0 14.6 4.5L21 15M21 20v-5h-5",
  phone: "M8 2h8a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zM11 18h2",
  filter: "M3 5h18l-7 8v6l-4 2v-8L3 5z",
  pocket: "M4 4h16v6a8 8 0 0 1-16 0V4zM4 4l8 6 8-6",
  chart: "M3 3v18h18M7 15l4-4 3 3 5-6",
  layers: "M12 3l9 5-9 5-9-5 9-5zM3 13l9 5 9-5M3 17l9 5 9-5",
  bell: "M6 8a6 6 0 1 1 12 0c0 7 3 8 3 8H3s3-1 3-8zM10 20a2 2 0 0 0 4 0",
  brain: "M9 3a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 3 3h0a3 3 0 0 0 3-3V6a3 3 0 0 0-3-3zM15 3a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-3 3h0a3 3 0 0 1-3-3",
  elder: "M13 4a2 2 0 1 1-4 0 2 2 0 0 1 4 0zM10 8l-2 6 3 1 1 6M10 8l4 2 2 3M14 13l-2 8M18 11v10",
  rehab: "M4 12h3l2-5 4 10 2-5h5",
  neuro: "M12 2a7 7 0 0 0-7 7c0 3 2 4.5 2 7v2h10v-2c0-2.5 2-4 2-7a7 7 0 0 0-7-7zM9 22h6M12 6v5l3 2",
  family: "M8 7a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM17 9a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM2 21v-3a5 5 0 0 1 10 0v3M13 21v-2a4 4 0 0 1 8 0v2",
  check: "M4 12l5 5L20 6",
  x: "M6 6l12 12M18 6L6 18",
  code: "M8 6l-6 6 6 6M16 6l6 6-6 6",
  shield: "M12 2l8 3v6c0 5-3.5 9.5-8 11-4.5-1.5-8-6-8-11V5l8-3z",
  cpu: "M6 6h12v12H6zM9 9h6v6H9zM9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4",
  test: "M9 2h6M10 2v6L4 19a2 2 0 0 0 1.8 3h12.4a2 2 0 0 0 1.8-3L14 8V2M7 14h10",
  arrow: "M5 12h14M13 6l6 6-6 6",
  play: "M7 4l13 8-13 8V4z",
  stairs: "M3 20h5v-5h5v-5h5V5h3",
  eye: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z",
  target: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM12 12h.01",
};

const NS = "http://www.w3.org/2000/svg";

/** Devuelve un <svg> con el icono pedido. ``size`` en px. */
export function icon(name, { size = 24, label = "", className = "icon" } = {}) {
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("width", size);
  svg.setAttribute("height", size);
  svg.setAttribute("class", className);
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "1.8");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  if (label) { svg.setAttribute("role", "img"); svg.setAttribute("aria-label", label); }
  else svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(NS, "path");
  path.setAttribute("d", PATHS[name] || PATHS.target);
  svg.append(path);
  return svg;
}

/** Reemplaza cada <i data-icon="nombre"> del documento por su SVG. */
export function hydrateIcons(root = document) {
  for (const slot of root.querySelectorAll("i[data-icon]")) {
    const svg = icon(slot.dataset.icon, { size: +(slot.dataset.size || 24), className: "icon " + (slot.className || "") });
    slot.replaceWith(svg);
  }
}
