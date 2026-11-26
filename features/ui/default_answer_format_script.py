"""Save the workspace fallback for agent answer formats."""

DEFAULT_ANSWER_FORMAT_SCRIPT: str = r"""
let answerFormatSaving = false;

function savedAnswerFormat() {
  const id = workspaceConfig.default_answer_format || "";
  return availableFormats.some(format => format.id === id) ? id : "";
}

function renderDefaultAnswerFormat() {
  const select = document.getElementById("workspace-answer-format");
  if (!select || answerFormatSaving) { return; }
  select.replaceChildren(new Option(t("fmt_free_conversation"), ""),
    ...availableFormats.map(format => new Option(format.name, format.id)));
  select.value = savedAnswerFormat();
  select.disabled = !availableFormats.length;
  document.getElementById("workspace-answer-format-save").disabled = true;
}

function bindDefaultAnswerFormat() {
  const form = document.getElementById("workspace-answer-format-form");
  if (!form) { return; }
  const select = document.getElementById("workspace-answer-format");
  const save = document.getElementById("workspace-answer-format-save");
  const status = document.getElementById("workspace-answer-format-status");
  select.addEventListener("change", () => { save.disabled = select.value === savedAnswerFormat(); status.textContent = ""; });
  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (answerFormatSaving || save.disabled) { return; }
    const chosen = select.value, version = areaVersion;
    answerFormatSaving = true;
    save.disabled = select.disabled = true;
    try {
      const res = await areaFetch("/api/workspace/appearance", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ default_answer_format: chosen }),
      });
      const data = await safeJson(res);
      if (!res.ok || data.config?.default_answer_format !== chosen) { throw new Error("Unconfirmed default format"); }
      if (version === areaVersion) {
        workspaceConfig.default_answer_format = chosen;
        status.textContent = t("fmt_default_saved");
        syncCopilotControls();
      }
    } catch (_e) {
      if (version === areaVersion) { status.textContent = t("fmt_default_error"); }
    } finally {
      answerFormatSaving = false;
      select.disabled = !availableFormats.length;
      save.disabled = select.value === savedAnswerFormat();
    }
  });
}
"""
