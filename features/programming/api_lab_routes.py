"""FastAPI sub-router for the Postman-style local API Lab inside Programming Studio."""

from collections.abc import Callable

from fastapi import APIRouter, HTTPException

from core import api_lab_contracts as ac
from features.programming import api_lab_runner, api_lab_store


def build_router(is_local_only: Callable[[], bool] = lambda: False) -> APIRouter:
    router = APIRouter(prefix="/api/programming/api-lab", tags=["api_lab"])

    def _guard(fn: Callable[[], object]) -> object:
        try:
            return fn()
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("")
    def get_lab() -> object:
        return _guard(lambda: api_lab_store.load_state().model_dump())

    @router.post("/active")
    def post_active(payload: ac.ApiActiveSelection) -> object:
        return _guard(lambda: api_lab_store.set_active(payload.active_env_id, payload.active_user_id).model_dump())

    @router.post("/environments")
    def post_env(payload: ac.ApiEnvUpsert) -> object:
        def _do() -> object:
            item, st = api_lab_store.upsert_env(payload)
            return {"environment": item.model_dump(), "state": st.model_dump()}
        return _guard(_do)

    @router.delete("/environments/{env_id}")
    def del_env(env_id: str) -> object:
        return _guard(lambda: {"state": api_lab_store.delete_env(env_id).model_dump()})

    @router.post("/users")
    def post_user(payload: ac.ApiUserUpsert) -> object:
        def _do() -> object:
            item, st = api_lab_store.upsert_user(payload)
            return {"user": item.model_dump(), "state": st.model_dump()}
        return _guard(_do)

    @router.delete("/users/{user_id}")
    def del_user(user_id: str) -> object:
        return _guard(lambda: {"state": api_lab_store.delete_user(user_id).model_dump()})

    @router.post("/requests")
    def post_request(payload: ac.ApiRequestUpsert) -> object:
        def _do() -> object:
            item, st = api_lab_store.upsert_request(payload)
            return {"request": item.model_dump(), "state": st.model_dump()}
        return _guard(_do)

    @router.delete("/requests/{req_id}")
    def del_request(req_id: str) -> object:
        return _guard(lambda: {"state": api_lab_store.delete_request(req_id).model_dump()})

    @router.post("/import-curl")
    def post_import_curl(payload: ac.ApiCurlImportRequest) -> object:
        def _do() -> object:
            parsed = api_lab_store.parse_curl_command(payload.curl, collection=payload.collection)
            if payload.save:
                item, st = api_lab_store.upsert_request(ac.ApiRequestUpsert(**parsed))  # type: ignore[arg-type]
                return {"parsed": item.model_dump(), "state": st.model_dump()}
            return {"parsed": parsed}
        return _guard(_do)

    @router.post("/send")
    def post_send(payload: ac.ApiSendRequest) -> object:
        return _guard(lambda: api_lab_runner.execute_request(payload, strict_local_only=is_local_only()))

    @router.post("/run-suite")
    def post_run_suite(payload: ac.ApiSuiteRunRequest) -> object:
        return _guard(lambda: api_lab_runner.run_suite(payload, strict_local_only=is_local_only()))

    return router
