"""Deterministic offline natural-language parser for mobile Health, Task, and Codex Note captures."""

from __future__ import annotations

import re

from core import channel_contracts as cc
from core.json_store import today_iso

_WEIGHT_RE = re.compile(r"\b(\d{2,3}(?:[.,]\d{1,2})?)\s*(kg|lb|lbs)\b", re.IGNORECASE)
_WATER_ML_RE = re.compile(r"\b(\d{2,4})\s*ml(?:\s+(?:water|wasser|agua))?\b", re.IGNORECASE)
_WATER_L_RE = re.compile(r"\b(\d(?:[.,]\d{1,2})?)\s*l(?:iters?|itres?|iter)?\s+(?:water|wasser|agua)\b", re.IGNORECASE)
_SLEEP_RE = re.compile(r"\b(\d{1,2}(?:[.,]\d{1,2})?)\s*(?:h|hr|hrs|hours|std|stunden)\s*(?:of\s+)?(?:sleep|schlaf|sueño)\b", re.IGNORECASE)
_STAND_RE = re.compile(r"\b(?:stood|standing|stand|gestanden|stehen)\s+(\d{1,3})\s*(min|m|h|hr|hrs)\b", re.IGNORECASE)
_SIT_RE = re.compile(r"\b(?:sat|sitting|sit|gesessen|sitzen)\s+(\d{1,3})\s*(min|m|h|hr|hrs)\b", re.IGNORECASE)
_STEPS_RE = re.compile(r"\b(\d{3,6})\s*(?:steps|schritte|pasos)\b", re.IGNORECASE)
_WORKOUT_RE = re.compile(
    r"\b(?:(\d{1,2}(?:[.,]\d)?)\s*k\s+)?(run|running|jog|walk|walking|cycle|cycling|bike|swim|swimming|yoga|gym|strength|pilates|hike|hiking|workout)\b(?:[^\n,.;]{0,24}?(\d{1,3})\s*(min|m|h))?",
    re.IGNORECASE,
)
_SYMPTOM_RE = re.compile(r"^(?:symptom|symptome?|s[ií]ntoma)\s*:\s*(.+)$", re.IGNORECASE)
_TASK_RE = re.compile(r"^(?:(?:task|todo|aufgabe|tarea)\s*:|-\s*\[\s*\]\s*|remind me to\s+)(.+)$", re.IGNORECASE)
_NOTE_RE = re.compile(r"^(?:note|notiz|nota|memo)\s*:\s*(.+)$", re.IGNORECASE)
_DUE_RE = re.compile(r"\b(?:due|by|bis|para)\s+(\d{4}-\d{2}-\d{2})\b", re.IGNORECASE)
_PRIO_RE = re.compile(r"#(urgent|high|medium|low)\b", re.IGNORECASE)


def _num(raw: str) -> float:
    return float(raw.replace(",", "."))


def _to_min(val: str, unit: str) -> int:
    n = _num(val)
    return int(round(n * 60)) if unit.lower().startswith("h") else int(round(n))


def parse_capture_message(raw_text: str, *, date_iso: str = "") -> list[cc.ParsedCaptureAction]:
    """Deterministically extract Health signals, Work OS tasks, or a Codex Note without an LLM."""
    text = raw_text.strip()
    day = date_iso or today_iso()
    actions: list[cc.ParsedCaptureAction] = []

    if m_task := _TASK_RE.match(text):
        body = m_task.group(1).strip()
        due = m_due.group(1) if (m_due := _DUE_RE.search(body)) else ""
        prio = m_pr.group(1).lower() if (m_pr := _PRIO_RE.search(body)) else "medium"
        title = _PRIO_RE.sub("", _DUE_RE.sub("", body)).strip(" -–,")[:180] or body[:180]
        extra = f" (due {due})" if due else ""
        actions.append(cc.ParsedCaptureAction(
            target="work_task",
            summary=f"Add Work OS task: {title}{extra}",
            data={"title": title, "priority": prio, "due_date": due},
        ))
        return actions

    if m_note := _NOTE_RE.match(text):
        body = m_note.group(1).strip()
        actions.append(cc.ParsedCaptureAction(
            target="codex_note",
            summary=f"Save Codex inbox note ({len(body)} chars)",
            data={"date": day, "text": body},
        ))
        return actions

    health: dict[str, object] = {"date": day}
    parts: list[str] = []
    if m_sym := _SYMPTOM_RE.match(text):
        sym_txt = m_sym.group(1).strip()[:100]
        health["symptom"] = sym_txt
        parts.append(f"symptom '{sym_txt}'")
    else:
        if m_w := _WEIGHT_RE.search(text):
            val, unit = _num(m_w.group(1)), m_w.group(2).lower()
            kg = round(val * 0.45359237, 2) if unit.startswith("lb") else round(val, 2)
            if 20.0 <= kg <= 500.0:
                health["weight"] = kg
                parts.append(f"{kg} kg")
        water_ml = 0
        for mw in _WATER_ML_RE.finditer(text):
            water_ml += int(mw.group(1))
        for ml in _WATER_L_RE.finditer(text):
            water_ml += int(round(_num(ml.group(1)) * 1000))
        if water_ml > 0:
            health["water_delta_ml"] = min(6000, water_ml)
            parts.append(f"+{min(6000, water_ml)} ml water")
        if m_sl := _SLEEP_RE.search(text):
            hrs = round(_num(m_sl.group(1)), 2)
            if 0.5 <= hrs <= 24.0:
                health["sleep_hours"] = hrs
                parts.append(f"{hrs}h sleep")
        if m_st := _STAND_RE.search(text):
            mins = min(720, _to_min(m_st.group(1), m_st.group(2)))
            health["standing_delta_min"] = mins
            parts.append(f"+{mins}m standing")
        if m_si := _SIT_RE.search(text):
            mins = min(720, _to_min(m_si.group(1), m_si.group(2)))
            health["sitting_delta_min"] = mins
            parts.append(f"+{mins}m sitting")
        if m_sp := _STEPS_RE.search(text):
            steps = min(150000, int(m_sp.group(1)))
            health["steps"] = steps
            parts.append(f"{steps} steps")
        if m_wk := _WORKOUT_RE.search(text):
            act = m_wk.group(2).capitalize()
            dur = min(360, _to_min(m_wk.group(3), m_wk.group(4))) if m_wk.group(3) and m_wk.group(4) else 30
            dist = f" ({m_wk.group(1)}k)" if m_wk.group(1) else ""
            health["workout"] = {"activity": act, "duration_min": max(1, dur), "notes": f"Mobile capture{dist}"}
            parts.append(f"{act} {max(1, dur)}m{dist}")

    if parts:
        actions.append(cc.ParsedCaptureAction(
            target="health",
            summary=f"Log Health ({day}): {', '.join(parts)}",
            data=health,
        ))
        return actions

    actions.append(cc.ParsedCaptureAction(
        target="codex_note",
        summary=f"Save Codex inbox note: {text[:90]}",
        data={"date": day, "text": text},
    ))
    return actions
