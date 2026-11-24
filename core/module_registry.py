"""Declarative REALM Engine Module Catalog and safe legacy-workspace detection."""

from pathlib import Path

from core.module_contracts import CoreCapability, ModuleManifest

CORE_CAPABILITIES: tuple[CoreCapability, ...] = (
    CoreCapability(id="chat", name="Chat & Specialist Agents", summary="Multi-turn grounded chat, @mentions, and custom personas."),
    CoreCapability(id="files", name="Files & Code Editor", summary="Workspace file explorer, Markdown & code editing, and ⌘P Quick Open."),
    CoreCapability(id="library", name="Knowledge Library & Graph", summary="Local Hybrid RAG search, linked folders, and 2D Knowledge Graph."),
    CoreCapability(id="copilot", name="Right Sidebar Copilot", summary="Context-aware assistant beside open files with diffs and 1-click Undo."),
    CoreCapability(id="privacy", name="Local AI & Privacy Shield", summary="Built-in local models, strict local-only lock, GDPR audit, and ZIP backups."),
)

MODULE_CATALOG: tuple[ModuleManifest, ...] = (
    ModuleManifest(
        id="work_os", name="Project Management & Work OS", category="productivity",
        tagline="Kanban Board, Local Calendar (.ics), Focus Seasons & Time/Impact ROI.",
        description="Turn notes and chats into projects, tasks, calendar deadlines, focus blocks, and measurable impact reports.",
        status="ready", recommended_class="mage", rail_sections=["work"], bottom_tools=["work", "focus", "impact"],
        capabilities=["Kanban Board & Calendar", "Focus & Goals", "Time & Impact Ledger", "Extract Tasks from Docs"],
    ),
    ModuleManifest(
        id="workflows", name="Workflows & Automation", category="automation",
        tagline="Visual node-graph multi-agent pipelines with scheduled runs.",
        description="Chain RAG retrieval, specialist agents, document saves, and actions into repeatable local pipelines.",
        status="ready", recommended_class="warrior", rail_sections=["workflows"], bottom_tools=["workflows"],
        capabilities=["Visual Node Studio", "Multi-Agent Pipelines", "Scheduled Ticks"],
    ),
    ModuleManifest(
        id="developer", name="Developer & Integrated Terminal", category="engineering",
        tagline="Built-in interactive shell (Ctrl+`), ANSI colors & Send-to-Copilot.",
        description="Run local commands, scripts, and tests in your active workspace and send output straight to Copilot.",
        status="ready", recommended_class="warrior", bottom_tools=["terminal"],
        capabilities=["Interactive PTY Shell", "Multi-Session Tabs", "Theme Sync & Neutral Mode", "Send Output to Copilot"],
    ),
    ModuleManifest(
        id="learning_craft", name="Study & Presentations", category="learning",
        tagline="Active Recall Study Cards, Socratic Quiz, Slide Decks & Audio Briefings.",
        description="Generate flashcards, Anki exports, PowerPoint/PDF slide decks, and offline audio briefings from your Library.",
        status="ready", recommended_class="bard",
        capabilities=["Study Cards & Socratic Quiz", "Slide Deck Export (.pptx/.pdf)", "Offline Audio Briefings"],
    ),
    ModuleManifest(
        id="ai_engineering", name="AI Engineering & Forge", category="engineering",
        tagline="Skills (SKILL.md), MCP Client Hub, A2A Delegation & Creator Studio.",
        description="Build reusable skills, connect guarded MCP tool servers, and wire multi-agent A2A handoffs visually.",
        status="ready", recommended_class="mage", rail_sections=["forge"],
        capabilities=["SKILL.md Engine", "MCP Client Hub", "A2A Agent Cards", "Visual Creator Forge"],
    ),
    ModuleManifest(
        id="health_vitality", name="Health & Vitality", category="life",
        tagline="Weight, water, sitting/standing posture, sleep, workouts, symptoms, doctor appts & opt-in cycle.",
        description="Private local-only daily health studio paired with your Cleric — includes a dedicated Health Calendar and optional masked Work Calendar sync.",
        status="ready", recommended_class="cleric", privacy_default="local_only", rail_sections=["health"],
        capabilities=["Weight & 7d Avg", "Hydration & Posture", "Sleep & Workouts", "Symptoms & Doctor Appts", "Private/Shared Calendar", "Opt-In Cycle Log"],
    ),
    ModuleManifest(
        id="requirements_eng", name="Requirements Engineering", category="productivity",
        tagline="Structured REQ-* specs, MoSCoW, Gherkin acceptance, Hunter ambiguity linter & traceability.",
        description="Author clear IEEE 29148 specs, catch ambiguous terms automatically, freeze baselines, and push requirements to Work Board tasks.",
        status="ready", recommended_class="mage", rail_sections=["requirements"],
        capabilities=["REQ-ID & MoSCoW Catalog", "Gherkin Given/When/Then", "Hunter Ambiguity Linter", "Traceability & Baselines"],
    ),
    ModuleManifest(
        id="seo_aeo_geo",
        name="SEO, AEO & GEO Studio",
        category="growth",
        tagline="Optimize drafts & live pages for Search, Answer Engines & Generative AI.",
        description="Audit SEO structure, AEO direct-answer blocks, GEO citation readiness, Schema JSON-LD, llms.txt & AI crawlers with Bard & Hunter.",
        status="ready", recommended_class="bard", rail_sections=["seo"],
        capabilities=["SEO / AEO / GEO Scorer", "Live URL & Offline Audit", "Schema JSON-LD Builder", "llms.txt & AI Crawlers"],
    ),
    ModuleManifest(
        id="programming", name="Programming Studio", category="engineering",
        tagline="Git diff/status, test-runner presets, REALM DECISIONS/ (ADRs) & Spec-to-Code.",
        description="Deep coding workspace pairing Warrior execution with Mage intelligence, REALM v2.0 Autonomy Tiers & append-only DECISIONS/.",
        status="ready", recommended_class="warrior", rail_sections=["programming"],
        capabilities=["Git Status & Diff", "Test Runner Presets", "REALM DECISIONS/ (ADRs)", "Spec-to-Code Handoff"],
    ),
    ModuleManifest(
        id="browser_pilot", name="Built-In Browser & Web Pilot", category="automation",
        tagline="Isolated CDP browser pane with live viewport, DOM clipping & SEO/AEO/GEO handoff.",
        description="Zero-bloat interactive browser driving local Chrome/Edge in an isolated profile with REALM Autonomy Tiers & Reach safety.",
        status="ready", recommended_class="hunter", rail_sections=["browser"],
        capabilities=["Isolated Browser Profile", "Live Viewport Pane", "1-Click Clip to Codex", "SPA Audit to SEO Studio"],
    ),
    ModuleManifest(
        id="channels_bridge", name="Messaging Channels Bridge", category="automation",
        tagline="Opt-in mobile capture via Apple Shortcuts/Webhook & allowlisted Telegram Bot.",
        description="Text Health logs, Work OS tasks, or Codex inbox notes from your phone — parsed 100% offline with Tier 3 reply guards.",
        status="ready", recommended_class="cleric", rail_sections=["channels"],
        capabilities=["Apple Shortcuts / Webhook", "Allowlisted Telegram Poll", "Offline Health/Task Parser", "Inbox Review Queue"],
    ),
    ModuleManifest(
        id="social_studio", name="Social, Media & Reels Studio", category="growth",
        tagline="Content Atomizer, Hunter Hook Linter, 4:5 PDF Carousels, PNG Cards & ffmpeg Quick Reels.",
        description="Turn Codex notes into LinkedIn, X, and Short/Reel scripts with Brand Voice, Content Calendar, instant carousels & OpenCut/Concat MCP bridges.",
        status="ready", recommended_class="bard", rail_sections=["social"],
        capabilities=["Multi-Platform Atomizer", "Hunter Hook & Cliché Linter", "4:5 PDF Carousels & PNG Cards", "Content Calendar & .srt/ffmpeg Reels"],
    ),
    ModuleManifest(
        id="finance_studio", name="Solo Finance, Receipts & Invoices", category="productivity",
        tagline="Strict local-only receipts (with OCR import), subscriptions & branded PDF invoices.",
        description="Track solo expenses, recurring subscriptions, and Time-to-Invoice PDFs 100% locally with accountant-ready CSV export.",
        status="ready", recommended_class="cleric", privacy_default="local_only", rail_sections=["finance"],
        capabilities=["OCR Receipt Parser", "Subscriptions Burn Rate", "Time-to-Invoice PDF", "Tax-Ready CSV Export"],
    ),
)

