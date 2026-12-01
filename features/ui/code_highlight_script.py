"""Zero-dependency offline VS Code-style syntax highlighter & synchronized code editor overlay."""

CODE_HIGHLIGHT_SCRIPT: str = r"""
const CODE_KW_SET = new Set([
  "as", "async", "await", "break", "case", "catch", "class", "const", "continue", "debugger",
  "def", "default", "del", "delete", "do", "elif", "else", "enum", "except", "export", "extends",
  "finally", "fn", "for", "from", "func", "function", "global", "go", "if", "impl", "import",
  "in", "instanceof", "interface", "is", "lambda", "let", "match", "mut", "new", "nonlocal",
  "not", "of", "or", "package", "pass", "private", "protected", "pub", "public", "raise",
  "readonly", "require", "return", "select", "static", "struct", "switch", "throw", "trait",
  "try", "type", "typeof", "use", "var", "void", "where", "while", "with", "yield", "and"
]);
const CODE_CONST_SET = new Set([
  "true", "false", "null", "undefined", "NaN", "Infinity", "True", "False", "None",
  "self", "this", "super", "console", "window", "document", "process", "module", "exports",
  "Math", "JSON", "Promise", "Array", "Object", "String", "Number", "Boolean", "Map", "Set"
]);
const CODE_HASH_CM_LANGS = new Set(["python", "yaml", "toml", "ini", "bash", "ruby", "r"]);

function highlightCodeHtml(source, lang) {
  const src = String(source || "");
  const l = String(lang || "").toLowerCase();
  const isHashCm = CODE_HASH_CM_LANGS.has(l);
  const isMarkup = l === "html" || l === "xml" || l === "svg";
  const isJson = l === "json";
  const isCss = l === "css" || l === "scss";
  const re = /<!--[\s\S]*?-->|\/\*[\s\S]*?\*\/|\/\/[^\n]*|"{3}[\s\S]*?"{3}|'{3}[\s\S]*?'{3}|`(?:\\.|[^`\\])*`|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|#[0-9a-fA-F]{3,8}\b|#[^\n]*|@[A-Za-z_][\w-]*|\b0[xXbBoO][0-9a-fA-F_]+\b|\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b|<\/?[A-Za-z][\w:-]*|\b[A-Za-z_$][\w$]*\b/g;
  let out = "", last = 0, m;
  while ((m = re.exec(src)) !== null) {
    if (m.index > last) { out += escapeHtml(src.slice(last, m.index)); }
    const tok = m[0], nextCh = src[re.lastIndex] || "", prevCh = m.index > 0 ? src[m.index - 1] : "";
    let cls = "";
    if (tok.startsWith("<!--") || tok.startsWith("/*") || tok.startsWith("//")) { cls = "tok-cm"; }
    else if (tok.startsWith("#")) {
      if (isCss && /^#[0-9a-fA-F]{3,8}$/.test(tok)) { cls = "tok-num"; }
      else if (isHashCm || !/^#[0-9a-fA-F]{3,8}$/.test(tok)) { cls = "tok-cm"; }
      else { cls = "tok-num"; }
    } else if (tok[0] === '"' || tok[0] === "'" || tok[0] === "`") {
      cls = (isJson && /^\s*:/.test(src.slice(re.lastIndex, re.lastIndex + 12))) ? "tok-prop" : "tok-str";
    } else if (tok[0] === "@") { cls = "tok-dec"; }
    else if (tok[0] === "<" && isMarkup) { cls = "tok-tag"; }
    else if (tok[0] === "<") {
      out += escapeHtml(tok);
      last = re.lastIndex;
      continue;
    } else if (/^\d|^0[xXbBoO]/.test(tok)) { cls = "tok-num"; }
    else if (CODE_KW_SET.has(tok) && prevCh !== ".") { cls = "tok-kw"; }
    else if (CODE_CONST_SET.has(tok) && prevCh !== ".") { cls = "tok-const"; }
    else if (isMarkup && nextCh === "=") { cls = "tok-attr"; }
    else if ((isCss || l === "yaml" || l === "toml") && /^\s*:/.test(src.slice(re.lastIndex, re.lastIndex + 8)) && prevCh !== ".") { cls = "tok-prop"; }
    else if (nextCh === "(") { cls = "tok-fn"; }
    else if (prevCh === ".") { cls = "tok-prop"; }
    else if (/^[A-Z][A-Za-z0-9_]*$/.test(tok)) { cls = "tok-type"; }
    out += cls ? ("<span class='" + cls + "'>" + escapeHtml(tok) + "</span>") : escapeHtml(tok);
    last = re.lastIndex;
  }
  if (last < src.length) { out += escapeHtml(src.slice(last)); }
  return out + (src.endsWith("\n") ? "\n" : "");
}

function ftSyncCodeVisuals(ta, hlCode, hlPre, gutter, activeLineEl, lang) {
  if (!ta) { return; }
  const val = ta.value || "";
  if (hlCode) { hlCode.innerHTML = highlightCodeHtml(val, lang); }
  const preText = val.slice(0, ta.selectionStart || 0);
  const activeIdx = preText.split("\n").length - 1;
  if (gutter) {
    const count = Math.max(1, val.split("\n").length);
    if (Number(gutter.dataset.lines || 0) !== count || Number(gutter.dataset.active || -1) !== activeIdx) {
      gutter.dataset.lines = String(count);
      gutter.dataset.active = String(activeIdx);
      const parts = [];
      for (let i = 0; i < count; i++) {
        parts.push(i === activeIdx ? ("<span class='cf-g-act'>" + (i + 1) + "</span>") : String(i + 1));
      }
      gutter.innerHTML = parts.join("\n");
    }
  }
  if (hlPre) { hlPre.scrollTop = ta.scrollTop; hlPre.scrollLeft = ta.scrollLeft; }
  if (gutter) { gutter.scrollTop = ta.scrollTop; }
  if (activeLineEl) {
    const cs = getComputedStyle(ta);
    const lh = parseFloat(cs.lineHeight) || 22.5;
    const pt = parseFloat(cs.paddingTop) || 14;
    activeLineEl.style.height = Math.round(lh) + "px";
    activeLineEl.style.transform = "translateY(" + Math.round(pt + activeIdx * lh - ta.scrollTop) + "px)";
  }
}
"""
