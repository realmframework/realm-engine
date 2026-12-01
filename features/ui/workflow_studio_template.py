"""HTML template for Native Local Workflow & Agent Pipeline Studio (Visual Canvas + Step View)."""

WORKFLOWS_VIEW_HTML: str = r"""<section id="workflows-view" class="wb-view hidden" aria-label="Workflow Pipelines">
  <header class="wf-studio-header">
    <div class="wf-studio-identity">
      <h1 id="wf-empty-title" data-i18n="wf_title" class="wb-title">Workflows</h1>
      <select id="wf-select" hidden aria-label="Active workflow" data-i18n-aria-label="wf_select_aria" class="wb-select"></select>
      <span id="wf-trigger-pill" hidden class="wf-trigger-summary"></span>
    </div>
    <div class="wf-studio-actions">
      <button id="wf-more-btn" type="button" class="wf-tb-btn" popovertarget="wf-more-menu" aria-expanded="false" aria-controls="wf-more-menu">
        <span data-i18n="wf_title">Workflows</span><span aria-hidden="true">⌄</span>
      </button>
      <div id="wf-more-menu" popover="auto" class="rail-popover wf-more-menu">
        <button id="wf-new-btn" type="button" data-i18n="wf_new_btn" class="drawer-item">+ New Workflow</button>
        <button id="wf-templates-btn" type="button" data-i18n="wf_templates_btn" class="drawer-item">Templates</button>
      </div>
      <button id="wf-save-btn" hidden type="button" data-i18n="save" class="wf-tb-btn">Save</button>
      <button id="wf-run-btn" hidden type="button" data-i18n="wf_run_btn" class="wb-btn wb-btn-sm wb-btn-primary">Run Workflow</button>
      <button id="wf-stop-btn" type="button" hidden data-i18n="wf_stop_btn" class="wb-btn wb-btn-sm wb-btn-danger">Stop Run</button>
    </div>
  </header>

  <div id="wf-toolbar" hidden role="toolbar" focusgroup="toolbar wrap" aria-label="Workflow studio controls" data-i18n-aria-label="wf_toolbar_aria" class="wf-toolbar">
    <div class="wf-tb-group">
      <div role="group" aria-label="View mode" class="wf-view-switch">
        <button id="wf-mode-canvas" type="button" data-wf-mode="canvas" aria-pressed="true" data-i18n="wf_view_canvas" class="wf-tb-btn">Canvas</button>
        <button id="wf-mode-steps" type="button" data-wf-mode="steps" aria-pressed="false" data-i18n="wf_view_steps" class="wf-tb-btn">Steps</button>
      </div>
      <button id="wf-add-node-btn" type="button" data-i18n="wf_add_step" class="wf-tb-btn wf-add-step" aria-haspopup="dialog">+ Add Step</button>
    </div>
    <div class="wf-tb-group">
      <button id="wf-tab-inspect" type="button" data-wf-side="inspect" aria-expanded="false" aria-controls="wf-side-panel" data-i18n="wf_inspector_btn" class="wf-tb-btn">Inspector</button>
      <button id="wf-tab-runs" type="button" data-wf-side="runs" aria-expanded="false" aria-controls="wf-side-panel" data-i18n="wf_runs_btn" class="wf-tb-btn">Runs</button>
      <button id="wf-tab-settings" type="button" data-wf-side="settings" aria-expanded="false" aria-controls="wf-side-panel" data-i18n="wf_settings_btn" class="wf-tb-btn">Settings</button>
    </div>
  </div>
  <p id="wf-live-status" role="status" aria-live="polite" class="visually-hidden"></p>

  <div id="wf-empty-banner" hidden class="wb-empty wf-empty-state">
    <p data-i18n="wf_empty_msg">No workflows yet.</p>
    <div class="wf-tb-group">
      <button id="wf-empty-new-btn" type="button" data-i18n="wf_new_btn" class="wb-btn wb-btn-primary">+ New Workflow</button>
      <button id="wf-empty-tpl-btn" type="button" data-i18n="wf_browse_templates" class="wb-btn">Browse templates</button>
    </div>
  </div>

  <div id="wf-workspace-grid" hidden class="wf-workspace-grid">
    <div id="wf-canvas-viewport" class="wf-canvas-viewport" aria-label="Visual workflow node canvas">
      <div id="wf-canvas-stage" class="wf-canvas-stage">
        <svg id="wf-svg-layer" class="wf-svg-layer" aria-hidden="true"></svg>
        <div id="wf-nodes-layer"></div>
      </div>
      <div id="wf-zoom-hud" class="wf-zoom-hud" role="group" aria-label="Canvas zoom controls">
        <button id="wf-zoom-out" type="button" aria-label="Zoom out" title="Zoom out" class="wf-hud-btn">−</button>
        <span id="wf-zoom-pct" class="wf-hud-pct">100%</span>
        <button id="wf-zoom-in" type="button" aria-label="Zoom in" title="Zoom in" class="wf-hud-btn">+</button>
        <button id="wf-zoom-fit" type="button" data-i18n="wf_zoom_fit" class="wf-hud-btn wf-hud-fit">Fit</button>
      </div>
      <div id="wf-steps-panel" hidden class="wf-step-list"></div>
    </div>

    <aside id="wf-side-panel" class="wf-side-panel" hidden aria-labelledby="wf-side-title">
      <div class="wf-side-heading">
        <h2 id="wf-side-title" tabindex="-1"></h2>
        <button id="wf-side-close" type="button" aria-label="Close panel" data-i18n-aria-label="wf_close_panel" class="wb-icon-btn">×</button>
      </div>
      <div id="wf-side-body" class="wf-side-body">
        <div id="wf-panel-inspect" hidden class="wf-panel-body"><div id="wf-node-inspector"></div></div>
        <div id="wf-panel-runs" hidden class="wf-panel-body">
          <div id="wf-live-console" class="wf-panel-body"></div>
          <div id="wf-runs-history" class="wf-panel-body"></div>
        </div>
        <div id="wf-panel-settings" hidden class="wf-panel-body">
          <div class="wb-field"><label for="wf-name-in" data-i18n="wf_name_lbl">Workflow Name</label><input id="wf-name-in" type="text" maxlength="140" class="wb-input" /></div>
          <div class="wb-field"><label for="wf-trig-sel" data-i18n="wf_trigger_lbl">Trigger</label><select id="wf-trig-sel" class="wb-select"><option value="manual" data-i18n="wf_trig_manual">Manual Run</option><option value="schedule" data-i18n="wf_trig_schedule">Local Schedule</option></select></div>
          <div id="wf-sched-wrap" hidden>
            <div class="wb-field"><label for="wf-sched-kind" data-i18n="rt_sched_lbl">Calendar Schedule</label><select id="wf-sched-kind" class="wb-select"><option value="interval" data-i18n="rt_sk_interval">Every N Minutes</option><option value="daily" data-i18n="rt_sk_daily">Daily</option><option value="weekdays" data-i18n="rt_sk_weekdays">Weekdays (Mon–Fri)</option><option value="weekly" data-i18n="rt_sk_weekly">Weekly (Pick Days)</option><option value="monthly" data-i18n="rt_sk_monthly">Monthly (Day of Month)</option></select></div>
            <div id="wf-sched-mins-box" class="wb-field"><label for="wf-sched-mins" data-i18n="wf_sched_lbl">Interval (min)</label><input id="wf-sched-mins" type="number" min="5" max="10080" step="5" value="60" class="wb-input" /></div>
            <div id="wf-sched-time-box" hidden class="wb-field"><label for="wf-sched-time" data-i18n="rt_time_lbl">Time (24h)</label><input id="wf-sched-time" type="time" value="07:00" class="wb-input" /></div>
            <fieldset id="wf-sched-day-box" hidden class="wb-field">
              <legend data-i18n="rt_days_lbl">Days</legend>
              <div class="wf-weekdays">
                <label><input type="checkbox" value="1" /><span data-i18n="rt_day_1">Mon</span></label>
                <label><input type="checkbox" value="2" /><span data-i18n="rt_day_2">Tue</span></label>
                <label><input type="checkbox" value="3" /><span data-i18n="rt_day_3">Wed</span></label>
                <label><input type="checkbox" value="4" /><span data-i18n="rt_day_4">Thu</span></label>
                <label><input type="checkbox" value="5" /><span data-i18n="rt_day_5">Fri</span></label>
                <label><input type="checkbox" value="6" /><span data-i18n="rt_day_6">Sat</span></label>
                <label><input type="checkbox" value="7" /><span data-i18n="rt_day_7">Sun</span></label>
              </div>
            </fieldset>
            <div id="wf-sched-month-box" hidden class="wb-field"><label for="wf-sched-month-day" data-i18n="rt_month_day_lbl">Day (1–28)</label><input id="wf-sched-month-day" type="number" min="1" max="28" step="1" required class="wb-input" /></div>
          </div>
          <div class="wf-settings-danger">
            <button id="wf-delete-btn" type="button" class="wb-btn wb-btn-sm wb-btn-danger" data-i18n="wf_delete_workflow">Delete workflow</button>
          </div>
        </div>
      </div>
    </aside>
  </div>
</section>"""

