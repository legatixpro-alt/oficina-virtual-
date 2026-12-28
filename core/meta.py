from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any

import aiohttp

from core.llm import _cargar_env

# Marcas conectadas a Meta (variables del archivo .env): id de marca -> sufijo de la variable
MARCAS_META = {
    "legatix": "LEGATIX",
    "abba_import": "ABBA_IMPORT",
    "servigrua_las_mercedes": "SERVIGRUA",
}


class MetaPublisher:
    """Publicación oficial en Facebook (Páginas) e Instagram (cuentas profesionales) con la Graph API de Meta.

    - El token y los IDs viven solo en .env (nunca en el código ni en el chat).
    - Facebook: publica en Páginas. Los perfiles personales y los grupos NO admiten publicación por API.
    - Instagram: exige imagen o video con URL pública (no admite texto solo).
    """

    def __init__(self) -> None:
        self._tokens_pagina: dict[str, str] = {}
        self.recargar()

    def recargar(self) -> None:
        env = _cargar_env()
        nuevo_token = env.get("META_ACCESS_TOKEN", "")
        if nuevo_token != getattr(self, "token", ""):
            self._tokens_pagina.clear()
        self.version = env.get("META_GRAPH_VERSION", "v21.0")
        self.token = nuevo_token
        self.cuentas: dict[str, dict[str, str]] = {
            mid: {
                "page_id": env.get(f"META_PAGE_ID_{suf}", ""),
                "ig_id": env.get(f"META_IG_ID_{suf}", ""),
            }
            for mid, suf in MARCAS_META.items()
        }

    @property
    def configurado(self) -> bool:
        return bool(self.token)

    def configurado_para(self, marca_id: str, red: str) -> bool:
        c = self.cuentas.get(marca_id, {})
        return bool(self.token and c.get("page_id" if red == "facebook" else "ig_id"))

    def estado(self) -> dict[str, Any]:
        return {
            "token": bool(self.token),
            "marcas": {
                mid: {"facebook": bool(c["page_id"]), "instagram": bool(c["ig_id"])} for mid, c in self.cuentas.items()
            },
        }

    async def _llamar(self, metodo: str, ruta: str, **params: Any) -> tuple[int, dict[str, Any]]:
        url = f"https://graph.facebook.com/{self.version}/{ruta}"
        try:
            async with aiohttp.ClientSession() as s:
                async with s.request(
                    metodo, url, data=params if metodo == "POST" else None, params=params if metodo == "GET" else None,
                    timeout=aiohttp.ClientTimeout(total=120),
                ) as r:
                    return r.status, await r.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            return 0, {"error": {"message": f"Conexión: {type(exc).__name__}"}}

    @staticmethod
    def _err(datos: dict[str, Any]) -> str:
        return str((datos.get("error") or {}).get("message", "Error desconocido"))[:200]

    async def _token_pagina(self, page_id: str) -> str | None:
        if page_id in self._tokens_pagina:
            return self._tokens_pagina[page_id]
        st, d = await self._llamar("GET", page_id, fields="access_token,name", access_token=self.token)
        if st == 200 and d.get("access_token"):
            self._tokens_pagina[page_id] = d["access_token"]
            return d["access_token"]
        return None

    async def probar(self) -> dict[str, Any]:
        """Verifica el token y cada Página/cuenta de Instagram configurada (sin publicar nada)."""
        self.recargar()
        salida: dict[str, Any] = {}
        for mid, c in self.cuentas.items():
            fila: dict[str, str] = {}
            if not self.token:
                fila["facebook"] = fila["instagram"] = "Falta META_ACCESS_TOKEN en .env"
            else:
                if c["page_id"]:
                    st, d = await self._llamar("GET", c["page_id"], fields="name,access_token", access_token=self.token)
                    if st == 200 and d.get("access_token"):
                        fila["facebook"] = f"OK · {d.get('name')}"
                    elif st == 200:
                        fila["facebook"] = f"Lectura OK ({d.get('name')}), falta permiso de publicación"
                    else:
                        fila["facebook"] = f"Error: {self._err(d)}"
                else:
                    fila["facebook"] = "Falta el ID de la Página"
                if c["ig_id"]:
                    st, d = await self._llamar("GET", c["ig_id"], fields="username", access_token=self.token)
                    if st == 200:
                        st_pub, _ = await self._llamar(
                            "GET", f"{c['ig_id']}/content_publishing_limit", fields="quota_usage", access_token=self.token
                        )
                        if st_pub == 200:
                            fila["instagram"] = f"OK · @{d.get('username')}"
                        else:
                            fila["instagram"] = (
                                f"Solo lectura (@{d.get('username')}): asigna esta cuenta de Instagram al usuario del sistema "
                                "y confirma que sea cuenta Empresa"
                            )
                    else:
                        fila["instagram"] = f"Error: {self._err(d)}"
                else:
                    fila["instagram"] = "Falta el ID de Instagram"
            salida[mid] = fila
        return salida

    async def publicar(
        self,
        red: str,
        marca_id: str,
        texto: str,
        media_url: str | None,
        tipo: str,
        programado_para: datetime | None = None,
        es_prueba: bool = False,
    ) -> dict[str, Any]:
        if red == "facebook":
            return await self._publicar_facebook(
                self.cuentas[marca_id]["page_id"], texto, media_url, tipo, programado_para=programado_para
            )
        return await self._publicar_instagram(
            self.cuentas[marca_id]["ig_id"], texto, media_url, tipo, programado_para=programado_para, es_prueba=es_prueba
        )

    async def _publicar_facebook(
        self,
        page_id: str,
        texto: str,
        media_url: str | None,
        tipo: str,
        programado_para: datetime | None = None,
    ) -> dict[str, Any]:
        tok = await self._token_pagina(page_id)
        if not tok:
            return {"estado": "error", "mensaje": "No se obtuvo permiso sobre la Página (revisa token y asignación de activos)."}
        if media_url and tipo in ("reel", "historia"):
            ruta, extra = f"{page_id}/videos", {"file_url": media_url, "description": texto}
        elif media_url:
            ruta, extra = f"{page_id}/photos", {"url": media_url, "caption": texto}
        else:
            ruta, extra = f"{page_id}/feed", {"message": texto}

        if programado_para is not None:
            ahora = datetime.now()
            delta_seg = (programado_para - ahora).total_seconds()
            # Meta exige entre 10 minutos y 30 días en el futuro para scheduled_publish_time
            if 620 <= delta_seg <= 30 * 86400 - 300:
                extra["published"] = "false"
                extra["scheduled_publish_time"] = int(programado_para.timestamp())
                st, d = await self._llamar("POST", ruta, access_token=tok, **extra)
                if st == 200:
                    pid = d.get("id") or d.get("post_id")
                    return {
                        "estado": "programado_meta",
                        "meta_id": str(pid or ""),
                        "mensaje": f"Programado en el Planificador de Meta Business (Facebook) para {programado_para.strftime('%Y-%m-%d %H:%M')} (id {pid})",
                    }
                return {"estado": "error", "mensaje": self._err(d)}
            if delta_seg > 0:
                return {
                    "estado": "programado_cola",
                    "mensaje": f"En cola local para publicar en Facebook el {programado_para.strftime('%Y-%m-%d %H:%M')} (faltan menos de 10 min o excede 30 días para Meta).",
                }

        st, d = await self._llamar("POST", ruta, access_token=tok, **extra)
        if st == 200:
            return {"estado": "publicado", "mensaje": f"Publicado en Facebook (id {d.get('id') or d.get('post_id')})"}
        return {"estado": "error", "mensaje": self._err(d)}

    async def _publicar_instagram(
        self,
        ig_id: str,
        texto: str,
        media_url: str | None,
        tipo: str,
        programado_para: datetime | None = None,
        es_prueba: bool = False,
    ) -> dict[str, Any]:
        etiqueta_ig = "Instagram (Reel de prueba / Trial)" if (es_prueba and tipo == "reel") else "Instagram"
        if programado_para is not None and (programado_para - datetime.now()).total_seconds() > 30:
            nota = "" if (media_url and tipo != "carrusel") else " · pendiente imagen/video URL pública"
            return {
                "estado": "programado_cola",
                "mensaje": f"En cola automática de {etiqueta_ig} para {programado_para.strftime('%Y-%m-%d %H:%M')}{nota} (la API de Instagram no tiene calendario nativo).",
            }
        if not media_url or tipo == "carrusel":
            return {"estado": "requiere_media", "mensaje": f"{etiqueta_ig} exige imagen o video con URL pública; el módulo de edición aún no los genera."}
        params: dict[str, Any] = {"caption": texto, "access_token": self.token}
        if tipo == "reel":
            params.update(media_type="REELS", video_url=media_url)
            if es_prueba:
                params["trial_params"] = '{"graduation_strategy":"MANUAL"}'
        elif tipo == "historia":
            params.update(media_type="STORIES", image_url=media_url)
        else:
            params.update(image_url=media_url)
        st, d = await self._llamar("POST", f"{ig_id}/media", **params)
        if st != 200 or not d.get("id"):
            return {"estado": "error", "mensaje": self._err(d)}
        creation_id = d["id"]
        for _ in range(30):  # los videos tardan en procesarse
            st, e = await self._llamar("GET", creation_id, fields="status_code", access_token=self.token)
            if e.get("status_code") == "FINISHED":
                break
            if e.get("status_code") == "ERROR":
                return {"estado": "error", "mensaje": "Instagram no pudo procesar el archivo."}
            await asyncio.sleep(4)
        st, d = await self._llamar("POST", f"{ig_id}/media_publish", creation_id=creation_id, access_token=self.token)
        if st == 200:
            return {"estado": "publicado", "mensaje": f"Publicado en Instagram (id {d.get('id')})"}
        return {"estado": "error", "mensaje": self._err(d)}
