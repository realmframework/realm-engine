"""Strict Pydantic v2 contracts for the Postman-style API Lab (Environments, Test Users, Cases & Suites)."""

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel

ApiMethod = Literal["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"]
ApiAuthKind = Literal["none", "basic", "bearer", "header", "json_vars"]
ApiAssertKind = Literal["status", "contains", "json_eq"]


class ApiEnvironment(StrictModel):
    id: str = Field(..., min_length=1, max_length=48)
    name: str = Field(..., min_length=1, max_length=80)
    base_url: str = Field(default="http://127.0.0.1:3000", max_length=400)
    variables: dict[str, str] = Field(default_factory=dict)


class ApiTestUser(StrictModel):
    id: str = Field(..., min_length=1, max_length=48)
    label: str = Field(..., min_length=1, max_length=80)
    role: str = Field(default="", max_length=60)
    auth_kind: ApiAuthKind = "header"
    username: str = Field(default="", max_length=160)
    password: str = Field(default="", max_length=240)
    token: str = Field(default="", max_length=2000)
    header_name: str = Field(default="", max_length=120)
    header_value: str = Field(default="", max_length=1000)
    extra_vars: dict[str, str] = Field(default_factory=dict)


class ApiAssertion(StrictModel):
    kind: ApiAssertKind = "status"
    target: str = Field(default="", max_length=160)
    expected: str = Field(default="200", max_length=400)


class ApiRequestCase(StrictModel):
    id: str = Field(..., min_length=1, max_length=48)
    collection: str = Field(default="General", max_length=80)
    name: str = Field(..., min_length=1, max_length=120)
    method: ApiMethod = "GET"
    url: str = Field(..., min_length=1, max_length=2000)
    headers: dict[str, str] = Field(default_factory=dict)
    params: dict[str, str] = Field(default_factory=dict)
    body: str = Field(default="", max_length=50000)
    user_id: str = Field(default="", max_length=48)
    assertions: list[ApiAssertion] = Field(default_factory=list, max_length=20)


class ApiLabState(StrictModel):
    schema_version: int = 1
    active_env_id: str = Field(default="", max_length=48)
    active_user_id: str = Field(default="", max_length=48)
    environments: list[ApiEnvironment] = Field(default_factory=list, max_length=40)
    users: list[ApiTestUser] = Field(default_factory=list, max_length=80)
    requests: list[ApiRequestCase] = Field(default_factory=list, max_length=200)


class ApiEnvUpsert(StrictModel):
    id: str = Field(default="", max_length=48)
    name: str = Field(..., min_length=1, max_length=80)
    base_url: str = Field(default="http://127.0.0.1:3000", max_length=400)
    variables: dict[str, str] = Field(default_factory=dict)


class ApiUserUpsert(StrictModel):
    id: str = Field(default="", max_length=48)
    label: str = Field(..., min_length=1, max_length=80)
    role: str = Field(default="", max_length=60)
    auth_kind: ApiAuthKind = "header"
    username: str = Field(default="", max_length=160)
    password: str = Field(default="", max_length=240)
    token: str = Field(default="", max_length=2000)
    header_name: str = Field(default="", max_length=120)
    header_value: str = Field(default="", max_length=1000)
    extra_vars: dict[str, str] = Field(default_factory=dict)


class ApiRequestUpsert(StrictModel):
    id: str = Field(default="", max_length=48)
    collection: str = Field(default="General", max_length=80)
    name: str = Field(..., min_length=1, max_length=120)
    method: ApiMethod = "GET"
    url: str = Field(..., min_length=1, max_length=2000)
    headers: dict[str, str] = Field(default_factory=dict)
    params: dict[str, str] = Field(default_factory=dict)
    body: str = Field(default="", max_length=50000)
    user_id: str = Field(default="", max_length=48)
    assertions: list[ApiAssertion] = Field(default_factory=list, max_length=20)


class ApiActiveSelection(StrictModel):
    active_env_id: str | None = None
    active_user_id: str | None = None


class ApiSendRequest(StrictModel):
    method: ApiMethod = "GET"
    url: str = Field(..., min_length=1, max_length=2000)
    headers: dict[str, str] = Field(default_factory=dict)
    params: dict[str, str] = Field(default_factory=dict)
    body: str = Field(default="", max_length=50000)
    env_id: str = Field(default="", max_length=48)
    user_id: str = Field(default="", max_length=48)
    assertions: list[ApiAssertion] = Field(default_factory=list, max_length=20)
    timeout_sec: float = Field(default=15.0, ge=1.0, le=60.0)


class ApiCurlImportRequest(StrictModel):
    curl: str = Field(..., min_length=4, max_length=32000)
    collection: str = Field(default="Imported", max_length=80)
    save: bool = False


class ApiSuiteRunRequest(StrictModel):
    collection: str = Field(default="", max_length=80)
    env_id: str = Field(default="", max_length=48)
    user_id: str = Field(default="", max_length=48)
