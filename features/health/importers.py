"""Local-only Apple Health XML / ZIP and Health CSV importer (strictly offline, bounded, zero cloud)."""

from __future__ import annotations

import csv
import io
import math
import re
import xml.etree.ElementTree as ET
import zipfile
import zlib
from datetime import datetime
from pathlib import Path

from core import health_contracts as hc
from core import json_store as js
from core.archive_limits import check_zip_member_count, iter_bounded_xml
from features.health import service, store

MAX_IMPORT_BYTES = 50 * 1024 * 1024
_DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})")


def _f(raw: object) -> float | None:
    try:
        v = float(str(raw or "").strip().replace(",", "."))
        return v if math.isfinite(v) else None
    except ValueError:
        return None
def _i(raw: object) -> int | None:
    return int(round(v)) if (v := _f(raw)) is not None else None
def _iso_date(raw: str) -> str:
    return m.group(1) if (m := _DATE_RE.match(str(raw or "").strip())) else ""


def _extract_xml_bytes(filename: str, raw: bytes) -> bytes:
    if filename.lower().endswith(".zip") or raw[:4] == b"PK\x03\x04":
        try:
            check_zip_member_count(raw, 4096)
            with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                xmls = [n for n in zf.namelist() if n.lower().endswith("export.xml") and not n.startswith("__MACOSX")]
                if not xmls:
                    raise ValueError("ZIP archive does not contain an Apple Health export.xml file.")
                info = zf.getinfo(xmls[0])
                if info.file_size > MAX_IMPORT_BYTES:
                    raise ValueError("Apple Health export.xml exceeds the 50 MiB local import limit.")
                with zf.open(info) as handle:
                    return handle.read(MAX_IMPORT_BYTES + 1)
        except (OverflowError, zipfile.BadZipFile, NotImplementedError, zlib.error, RuntimeError) as exc:
            raise ValueError("Invalid, encrypted, or oversized Apple Health ZIP archive.") from exc
    return raw


def _parse_apple_xml(xml_bytes: bytes, unit: hc.WeightUnit) -> tuple[dict[str, dict[str, object]], list[hc.WorkoutEntry]]:
    if len(xml_bytes) > MAX_IMPORT_BYTES:
        raise ValueError("Apple Health export.xml exceeds the 50 MiB local import limit.")
    days: dict[str, dict[str, object]] = {}
    workouts: list[hc.WorkoutEntry] = []
    try:
        for elem in iter_bounded_xml(xml_bytes):
            tag = elem.tag.rsplit("}", 1)[-1]
            if tag == "Record":
                rtype, d = elem.attrib.get("type", ""), _iso_date(elem.attrib.get("startDate", ""))
                if d:
                    b = days.setdefault(d, {})
                    val, u = _f(elem.attrib.get("value")), elem.attrib.get("unit", "").lower()
                    if rtype == "HKQuantityTypeIdentifierBodyMass" and val is not None:
                        w = val * 0.45359237 if (u == "lb" and unit == "kg") else (val / 0.45359237 if (u == "kg" and unit == "lb") else val)
                        if 20.0 <= w <= 500.0:
                            b["weight"] = round(w, 2)
                    elif rtype == "HKQuantityTypeIdentifierDietaryWater" and val is not None:
                        ml = val * 1000.0 if u == "l" else (val * 29.5735 if "oz" in u else val)
                        b["water_ml"] = min(15000, (_i(b.get("water_ml")) or 0) + max(0, int(round(ml))))
                    elif rtype == "HKQuantityTypeIdentifierAppleStandTime" and val is not None:
                        b["standing_min"] = min(1440, (_i(b.get("standing_min")) or 0) + max(0, int(round(val))))
                    elif rtype == "HKQuantityTypeIdentifierStepCount" and val is not None:
                        b["steps"] = min(150000, (_i(b.get("steps")) or 0) + max(0, int(round(val))))
                    elif rtype == "HKCategoryTypeIdentifierSleepAnalysis" and "Asleep" in elem.attrib.get("value", ""):
                        try:
                            hrs = max(0.0, (datetime.strptime(elem.attrib.get("endDate", "")[:19], "%Y-%m-%d %H:%M:%S") - datetime.strptime(elem.attrib.get("startDate", "")[:19], "%Y-%m-%d %H:%M:%S")).total_seconds() / 3600.0)
                            b["sleep_hours"] = round(min(24.0, (_f(b.get("sleep_hours")) or 0.0) + hrs), 2)
                        except ValueError:
                            pass
            elif tag == "Workout":
                d, dur = _iso_date(elem.attrib.get("startDate", "")), _i(elem.attrib.get("duration"))
                if len(workouts) < 1000 and d and dur and 1 <= dur <= 720:
                    clean = elem.attrib.get("workoutActivityType", "Workout").removeprefix("HKWorkoutActivityType") or "Workout"
                    pretty = re.sub(r"(?<!^)([A-Z])", r" \1", clean).strip()[:60]
                    workouts.append(hc.WorkoutEntry(id=js.new_id("wrk"), date=d, activity=pretty, duration_min=dur, intensity="moderate", notes="Imported from Apple Health", created_at=js.utc_now()))
    except (ET.ParseError, OverflowError, UnicodeDecodeError) as exc:
        raise ValueError(f"Could not parse Apple Health XML: {exc}") from exc
    return days, workouts


