"""Strict Pydantic v2 contracts for SEO, AEO & GEO Studio (Bard + Hunter)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel

SeoPillar = Literal["seo", "aeo", "geo"]
SeoSeverity = Literal["high", "medium", "low"]
AuditSourceMode = Literal["offline", "live_url", "browser_dom"]
SchemaKind = Literal["Article", "FAQPage", "HowTo", "Product", "SoftwareApplication", "Organization"]
BriefStatus = Literal["idea", "drafting", "optimized", "published"]
SearchIntent = Literal["informational", "commercial", "transactional", "navigational"]


class SeoFinding(StrictModel):
    pillar: SeoPillar
    severity: SeoSeverity
    code: str = Field(..., min_length=2, max_length=60)
    message: str = Field(..., min_length=4, max_length=400)


class AiBotRule(StrictModel):
    bot: str = Field(..., min_length=1, max_length=40)
    engine: str = Field(..., min_length=1, max_length=40)
    role: Literal["search", "training"] = "training"
    allowed: bool = True


class SeoAuditSnapshot(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    audited_at: str = Field(default="", max_length=64)
    source_mode: AuditSourceMode = "offline"
    url: str = Field(default="", max_length=500)
    title: str = Field(default="", max_length=200)
    target_keyword: str = Field(default="", max_length=120)
    seo_score: int = Field(default=0, ge=0, le=100)
    aeo_score: int = Field(default=0, ge=0, le=100)
    geo_score: int = Field(default=0, ge=0, le=100)
    overall_score: int = Field(default=0, ge=0, le=100)
    word_count: int = Field(default=0, ge=0)
    metrics: dict[str, int | float | str | bool] = Field(default_factory=dict)
    findings: list[SeoFinding] = Field(default_factory=list, max_length=60)
    ai_crawlers: list[AiBotRule] = Field(default_factory=list, max_length=20)
    has_llms_txt: bool | None = None


class ContentBrief(StrictModel):
    id: str = Field(..., pattern=r"^SEO-\d{3,5}$")
    title: str = Field(..., min_length=2, max_length=160)
    target_keyword: str = Field(..., min_length=1, max_length=120)
    secondary_keywords: list[str] = Field(default_factory=list, max_length=20)
    intent: SearchIntent = "informational"
    target_questions: list[str] = Field(default_factory=list, max_length=20)
    target_entities: list[str] = Field(default_factory=list, max_length=20)
    target_url: str = Field(default="", max_length=300)
    status: BriefStatus = "idea"
    linked_tasks: list[str] = Field(default_factory=list, max_length=20)
    notes: str = Field(default="", max_length=2000)
    created_at: str = Field(default="", max_length=64)
    updated_at: str = Field(default="", max_length=64)


class SeoSiteProfile(StrictModel):
    site_name: str = Field(default="", max_length=120)
    base_url: str = Field(default="", max_length=300)
    tagline: str = Field(default="", max_length=400)
    author_name: str = Field(default="", max_length=120)
    brand_entities: list[str] = Field(default_factory=list, max_length=24)
    key_pages: list[str] = Field(default_factory=list, max_length=30)


class SeoStudioState(StrictModel):
    schema_version: int = 1
    next_seq: int = Field(default=1, ge=1, le=99999)
    site_profile: SeoSiteProfile = Field(default_factory=SeoSiteProfile)
    briefs: list[ContentBrief] = Field(default_factory=list, max_length=300)
    audits: list[SeoAuditSnapshot] = Field(default_factory=list, max_length=30)


class SeoAnalyzeRequest(StrictModel):
    url: str = Field(default="", max_length=500)
    raw_html: str = Field(default="", max_length=400000)
    markdown_text: str = Field(default="", max_length=200000)
    target_keyword: str = Field(default="", max_length=120)
    fetch_live: bool = False
    source_mode: AuditSourceMode = "offline"
    save_snapshot: bool = True


class SchemaQaItem(StrictModel):
    question: str = Field(..., min_length=2, max_length=300)
    answer: str = Field(..., min_length=2, max_length=1200)


class SchemaGenRequest(StrictModel):
    kind: SchemaKind = "Article"
    title: str = Field(..., min_length=2, max_length=200)
    description: str = Field(default="", max_length=600)
    url: str = Field(default="", max_length=500)
    author: str = Field(default="", max_length=120)
    date_published: str = Field(default="", max_length=40)
    brand: str = Field(default="", max_length=120)
    price: str = Field(default="", max_length=30)
    currency: str = Field(default="USD", max_length=10)
    qa_pairs: list[SchemaQaItem] = Field(default_factory=list, max_length=20)
    steps: list[str] = Field(default_factory=list, max_length=25)


class BriefUpsertRequest(StrictModel):
    id: str = Field(default="", max_length=20)
    title: str = Field(..., min_length=2, max_length=160)
    target_keyword: str = Field(..., min_length=1, max_length=120)
    secondary_keywords: list[str] = Field(default_factory=list, max_length=20)
    intent: SearchIntent = "informational"
    target_questions: list[str] = Field(default_factory=list, max_length=20)
    target_entities: list[str] = Field(default_factory=list, max_length=20)
    target_url: str = Field(default="", max_length=300)
    status: BriefStatus = "idea"
    notes: str = Field(default="", max_length=2000)


class BriefStatusPatch(StrictModel):
    status: BriefStatus


class SiteProfileUpdateRequest(StrictModel):
    site_name: str = Field(default="", max_length=120)
    base_url: str = Field(default="", max_length=300)
    tagline: str = Field(default="", max_length=400)
    author_name: str = Field(default="", max_length=120)
    brand_entities: list[str] = Field(default_factory=list, max_length=24)
    key_pages: list[str] = Field(default_factory=list, max_length=30)
