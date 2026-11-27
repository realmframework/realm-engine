"""Named workspace theme controls and the shared palette editor."""

THEME_LIBRARY_CONTROLS = r"""<div class="theme-library-actions">
  <button id="theme-create-btn" type="button" class="wb-btn wb-btn-sm" data-i18n="themes_new">+ New Theme</button>
  <div id="theme-manage-group" hidden>
    <label for="theme-manage-select" data-i18n="themes_mine">My themes</label>
    <select id="theme-manage-select"></select>
    <button id="theme-edit-btn" type="button" class="wb-btn wb-btn-sm" data-i18n="themes_edit">Edit theme</button>
  </div>
</div>"""

THEME_LIBRARY_DIALOG = r"""<dialog id="theme-library-dialog" aria-labelledby="theme-library-title" class="theme-library-dialog">
  <form id="theme-library-form">
    <h1 id="theme-library-title" data-i18n="themes_create">Create theme</h1>
    <div id="theme-library-preview" class="theme-library-preview">
      <canvas id="theme-preview-aura" class="ambient-preview-aura" aria-hidden="true"></canvas>
      <canvas id="theme-preview-field" class="ambient-preview-field" aria-hidden="true"></canvas>
      <span class="theme-preview-caption">
        <span class="theme-preset-swatch" aria-hidden="true"></span>
        <span data-i18n="themes_live">Interactive preview</span>
      </span>
    </div>
    <label for="theme-library-name" data-i18n="themes_name">Theme name</label>
    <input id="theme-library-name" type="text" maxlength="48" required autofocus autocomplete="off">
    <div class="theme-library-inspiration">
      <label for="theme-library-seed" data-i18n="themes_seed">Start from</label>
      <select id="theme-library-seed"></select>
      <button type="button" id="theme-library-shuffle" class="wb-btn wb-btn-sm" data-i18n="themes_shuffle">Shuffle Harmony</button>
    </div>
    <div class="theme-library-colors">
      <label><span data-i18n="primary_accent">Primary Accent</span><input id="theme-library-accent" type="color"></label>
      <label><span data-i18n="ambient_glow">Ambient Glow</span><input id="theme-library-glow" type="color"></label>
    </div>
    <fieldset class="theme-effects" aria-describedby="theme-aura-description">
      <legend data-i18n="themes_aura">Aura Effect</legend>
      <div id="theme-aura-chips" class="theme-effect-chips"></div>
      <p id="theme-aura-description" aria-live="polite"></p>
    </fieldset>
    <fieldset class="theme-effects" aria-describedby="theme-field-description">
      <legend data-i18n="themes_field">Touch Field</legend>
      <div id="theme-field-chips" class="theme-effect-chips"></div>
      <p id="theme-field-description" aria-live="polite"></p>
    </fieldset>
    <p id="theme-library-status" role="status"></p>
    <div class="theme-library-footer">
      <button id="theme-library-delete" type="button" class="wb-btn wb-btn-sm" data-i18n="themes_delete">Delete theme</button>
      <button id="theme-library-copy" type="button" class="wb-btn wb-btn-sm" data-i18n="themes_copy">Make a copy</button>
      <button type="submit" formmethod="dialog" formnovalidate class="wb-btn wb-btn-sm" data-i18n="cancel">Cancel</button>
      <button id="theme-library-save" type="submit" class="wb-btn wb-btn-primary" data-i18n="themes_save">Save theme</button>
    </div>
  </form>
</dialog>"""
