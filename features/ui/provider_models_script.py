"""Settings table for comparing provider models without contacting providers."""

PROVIDER_MODELS_SCRIPT: str = r"""
const MODEL_KIND_LABELS = {
  chat: "Text chat", vision: "Chat with image input", image: "Image generation",
  video: "Video generation", audio: "Audio model", embedding: "Embeddings", other: "Specialized model"
};
const modelDateFormatter = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeZone: "UTC" });
const modelUsdFormatter = new Intl.NumberFormat(undefined, { style: "currency", currency: "USD", maximumFractionDigits: 4 });

function modelCanEnterPicker(row) {
  return !row.details?.kind || ["chat", "vision"].includes(row.details.kind);
}

function filterProviderModels(rows, query, kind, sort) {
  const matching = rows.filter(row => {
    const capabilities = MODEL_KIND_LABELS[row.details?.kind] || "";
    const matchesType = kind === "all" || (kind === "chat") === modelCanEnterPicker(row);
    return matchesType && (row.id + " " + (row.details?.name || "") + " " + capabilities).toLowerCase().includes(query);
  });
  if (sort === "input" || sort === "output") {
    const index = sort === "input" ? 0 : 1;
    matching.sort((a, b) => (a.details?.rates?.[index] ?? Infinity) - (b.details?.rates?.[index] ?? Infinity));
  }
  return matching;
}

function renderProviderModelPricing(catalog) {
  const pricing = document.getElementById("provider-model-pricing");
  const note = document.getElementById("provider-model-price-note");
  const link = document.getElementById("provider-model-price-source");
  const withSource = Boolean(catalog?.pricing_url);
  pricing.hidden = !withSource;
  link.hidden = !withSource;
  if (withSource) { link.href = catalog.pricing_url; } else { link.removeAttribute("href"); }
  note.textContent = "USD per 1M uncached text tokens. Rates can vary by context, plan or region.";
  if (catalog?.reference_date) {
    note.textContent += " Reference prices checked " + modelDateFormatter.format(new Date(catalog.reference_date + "T00:00:00Z")) + ".";
  }
}

function renderScopedProviderModels(provider, catalog) {
  const box = document.getElementById("provider-models-list");
  const search = document.getElementById("provider-model-search");
  const filters = document.getElementById("provider-model-filters");
  const empty = document.getElementById("provider-model-empty");
  const table = document.getElementById("provider-model-table");
  const rows = catalog?.models || [];
  const query = search.value.trim().toLowerCase();
  const kind = document.getElementById("provider-model-kind").value;
  const sort = document.getElementById("provider-model-sort").value;
  const focusedModel = box.contains(document.activeElement) ? document.activeElement.dataset.model : null;
  const matching = filterProviderModels(rows, query, kind, sort);
  filters.hidden = !rows.length;
  table.hidden = !matching.length;
  empty.hidden = Boolean(matching.length);
  renderProviderModelPricing(catalog);
  box.replaceChildren();
  if (!matching.length) {
    empty.textContent = rows.length ? "No models match these filters." :
      provider === "builtin" ? "Install a Built-in Private AI tier to add models." :
      !isProviderReady(provider) ? "Connect this provider to load its models." :
      catalog?.checked_at ? "This provider reported no available models." : "Check for models to load this provider’s catalog.";
    return;
  }
  const fragment = document.createDocumentFragment();
  for (const row of matching) { fragment.append(renderProviderModelRow(provider, row, catalog.checked_at)); }
  box.append(fragment);
  if (focusedModel) {
    Array.from(box.querySelectorAll("input")).find(input => input.dataset.model === focusedModel)?.focus();
  }
}

function renderProviderModelRow(provider, row, checkedAt) {
  const tr = document.createElement("tr");
  const heading = document.createElement("th");
  const name = document.createElement("span");
  const note = document.createElement("small");
  const details = row.details || {};
  const title = provider === "builtin" ? formatBuiltinModelLabel(row.id) : details.name || row.id;
  heading.scope = "row";
  name.textContent = title;
  heading.append(name);
  if (title !== row.id && provider !== "builtin") {
    const id = document.createElement("small");
    id.className = "prov-model-id";
    id.textContent = row.id;
    heading.append(id);
  }
  const date = details.date ? modelDateFormatter.format(new Date(details.date + "T00:00:00Z")) : "Date unavailable";
  const capability = MODEL_KIND_LABELS[details.kind] || "Type unavailable";
  note.textContent = [capability, provider === "builtin" ? "On-device" : date, !row.available && (checkedAt ? "Unavailable" : "Awaiting check")].filter(Boolean).join(" · ");
  heading.append(note);
  tr.append(heading);
  for (const index of [0, 1]) {
    const price = document.createElement("td");
    const rate = details.rates?.[index];
    price.className = "prov-model-rate";
    price.textContent = Number.isFinite(rate) ? modelUsdFormatter.format(rate) : "—";
    if (!Number.isFinite(rate)) { price.title = "Rate unavailable"; price.setAttribute("aria-label", "Rate unavailable"); }
    if (index === 0 && details.price_basis) {
      const basis = document.createElement("small");
      basis.textContent = details.price_basis;
      price.append(basis);
    }
    tr.append(price);
  }
  const action = document.createElement("td");
  if (modelCanEnterPicker(row)) { action.append(providerPickerSwitch(provider, row)); }
  else { action.textContent = "—"; action.setAttribute("aria-label", "Specialized model"); }
  tr.append(action);
  return tr;
}

function providerPickerSwitch(provider, row) {
  const toggle = document.createElement("input");
  toggle.type = "checkbox";
  toggle.dataset.model = row.id;
  toggle.setAttribute("switch", "");
  toggle.setAttribute("role", "switch");
  toggle.setAttribute("aria-label", "Show " + row.id + " in chat pickers");
  toggle.checked = row.enabled;
  toggle.disabled = !row.available && !row.enabled;
  toggle.addEventListener("change", async function () {
    const enabled = toggle.checked;
    toggle.disabled = true;
    try {
      const url = catalogProviderUrl(provider) + "&model=" + encodeURIComponent(row.id);
      const res = await areaFetch(url, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ enabled }) });
      if (!res.ok) { throw new Error("Model visibility could not be saved."); }
      modelCatalogRead = null;
      await Promise.all([loadModels(), syncSelectedProviderPanel(providerEl.value, true)]);
    } catch (error) {
      toggle.checked = !enabled;
      showToast(error.message, 3500);
    } finally { toggle.disabled = !row.available && !toggle.checked; }
  });
  return toggle;
}
"""
