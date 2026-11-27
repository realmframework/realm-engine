"""Named workspace theme controls and the shared palette editor."""

THEME_LIBRARY_CONTROLS = r"""<div class="theme-library-actions">
  <button id="theme-create-btn" type="button" class="wb-btn wb-btn-sm" data-i18n="themes_create">Create theme</button>
  <div id="theme-manage-group" hidden>
    <label for="theme-manage-select" data-i18n="themes_mine">My themes</label>
    <select id="theme-manage-select"></select>
    <button id="theme-edit-btn" type="button" class="wb-btn wb-btn-sm" data-i18n="themes_edit">Edit theme</button>
  </div>
</div>"""

THEME_LIBRARY_DIALOG = r"""<dialog id="theme-library-dialog" aria-labelledby="theme-library-title" class="theme-library-dialog">
  <form id="theme-library-form">
    <h1 id="theme-library-title" data-i18n="themes_create">Create theme</h1>
    <label for="theme-library-name" data-i18n="themes_name">Theme name</label>
    <input id="theme-library-name" type="text" maxlength="48" required autofocus autocomplete="off">
    <label id="theme-library-seed-label"><span data-i18n="themes_seed">Start from</span><select id="theme-library-seed"></select></label>
    <div class="theme-library-colors">
      <label><span data-i18n="primary_accent">Primary Accent</span><input id="theme-library-accent" type="color"></label>
      <label><span data-i18n="ambient_glow">Ambient Glow</span><input id="theme-library-glow" type="color"></label>
    </div>
    <div id="theme-library-preview" class="theme-library-preview">
      <div class="theme-preview-dark"><span data-i18n="theme_dark">Dark</span><span class="theme-preview-pill">Aa</span></div>
      <div class="theme-preview-light"><span data-i18n="theme_light">Light</span><span class="theme-preview-pill">Aa</span></div>
    </div>
    <p id="theme-library-status" role="status"></p>
    <div class="theme-library-footer">
      <button id="theme-library-delete" type="button" class="wb-btn wb-btn-sm" data-i18n="themes_delete">Delete theme</button>
      <button id="theme-library-copy" type="button" class="wb-btn wb-btn-sm" data-i18n="themes_copy">Make a copy</button>
      <button id="theme-library-use" type="button" class="wb-btn wb-btn-sm" data-i18n="themes_use_millennium">Use Millennium</button>
      <button type="submit" formmethod="dialog" formnovalidate class="wb-btn wb-btn-sm" data-i18n="cancel">Cancel</button>
      <button id="theme-library-save" type="submit" class="wb-btn wb-btn-primary" data-i18n="themes_save">Save theme</button>
    </div>
  </form>
</dialog>"""
