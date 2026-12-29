from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any

import aiohttp

from core.llm import _cargar_env

MARCAS_MULTIRED = {
    "legatix": "LEGATIX",
    "abba_import": "ABBA_IMPORT",
    "servigrua_las_mercedes": "SERVIGRUA",
    "la_clinica_del_ring": "CLINICA_RING",
    "javier_castellano": "JAVIER",
}

TIKTOK_API_BASE = "https://open.tiktokapis.com/v2"


class MultiredPublisher:
    """Conector multired para TikTok (y YouTube Shorts / distribución externa).

    Soporta dos modos controlados exclusivamente por variables de entorno (.env / Render):
      1) Proveedor Multired / Webhook (Postrippl, Socialync o puente propio):
         - MULTIRRED_PROVIDER=postrippl | socialync | webhook
         - MULTIRRED_API_URL=https://...
         - MULTIRRED_API_KEY=<token Bearer opcional>
         - MULTIRRED_ACCOUNT_<MARCA>=<id de cuenta/perfil por marca>
      2) TikTok Content Posting API v2 directa (OAuth2 user token):
         - MULTIRRED_PROVIDER=tiktok_api  (o definir TIKTOK_ACCESS_TOKEN / TIKTOK_ACCESS_TOKEN_<MARCA>)
         - TIKTOK_ACCESS_TOKEN=<token global> y/o TIKTOK_ACCESS_TOKEN_<MARCA>
         - TIKTOK_MODE=inbox | direct   (por defecto 'inbox': envía a bandeja de borradores de TikTok)
         - TIKTOK_PRIVACY=PUBLIC_TO_EVERYONE | MUTUAL_FOLLOW_FRIENDS | SELF_ONLY

    Seguridad: nunca publica sin autorización previa de Javier (verificada en AgentePublicador).
    """

    def __init__(self) -> None:
        self.proveedor: str = ""
        self.api_url: str = ""
        self.api_key: str = ""
        self.cuentas: dict[str, str] = {}
        self.tiktok_token_global: str = ""
        self.tiktok_tokens: dict[str, str] = {}
        self.tiktok_mode: str = "inbox"
        self.tiktok_privacy: str = "PUBLIC_TO_EVERYONE"
        self.recargar()

    def recargar(self) -> None:
        env = _cargar_env()
        self.api_url = env.get("MULTIRRED_API_URL", "").strip()
        self.api_key = env.get("MULTIRRED_API_KEY", "").strip()
        self.cuentas = {
            mid: env.get(f"MULTIRRED_ACCOUNT_{suf}", "").strip()
            for mid, suf in MARCAS_MULTIRED.items()
        }
        self.tiktok_token_global = env.get("TIKTOK_ACCESS_TOKEN", "").strip()
        self.tiktok_tokens = {
            mid: env.get(f"TIKTOK_ACCESS_TOKEN_{suf}", "").strip() or self.tiktok_token_global
            for mid, suf in MARCAS_MULTIRED.items()
        }
        modo = env.get("TIKTOK_MODE", "inbox").strip().lower()
        self.tiktok_mode = modo if modo in ("inbox", "direct") else "inbox"
        priv = env.get("TIKTOK_PRIVACY", "PUBLIC_TO_EVERYONE").strip().upper()
        self.tiktok_privacy = (
            priv if priv in ("PUBLIC_TO_EVERYONE", "MUTUAL_FOLLOW_FRIENDS", "FOLLOWER_OF_CREATOR", "SELF_ONLY") else "PUBLIC_TO_EVERYONE"
        )

        prov_env = env.get("MULTIRRED_PROVIDER", "").strip().lower()
        if prov_env:
            self.proveedor = prov_env
        elif self.api_url:
            self.proveedor = "postrippl"
        elif any(self.tiktok_tokens.values()):
            self.proveedor = "tiktok_api"
        else:
            self.proveedor = "postrippl"

    @property
    def usa_tiktok_directo(self) -> bool:
        return bool(any(self.tiktok_tokens.values())) and (self.proveedor == "tiktok_api" or not self.api_url)

    @property
    def configurado(self) -> bool:
        return bool(self.api_url) or any(self.tiktok_tokens.values())

    def token_tiktok_para(self, marca_id: str) -> str:
        return self.tiktok_tokens.get(marca_id, "") or self.tiktok_token_global

    def estado(self) -> dict[str, Any]:
        self.recargar()
        marcas_ok = {
            mid: bool(self.token_tiktok_para(mid)) if self.usa_tiktok_directo else bool(self.api_url and (self.cuentas.get(mid) or True))
            for mid in MARCAS_MULTIRED
        }
        return {
            "configurado": self.configurado,
            "proveedor": self.proveedor if self.configurado else "",
            "modo": f"tiktok_api ({self.tiktok_mode})" if self.usa_tiktok_directo else (self.proveedor if self.api_url else "sin_configurar"),
            "marcas_con_cuenta": sum(1 for v in self.cuentas.values() if v)
            if not self.usa_tiktok_directo
            else sum(1 for v in self.tiktok_tokens.values() if v),
            "marcas": marcas_ok,
            "redes_soportadas": ["tiktok", "youtube_shorts", "instagram", "facebook"],
        }

    async def probar(self) -> dict[str, Any]:
        """Valida la configuración del conector multired / TikTok sin publicar ningún contenido."""
        self.recargar()
        est = self.estado()
        if not self.configurado:
            return {
                "ok": False,
                "estado": est,
                "mensaje": (
                    "Conector multired TikTok listo en el código, pero faltan credenciales en .env / Render: "
                    "configura MULTIRRED_API_URL + MULTIRRED_API_KEY (Postrippl / Socialync) o "
                    "TIKTOK_ACCESS_TOKEN (TikTok Content Posting API v2)."
                ),
            }

        if self.usa_tiktok_directo:
            pruebas: dict[str, str] = {}
            alguna_ok = False
            async with aiohttp.ClientSession() as s:
                for mid in MARCAS_MULTIRED:
                    tok = self.token_tiktok_para(mid)
                    if not tok:
                        pruebas[mid] = "Sin TIKTOK_ACCESS_TOKEN asignado"
                        continue
                    try:
                        async with s.get(
                            f"{TIKTOK_API_BASE}/user/info/?fields=open_id,display_name,username",
                            headers={"Authorization": f"Bearer {tok}"},
                            timeout=aiohttp.ClientTimeout(total=15),
                        ) as r:
                            datos = await r.json(content_type=None)
                            err_code = ((datos or {}).get("error") or {}).get("code", "")
                            if r.status == 200 and (not err_code or err_code == "ok"):
                                user = ((datos or {}).get("data") or {}).get("user") or {}
                                handle = user.get("username") or user.get("display_name") or user.get("open_id", "OK")
                                pruebas[mid] = f"OK · @{handle} (modo {self.tiktok_mode})"
                                alguna_ok = True
                            else:
                                msg_err = ((datos or {}).get("error") or {}).get("message") or f"HTTP {r.status}"
                                pruebas[mid] = f"Error TikTok: {str(msg_err)[:140]}"
                    except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                        pruebas[mid] = f"Error de conexión: {type(exc).__name__}"
            return {
                "ok": alguna_ok,
                "estado": est,
                "pruebas": pruebas,
                "mensaje": (
                    f"TikTok API v2 verificado ({sum(1 for v in pruebas.values() if v.startswith('OK'))} marca(s) OK)."
                    if alguna_ok
                    else "No se pudo validar ningún token de TikTok API v2. Revisa TIKTOK_ACCESS_TOKEN y los permisos video.upload / video.publish."
                ),
            }

        # Proveedor multired externo (Postrippl / Socialync / Webhook)
        return {
            "ok": True,
            "estado": est,
            "mensaje": (
                f"Conector multired ({self.proveedor}) configurado hacia endpoint HTTPS"
                f"{' con Bearer token' if self.api_key else ''}. Se dispara al autorizar cada pieza."
            ),
        }

    async def _publicar_tiktok_api(
        self,
        marca_id: str,
        texto: str,
        media_url: str,
        programado_para: datetime | None,
    ) -> dict[str, Any]:
        tok = self.token_tiktok_para(marca_id)
        if not tok:
            return {"estado": "sin_cuenta", "mensaje": f"Falta TIKTOK_ACCESS_TOKEN para {marca_id} en .env."}

        if programado_para is not None and (programado_para - datetime.now()).total_seconds() > 30:
            return {
                "estado": "programado_cola",
                "mensaje": (
                    f"En cola local para publicar en TikTok el {programado_para.strftime('%Y-%m-%d %H:%M')} "
                    "(TikTok Content Posting API no admite programación futura nativa; el programador local lo enviará a la hora pactada)."
                ),
            }

        if not media_url.startswith("https://"):
            return {
                "estado": "requiere_media",
                "mensaje": "TikTok API v2 (PULL_FROM_URL) requiere un MP4 9:16 con URL pública HTTPS (p. ej. Supabase Storage).",
            }

        endpoint = (
            f"{TIKTOK_API_BASE}/post/publish/video/init/"
            if self.tiktok_mode == "direct"
            else f"{TIKTOK_API_BASE}/post/publish/inbox/video/init/"
        )
        payload: dict[str, Any] = {
            "source_info": {
                "source": "PULL_FROM_URL",
                "video_url": media_url,
            }
        }
        if self.tiktok_mode == "direct":
            payload["post_info"] = {
                "title": (texto or "Video oficial")[:2200],
                "privacy_level": self.tiktok_privacy,
                "disable_duet": False,
                "disable_comment": False,
                "disable_stitch": False,
            }

        try:
            async with aiohttp.ClientSession() as s:
                async with s.post(
                    endpoint,
                    json=payload,
                    headers={
                        "Authorization": f"Bearer {tok}",
                        "Content-Type": "application/json; charset=UTF-8",
                    },
                    timeout=aiohttp.ClientTimeout(total=45),
                ) as r:
                    datos = await r.json(content_type=None)
                    err = (datos or {}).get("error") or {}
                    err_code = str(err.get("code") or "")
                    if r.status == 200 and (not err_code or err_code == "ok"):
                        pub_id = ((datos or {}).get("data") or {}).get("publish_id", "")
                        etiqueta = "Publicado en TikTok" if self.tiktok_mode == "direct" else "Enviado a borradores (Inbox) de TikTok"
                        return {
                            "estado": "publicado",
                            "tiktok_publish_id": str(pub_id),
                            "mensaje": f"{etiqueta} vía TikTok API v2 (publish_id {pub_id}).",
                        }
                    msg_err = err.get("message") or f"HTTP {r.status}"
                    return {"estado": "error", "mensaje": f"TikTok API v2 ({err_code or r.status}): {str(msg_err)[:180]}"}
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            return {"estado": "error", "mensaje": f"Error de conexión con TikTok API v2: {type(exc).__name__}"}

    async def publicar(
        self,
        red: str,
        pieza: dict[str, Any],
        texto: str,
        media_url: str | None,
        programado_para: datetime | None = None,
    ) -> dict[str, Any]:
        self.recargar()
        marca_id = pieza["marca_id"]

        if not self.configurado:
            return {
                "estado": "no_conectado",
                "mensaje": (
                    f"{red.capitalize()} pendiente de configurar: define MULTIRRED_API_URL "
                    "(Postrippl / Socialync) o TIKTOK_ACCESS_TOKEN en .env / Render."
                ),
            }

        if not media_url and red == "tiktok":
            return {
                "estado": "requiere_media",
                "mensaje": "TikTok exige un video MP4 9:16 con media_url pública (renderízalo con el Worker Local aislado o adjunta el enlace).",
            }

        if red == "tiktok" and self.usa_tiktok_directo:
            return await self._publicar_tiktok_api(marca_id, texto, str(media_url or ""), programado_para)

        # Proveedor multired externo (Postrippl / Socialync / Webhook)
        payload: dict[str, Any] = {
            "origen": "LEGATIX_OFICINA_MULTIAGENTE",
            "proveedor": self.proveedor,
            "plataforma": red,
            "pieza_id": pieza["id"],
            "marca_id": marca_id,
            "marca_nombre": pieza.get("marca_nombre", ""),
            "cuenta_id": self.cuentas.get(marca_id, ""),
            "tipo": pieza.get("tipo", "reel"),
            "titulo": pieza.get("titulo", ""),
            "texto": texto,
            "media_url": media_url or "",
            "programado_para": programado_para.isoformat() if programado_para else "",
        }
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        try:
            async with aiohttp.ClientSession() as s:
                async with s.post(
                    self.api_url,
                    json=payload,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as r:
                    if 200 <= r.status < 300:
                        est = "programado_meta" if programado_para else "publicado"
                        accion = (
                            f"Programado en {red.capitalize()} vía {self.proveedor} para {programado_para.strftime('%Y-%m-%d %H:%M')}"
                            if programado_para
                            else f"Enviado a {red.capitalize()} vía {self.proveedor}"
                        )
                        return {"estado": est, "mensaje": f"{accion} (HTTP {r.status})."}
                    txt = (await r.text())[:180]
                    return {"estado": "error", "mensaje": f"{self.proveedor} respondió HTTP {r.status}: {txt}"}
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            return {"estado": "error", "mensaje": f"No se pudo conectar con {self.proveedor}: {type(exc).__name__}"}
