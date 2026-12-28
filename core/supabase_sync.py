from __future__ import annotations

import asyncio
import json
import sqlite3
from datetime import datetime
from typing import Any
from urllib.parse import quote, urlparse

import aiohttp

from core.llm import _cargar_env

# Tablas sincronizadas con Supabase (clave primaria, columnas JSONB)
TABLAS_SYNC: dict[str, tuple[str, set[str]]] = {
    "ordenes": ("id", {"plan_json"}),
    "piezas": ("id", {"tendencia_json", "guion_json", "grafica_json", "redes_json", "calidad_json", "programacion_json"}),
    "movimientos_financieros": ("id", set()),
    "auditorias_calidad": ("id", {"hallazgos_json"}),
    "deudas": ("id", set()),
    "aplicaciones": ("id", {"tareas_json", "modulos_json", "bitacora_json"}),
    "clientes_fichas": ("marca_id", {"servicios_json"}),
    "pagos_clientes": ("id", set()),
    "oportunidades_ventas": ("id", set()),
    "estado_sistema": ("clave", set()),
}


class SupabaseSync:
    """Sincronización bidireccional entre SQLite local y Supabase Postgres vía Data API (PostgREST).

    - Usa exclusivamente SUPABASE_SECRET_KEY desde .env en el backend (nunca expuesta al navegador).
    - Si las tablas aún no se crearon en Supabase, mantiene la oficina operativa en local sin errores.
    - Al arrancar en Render (disco efímero), restaura automáticamente los registros desde Supabase.
    """

    def __init__(self) -> None:
        self.url: str = ""
        self.secret_key: str = ""
        self.proyecto: str = ""
        self.tablas_listas: bool = False
        self.ultima_sync: str = ""
        self.ultimo_error: str = ""
        self._sync_lock = asyncio.Lock()
        self.recargar()

    def recargar(self) -> None:
        env = _cargar_env()
        raw_url = env.get("SUPABASE_URL", "").strip().rstrip("/")
        if raw_url.endswith("/rest/v1"):
            raw_url = raw_url[:-8]
        self.url = raw_url
        self.secret_key = env.get("SUPABASE_SECRET_KEY", "").strip()
        host = urlparse(self.url).hostname or ""
        self.proyecto = host.split(".")[0] if host else ""

    @property
    def configurado(self) -> bool:
        return bool(self.url and self.secret_key)

    def _headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        h = {
            "apikey": self.secret_key,
            "Content-Type": "application/json",
        }
        if extra:
            h.update(extra)
        return h

    def estado(self) -> dict[str, Any]:
        return {
            "configurado": self.configurado,
            "proyecto": self.proyecto,
            "tablas_listas": self.tablas_listas,
            "ultima_sync": self.ultima_sync,
            "ultimo_error": self.ultimo_error,
        }

    @staticmethod
    def _a_remoto(tabla: str, fila: dict[str, Any]) -> dict[str, Any]:
        _, json_cols = TABLAS_SYNC.get(tabla, ("id", set()))
        out: dict[str, Any] = {}
        for k, v in fila.items():
            if k in json_cols and isinstance(v, str):
                try:
                    out[k] = json.loads(v)
                except Exception:
                    out[k] = v
            else:
                out[k] = v
        return out

    @staticmethod
    def _a_local(tabla: str, fila: dict[str, Any]) -> dict[str, Any]:
        _, json_cols = TABLAS_SYNC.get(tabla, ("id", set()))
        out: dict[str, Any] = {}
        for k, v in fila.items():
            if k in json_cols and not isinstance(v, str):
                out[k] = json.dumps(v, ensure_ascii=False)
            else:
                out[k] = v
        return out

    async def probar_y_sincronizar(self, memory: Any = None) -> dict[str, Any]:
        self.recargar()
        if not self.configurado:
            self.tablas_listas = False
            self.ultimo_error = "Falta SUPABASE_URL o SUPABASE_SECRET_KEY en .env"
            return {"ok": False, "estado": self.estado(), "mensaje": self.ultimo_error}

        try:
            async with aiohttp.ClientSession() as s:
                async with s.get(
                    f"{self.url}/rest/v1/aplicaciones?select=id&limit=1",
                    headers=self._headers(),
                    timeout=aiohttp.ClientTimeout(total=15),
                ) as r:
                    if r.status == 200:
                        self.tablas_listas = True
                        self.ultimo_error = ""
                        resumen = ""
                        if memory is not None:
                            n_pull, n_push = await self.sincronizar_todo(memory, preferir_remoto=True)
                            resumen = f" Sincronización completa: {n_pull} registro(s) cargados de nube, {n_push} respaldados."
                        self.ultima_sync = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        return {
                            "ok": True,
                            "estado": self.estado(),
                            "mensaje": f"Conectado a Supabase ({self.proyecto}) con tablas listas y RLS activo.{resumen}",
                        }
                    txt = await r.text()
                    self.tablas_listas = False
                    if r.status in (404, 400) and ("PGRST205" in txt or "aplicaciones" in txt):
                        self.ultimo_error = "Falta ejecutar supabase/schema.sql en el SQL Editor de Supabase."
                        return {
                            "ok": False,
                            "estado": self.estado(),
                            "mensaje": (
                                f"Conexión OK con Supabase ({self.proyecto}), pero aún no existen las tablas. "
                                f"Abre supabase/schema.sql y ejecútalo una vez en: "
                                f"https://supabase.com/dashboard/project/{self.proyecto}/sql/new"
                            ),
                        }
                    self.ultimo_error = f"HTTP {r.status}: {txt[:160]}"
                    return {"ok": False, "estado": self.estado(), "mensaje": self.ultimo_error}
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            self.tablas_listas = False
            self.ultimo_error = f"Conexión fallida: {type(exc).__name__}"
            return {"ok": False, "estado": self.estado(), "mensaje": self.ultimo_error}

    async def sincronizar_todo(self, memory: Any, preferir_remoto: bool = False) -> tuple[int, int]:
        """Fusiona nube → local (para reinicios en Render) y local → nube (respaldo)."""
        if not (self.configurado and self.tablas_listas):
            return 0, 0
        total_pull = 0
        total_push = 0
        async with self._sync_lock:
            async with aiohttp.ClientSession() as s:
                for tabla, (pk, _) in TABLAS_SYNC.items():
                    remotas: list[dict[str, Any]] = []
                    ids_remotos: set[str] = set()
                    if preferir_remoto:
                        async with s.get(
                            f"{self.url}/rest/v1/{tabla}?select=*&limit=500",
                            headers=self._headers(),
                            timeout=aiohttp.ClientTimeout(total=20),
                        ) as r:
                            remotas = await r.json(content_type=None) if r.status == 200 else []
                        if not isinstance(remotas, list):
                            remotas = []
                        ids_remotos = {str(x.get(pk)) for x in remotas if pk in x}

                    with sqlite3.connect(memory.db_path) as conn:
                        conn.row_factory = sqlite3.Row
                        cols_local = [row["name"] for row in conn.execute(f"PRAGMA table_info({tabla})").fetchall()]
                        if preferir_remoto and remotas:
                            for fila_rem in remotas:
                                loc = self._a_local(tabla, fila_rem)
                                cols = [c for c in cols_local if c in loc]
                                if not cols:
                                    continue
                                placeholders = ", ".join("?" for _ in cols)
                                conn.execute(
                                    f"INSERT OR REPLACE INTO {tabla} ({', '.join(cols)}) VALUES ({placeholders})",
                                    [loc[c] for c in cols],
                                )
                                total_pull += 1
                            conn.commit()
                        locales = [dict(row) for row in conn.execute(f"SELECT * FROM {tabla}").fetchall()]

                    # Al arrancar (preferir_remoto=True) solo subimos lo que no exista en la nube;
                    # en tiempo real (preferir_remoto=False) hacemos upsert de todas las filas locales.
                    a_subir = (
                        [self._a_remoto(tabla, loc) for loc in locales if str(loc.get(pk)) not in ids_remotos]
                        if preferir_remoto
                        else [self._a_remoto(tabla, loc) for loc in locales]
                    )
                    if a_subir:
                        async with s.post(
                            f"{self.url}/rest/v1/{tabla}?on_conflict={pk}",
                            headers=self._headers({"Prefer": "resolution=merge-duplicates,return=minimal"}),
                            json=a_subir,
                            timeout=aiohttp.ClientTimeout(total=20),
                        ) as r_up:
                            if r_up.status in (200, 201, 204):
                                total_push += len(a_subir)
            self.ultima_sync = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return total_pull, total_push

    def programar_respaldo(self, memory: Any, tabla: str, fila: dict[str, Any] | None = None) -> None:
        """Lanza un respaldo asíncrono no bloqueante a Supabase si las tablas están activas."""
        if not (self.configurado and self.tablas_listas and tabla in TABLAS_SYNC):
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        if fila is not None:
            loop.create_task(self._upsert_remoto(tabla, fila))
        else:
            loop.create_task(self.sincronizar_todo(memory, preferir_remoto=False))

    def programar_eliminacion(self, tabla: str, valor_pk: str) -> None:
        """Elimina una fila en Supabase de forma asíncrona (p. ej. al borrar una app)."""
        if not (self.configurado and self.tablas_listas and tabla in TABLAS_SYNC):
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        loop.create_task(self._eliminar_remoto(tabla, valor_pk))

    async def _eliminar_remoto(self, tabla: str, valor_pk: str) -> None:
        pk, _ = TABLAS_SYNC[tabla]
        try:
            async with aiohttp.ClientSession() as s:
                async with s.delete(
                    f"{self.url}/rest/v1/{tabla}?{pk}=eq.{quote(str(valor_pk), safe='')}",
                    headers=self._headers(),
                    timeout=aiohttp.ClientTimeout(total=15),
                ) as r:
                    if r.status in (200, 204):
                        self.ultima_sync = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            pass

    async def _upsert_remoto(self, tabla: str, fila: dict[str, Any]) -> None:
        pk, _ = TABLAS_SYNC[tabla]
        try:
            async with aiohttp.ClientSession() as s:
                async with s.post(
                    f"{self.url}/rest/v1/{tabla}?on_conflict={pk}",
                    headers=self._headers({"Prefer": "resolution=merge-duplicates,return=minimal"}),
                    json=[self._a_remoto(tabla, fila)],
                    timeout=aiohttp.ClientTimeout(total=15),
                ) as r:
                    if r.status in (200, 201, 204):
                        self.ultima_sync = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            pass
