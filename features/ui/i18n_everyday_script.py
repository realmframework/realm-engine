"""EN/DE/ES i18n translations for Everyday Power Pack (Starter Packs, Cross-Studio Workflows, Tray/Login)."""

I18N_EVERYDAY_SCRIPT: str = r"""
const I18N_EVERYDAY = {
  en: {
    mod_packs_lbl: "Starter Packs:",
    mod_pack_everyday: "Everyday & Study",
    mod_pack_creator: "Solo Creator",
    mod_pack_builder: "Builder & Dev",
    wf_k_web_pilot_read: "Web Pilot Read (Tier 1)",
    wf_k_social_atomize: "Social Studio Atomize (Tier 2)",
    wf_k_mcp_tool: "MCP Tool Call (Tier 3)",
    wf_url_lbl: "Public HTTPS URL (or {{input}})",
    wf_mcp_srv_lbl: "MCP Server ID",
    wf_mcp_tool_lbl: "MCP Tool Name",
    wf_mcp_args_lbl: "Arguments JSON",
    aut_tier_3_short: "Tier 3 · Player",
    desk_bg_head: "Background Presence (Desktop App)",
    desk_bg_sub: "Keep Scheduled Routines, Briefings, and local Apple Shortcuts webhooks alive even when you close the window.",
    desk_tray_lbl: "Keep running quietly in Menu Bar / System Tray",
    desk_tray_desc: "Closing the window hides it to your Menu Bar instead of stopping background routines.",
    desk_login_lbl: "Launch REALM Engine at Login",
    desk_login_desc: "Starts automatically when you sign into your computer so morning routines never miss a beat.",
    desk_saved_ok: "Saved"
  },
  de: {
    mod_packs_lbl: "Starter-Pakete:",
    mod_pack_everyday: "Alltag & Lernen",
    mod_pack_creator: "Solo-Creator",
    mod_pack_builder: "Entwickler & Builder",
    wf_k_web_pilot_read: "Web-Pilot lesen (Stufe 1)",
    wf_k_social_atomize: "Social Studio atomisieren (Stufe 2)",
    wf_k_mcp_tool: "MCP-Tool aufrufen (Stufe 3)",
    wf_url_lbl: "Öffentliche HTTPS-URL (oder {{input}})",
    wf_mcp_srv_lbl: "MCP-Server-ID",
    wf_mcp_tool_lbl: "MCP-Tool-Name",
    wf_mcp_args_lbl: "Argumente (JSON)",
    aut_tier_3_short: "Stufe 3 · Freigabe",
    desk_bg_head: "Hintergrundbetrieb (Desktop-App)",
    desk_bg_sub: "Hält geplante Routinen, Briefings und lokale Apple-Kurzbefehle-Webhooks auch bei geschlossenem Fenster aktiv.",
    desk_tray_lbl: "Leise in der Menüleiste / Taskleiste weiterlaufen",
    desk_tray_desc: "Beim Schließen des Fensters wird es nur ausgeblendet, statt geplante Routinen zu beenden.",
    desk_login_lbl: "REALM Engine bei der Anmeldung starten",
    desk_login_desc: "Startet automatisch nach dem Login, damit Morgen-Routinen pünktlich laufen.",
    desk_saved_ok: "Gespeichert"
  },
  es: {
    mod_packs_lbl: "Paquetes iniciales:",
    mod_pack_everyday: "Día a día y Estudio",
    mod_pack_creator: "Creador Solo",
    mod_pack_builder: "Builder y Dev",
    wf_k_web_pilot_read: "Leer con Piloto Web (Nivel 1)",
    wf_k_social_atomize: "Atomizar en Estudio Social (Nivel 2)",
    wf_k_mcp_tool: "Llamar herramienta MCP (Nivel 3)",
    wf_url_lbl: "URL HTTPS pública (o {{input}})",
    wf_mcp_srv_lbl: "ID del servidor MCP",
    wf_mcp_tool_lbl: "Nombre de herramienta MCP",
    wf_mcp_args_lbl: "Argumentos JSON",
    aut_tier_3_short: "Nivel 3 · Aprobación",
    desk_bg_head: "Presencia en segundo plano (App de escritorio)",
    desk_bg_sub: "Mantiene activas las rutinas programadas, informes y webhooks locales de Atajos incluso al cerrar la ventana.",
    desk_tray_lbl: "Seguir en segundo plano en la barra de menú / bandeja",
    desk_tray_desc: "Cerrar la ventana la oculta en la barra de menú en lugar de detener las rutinas.",
    desk_login_lbl: "Iniciar REALM Engine al encender el equipo",
    desk_login_desc: "Arranca automáticamente al iniciar sesión para que tus rutinas matutinas nunca fallen.",
    desk_saved_ok: "Guardado"
  }
};
["en", "de", "es"].forEach(function (l) { Object.assign(I18N[l], I18N_EVERYDAY[l]); });
"""