WORKFLOWS_MODALS_HTML: str = r"""<dialog id="wf-add-modal" aria-labelledby="wf-add-title" class="wb-dialog wf-add-dialog">
  <header class="wf-side-heading">
    <h2 id="wf-add-title" data-i18n="wf_add_title">Add a step</h2>
    <button type="button" data-close-dialog="wf-add-modal" aria-label="Close" data-i18n-aria-label="wf_close_panel" class="wb-icon-btn">×</button>
  </header>
  <div id="wf-step-picker" class="wf-step-picker"></div>
</dialog>

<dialog id="wf-templates-modal" closedby="any" aria-labelledby="wf-tpl-title" class="wb-dialog" style="max-width:48rem">
  <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.9rem;border-bottom:1px solid var(--border-subtle);padding-bottom:0.65rem">
    <h2 id="wf-tpl-title" data-i18n="wf_tpl_modal_title" style="margin:0;font-size:calc(1.15rem * var(--ui-scale,1));font-weight:600">Starter Workflow Templates</h2>
    <button type="button" data-close-dialog="wf-templates-modal" aria-label="Close templates" class="wb-icon-btn">✕</button>
  </div>
  <div id="wf-tpl-grid" class="wf-tpl-grid"></div>
</dialog>

<dialog id="wf-run-modal" closedby="any" aria-labelledby="wf-run-title" class="wb-dialog" style="max-width:34rem">
  <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.85rem;border-bottom:1px solid var(--border-subtle);padding-bottom:0.6rem">
    <h2 id="wf-run-title" data-i18n="wf_run_modal_title" style="margin:0;font-size:calc(1.1rem * var(--ui-scale,1));font-weight:600">Run Workflow Pipeline</h2>
    <button type="button" data-close-dialog="wf-run-modal" aria-label="Close run dialog" class="wb-icon-btn">✕</button>
  </div>
  <form id="wf-run-form" style="display:flex;flex-direction:column;gap:0.8rem">
    <div class="wb-field"><label for="wf-run-input" data-i18n="wf_run_input_lbl">Topic, Report, or Notes Input (used as {{input}})</label><textarea id="wf-run-input" rows="4" maxlength="8000" placeholder="e.g. Q4 Client Strategy Review..." class="wb-textarea"></textarea></div>
    <div style="display:flex;justify-content:flex-end;gap:0.5rem">
      <button type="button" data-close-dialog="wf-run-modal" data-i18n="cancel" class="wb-btn">Cancel</button>
      <button type="submit" data-i18n="wf_start_run" class="wb-btn wb-btn-primary">Start Pipeline</button>
    </div>
  </form>
</dialog>"""