def _parse_csv(raw: bytes) -> dict[str, dict[str, object]]:
    text = raw.decode("utf-8-sig", errors="replace").strip()
    if not text:
        raise ValueError("CSV file is empty.")
    delim = "\t" if ("\t" in text.splitlines()[0] and "," not in text.splitlines()[0]) else ","
    days: dict[str, dict[str, object]] = {}
    try:
        rows = list(csv.DictReader(io.StringIO(text), delimiter=delim))
    except csv.Error as exc:
        raise ValueError(f"Invalid CSV file: {exc}") from exc
    for row in rows:
        n = {str(k or "").strip().lower().replace(" ", "_"): str(v or "").strip() for k, v in row.items() if k}
        if not (d := _iso_date(n.get("date") or n.get("day") or "")):
            continue
        b = days.setdefault(d, {})
        for key, raw_v, lo, hi in (("weight", n.get("weight") or n.get("weight_kg") or n.get("weight_lb"), 20.0, 500.0), ("sleep_hours", n.get("sleep_hours") or n.get("sleep"), 0.0, 24.0)):
            if (fv := _f(raw_v)) is not None and lo <= fv <= hi:
                b[key] = round(fv, 2)
        for key, raw_v, lo, hi in (("water_ml", n.get("water_ml") or n.get("water"), 0, 15000), ("sitting_min", n.get("sitting_min"), 0, 1440), ("standing_min", n.get("standing_min"), 0, 1440), ("sleep_quality", n.get("sleep_quality"), 0, 5), ("energy", n.get("energy"), 0, 5), ("steps", n.get("steps"), 0, 150000)):
            if (iv := _i(raw_v)) is not None and lo <= iv <= hi:
                b[key] = iv
        if note := (n.get("notes") or "")[:1000]:
            b["notes"] = note
    return days


def import_health_bytes(root: Path, filename: str, raw: bytes) -> dict[str, object]:
    """Parse local Apple Health XML/ZIP or CSV and non-destructively merge into modules/health_vitality/health.json."""
    if not raw or len(raw) > MAX_IMPORT_BYTES:
        raise ValueError("Provide a non-empty CSV, XML, or Apple Health ZIP file (max 50 MiB).")
    state = store.load_health_state(root)
    is_xml = filename.lower().endswith((".xml", ".zip")) or raw[:4] == b"PK\x03\x04" or raw.lstrip()[:1] == b"<"
    days, new_w = _parse_apple_xml(_extract_xml_bytes(filename, raw), state.settings.weight_unit) if is_xml else (_parse_csv(raw), [])
    if not days and not new_w:
        raise ValueError("No valid health dates or workouts found in this file.")
    by_date = {e.date: e for e in state.daily_logs}
    for d, upd in days.items():
        cur = by_date.get(d) or hc.DailyHealthEntry(date=d)
        by_date[d] = cur.model_copy(update={k: v for k, v in upd.items() if v is not None})
    state.daily_logs = sorted(by_date.values(), key=lambda e: e.date, reverse=True)[:1500]
    seen_w = {(w.date, w.activity.lower(), w.duration_min) for w in state.workouts}
    added_w = 0
    for w in new_w:
        key = (w.date, w.activity.lower(), w.duration_min)
        if key not in seen_w:
            state.workouts.insert(0, w)
            seen_w.add(key)
            added_w += 1
    state.workouts = sorted(state.workouts, key=lambda x: x.date, reverse=True)[:1500]
    store.save_health_state(root, state)
    return {"source_format": "apple_health_xml" if is_xml else "csv", "imported_days": len(days), "imported_workouts": added_w, "overview": service.get_health_overview(root)}
