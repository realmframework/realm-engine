"""Local-only FastAPI router for Health & Vitality (Cleric · Strict Local-Only Privacy)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException, Response, UploadFile
from starlette.concurrency import run_in_threadpool

from core import health_contracts as hc
from core import policy
from core.json_store import today_iso
from features.health import exporters, importers, service, store


def build_router(get_root: Callable[[], Path], get_area: Callable[[], str]) -> APIRouter:
    router = APIRouter(prefix="/api/health", tags=["health"], dependencies=[policy.module_access("health_vitality", get_root)])

    @router.get("")
    def get_overview(month: str = "") -> dict[str, object]:
        try:
            return service.get_health_overview(get_root(), month=month)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.put("/daily")
    def put_daily(payload: hc.DailyHealthEntry) -> dict[str, object]:
        try:
            return service.upsert_daily_entry(get_root(), payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/quick")
    def post_quick(payload: hc.QuickDeltaRequest) -> dict[str, object]:
        try:
            return service.apply_quick_delta(get_root(), payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/workouts")
    def post_workout(payload: hc.WorkoutCreateRequest) -> dict[str, object]:
        try:
            return service.add_workout(get_root(), payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.delete("/workouts/{workout_id}")
    def del_workout(workout_id: str) -> dict[str, object]:
        try:
            return service.delete_workout(get_root(), workout_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/symptoms")
    def post_symptom(payload: hc.SymptomCreateRequest) -> dict[str, object]:
        try:
            return service.add_symptom(get_root(), payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.delete("/symptoms/{symptom_id}")
    def del_symptom(symptom_id: str) -> dict[str, object]:
        try:
            return service.delete_symptom(get_root(), symptom_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/appointments")
    def post_appointment(payload: hc.AppointmentCreateRequest) -> dict[str, object]:
        try:
            return service.add_appointment(get_root(), get_area(), payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.patch("/appointments/{appt_id}")
    def patch_appointment(appt_id: str, payload: hc.AppointmentStatusPatch) -> dict[str, object]:
        try:
            return service.update_appointment_status(get_root(), get_area(), appt_id, payload.status)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.delete("/appointments/{appt_id}")
    def del_appointment(appt_id: str) -> dict[str, object]:
        try:
            return service.delete_appointment(get_root(), get_area(), appt_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.patch("/settings")
    def patch_settings(payload: hc.HealthSettingsPatch) -> dict[str, object]:
        try:
            return service.update_settings(get_root(), get_area(), payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/summary.md")
    def get_summary_md() -> Response:
        state = store.load_health_state(get_root())
        return Response(content=exporters.build_weekly_summary_md(state, today_iso()), media_type="text/markdown; charset=utf-8")

    @router.get("/calendar.ics")
    def get_calendar_ics() -> Response:
        state = store.load_health_state(get_root())
        return Response(
            content=exporters.build_appointments_ics(state),
            media_type="text/calendar; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="realm-health-appointments.ics"'},
        )

    @router.get("/export.csv")
    def get_export_csv() -> Response:
        state = store.load_health_state(get_root())
        return Response(
            content=exporters.build_daily_csv(state),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="realm-health-daily.csv"'},
        )

    @router.post("/import")
    async def post_import(file: UploadFile) -> dict[str, object]:
        try:
            raw = await file.read(importers.MAX_IMPORT_BYTES + 1)
            if len(raw) > importers.MAX_IMPORT_BYTES:
                raise HTTPException(status_code=413, detail="Health import exceeds 50 MiB limit.")
            return await run_in_threadpool(importers.import_health_bytes, get_root(), file.filename or "health.csv", raw)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return router
