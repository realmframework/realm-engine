"""Native dialog markup for the REALM self-contained Modules Hub."""

MODULES_MODAL_HTML: str = (
    '<dialog id="modules-modal" closedby="any" aria-labelledby="modules-modal-title" '
    'class="m-auto rounded-2xl bg-[#0B1020] text-[#EEF2F8] border border-[rgba(238,242,248,0.16)] shadow-2xl">'
    '<header class="mod-head">'
    '<div class="mod-head-left">'
    '<h2 id="modules-modal-title" data-i18n="mod_hub_title" class="text-lg font-semibold text-[#EEF2F8]">Modules Hub</h2>'
    '<span id="mod-active-pill" class="mod-pill">0 / 13</span>'
    "</div>"
    '<div class="mod-head-actions">'
    '<button id="mod-preset-core-btn" type="button" data-i18n="mod_preset_core" class="wb-btn wb-btn-sm">Lean Core</button>'
    '<button id="mod-preset-all-btn" type="button" data-i18n="mod_preset_all" class="wb-btn wb-btn-sm">Enable All</button>'
    '<button id="close-modules-modal" type="button" autofocus aria-label="Close Modules Hub" data-i18n-aria-label="mod_close_aria" '
    'class="h-8 w-8 rounded-full text-[#738196] hover:text-[#EEF2F8] hover:bg-white/[0.06] flex items-center justify-center text-sm shrink-0">✕</button>'
    "</div></header>"
    '<div class="mod-body">'
    '<section aria-labelledby="mod-core-heading">'
    '<div class="mod-sec-head">'
    '<h3 id="mod-core-heading" data-i18n="mod_core_head" class="mod-sec-title">Core Workspace (Always On)</h3>'
    '<span data-i18n="mod_core_sub" class="mod-sec-sub">Your fast, private foundation stays lean when optional modules are off.</span>'
    "</div>"
    '<div id="mod-core-strip" class="mod-core-strip"></div>'
    "</section>"
    '<section aria-labelledby="mod-ready-heading">'
    '<div class="mod-sec-head">'
    '<h3 id="mod-ready-heading" data-i18n="mod_ready_head" class="mod-sec-title">Optional Modules</h3>'
    '<span data-i18n="mod_ready_sub" class="mod-sec-sub">Toggle on or off anytime and optionally pair a dedicated agent.</span>'
    "</div>"
    '<div class="flex items-center gap-1.5 flex-wrap pb-2.5" role="group" aria-label="Role starter packs">'
    '<span data-i18n="mod_packs_lbl" class="text-xs text-[#738196] mr-1">Starter Packs:</span>'
    '<button id="mod-preset-everyday-btn" type="button" data-i18n="mod_pack_everyday" class="rt-tpl-pill">Everyday &amp; Study</button>'
    '<button id="mod-preset-creator-btn" type="button" data-i18n="mod_pack_creator" class="rt-tpl-pill">Solo Creator</button>'
    '<button id="mod-preset-builder-btn" type="button" data-i18n="mod_pack_builder" class="rt-tpl-pill">Builder &amp; Dev</button>'
    "</div>"
    '<div id="mod-ready-grid" class="mod-grid"></div>'
    "</section>"
    '<section id="mod-planned-sec" hidden aria-labelledby="mod-planned-heading">'
    '<div class="mod-sec-head">'
    '<h3 id="mod-planned-heading" data-i18n="mod_planned_head" class="mod-sec-title">Upcoming Company-of-One Modules</h3>'
    '<span data-i18n="mod_planned_sub" class="mod-sec-sub">Next domain modules on the roadmap — each self-contained and opt-in.</span>'
    "</div>"
    '<div id="mod-planned-grid" class="mod-grid"></div>'
    "</section>"
    "</div>"
    '<footer class="mod-foot">'
    '<span id="mod-status" role="status" aria-live="polite" data-i18n="mod_data_safe" class="mod-foot-note">'
    "Turning a module off hides its controls only — your saved data stays untouched on disk."
    "</span>"
    '<button id="mod-done-btn" type="button" data-i18n="mod_done" class="px-4 py-1.5 rounded-xl bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Done</button>'
    "</footer>"
    "</dialog>"
)
