"""Secondary tab panels for SEO/AEO/GEO Studio: Content Briefs, Schema JSON-LD & llms.txt/AI Crawlers."""

SEO_BRIEFS_PANEL_HTML: str = (
    '<section id="seo-panel-briefs" role="tabpanel" aria-labelledby="seo-tab-briefs" hidden class="mem-panel">'
    '<div class="fg-split">'
    '<div id="seo-brief-list" class="flex flex-col gap-2"></div>'
    '<form id="seo-brief-form" class="mem-card">'
    '<input id="seo-b-id" type="hidden" value=""/>'
    '<div class="mem-card-top">'
    '<span id="seo-b-heading" class="mem-card-title" data-i18n="seo_b_new">New Content Brief</span>'
    '<div class="flex items-center gap-1.5">'
    '<button id="seo-b-reset" type="button" data-i18n="seo_btn_new" class="wb-btn wb-btn-sm">+ New</button>'
    '<button type="submit" data-i18n="seo_b_save" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Save Brief</button>'
    "</div></div>"
    '<input id="seo-b-title" type="text" required maxlength="160" aria-label="Content brief title" data-i18n-placeholder="seo_b_title_ph" placeholder="Title (e.g. Local-First Hybrid RAG Guide 2026)" class="fg-inp"/>'
    '<div class="fg-grid-2">'
    '<input id="seo-b-kw" type="text" required maxlength="120" aria-label="Target keyword" data-i18n-placeholder="seo_b_kw_ph" placeholder="Primary keyword (e.g. local hybrid rag)" class="fg-inp"/>'
    '<input id="seo-b-sec" type="text" maxlength="300" aria-label="Secondary keywords" data-i18n-placeholder="seo_b_sec_ph" placeholder="Secondary keywords (comma-separated)" class="fg-inp"/>'
    "</div>"
    '<div class="fg-grid-2">'
    '<label class="hl-field"><span data-i18n="seo_b_intent">Search Intent</span><select id="seo-b-intent" aria-label="Search intent" class="mod-agent-sel"><option value="informational">Informational</option><option value="commercial">Commercial</option><option value="transactional">Transactional</option><option value="navigational">Navigational</option></select></label>'
    '<label class="hl-field"><span data-i18n="seo_b_status">Status</span><select id="seo-b-status" aria-label="Brief status" class="mod-agent-sel"><option value="idea">Idea</option><option value="drafting">Drafting</option><option value="optimized">Optimized</option><option value="published">Published</option></select></label>'
    "</div>"
    '<input id="seo-b-url" type="text" maxlength="300" aria-label="Target canonical URL" data-i18n-placeholder="seo_b_url_ph" placeholder="Target URL slug (e.g. /guides/local-hybrid-rag)" class="fg-inp"/>'
    '<textarea id="seo-b-qs" rows="3" maxlength="1200" aria-label="Target AEO questions one per line" data-i18n-placeholder="seo_b_qs_ph" placeholder="AEO questions to answer (1 per line, e.g. How does local hybrid RAG protect privacy?)" class="fg-inp"></textarea>'
    '<input id="seo-b-ents" type="text" maxlength="400" aria-label="Target GEO entities" data-i18n-placeholder="seo_b_ents_ph" placeholder="GEO entities &amp; citations (comma-separated, e.g. Ollama, SQLite, GDPR)" class="fg-inp"/>'
    '<input id="seo-b-notes" type="text" maxlength="800" aria-label="Brief notes" data-i18n-placeholder="seo_b_notes_ph" placeholder="Angle, target audience, internal links…" class="fg-inp"/>'
    "</form></div></section>"
)

