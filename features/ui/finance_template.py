"""Native <dialog> markup for Opt-In 13th Module: Solo Finance, Receipts & Invoices (Cleric · Local-Only)."""

FINANCE_MODAL_HTML: str = (
    '<dialog id="finance-modal" closedby="any" aria-labelledby="fin-modal-title" '
    'class="m-auto rounded-2xl bg-[#0B1020] text-[#EEF2F8] border border-[rgba(238,242,248,0.16)] shadow-2xl">'
    '<header class="mem-head">'
    '<div class="flex items-center gap-2.5 min-w-0 flex-wrap">'
    '<h2 id="fin-modal-title" data-i18n="fin_title" class="text-lg font-semibold text-[#EEF2F8]">Solo Finance, Receipts &amp; Invoices</h2>'
    '<span class="mod-pill" data-i18n="fin_role_pill">Cleric · Strict Local-Only (0600)</span>'
    "</div>"
    '<button id="close-finance-modal" type="button" autofocus aria-label="Close Solo Finance Studio" data-i18n-aria-label="fin_close_aria" '
    'class="h-8 w-8 rounded-full text-[#738196] hover:text-[#EEF2F8] hover:bg-white/[0.06] flex items-center justify-center text-sm shrink-0">✕</button>'
    "</header>"
    '<div id="finance-tablist" role="tablist" focusgroup="tablist nomemory" aria-label="Solo Finance sections" data-i18n-aria-label="fin_tabs_aria" class="mem-tabs">'
    '<button id="fin-tab-expenses" type="button" role="tab" data-fin-tab="expenses" aria-selected="true" focusgroupstart tabindex="0" class="mem-tab"><span data-i18n="fin_t_exp">Receipts &amp; Expenses</span></button>'
    '<button id="fin-tab-subs" type="button" role="tab" data-fin-tab="subs" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="fin_t_subs">Subscriptions</span></button>'
    '<button id="fin-tab-invoices" type="button" role="tab" data-fin-tab="invoices" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="fin_t_inv">Invoices &amp; Tax CSV</span></button>'
    "</div>"
    '<div class="mem-body">'
    '<div id="fin-kpi-strip" class="fin-kpi-grid"></div>'
    # --- TAB 1: EXPENSES & OCR RECEIPTS ---
    '<section id="fin-panel-expenses" role="tabpanel" aria-labelledby="fin-tab-expenses" class="mem-panel">'
    '<form id="fin-exp-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="fin_exp_add_h">Log Expense or Receipt</span>'
    '<button id="fin-exp-save-btn" type="submit" data-i18n="fin_exp_add_btn" class="px-3.5 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">+ Add Expense</button></div>'
    '<div class="rt-grid-3">'
    '<input id="fin-exp-merchant" type="text" maxlength="140" required aria-label="Merchant" data-i18n-placeholder="fin_merch_ph" placeholder="Merchant (e.g. Hetzner, DB)…" class="fg-inp"/>'
    '<input id="fin-exp-amount" type="number" step="0.01" min="0" required aria-label="Amount" placeholder="0.00" class="fg-inp font-mono"/>'
    '<input id="fin-exp-date" type="date" aria-label="Expense date" class="fg-inp font-mono"/>'
    "</div>"
    '<div class="rt-grid-3">'
    '<select id="fin-exp-cur" aria-label="Currency" class="fg-inp"><option value="EUR">EUR</option><option value="USD">USD</option><option value="GBP">GBP</option><option value="CHF">CHF</option></select>'
    '<select id="fin-exp-cat" aria-label="Category" class="fg-inp"><option value="software">Software</option><option value="hardware">Hardware</option><option value="travel">Travel</option><option value="office">Office</option><option value="meals">Meals</option><option value="services">Services</option><option value="other">Other</option></select>'
    '<label class="mem-switch-row"><span data-i18n="fin_tax_ded">Tax-deductible</span><input id="fin-exp-ded" type="checkbox" switch role="switch" checked/></label>'
    "</div></form>"
    '<form id="fin-ocr-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="fin_ocr_h">Quick Import from OCR Receipt Text or Codex Doc</span>'
    '<button id="fin-ocr-btn" type="submit" data-i18n="fin_ocr_btn" class="wb-btn wb-btn-sm">Parse &amp; Save</button></div>'
    '<div class="fg-grid-2">'
    '<select id="fin-ocr-doc" aria-label="OCR Codex document" class="fg-inp"><option value="" data-i18n="fin_doc_none">Optional: Select an OCR Codex doc…</option></select>'
    '<input id="fin-ocr-text" type="text" maxlength="4000" aria-label="Receipt OCR text" data-i18n-placeholder="fin_ocr_ph" placeholder="Or paste OCR text (e.g. Acme Cloud Total 29.00 EUR 2026-11-20)…" class="fg-inp"/>'
    "</div></form>"
    '<div id="fin-exp-list" class="flex flex-col gap-1.5"></div>'
    "</section>"
    # --- TAB 2: SUBSCRIPTIONS ---
    '<section id="fin-panel-subs" role="tabpanel" aria-labelledby="fin-tab-subs" hidden class="mem-panel">'
    '<form id="fin-sub-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="fin_sub_add_h">Track Recurring Subscription</span>'
    '<button id="fin-sub-save-btn" type="submit" data-i18n="fin_sub_add_btn" class="px-3.5 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">+ Add Subscription</button></div>'
    '<div class="rt-grid-3">'
    '<input id="fin-sub-name" type="text" maxlength="120" required aria-label="Service name" data-i18n-placeholder="fin_sub_ph" placeholder="Service (e.g. Domain, Hosting)…" class="fg-inp"/>'
    '<input id="fin-sub-amount" type="number" step="0.01" min="0" required aria-label="Subscription cost" placeholder="19.00" class="fg-inp font-mono"/>'
    '<select id="fin-sub-cad" aria-label="Billing cadence" class="fg-inp"><option value="monthly" data-i18n="fin_monthly">Monthly</option><option value="yearly" data-i18n="fin_yearly">Yearly</option></select>'
    "</div>"
    '<div class="fg-grid-2">'
    '<select id="fin-sub-cur" aria-label="Currency" class="fg-inp"><option value="EUR">EUR</option><option value="USD">USD</option><option value="GBP">GBP</option><option value="CHF">CHF</option></select>'
    '<input id="fin-sub-ren" type="date" aria-label="Next renewal date" class="fg-inp font-mono"/>'
    "</div></form>"
    '<div id="fin-sub-list" class="flex flex-col gap-1.5"></div>'
    "</section>"
    # --- TAB 3: INVOICES & CSV ---
    '<section id="fin-panel-invoices" role="tabpanel" aria-labelledby="fin-tab-invoices" hidden class="mem-panel">'
    '<form id="fin-inv-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="fin_inv_add_h">Create Branded Invoice (PDF)</span>'
    '<div class="flex items-center gap-1.5 flex-wrap">'
    '<button id="fin-pull-hrs-btn" type="button" data-i18n="fin_pull_hrs" class="wb-btn wb-btn-sm">Pull Impact Hours</button>'
    '<button id="fin-csv-btn" type="button" data-i18n="fin_csv_btn" class="wb-btn wb-btn-sm">Export Tax CSV</button>'
    '<button id="fin-inv-save-btn" type="submit" data-i18n="fin_inv_add_btn" class="px-3.5 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">+ Create Invoice</button>'
    "</div></div>"
    '<div class="rt-grid-3">'
    '<input id="fin-inv-sender" type="text" maxlength="140" aria-label="Your name or business" data-i18n-placeholder="fin_sender_ph" placeholder="From (Your name / studio)…" class="fg-inp"/>'
    '<input id="fin-inv-client" type="text" maxlength="140" required aria-label="Client name" data-i18n-placeholder="fin_client_ph" placeholder="Bill To (Client name)…" class="fg-inp"/>'
    '<input id="fin-inv-due" type="date" aria-label="Due date" class="fg-inp font-mono"/>'
    "</div>"
    '<div class="rt-grid-3">'
    '<input id="fin-inv-desc" type="text" maxlength="200" required aria-label="Line item description" data-i18n-placeholder="fin_item_ph" placeholder="Consulting / Engineering Sprint…" class="fg-inp"/>'
    '<input id="fin-inv-qty" type="number" step="0.25" min="0.25" value="1" required aria-label="Hours or quantity" class="fg-inp font-mono"/>'
    '<input id="fin-inv-rate" type="number" step="0.01" min="0" value="120" required aria-label="Unit rate" class="fg-inp font-mono"/>'
    "</div>"
    '<div class="fg-grid-2">'
    '<select id="fin-inv-cur" aria-label="Currency" class="fg-inp"><option value="EUR">EUR</option><option value="USD">USD</option><option value="GBP">GBP</option><option value="CHF">CHF</option></select>'
    '<input id="fin-inv-tax" type="number" step="0.5" min="0" max="50" value="19" aria-label="Tax / VAT percent" placeholder="VAT %" class="fg-inp font-mono"/>'
    "</div></form>"
    '<div id="fin-inv-list" class="flex flex-col gap-1.5"></div>'
    "</section>"
    "</div>"
    '<footer class="mem-foot">'
    '<span id="fin-status" role="status" aria-live="polite" data-i18n="fin_notice" class="mod-foot-note">100% local bookkeeping helper (0600, never synced to cloud) — not certified tax or legal advice.</span>'
    '<button id="fin-done-btn" type="button" data-i18n="mod_done" class="px-4 py-1.5 rounded-xl bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Done</button>'
    "</footer></dialog>"
)
