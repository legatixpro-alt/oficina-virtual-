from __future__ import annotations

import re
from datetime import datetime
from typing import Any

# Voces neuronales sugeridas por marca cuando se usa el motor gratuito Edge-TTS
# (si existe ELEVENLABS_API_KEY + ELEVENLABS_VOICE_ID en el worker local, ElevenLabs tiene prioridad).
VOCES_POR_MARCA: dict[str, dict[str, str]] = {
    "servigrua_las_mercedes": {
        "edge_tts": "es-CO-SalomeNeural",
        "estilo": "Cercana, enérgica y resolutiva",
    },
    "la_clinica_del_ring": {
        "edge_tts": "es-MX-JorgeNeural",
        "estilo": "Técnica, directa y deportiva",
    },
    "abba_import": {
        "edge_tts": "es-CO-GonzaloNeural",
        "estilo": "Comercial, vibrante y cercana",
    },
    "legatix": {
        "edge_tts": "es-CO-GonzaloNeural",
        "estilo": "Ejecutiva, sobria y tecnológica",
    },
    "javier_castellano": {
        "edge_tts": "es-CO-GonzaloNeural",
        "estilo": "Ejecutiva, natural y persuasiva",
    },
}


def _limpiar_dialogo(texto: str) -> str:
    """Quita prefijos de locutor tipo 'Ejecutivo Legatix: «...»' para dejar solo el diálogo hablado."""
    limpio = str(texto or "").strip()
    limpio = re.sub(r"^[^:«\"]{2,45}:\s*", "", limpio)
    limpio = limpio.replace("«", "").replace("»", "").strip().strip('"').strip("'")
    # Regla de marca personal: siempre 'Javier Castellano' (sin 's' al final)
    limpio = re.sub(r"\bJavier\s+Castellanos\b", "Javier Castellano", limpio, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", limpio)


class AgenteProductorVideo:
    """Plan de Producción Viral 9:16 para conectar DEP-MKT con el Worker Local de Renderizado.

    Produce:
      - Guion limpio de locución listo para ElevenLabs / Edge-TTS (-16 LUFS).
      - Prompts hiperrealistas 9:16 por escena listos para Google Flow (respetando zonas seguras).
      - Especificación de subtítulos palabra por palabra (faster-whisper) con colores corporativos.
      - Especificación de beat-sync (librosa) y exportación MP4 1080×1920 H.264/yuv420p/AAC < 32 MB.
    """

    nombre = "Productor de Video Viral"
    clave = "productor_video"

    def preparar_plan(
        self,
        marca: dict[str, Any],
        guion: dict[str, Any],
        grafica: dict[str, Any],
        tendencia: dict[str, Any],
        tipo: str,
    ) -> dict[str, Any]:
        colores = grafica.get("paleta") or marca.get("colores_corporativos") or {}
        primario = colores.get("primario") or "#E01B22"
        acento = colores.get("acento") or colores.get("dorado_brillo") or primario
        fondo = colores.get("fondo") or colores.get("fondo_oscuro") or "#0A0A0B"
        pers = marca.get("personaje") or {}
        pers_desc = pers.get("descripcion") or pers.get("nombre") or f"Presentador oficial de {marca['nombre']}"
        vestimenta = grafica.get("vestimenta_sugerida") or pers.get("vestimenta_base") or ""
        escenario = grafica.get("escenario_sugerido") or f"Escenario corporativo de {marca['nombre']}"
        vehiculo = grafica.get("vehiculo_oficial") or pers.get("vehiculo_oficial") or ""
        estilo = marca.get("identidad", {}).get("estilo_visual") or "Fotorealismo cinematográfico"
        voz_cfg = VOCES_POR_MARCA.get(
            marca.get("id", ""),
            {"edge_tts": "es-CO-GonzaloNeural", "estilo": "Natural, clara y ejecutiva"},
        )

        escenas = guion.get("escenas") or []
        dialogos: list[str] = []
        prompts_flow: list[dict[str, Any]] = []

        for idx, esc in enumerate(escenas, start=1):
            tiempo = str(esc.get("tiempo") or f"Escena {idx}")
            visual = str(esc.get("visual") or "").strip()
            locucion = _limpiar_dialogo(str(esc.get("locucion") or ""))
            if locucion:
                dialogos.append(locucion)

            extra_veh = f" Vehículo oficial en plano: {vehiculo}." if vehiculo and idx in (1, len(escenas)) else ""
            prompt = (
                f"Vertical 9:16 hyperrealistic cinematic live-action shot (1080x1920), 35mm cinema lens, "
                f"natural physical lighting, authentic skin and fabric textures, shallow depth of field. "
                f"Subject: {pers_desc}. Wardrobe: {vestimenta}. Setting: {escenario}.{extra_veh} "
                f"Action ({tiempo}): {visual} Brand identity: {marca['nombre']} ({estilo}), "
                f"keep top 14%, bottom 22%, and right 12% clean for TikTok/Reels safe zones. No cartoon or plastic CGI."
            )
            prompts_flow.append(
                {
                    "escena": idx,
                    "tiempo": tiempo,
                    "dialogo": locucion,
                    "prompt_flow": re.sub(r"\s+", " ", prompt).strip(),
                }
            )

        es_vertical = tipo in ("reel", "historia")
        return {
            "estado": "pendiente",
            "formato_salida": "1080x1920 · 9:16 · H.264/yuv420p/AAC/+faststart · <32MB" if es_vertical else "1080x1350 · 4:5 · PNG/MP4",
            "perfil_visual": "Hiperrealista cinematográfico (cámara real 35mm, cero apariencia animada o plástica)",
            "plataformas_destino": ["instagram", "tiktok", "facebook"],
            "stack": {
                "voz": "ElevenLabs (si hay API key) o Edge-TTS masterizado -16 LUFS",
                "subtitulos": "faster-whisper (palabra por palabra · CPU int8)",
                "ritmo": "librosa (detección de beats musicales)",
                "edicion": "HyperFrames + FFmpeg + clips opcionales Google Flow (carpeta aislada)",
            },
            "voz_sugerida": voz_cfg,
            "subtitulos_estilo": {
                "posicion": "superior-central (zona segura 9:16)",
                "color_resaltado": primario,
                "color_acento": acento,
                "fondo": fondo,
                "modo": "palabra_por_palabra",
            },
            "zonas_seguras": {
                "top_pct": 14,
                "bottom_pct": 22,
                "right_pct": 12,
                "limite_whatsapp_mb": 32,
            },
            "guion_locucion": " ".join(dialogos).strip(),
            "prompts_flow": prompts_flow,
            "duracion_seg": None,
            "peso_mb": None,
            "motor_voz": "",
            "palabras_subtituladas": 0,
            "bpm": None,
            "directorio_aislado": "",
            "actualizado_en": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