SEO_SCHEMA_PANEL_HTML: str = (
    '<section id="seo-panel-schema" role="tabpanel" aria-labelledby="seo-tab-schema" hidden class="mem-panel">'
    '<div class="fg-split">'
    '<form id="seo-schema-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="seo_sc_head">Schema.org JSON-LD Builder</span>'
    '<button type="submit" data-i18n="seo_sc_gen" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Generate JSON-LD</button></div>'
    '<div class="fg-grid-2">'
    '<label class="hl-field"><span data-i18n="seo_sc_type">Schema Type</span><select id="seo-sc-kind" aria-label="Schema.org type" class="mod-agent-sel"><option value="Article">Article</option><option value="FAQPage">FAQPage (AEO)</option><option value="HowTo">HowTo (AEO)</option><option value="SoftwareApplication">SoftwareApplication</option><option value="Product">Product</option><option value="Organization">Organization</option></select></label>'
    '<label class="hl-field"><span data-i18n="seo_sc_date">Publish Date</span><input id="seo-sc-date" type="date" aria-label="Publish date" class="fg-inp"/></label>'
    "</div>"
    '<input id="seo-sc-title" type="text" required maxlength="200" aria-label="Schema title or name" data-i18n-placeholder="seo_sc_title_ph" placeholder="Headline / Page / Product Name" class="fg-inp"/>'
    '<input id="seo-sc-desc" type="text" maxlength="600" aria-label="Schema description" data-i18n-placeholder="seo_sc_desc_ph" placeholder="Concise summary for search &amp; AI engines…" class="fg-inp"/>'
    '<div class="fg-grid-2">'
    '<input id="seo-sc-url" type="text" maxlength="500" aria-label="Canonical page URL" data-i18n-placeholder="seo_sc_url_ph" placeholder="https://example.com/guide" class="fg-inp"/>'
    '<input id="seo-sc-author" type="text" maxlength="120" aria-label="Author or organization name" data-i18n-placeholder="seo_sc_author_ph" placeholder="Author / Brand" class="fg-inp"/>'
    "</div>"
    '<div class="fg-grid-2">'
    '<input id="seo-sc-price" type="text" maxlength="30" aria-label="Offer price optional" data-i18n-placeholder="seo_sc_price_ph" placeholder="Price (optional, e.g. 0 or 29)" class="fg-inp"/>'
    '<input id="seo-sc-curr" type="text" maxlength="10" value="USD" aria-label="Currency code" placeholder="USD / EUR" class="fg-inp"/>'
    "</div>"
    '<div id="seo-qa-box" hidden class="flex flex-col gap-1"><span class="text-xs text-[#A0B0C8]" data-i18n="seo_sc_qa_lbl">FAQ Pairs (one per line: Question | Answer)</span>'
    '<textarea id="seo-sc-qa" rows="4" maxlength="3000" aria-label="FAQ question and answer pairs" data-i18n-placeholder="seo_sc_qa_ph" placeholder="What is GEO? | Generative Engine Optimization improves how AI engines cite your content." class="fg-inp"></textarea></div>'
    '<div id="seo-steps-box" hidden class="flex flex-col gap-1"><span class="text-xs text-[#A0B0C8]" data-i18n="seo_sc_steps_lbl">HowTo Steps (one step per line)</span>'
    '<textarea id="seo-sc-steps" rows="4" maxlength="3000" aria-label="HowTo steps one per line" data-i18n-placeholder="seo_sc_steps_ph" placeholder="Publish a clear entity definition in the opening paragraph&#10;Add FAQPage JSON-LD schema&#10;Publish /llms.txt at site root" class="fg-inp"></textarea></div>'
    "</form>"
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="seo_sc_out_head">Ready-to-Embed JSON-LD Tag</span>'
    '<button id="seo-sc-copy" type="button" data-i18n="copy_btn" class="wb-btn wb-btn-sm">Copy</button></div>'
    '<pre id="seo-sc-out" class="mem-daily-pre" style="max-height:26rem"></pre>'
    "</div></div></section>"
)

SEO_AI_PANEL_HTML: str = (
    '<section id="seo-panel-ai" role="tabpanel" aria-labelledby="seo-tab-ai" hidden class="mem-panel">'
    '<div class="fg-split">'
    '<div class="flex flex-col gap-2.5">'
    '<form id="seo-prof-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="seo_p_head">Site Identity &amp; GEO Entities</span>'
    '<button type="submit" data-i18n="save" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Save</button></div>'
    '<div class="fg-grid-2">'
    '<input id="seo-p-name" type="text" maxlength="120" aria-label="Site name" data-i18n-placeholder="seo_p_name_ph" placeholder="Site / Brand Name" class="fg-inp"/>'
    '<input id="seo-p-url" type="text" maxlength="300" aria-label="Site base URL" data-i18n-placeholder="seo_p_url_ph" placeholder="https://yourdomain.com" class="fg-inp"/>'
    "</div>"
    '<input id="seo-p-tag" type="text" maxlength="400" aria-label="Site tagline" data-i18n-placeholder="seo_p_tag_ph" placeholder="One-sentence summary of what your brand/product solves…" class="fg-inp"/>'
    '<div class="fg-grid-2">'
    '<input id="seo-p-author" type="text" maxlength="120" aria-label="Primary author" data-i18n-placeholder="seo_p_author_ph" placeholder="Author / Founder" class="fg-inp"/>'
    '<input id="seo-p-ents" type="text" maxlength="400" aria-label="Core brand entities" data-i18n-placeholder="seo_p_ents_ph" placeholder="Core entities (comma-separated)" class="fg-inp"/>'
    "</div>"
    '<input id="seo-p-pages" type="text" maxlength="600" aria-label="Canonical key pages" data-i18n-placeholder="seo_p_pages_ph" placeholder="Key pages (comma-separated, e.g. /about, /docs, /pricing, /faq)" class="fg-inp"/>'
    "</form>"
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="seo_rob_head">AI Crawler robots.txt Policy</span>'
    '<button id="seo-rob-copy" type="button" data-i18n="copy_btn" class="wb-btn wb-btn-sm">Copy</button></div>'
    '<label class="mem-switch-row"><span data-i18n="seo_rob_search">Allow AI Search &amp; Citation Bots (OAI-SearchBot, PerplexityBot)</span><input id="seo-rob-search" type="checkbox" switch role="switch" checked/></label>'
    '<label class="mem-switch-row"><span data-i18n="seo_rob_train">Allow Foundation Training Crawlers (GPTBot, ClaudeBot, CCBot)</span><input id="seo-rob-train" type="checkbox" switch role="switch"/></label>'
    '<pre id="seo-rob-pre" class="mem-daily-pre" style="max-height:11.5rem"></pre>'
    "</div></div>"
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="seo_llms_head">Generated llms.txt &amp; Studio Report</span>'
    '<div class="flex items-center gap-1.5 flex-wrap">'
    '<button id="seo-llms-copy" type="button" data-i18n="copy_btn" class="wb-btn wb-btn-sm">Copy</button>'
    '<a id="seo-dl-llms" href="/api/seo/llms.txt" download="llms.txt" class="wb-btn wb-btn-sm">llms.txt</a>'
    '<a id="seo-dl-rep" href="/api/seo/report.md" download="seo-aeo-geo-report.md" data-i18n="seo_dl_rep" class="wb-btn wb-btn-sm">report.md</a>'
    "</div></div>"
    '<pre id="seo-llms-pre" class="mem-daily-pre" style="max-height:27rem"></pre>'
    "</div></div></section>"
)
