"""Strict Pydantic v2 contracts for Opt-In Social, Media & Reels Studio (Bard + Hunter)."""

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel

SocialPlatform = Literal["linkedin", "x_thread", "instagram_reel", "youtube_short", "newsletter"]
PostStatus = Literal["idea", "draft", "media_ready", "scheduled", "posted"]
MediaJobKind = Literal["carousel_pdf", "quote_png", "thumb_png", "reel_mp4", "video_crop", "captions_srt", "asset_pack"]
ReelMotion = Literal["none", "zoom_in", "zoom_out", "pan"]
ReelTheme = Literal["obsidian", "sunset", "emerald", "studio_light"]
CaptionStyle = Literal["bold_pop", "glass_pill", "subtitle_bar", "none"]
CaptionPos = Literal["bottom", "center", "top"]
ReelAspect = Literal["9:16", "1:1", "16:9"]
ReelFitMode = Literal["cover", "blur_fit"]
ReelColorFilter = Literal["none", "cinematic", "warm", "vivid", "bw"]
_DATE_RE = r"^(?:\d{4}-\d{2}-\d{2})?$"


class BrandVoice(StrictModel):
    brand_name: str = Field(default="", max_length=80)
    audience: str = Field(default="", max_length=200)
    tone: str = Field(default="Clear, practical, authentic — zero corporate buzzwords.", max_length=240)
    content_pillars: list[str] = Field(default_factory=list, max_length=8)
    banned_cliches: list[str] = Field(default_factory=lambda: ["delve", "game-changer", "in today's fast-paced world", "unlock the power"], max_length=20)
    default_cta: str = Field(default="What's your take? Reply or share your approach.", max_length=200)
    signature_hashtags: list[str] = Field(default_factory=list, max_length=12)


class CarouselSlide(StrictModel):
    heading: str = Field(..., min_length=1, max_length=120)
    body: str = Field(default="", max_length=500)
    footer_tag: str = Field(default="", max_length=60)


class ReelBeat(StrictModel):
    timecode: str = Field(default="00:00–00:05", max_length=32)
    visual_cue: str = Field(default="", max_length=200)
    spoken_line: str = Field(default="", max_length=400)
    caption: str = Field(default="", max_length=160)


class ReelSceneSpec(StrictModel):
    caption: str = Field(default="", max_length=240)
    spoken_line: str = Field(default="", max_length=500)
    media_file: str = Field(default="", max_length=160)
    duration: float = Field(default=4.0, ge=0.5, le=120.0)
    trim_start: float = Field(default=0.0, ge=0.0, le=3600.0)
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    fit_mode: ReelFitMode = "cover"
    color_filter: ReelColorFilter = "none"
    motion: ReelMotion = "none"
    theme: ReelTheme = "obsidian"


class SocialPost(StrictModel):
    id: str = Field(..., min_length=1, max_length=48)
    title: str = Field(..., min_length=1, max_length=140)
    platform: SocialPlatform = "linkedin"
    status: PostStatus = "draft"
    scheduled_date: str = Field(default="", pattern=_DATE_RE)
    content: str = Field(default="", max_length=6000)
    hook_score: int = Field(default=0, ge=0, le=100)
    lint_notes: list[str] = Field(default_factory=list, max_length=12)
    hashtags: list[str] = Field(default_factory=list, max_length=16)
    carousel_slides: list[CarouselSlide] = Field(default_factory=list, max_length=12)
    reel_beats: list[ReelBeat] = Field(default_factory=list, max_length=20)
    source_doc_id: str = Field(default="", max_length=240)
    asset_paths: list[str] = Field(default_factory=list, max_length=16)
    created_at: str = Field(default="", max_length=64)
    updated_at: str = Field(default="", max_length=64)


class MediaJob(StrictModel):
    id: str = Field(..., min_length=1, max_length=48)
    post_id: str = Field(default="", max_length=48)
    kind: MediaJobKind = "carousel_pdf"
    output_path: str = Field(default="", max_length=300)
    status: Literal["completed", "failed", "needs_approval"] = "completed"
    detail: str = Field(default="", max_length=300)
    created_at: str = Field(default="", max_length=64)


class SocialStudioState(StrictModel):
    schema_version: int = 1
    brand_voice: BrandVoice = Field(default_factory=BrandVoice)
    posts: list[SocialPost] = Field(default_factory=list, max_length=120)
    media_jobs: list[MediaJob] = Field(default_factory=list, max_length=60)


class AtomizeRequest(StrictModel):
    source_text: str = Field(default="", max_length=8000)
    source_doc_id: str = Field(default="", max_length=240)
    title: str = Field(default="", max_length=140)
    platforms: list[SocialPlatform] = Field(default_factory=lambda: ["linkedin", "x_thread", "instagram_reel"], max_length=5)
    use_ai: bool = True
    agent_id: str = Field(default="blomkvist", max_length=64)


class SocialPostCreate(StrictModel):
    title: str = Field(..., min_length=1, max_length=140)
    platform: SocialPlatform = "linkedin"
    status: PostStatus = "draft"
    scheduled_date: str = Field(default="", pattern=_DATE_RE)
    content: str = Field(default="", max_length=6000)
    hashtags: list[str] = Field(default_factory=list, max_length=16)
    carousel_slides: list[CarouselSlide] = Field(default_factory=list, max_length=12)
    reel_beats: list[ReelBeat] = Field(default_factory=list, max_length=20)


class SocialPostPatch(StrictModel):
    title: str | None = Field(default=None, min_length=1, max_length=140)
    platform: SocialPlatform | None = None
    status: PostStatus | None = None
    scheduled_date: str | None = Field(default=None, pattern=_DATE_RE)
    content: str | None = Field(default=None, max_length=6000)
    hashtags: list[str] | None = Field(default=None, max_length=16)
    carousel_slides: list[CarouselSlide] | None = Field(default=None, max_length=12)
    reel_beats: list[ReelBeat] | None = Field(default=None, max_length=20)


class GraphicExportRequest(StrictModel):
    format_preset: Literal["quote_4x5", "square_1x1", "thumb_16x9"] = "quote_4x5"
    dark_style: bool = True
    slide_index: int = Field(default=0, ge=0, le=24)


class RenderReelRequest(StrictModel):
    title: str = Field(default="My Reel", max_length=120)
    aspect_ratio: ReelAspect = "9:16"
    seconds_per_slide: int = Field(default=4, ge=2, le=12)
    audio_rel_path: str = Field(default="", max_length=260)
    audio_file: str = Field(default="", max_length=160)
    audio_volume: float = Field(default=1.0, ge=0.0, le=2.0)
    mute_clip_audio: bool = False
    burn_captions: bool = True
    caption_style: CaptionStyle = "glass_pill"
    caption_pos: CaptionPos = "bottom"
    fps: int = Field(default=30, ge=24, le=60)
    scenes: list[ReelSceneSpec] = Field(default_factory=list, max_length=24)
    approved: bool = False
    agent_id: str = Field(default="blomkvist", max_length=64)


class VoiceoverRequest(StrictModel):
    text: str = Field(..., min_length=2, max_length=4000)
    language: str = Field(default="en", max_length=12)
    title: str = Field(default="reel-voiceover", max_length=80)
