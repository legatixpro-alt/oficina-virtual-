from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any


class AgentePublicador:
    """Agente 4: se encarga netamente de publicar, SOLO tras la autorización expresa de Javier."""

    nombre = "Publicador"
    clave = "publicador"

    async def publicar(
        self,
        pieza: dict[str, Any],
        meta: Any = None,
        programado_para: datetime | None = None,
        solo_redes: list[str] | None = None,
        ghl: Any = None,
        multired: Any = None,
    ) -> dict[str, Any]:
        if pieza.get("estado") not in ("autorizado", "programado"):
            raise PermissionError("Bloqueo de seguridad activo: se requiere autorización explícita antes de publicar.")

        sello = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        copies = pieza.get("guion", {}).get("copies", {})
        grafica = pieza.get("grafica") or {}
        media_url = grafica.get("media_url")
        es_prueba = grafica.get("destino_reel") == "prueba"
        marca_id = pieza["marca_id"]
        resultados: dict[str, dict[str, Any]] = {}
        redes = solo_redes or pieza.get("redes", ["instagram", "tiktok", "facebook"])

        for red in redes:
            if red == "tiktok":
                if multired is not None:
                    resultados[red] = await multired.publicar(
                        red,
                        pieza,
                        copies.get(red, ""),
                        media_url,
                        programado_para=programado_para,
                    )
                else:
                    resultados[red] = {
                        "estado": "no_conectado",
                        "mensaje": "TikTok pendiente de conectar (configura MULTIRRED_API_URL o TIKTOK_ACCESS_TOKEN).",
                    }
            elif meta is not None and meta.configurado_para(marca_id, red):
                resultados[red] = await meta.publicar(
                    red,
                    marca_id,
                    copies.get(red, ""),
                    media_url,
                    pieza["tipo"],
                    programado_para=programado_para,
                    es_prueba=es_prueba,
                )
            elif meta is not None and meta.configurado and red in ("facebook", "instagram"):
                resultados[red] = {"estado": "sin_cuenta", "mensaje": f"Esta marca no tiene configurado su ID de {red} en .env."}
            else:
                await asyncio.sleep(0.3)
                resultados[red] = {"estado": "simulado", "mensaje": "Simulación: Meta todavía no está conectado (falta el token)."}

        if ghl is not None and ghl.url_para(marca_id) and solo_redes is None:
            prog_txt = programado_para.strftime("%Y-%m-%d %H:%M") if programado_para else pieza.get("programado_para", "")
            resultados["gohighlevel"] = await ghl.enviar_pieza(pieza, programado_para=prog_txt)

        alguno_ok = any(
            r["estado"] in ("publicado", "programado_meta", "programado_cola", "enviado_ghl", "simulado")
            for r in resultados.values()
        )
        return {"publicado_en": sello, "resultados": resultados, "alguno_ok": alguno_ok}
