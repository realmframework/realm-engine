"""EN/DE/ES translations for Invisible Trust Pack (Custom Endpoint, Admin Policy Lock & Audit Log)."""

I18N_TRUST_SCRIPT: str = r"""
const I18N_TRUST = {
  en: {
    ce_head: "Custom OpenAI-Compatible Endpoint (LM Studio / vLLM / LiteLLM / Azure)",
    ce_url_lbl: "Base URL",
    ce_url_ph: "http://127.0.0.1:1234/v1 or https://gateway.company.com/v1",
    ce_model_lbl: "Default Model ID",
    ce_model_ph: "e.g. qwen2.5-coder or gpt-4o",
    ce_save_btn: "Save Endpoint",
    ce_saved: "Custom endpoint saved.",
    ce_hint: "Loopback URLs (127.0.0.1 / localhost) work even with Strict Local-Only Lock ON. API key below is optional for local servers.",
    pol_managed_badge: "Managed by workspace policy (policy.json)",
    pol_managed_org: "Managed by {org} policy (policy.json)",
    pol_locked_local: "Locked by organization policy",
    pol_mod_locked: "Locked by policy",
    aud_export_jsonl: "↓ Activity Log (.jsonl)",
    aud_export_csv: "↓ Activity Log (.csv)"
  },
  de: {
    ce_head: "Eigener OpenAI-kompatibler Endpunkt (LM Studio / vLLM / LiteLLM / Azure)",
    ce_url_lbl: "Basis-URL",
    ce_url_ph: "http://127.0.0.1:1234/v1 oder https://gateway.firma.de/v1",
    ce_model_lbl: "Standard-Modell-ID",
    ce_model_ph: "z. B. qwen2.5-coder oder gpt-4o",
    ce_save_btn: "Endpunkt speichern",
    ce_saved: "Eigener Endpunkt gespeichert.",
    ce_hint: "Lokale URLs (127.0.0.1 / localhost) funktionieren auch bei aktiver Lokal-Sperre. API-Schlüssel unten ist für lokale Server optional.",
    pol_managed_badge: "Verwaltet durch Arbeitsbereichs-Richtlinie (policy.json)",
    pol_managed_org: "Verwaltet durch {org}-Richtlinie (policy.json)",
    pol_locked_local: "Durch Unternehmensrichtlinie gesperrt",
    pol_mod_locked: "Durch Richtlinie gesperrt",
    aud_export_jsonl: "↓ Aktivitätsprotokoll (.jsonl)",
    aud_export_csv: "↓ Aktivitätsprotokoll (.csv)"
  },
  es: {
    ce_head: "Endpoint Personalizado OpenAI-Compatible (LM Studio / vLLM / LiteLLM / Azure)",
    ce_url_lbl: "URL Base",
    ce_url_ph: "http://127.0.0.1:1234/v1 o https://gateway.empresa.com/v1",
    ce_model_lbl: "ID del Modelo",
    ce_model_ph: "ej. qwen2.5-coder o gpt-4o",
    ce_save_btn: "Guardar Endpoint",
    ce_saved: "Endpoint personalizado guardado.",
    ce_hint: "Las URLs locales (127.0.0.1 / localhost) funcionan incluso con el Bloqueo Local activo. La clave API es opcional para servidores locales.",
    pol_managed_badge: "Gestionado por política del espacio (policy.json)",
    pol_managed_org: "Gestionado por la política de {org} (policy.json)",
    pol_locked_local: "Bloqueado por política de la organización",
    pol_mod_locked: "Bloqueado por política",
    aud_export_jsonl: "↓ Registro de Actividad (.jsonl)",
    aud_export_csv: "↓ Registro de Actividad (.csv)"
  }
};
Object.keys(I18N_TRUST).forEach(function (k) { Object.assign(I18N[k], I18N_TRUST[k]); });
"""
