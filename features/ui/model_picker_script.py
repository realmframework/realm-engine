"""Keyboard-accessible model picker using the shared anchored popover."""

MODEL_PICKER_SCRIPT: str = r"""
function bindModelPicker(select) {
  if (!select || select._modelPicker) { return; }
  const popup = document.createElement("div");
  const trigger = document.createElement("button");
  const search = document.createElement("input");
  const list = document.createElement("div");
  const title = select.getAttribute("aria-label") || "Model";
  trigger.type = "button";
  trigger.id = select.id + "-trigger";
  trigger.className = (select.id === "cp-model-select" ? "cp-meta-select " : "") + "model-picker-trigger";
  trigger.setAttribute("popovertarget", select.id + "-picker");
  trigger.setAttribute("aria-controls", select.id + "-picker");
  trigger.setAttribute("aria-expanded", "false");
  popup.id = select.id + "-picker";
  popup.className = "rail-popover model-picker";
  popup.setAttribute("popover", "auto");
  popup.setAttribute("role", "group");
  popup.setAttribute("aria-label", title);
  search.type = "search";
  search.placeholder = "Find a model";
  search.setAttribute("aria-label", "Find a model");
  list.className = "model-picker-list";
  popup.append(search, list);
  select.after(trigger);
  if (HAS_NATIVE_POPOVER) { trigger.after(popup); }
  else { document.body.append(popup); } // Keep viewport coordinates on WebViews without a top layer.
  select.hidden = true;
  select._modelPicker = { trigger, popup, signature: null };
  const place = () => positionPopoverNearTrigger(popup, trigger, { preferAbove: true });
  bindAnchoredPopover(popup.id, trigger.id, { preferAbove: true });

  function render() {
    const fragment = document.createDocumentFragment();
    const query = search.value.trim().toLowerCase();
    let group = null;
    let count = 0;
    for (const option of select.options) {
      if (!option.value || option.disabled) { continue; }
      const provider = option.parentElement.label || PROVIDER_LABELS[option.dataset.provider] || "";
      if (!(option.textContent + " " + provider).toLowerCase().includes(query)) { continue; }
      if (provider && provider !== group) {
        const heading = document.createElement("div");
        heading.className = "model-picker-group";
        heading.textContent = provider;
        fragment.append(heading);
        group = provider;
      }
      const entry = document.createElement("button");
      entry.type = "button";
      entry.className = "turn-popover-item";
      entry.textContent = option.textContent;
      entry.title = option.textContent;
      entry.setAttribute("aria-pressed", String(option.selected));
      const index = option.index;
      entry.addEventListener("click", function () {
        select.selectedIndex = index;
        select.dispatchEvent(new Event("change", { bubbles: true }));
        syncModelPicker(select);
        safeHidePopover(popup);
        trigger.focus();
      });
      fragment.append(entry);
      count++;
    }
    if (!count) {
      const empty = document.createElement("p");
      empty.className = "model-picker-group";
      empty.textContent = query ? "No matching models" : "Enable models in Settings → AI & Voice.";
      fragment.append(empty);
    }
    list.replaceChildren(fragment);
  }

  popup.addEventListener("beforetoggle", function (event) {
    if (event.newState !== "open") { return; }
    popup.style.visibility = "hidden";
    search.value = "";
    render();
  });
  popup.addEventListener("toggle", function (event) {
    if (event.newState !== "open") { return; }
    place();
    popup.style.visibility = "";
    search.focus({ preventScroll: true });
  });
  search.addEventListener("input", function () { render(); place(); });
  search.addEventListener("keydown", function (event) {
    if (event.key === "Enter") { event.preventDefault(); }
  });
  popup.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      safeHidePopover(popup);
      trigger.focus();
      return;
    }
    if (!["ArrowDown", "ArrowUp"].includes(event.key)) { return; }
    const buttons = Array.from(list.querySelectorAll("button"));
    const index = buttons.indexOf(document.activeElement);
    const next = event.key === "ArrowDown" ? buttons[index + 1] : (index <= 0 ? search : buttons[index - 1]);
    if (next) { event.preventDefault(); next.focus(); }
  });
  window.addEventListener("resize", function () { if (isPopoverOpen(popup)) { place(); } });
  syncModelPicker(select);
}

function syncModelPicker(select) {
  const ui = select?._modelPicker;
  if (!ui) { return; }
  const option = select.selectedOptions[0];
  const label = option?.textContent || "Choose model";
  const name = select.getAttribute("aria-label") || "Model";
  ui.trigger.textContent = label;
  ui.trigger.setAttribute("aria-label", name + ", " + label);
  ui.trigger.title = select.title || name;
  ui.trigger.disabled = select.disabled;
  const signature = JSON.stringify(Array.from(select.options, o => [o.value, o.dataset.provider, o.selected]));
  if (signature !== ui.signature && isPopoverOpen(ui.popup)) {
    const restoreFocus = ui.popup.contains(document.activeElement);
    safeHidePopover(ui.popup);
    if (restoreFocus) { ui.trigger.focus(); }
  }
  ui.signature = signature;
}
"""
