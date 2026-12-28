from __future__ import annotations

import asyncio
from typing import Any


class AgenteGraficas:
    """Agente 3: Genera la composición visual respetando logo y colores corporativos de cada marca."""

    nombre = "Creador de Gráficas"
    clave = "graficas"

    async def disenar(
        self,
        marca: dict[str, Any],
        guion: dict[str, Any],
        tendencia: dict[str, Any],
        tipo: str,
        nota_ajuste: str = "",
    ) -> dict[str, Any]:
        await asyncio.sleep(0.55)
        colores = marca.get("colores_corporativos", {})
        primario = colores.get("primario") or "#D9B166"
        secundario = colores.get("secundario") or "#0F2B7A"
        acento = colores.get("acento") or colores.get("dorado_brillo") or colores.get("dorado_claro") or "#F3D89B"
        fondo = colores.get("fondo_oscuro") or "#0A0C12"
        texto = colores.get("texto_claro") or "#FFFFFF"

        logo_rel = marca.get("logo_path")
        logo_url = f"/{logo_rel}" if logo_rel else None
        pers_rel = marca.get("personaje_path")
        personaje_url = f"/{pers_rel}" if pers_rel else None
        veh_rel = marca.get("vehiculo_path")
        vehiculo_url = f"/{veh_rel}" if veh_rel else None
        pers_info = marca.get("personaje") or {}

        formato = {"reel": "9:16 (1080×1920 · Portada Reel)", "post": "4:5 (1080×1350 · Post Feed)", "carrusel": "4:5 (1080×1350 · Carrusel 5 slides)", "historia": "9:16 (1080×1920 · Historia)"}.get(tipo, "4:5")
        badge = {"reel": "REEL 9:16", "post": "POST 4:5", "carrusel": "CARRUSEL 4:5", "historia": "HISTORIA 9:16"}.get(tipo, "POST 4:5")

        titular = guion["hook"]
        if len(titular) > 68:
            titular = titular[:65].rstrip() + "..."

        subtitulo = marca.get("identidad", {}).get("eslogan") or tendencia["formato_viral"]
        if nota_ajuste:
            subtitulo = f"Revisión aplicada · {subtitulo}"

        return {
            "formato": formato,
            "badge": badge,
            "ratio": "9:16" if tipo in ("reel", "historia") else "4:5",
            "logo_url": logo_url,
            "personaje_url": personaje_url,
            "vehiculo_url": vehiculo_url,
            "personaje_nombre": pers_info.get("nombre", ""),
            "vestimenta_sugerida": guion.get("vestimenta_sugerida") or pers_info.get("vestimenta_base", ""),
            "escenario_sugerido": guion.get("escenario_sugerido") or f"Escenario adaptable al tema con logo de {marca['nombre']}",
            "vehiculo_oficial": pers_info.get("vehiculo_oficial", ""),
            "monograma": "JC" if marca["id"] == "javier_castellano" else marca["nombre"][:2].upper(),
            "titular_visual": titular,
            "subtitulo_visual": subtitulo,
            "cta_visual": guion["cta"],
            "paleta": {
                "primario": primario,
                "secundario": secundario,
                "acento": acento,
                "fondo": fondo,
                "texto": texto,
            },
            "estilo": marca.get("identidad", {}).get("estilo_visual", "Corporativo"),
            "hora_sugerida": tendencia.get("hora_pico_sugerida", "19:30"),
        }
