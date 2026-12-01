"""Comparison table styles shared by the provider settings view."""

PROVIDER_MODELS_STYLES_CSS: str = r"""<style id="realm-provider-models">
.prov-model-section { display: grid; gap: 0.55rem; min-width: 0; }
.prov-model-toolbar { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem; }
.prov-model-toolbar h3 { color: var(--text); font-size: calc(1rem * var(--ui-scale, 1)); font-weight: 650; margin: 0; }
.prov-model-meta { color: var(--text-muted); font-size: calc(0.74rem * var(--ui-scale, 1)); margin: 0; }
.prov-model-meta:empty { display: none; }
.prov-model-meta a { color: var(--accent); text-decoration: underline; text-underline-offset: 0.18em; }
.prov-model-filters { display: flex; flex-wrap: wrap; gap: 0.45rem; }
.prov-model-search { min-width: 0; padding: 0.48rem 0.6rem; border: 1px solid var(--border-control); border-radius: 0.5rem; background: var(--surface-raised); color: var(--text); font-size: calc(0.78rem * var(--ui-scale, 1)); }
#provider-model-search { flex: 1 1 9rem; }
.prov-model-table { border-collapse: separate; border-spacing: 0; table-layout: fixed; inline-size: 100%; font-size: calc(0.8rem * var(--ui-scale, 1)); }
.prov-model-table thead th { position: sticky; inset-block-start: 0; z-index: 1; background: var(--surface-raised); color: var(--text-muted); white-space: nowrap; }
.prov-model-table thead th:nth-child(2), .prov-model-table thead th:nth-child(3) { inline-size: 17%; }
.prov-model-table thead th:last-child { inline-size: 19%; }
.prov-model-table th, .prov-model-table td { padding: 0.56rem 0.46rem; border-block-end: 1px solid var(--border-subtle); text-align: start; vertical-align: middle; }
.prov-model-table th[scope="row"] { color: var(--text); font-weight: 600; overflow-wrap: anywhere; }
.prov-model-table :is(th, td):last-child { text-align: center; }
.prov-model-table small { display: block; color: var(--text-muted); font-size: 0.85em; line-height: 1.35; font-weight: 400; margin-block-start: 0.16rem; }
.prov-model-table .prov-model-id { font-family: var(--font-mono, monospace); }
.prov-model-table tbody tr:nth-child(even) { background: color-mix(in oklab, var(--surface-raised) 42%, transparent); }
.prov-model-rate { font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.prov-model-table input[type="checkbox"] { max-inline-size: 100%; }
.prov-model-table input:focus-visible, .prov-model-filters :focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
@container (max-width: 37rem) {
  .prov-model-table thead th:last-child { white-space: normal; }
  .prov-model-table th, .prov-model-table td { padding-inline: 0.3rem; }
}
</style>"""
