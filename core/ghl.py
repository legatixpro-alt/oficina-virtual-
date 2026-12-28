from __future__ import annotations

import asyncio
import hmac
from typing import Any

import aiohttp

from core.llm import _cargar_env

MARCAS_GHL = {
    "legatix": "LEGATIX",
    "abba_import": "ABBA_IMPORT",
    "servigrua_las_mercedes": "SERVIGRUA",
    "la_clinica_del_ring": "CLINICA_RING",
    "javier_castellano": "JAVIER",
}


class GoHighLevelConnector:
    """Puente oficial por Webhook hacia GoHighLevel para TODAS las empresas.

    Envía cada pieza autorizada (versión Feed Principal y versión Reel de Prueba / Trial)
    con copies para Instagram y Facebook, guion, personaje, horario (06:00–21:30) y variaciones
    para que el workflow de GoHighLevel amplifique exposición y genere data de prueba.
    """

    def __init__(self) -> None:
        self.webhook_global: str = ""
        self.secreto_entrante: str = ""
        self.webhooks: dict[str, str] = {}
        self.recargar()

    def recargar(self) -> None:
        env = _cargar_env()
        self.webhook_global = env.get("GHL_WEBHOOK_URL", "").strip()
        self.secreto_entrante = env.get("GHL_WEBHOOK_SECRET", "").strip()
        self.webhooks = {
            mid: env.get(f"GHL_WEBHOOK_{suf}", "").strip() or self.webhook_global
            for mid, suf in MARCAS_GHL.items()
        }

    def verificar_secreto(self, recibido: str) -> bool:
        """Comparación en tiempo constante del secreto del webhook entrante (GoHighLevel → oficina)."""
        self.recargar()
        if not self.secreto_entrante or not recibido:
            return False
        return hmac.compare_digest(self.secreto_entrante.encode(), recibido.strip().encode())

    def url_para(self, marca_id: str) -> str:
        return self.webhooks.get(marca_id, "") or self.webhook_global

    @property
    def configurado(self) -> bool:
        return any(bool(u) for u in self.webhooks.values())

    def estado(self) -> dict[str, Any]:
        activas = [mid for mid, u in self.webhooks.items() if u]
        return {
            "configurado": bool(activas),
            "marcas_activas": len(activas),
            "marcas": {mid: bool(u) for mid, u in self.webhooks.items()},
            "entrante_listo": bool(self.secreto_entrante),
            "ruta_entrante": "/api/ghl/webhook",
        }

    async def probar(self) -> dict[str, Any]:
        self.recargar()
        est = self.estado()
        if not est["configurado"]:
            return {
                "ok": False,
                "estado": est,
                "mensaje": (
                    "GoHighLevel está listo en el código para tus 5 marcas, pero falta pegar la URL del Webhook "
                    "de tu workflow en .env (GHL_WEBHOOK_URL para todas o GHL_WEBHOOK_LEGATIX / _ABBA_IMPORT / _SERVIGRUA / _CLINICA_RING / _JAVIER)."
                ),
            }
        activas = [mid for mid, ok in est["marcas"].items() if ok]
        return {
            "ok": True,
            "estado": est,
            "mensaje": f"Webhook de GoHighLevel configurado para {len(activas)} marca(s): {', '.join(activas)}. Se dispara al autorizar cada pieza.",
        }

    async def enviar_pieza(self, pieza: dict[str, Any], programado_para: str = "") -> dict[str, Any]:
        self.recargar()
        url = self.url_para(pieza["marca_id"])
        if not url:
            return {"estado": "no_configurado", "mensaje": "Falta webhook de GoHighLevel en .env para esta marca."}

        graf = pieza.get("grafica") or {}
        guion = pieza.get("guion") or {}
        destino = graf.get("destino_reel", "feed")
        payload = {
            "origen": "LEGATIX_OFICINA_MULTIAGENTE",
            "pieza_id": pieza["id"],
            "marca_id": pieza["marca_id"],
            "marca_nombre": pieza["marca_nombre"],
            "tipo": pieza["tipo"],
            "destino_reel": destino,
            "es_reel_prueba": destino == "prueba",
            "redes_objetivo": ["instagram", "facebook"],
            "programado_para": programado_para or pieza.get("programado_para", ""),
            "titulo": pieza["titulo"],
            "hook": guion.get("hook", ""),
            "cta": guion.get("cta", ""),
            "copies": guion.get("copies", {}),
            "variacion_prueba": guion.get("variacion_prueba"),
            "escenas": guion.get("escenas", []),
            "personaje": graf.get("personaje_nombre", ""),
            "vestimenta_sugerida": graf.get("vestimenta_sugerida", ""),
            "escenario_sugerido": graf.get("escenario_sugerido", ""),
            "media_url": graf.get("media_url") or "",
        }
        try:
            async with aiohttp.ClientSession() as s:
                async with s.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=20)) as r:
                    if 200 <= r.status < 300:
                        return {
                            "estado": "enviado_ghl",
                            "mensaje": f"Enviado a GoHighLevel ({'Reel de prueba' if destino == 'prueba' else 'Feed normal'}) para IG y FB.",
                        }
                    txt = await r.text()
                    return {"estado": "error", "mensaje": f"GoHighLevel HTTP {r.status}: {txt[:120]}"}
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            return {"estado": "error", "mensaje": f"Error conectando con GoHighLevel: {type(exc).__name__}"}