MODULE_MAP: dict[str, ModuleManifest] = {m.id: m for m in MODULE_CATALOG}
READY_MODULE_IDS: tuple[str, ...] = tuple(m.id for m in MODULE_CATALOG if m.status == "ready")

_LEGACY_MARKERS: dict[str, tuple[str, ...]] = {
    "work_os": ("work_board.json", "focus_engine.json", "impact_ledger.json"),
    "workflows": ("workflows.json",),
    "learning_craft": ("study_deck.json", "study_progress.json"),
}


def detect_legacy_enabled_modules(root: Path) -> set[str]:
    """Auto-enable modules that already have saved user data when upgrading without modules.json."""
    if not root.is_dir():
        return set()
    candidates = [root]
    cache_dir = root / ".realm_cache"
    if cache_dir.is_dir() and not cache_dir.is_symlink():
        candidates.append(cache_dir)
    try:
        for child in root.iterdir():
            if child.is_dir() and not child.is_symlink() and not child.name.startswith("."):
                candidates.append(child)
    except OSError:
        pass
    found: set[str] = set()
    for folder in candidates:
        try:
            names = [p.name for p in folder.iterdir() if p.is_file() and not p.is_symlink()]
        except OSError:
            continue
        for mod_id, filenames in _LEGACY_MARKERS.items():
            if any(n == fn or n.endswith("." + fn) for n in names for fn in filenames):
                found.add(mod_id)
    return found
