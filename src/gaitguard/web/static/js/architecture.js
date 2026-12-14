import { $, View, clear, el, request } from "./dom.js";

const STAT_LABEL = [
  ["modules", "Módulos"], ["classes", "Clases"], ["abstract", "Abstractas"],
  ["dataclasses", "Dataclasses"], ["mixins", "Con mixin"], ["lines", "Líneas"],
];
const KIND_LABEL = { abstract: "abstracta", dataclass: "dataclass", enum: "enum", class: "clase" };

export class ArchitectureView extends View {
  async onFirstShow() {
    try { this.data = await request("/api/architecture"); }
    catch (e) { this.panel.prepend(el("p", { class: "error", text: e.message })); return; }
    const { stats } = this.data;
    clear($("#arch-stats")).append(...STAT_LABEL.map(([key, label]) =>
      el("div", { class: "stat" }, el("small", { text: label }), el("b", { text: stats[key].toLocaleString("es") }))));
    this.concepts();
    this.patterns();
    this.registries();
    this.trees();
    $("#arch-filter").addEventListener("input", (e) => this.concepts(e.target.value));
  }

  refs(refs) {
    return el("ul", { class: "refs" }, refs.map((r) => el("li", {},
      el("code", { text: r.ref.split(".").slice(-2).join(".") }),
      el("span", { class: "file", text: r.file + (r.doc ? " — " + r.doc : "") }))));
  }

  card(title, text, refs) {
    return el("article", { class: "concept" }, el("h3", { text: title }), el("p", { text }), this.refs(refs));
  }

  concepts(filter = "") {
    const q = filter.trim().toLowerCase();
    const shown = this.data.concepts.filter((c) =>
      !q || `${c.name} ${c.idea} ${c.refs.map((r) => r.ref).join(" ")}`.toLowerCase().includes(q));
    clear($("#arch-concepts")).append(...(shown.length ? shown.map((c) => this.card(c.name, c.idea, c.refs))
      : [el("p", { class: "muted", text: "Sin coincidencias." })]));
  }

  patterns() {
    clear($("#arch-patterns")).append(...this.data.patterns.map((p) => this.card(p.name, p.purpose, p.refs)));
  }

  registries() {
    clear($("#arch-registries")).append(...this.data.registries.map((reg) =>
      el("article", { class: "concept" }, el("h3", { text: reg.kind }),
        el("ul", { class: "refs" }, reg.plugins.map((p) => el("li", {},
          el("code", { text: `"${p.name}"` }), " → ", el("code", { text: p.class }),
          el("span", { class: "file", text: p.doc })))))));
  }

  node(n) {
    const label = el("div", { class: "node" },
      el("code", { class: n.kind === "abstract" ? "abs" : "", text: n.name }), " ",
      el("span", { class: `tag ${n.kind}`, text: KIND_LABEL[n.kind] }),
      el("span", { class: "meta", text: [
        n.module, n.abstract_methods.length ? `abstractos: ${n.abstract_methods.join(", ")}` : "", n.doc,
      ].filter(Boolean).join(" · ") }));
    return el("li", {}, label, n.children.length ? el("ul", {}, n.children.map((c) => this.node(c))) : null);
  }

  trees() {
    clear($("#arch-trees")).append(...this.data.trees.map((t) => el("ul", { class: "tree" }, this.node(t))));
  }
}
