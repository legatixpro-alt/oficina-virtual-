from __future__ import annotations

import asyncio
import base64
import hmac
import json
import os
import time
from typing import Any

from aiohttp import WSMsgType, web

from core.director import AgenteDirector
from core.llm import _cargar_env
from core.memory import BASE_DIR, OfficeMemory

UI_DIR = BASE_DIR / "ui"
ASSETS_DIR = BASE_DIR / "assets"
RENDER_EXPORTS_DIR = BASE_DIR / "data" / "render_queue" / "exports"
RENDER_EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Rutas con su propia defensa (secreto propio, campo trampa y límite por IP): no piden la clave de acceso
RUTAS_SIN_CLAVE = {"/healthz", "/api/ghl/webhook", "/api/leads/web"}
RUTAS_WORKER_EXACTAS = {"/api/produccion/cola", "/api/produccion/heartbeat", "/api/marketing/herramientas"}


def _es_ruta_worker(path: str) -> bool:
    if path in RUTAS_WORKER_EXACTAS:
        return True
    return path.startswith("/api/piezas/") and path.endswith("/produccion")


@web.middleware
async def auth_basica(request: web.Request, handler: Any) -> web.StreamResponse:
    """Clave de acceso opcional: si existe APP_PASSWORD (p. ej. en Render) toda la oficina la exige.

    El Worker Local de Video solo puede autenticarse con X-Worker-Token sobre las rutas de producción.
    """
    env = _cargar_env()
    clave = env.get("APP_PASSWORD", "")
    if not clave or request.path in RUTAS_SIN_CLAVE or request.path.startswith("/media/"):
        return await handler(request)
    if _es_ruta_worker(request.path):
        worker_tok = env.get("WORKER_VIDEO_TOKEN", "").strip()
        recibido_tok = request.headers.get("X-Worker-Token", "").strip()
        if worker_tok and recibido_tok and hmac.compare_digest(recibido_tok.encode(), worker_tok.encode()):
            return await handler(request)
    usuario = env.get("APP_USER", "javier")
    cab = request.headers.get("Authorization", "")
    if cab.startswith("Basic "):
        try:
            u, _, p = base64.b64decode(cab[6:]).decode("utf-8").partition(":")
            if hmac.compare_digest(u.encode(), usuario.encode()) & hmac.compare_digest(p.encode(), clave.encode()):
                return await handler(request)
        except Exception:
            pass
    return web.Response(status=401, text="Acceso restringido", headers={"WWW-Authenticate": 'Basic realm="Oficina LEGATIX", charset="UTF-8"'})


class OficinaApp:
    def __init__(self) -> None:
        self.memory = OfficeMemory()
        self.clientes_ws: set[web.WebSocketResponse] = set()
        self.director = AgenteDirector(self.memory, self.broadcast)
        self._leads_hits: dict[str, list[float]] = {}

    async def broadcast(self, payload: dict[str, Any]) -> None:
        if not self.clientes_ws:
            return
        mensaje = json.dumps(payload, ensure_ascii=False)
        cerrados: list[web.WebSocketResponse] = []
        for ws in list(self.clientes_ws):
            try:
                await ws.send_str(mensaje)
            except Exception:
                cerrados.append(ws)
        for ws in cerrados:
            self.clientes_ws.discard(ws)

    async def handle_index(self, request: web.Request) -> web.StreamResponse:
        return web.FileResponse(UI_DIR / "index.html")

    async def handle_ws(self, request: web.Request) -> web.WebSocketResponse:
        ws = web.WebSocketResponse(heartbeat=25)
        await ws.prepare(request)
        self.clientes_ws.add(ws)

        await ws.send_str(
            json.dumps(
                {
                    "tipo": "estado_inicial",
                    **self.director.obtener_estado_completo(),
                },
                ensure_ascii=False,
            )
        )

        try:
            async for msg in ws:
                if msg.type == WSMsgType.TEXT and msg.data == "ping":
                    await ws.send_str(json.dumps({"tipo": "pong"}))
        finally:
            self.clientes_ws.discard(ws)
        return ws

    async def handle_estado(self, request: web.Request) -> web.Response:
        return web.json_response(self.director.obtener_estado_completo())

    # --- GERENCIA: ÓRDENES ---
    async def handle_crear_orden(self, request: web.Request) -> web.Response:
        data = await request.json()
        marca_id = str(data.get("marca_id") or "todas")
        instruccion = str(data.get("instruccion") or "Rutina diaria interdepartamental").strip()
        modo = str(data.get("modo") or "rutina_marca")
        fecha_objetivo = str(data.get("fecha_objetivo") or "").strip() or None
        orden_id = await self.director.despachar_orden(marca_id, instruccion, modo, fecha_objetivo=fecha_objetivo)
        return web.json_response({"ok": True, "orden_id": orden_id})

    # --- MARKETING: AUTORIZACIÓN / PROGRAMACIÓN / AJUSTES / DESCARTE ---
    async def handle_autorizar(self, request: web.Request) -> web.Response:
        pieza_id = request.match_info["pieza_id"]
        data: dict[str, Any] = {}
        try:
            if request.can_read_body:
                raw = await request.text()
                if raw.strip():
                    data = json.loads(raw)
        except Exception:
            data = {}
        inmediato = bool(data.get("inmediato", False))
        programado_para = data.get("programado_para")
        pieza, msg = await self.director.autorizar_y_publicar(
            pieza_id, inmediato=inmediato, programado_para=programado_para
        )
        if not pieza:
            status = 404 if "no encontrada" in msg.lower() else 400
            return web.json_response({"ok": False, "error": msg}, status=status)
        return web.json_response({"ok": True, "pieza": pieza, "mensaje": msg})

    async def handle_reprogramar(self, request: web.Request) -> web.Response:
        pieza_id = request.match_info["pieza_id"]
        data = await request.json()
        pieza, msg = await self.director.reprogramar_pieza(pieza_id, str(data.get("programado_para") or ""))
        if not pieza:
            status = 404 if "no encontrada" in msg.lower() else 400
            return web.json_response({"ok": False, "error": msg}, status=status)
        return web.json_response({"ok": True, "pieza": pieza, "mensaje": msg})

    async def handle_config_programacion(self, request: web.Request) -> web.Response:
        data = await request.json()
        ok, msg = await self.director.actualizar_config_programacion(data)
        if not ok:
            return web.json_response({"ok": False, "error": msg}, status=400)
        return web.json_response({"ok": True, "programacion": self.director.estado_programacion(), "mensaje": msg})

    async def handle_ajustes(self, request: web.Request) -> web.Response:
        pieza_id = request.match_info["pieza_id"]
        data = await request.json()
        nota = str(data.get("nota") or "Ajustar tono y contraste visual").strip()
        pieza = await self.director.solicitar_ajustes(pieza_id, nota)
        if not pieza:
            return web.json_response({"ok": False, "error": "Pieza no encontrada"}, status=404)
        return web.json_response({"ok": True, "pieza": pieza})

    async def handle_descartar(self, request: web.Request) -> web.Response:
        pieza_id = request.match_info["pieza_id"]
        pieza = await self.director.descartar_pieza(pieza_id)
        if not pieza:
            return web.json_response({"ok": False, "error": "Pieza no encontrada"}, status=404)
        return web.json_response({"ok": True, "pieza": pieza})

    # --- MARKETING: PLAN VIRAL 9:16, MULTIRED TIKTOK Y CONECTOR DE RENDERIZADO LOCAL ---
    async def handle_marketing_herramientas(self, request: web.Request) -> web.Response:
        return web.json_response({"ok": True, "herramientas": self.director.estado_herramientas_marketing()})

    async def handle_multired_probar(self, request: web.Request) -> web.Response:
        res = await self.director.multired.probar()
        await self.director._emitir_sincronizacion()
        return web.json_response(res)

    async def handle_produccion_cola(self, request: web.Request) -> web.Response:
        solo = request.query.get("solo_solicitados", "0") in ("1", "true", "si")
        tipo = request.query.get("tipo", "reel")
        limite = min(50, max(1, int(request.query.get("limite", "20") or 20)))
        cola = self.director.listar_cola_produccion(solo_solicitados=solo, tipo=tipo, limite=limite)
        return web.json_response({"ok": True, "total": len(cola), "cola": cola})

    async def handle_produccion_heartbeat(self, request: web.Request) -> web.Response:
        try:
            data = await request.json()
        except Exception:
            data = {}
        est = await self.director.registrar_heartbeat_worker(data if isinstance(data, dict) else {})
        return web.json_response({"ok": True, "herramientas": est})

    async def handle_actualizar_produccion(self, request: web.Request) -> web.Response:
        pieza_id = request.match_info["pieza_id"]
        try:
            data = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "JSON inválido"}, status=400)
        pieza = await self.director.actualizar_produccion_pieza(pieza_id, data if isinstance(data, dict) else {})
        if not pieza:
            return web.json_response({"ok": False, "error": "Pieza no encontrada"}, status=404)
        return web.json_response({"ok": True, "pieza": pieza})

    # --- ADMINISTRACIÓN: FINANZAS ---
    async def handle_crear_movimiento(self, request: web.Request) -> web.Response:
        data = await request.json()
        mov = await self.director.registrar_movimiento_financiero(
            marca_id=str(data.get("marca_id") or "legatix"),
            tipo=str(data.get("tipo") or "gasto"),
            categoria=str(data.get("categoria") or "Operación"),
            concepto=str(data.get("concepto") or "Movimiento registrado"),
            monto_usd=float(data.get("monto_usd") or 0.0),
        )
        if not mov:
            return web.json_response({"ok": False, "error": "Marca inválida"}, status=400)
        return web.json_response({"ok": True, "movimiento": mov})

    async def handle_eliminar_movimiento(self, request: web.Request) -> web.Response:
        ok = await self.director.eliminar_movimiento_financiero(request.match_info["mov_id"])
        return web.json_response({"ok": ok}, status=200 if ok else 404)

    # --- VENTAS: OPORTUNIDADES Y CIERRES ---
    async def handle_crear_venta(self, request: web.Request) -> web.Response:
        data = await request.json()
        op = await self.director.registrar_oportunidad_venta(
            marca_id=str(data.get("marca_id") or "legatix"),
            cliente=str(data.get("cliente") or "Prospecto Nuevo"),
            canal=str(data.get("canal") or "Instagram / WhatsApp"),
            oferta=str(data.get("oferta") or "Servicio principal"),
            valor_estimado_usd=float(data.get("valor_estimado_usd") or 100.0),
        )
        if not op:
            return web.json_response({"ok": False, "error": "Marca inválida"}, status=400)
        return web.json_response({"ok": True, "oportunidad": op})

    async def handle_cerrar_venta(self, request: web.Request) -> web.Response:
        op_id = request.match_info["op_id"]
        op = await self.director.cerrar_venta(op_id)
        if not op:
            return web.json_response({"ok": False, "error": "Oportunidad no encontrada"}, status=404)
        return web.json_response({"ok": True, "oportunidad": op})

    async def handle_orden_agente(self, request: web.Request) -> web.Response:
        agente = request.match_info["agente"]
        data = await request.json()
        res = await self.director.orden_directa(
            agente,
            str(data.get("marca_id") or "legatix"),
            str(data.get("instruccion") or ""),
        )
        if not res:
            return web.json_response({"ok": False, "error": "Agente no encontrado"}, status=404)
        return web.json_response({"ok": True, "resultado": res})

    async def handle_chat_agente(self, request: web.Request) -> web.Response:
        data = await request.json()
        res = await self.director.conversar(
            request.match_info["agente"], str(data.get("mensaje") or ""), str(data.get("marca_id") or "")
        )
        if not res:
            return web.json_response({"ok": False, "error": "Este agente no admite chat"}, status=404)
        return web.json_response({"ok": True, **res})

    async def handle_crear_deuda(self, request: web.Request) -> web.Response:
        d = await request.json()
        deuda = await self.director.registrar_deuda_personal(
            str(d.get("acreedor") or ""), str(d.get("concepto") or ""),
            float(d.get("saldo") or 0), float(d.get("cuota_minima") or 0),
            float(d.get("tasa_pct") or 0), int(d.get("dia_pago") or 30),
        )
        return web.json_response({"ok": True, "deuda": deuda})

    async def handle_pagar_deuda(self, request: web.Request) -> web.Response:
        d = await request.json()
        deuda = await self.director.pagar_deuda_personal(request.match_info["deuda_id"], float(d.get("monto") or 0))
        if not deuda:
            return web.json_response({"ok": False, "error": "Deuda no encontrada"}, status=404)
        return web.json_response({"ok": True, "deuda": deuda})

    async def handle_eliminar_deuda(self, request: web.Request) -> web.Response:
        ok = await self.director.eliminar_deuda_personal(request.match_info["deuda_id"])
        return web.json_response({"ok": ok}, status=200 if ok else 404)

    async def handle_presupuesto(self, request: web.Request) -> web.Response:
        d = await request.json()
        ok = self.director.actualizar_presupuesto(request.match_info["marca_id"], float(d.get("monto") or 0))
        if not ok:
            return web.json_response({"ok": False, "error": "Datos inválidos"}, status=400)
        await self.director._emitir_sincronizacion()
        return web.json_response({"ok": True})

    async def handle_ficha_cliente(self, request: web.Request) -> web.Response:
        ficha = await self.director.guardar_ficha_cliente(request.match_info["marca_id"], await request.json())
        if ficha is None:
            return web.json_response({"ok": False, "error": "Cliente inválido"}, status=404)
        return web.json_response({"ok": True, "ficha": ficha})

    async def handle_pago_cliente(self, request: web.Request) -> web.Response:
        d = await request.json()
        pago = await self.director.registrar_pago_cliente(
            request.match_info["marca_id"], float(d.get("monto") or 0),
            str(d.get("periodo") or ""), str(d.get("metodo") or ""), str(d.get("nota") or ""),
        )
        if pago is None:
            return web.json_response({"ok": False, "error": "Datos inválidos"}, status=400)
        return web.json_response({"ok": True, "pago": pago})

    async def handle_crear_app(self, request: web.Request) -> web.Response:
        creada = await self.director.crear_app(await request.json())
        if not creada:
            return web.json_response({"ok": False, "error": "El nombre es obligatorio"}, status=400)
        return web.json_response({"ok": True, "app": creada})

    async def handle_actualizar_app(self, request: web.Request) -> web.Response:
        app_ = await self.director.actualizar_app(request.match_info["app_id"], await request.json())
        if not app_:
            return web.json_response({"ok": False, "error": "App no encontrada"}, status=404)
        return web.json_response({"ok": True, "app": app_})

    async def handle_eliminar_app(self, request: web.Request) -> web.Response:
        ok = await self.director.eliminar_app(request.match_info["app_id"])
        return web.json_response({"ok": ok}, status=200 if ok else 404)

    async def handle_meta_probar(self, request: web.Request) -> web.Response:
        return web.json_response({"ok": True, "estado": self.director.meta.estado(), "pruebas": await self.director.meta.probar()})

    async def handle_supabase_probar(self, request: web.Request) -> web.Response:
        res = await self.director.supabase.probar_y_sincronizar(self.memory)
        await self.director._emitir_sincronizacion()
        return web.json_response(res)

    async def handle_ghl_webhook(self, request: web.Request) -> web.Response:
        """Webhook ENTRANTE de GoHighLevel: leads y oportunidades ganadas → embudo de Ventas."""
        ghl = self.director.ghl
        ghl.recargar()
        if not ghl.secreto_entrante:
            return web.json_response({"ok": False, "error": "Webhook entrante no configurado (falta GHL_WEBHOOK_SECRET)"}, status=503)
        token = request.headers.get("X-Webhook-Secret", "") or request.query.get("token", "")
        if not ghl.verificar_secreto(token):
            return web.json_response({"ok": False, "error": "No autorizado"}, status=401)
        try:
            data = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "JSON inválido"}, status=400)
        if not isinstance(data, dict):
            return web.json_response({"ok": False, "error": "Se esperaba un objeto JSON"}, status=400)
        marca_id = str(request.query.get("marca") or data.get("marca_id") or "legatix")
        res = await self.director.recibir_evento_ghl(marca_id, data)
        return web.json_response(res, status=200 if res.get("ok") else 400)

    # --- FORMULARIO WEB DE LEGATIX → COORDINADOR DE VENTAS (endpoint público con defensas) ---
    def _origenes_leads(self) -> set[str]:
        extra = {o.strip() for o in _cargar_env().get("LEADS_CORS_ORIGINS", "").split(",") if o.strip()}
        return {"https://legatix.pro", "https://www.legatix.pro"} | extra

    def _cors_leads(self, request: web.Request) -> dict[str, str]:
        origen = request.headers.get("Origin", "")
        if origen in self._origenes_leads():
            return {
                "Access-Control-Allow-Origin": origen,
                "Vary": "Origin",
                "Access-Control-Allow-Methods": "POST, OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type",
                "Access-Control-Max-Age": "600",
            }
        return {}

    async def handle_lead_web_opciones(self, request: web.Request) -> web.Response:
        return web.Response(status=204, headers=self._cors_leads(request))

    async def handle_lead_web(self, request: web.Request) -> web.Response:
        cors = self._cors_leads(request)
        ip = (request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or request.remote or "?")[:64]
        ahora = time.time()
        hits = [t for t in self._leads_hits.get(ip, []) if ahora - t < 600]
        if len(hits) >= 5:
            return web.json_response({"ok": False, "error": "Demasiados envíos. Intenta en unos minutos."}, status=429, headers=cors)
        if (request.content_length or 0) > 20_000:
            return web.json_response({"ok": False, "error": "Mensaje demasiado grande"}, status=413, headers=cors)
        try:
            if request.content_type == "application/json":
                data = await request.json()
            else:
                data = dict(await request.post())
        except Exception:
            return web.json_response({"ok": False, "error": "Formato inválido"}, status=400, headers=cors)
        if not isinstance(data, dict):
            return web.json_response({"ok": False, "error": "Formato inválido"}, status=400, headers=cors)
        # Campo trampa anti-bots: los humanos no lo ven ni lo llenan
        if str(data.get("website") or data.get("sitio_web_confirm") or "").strip():
            return web.json_response({"ok": True}, headers=cors)
        hits.append(ahora)
        self._leads_hits[ip] = hits
        if len(self._leads_hits) > 2000:
            self._leads_hits = {k: v for k, v in self._leads_hits.items() if v and ahora - v[-1] < 600}
        res = await self.director.recibir_lead_web(data)
        if not res.get("ok"):
            return web.json_response(res, status=400, headers=cors)
        return web.json_response({"ok": True, "mensaje": "¡Gracias! Recibimos tu mensaje y te contactaremos pronto."}, headers=cors)

    async def handle_ghl_probar(self, request: web.Request) -> web.Response:
        res = await self.director.ghl.probar()
        await self.director._emitir_sincronizacion()
        return web.json_response(res)

    async def handle_voz_transcribir(self, request: web.Request) -> web.Response:
        audio_bytes = await request.read()
        if not audio_bytes:
            return web.json_response({"ok": False, "error": "Audio vacío"}, status=400)
        mime = request.headers.get("Content-Type", "audio/webm")
        texto = await self.director.llm.transcribir_audio(audio_bytes, mime_type=mime)
        if texto is None:
            return web.json_response(
                {"ok": False, "error": self.director.llm.ultimo_error or "No se pudo transcribir el audio"},
                status=502,
            )
        return web.json_response({"ok": True, "texto": texto})

    def crear_web_app(self) -> web.Application:
        app = web.Application(client_max_size=10 * 1024 * 1024, middlewares=[auth_basica])
        app.router.add_post("/api/leads/web", self.handle_lead_web)
        app.router.add_route("OPTIONS", "/api/leads/web", self.handle_lead_web_opciones)
        app.router.add_post("/api/voz/transcribir", self.handle_voz_transcribir)
        app.router.add_post("/api/meta/probar", self.handle_meta_probar)
        app.router.add_post("/api/supabase/probar", self.handle_supabase_probar)
        app.router.add_post("/api/ghl/probar", self.handle_ghl_probar)
        app.router.add_post("/api/ghl/webhook", self.handle_ghl_webhook)
        app.router.add_post("/api/apps", self.handle_crear_app)
        app.router.add_post("/api/apps/{app_id}", self.handle_actualizar_app)
        app.router.add_delete("/api/apps/{app_id}", self.handle_eliminar_app)
        app.router.add_post("/api/clientes/{marca_id}/ficha", self.handle_ficha_cliente)
        app.router.add_post("/api/clientes/{marca_id}/pago", self.handle_pago_cliente)
        app.router.add_post("/api/agentes/{agente}/chat", self.handle_chat_agente)
        app.router.add_post("/api/finanzas/deudas", self.handle_crear_deuda)
        app.router.add_post("/api/finanzas/deudas/{deuda_id}/pago", self.handle_pagar_deuda)
        app.router.add_delete("/api/finanzas/deudas/{deuda_id}", self.handle_eliminar_deuda)
        app.router.add_post("/api/marcas/{marca_id}/presupuesto", self.handle_presupuesto)
        app.router.add_post("/api/agentes/{agente}/orden", self.handle_orden_agente)
        async def healthz(_r: web.Request) -> web.Response:
            return web.json_response({"ok": True})

        app.router.add_get("/healthz", healthz)
        app.router.add_get("/", self.handle_index)
        app.router.add_get("/ws", self.handle_ws)
        app.router.add_get("/api/estado", self.handle_estado)
        app.router.add_post("/api/ordenes", self.handle_crear_orden)
        app.router.add_post("/api/programacion/config", self.handle_config_programacion)
        app.router.add_post("/api/piezas/{pieza_id}/autorizar", self.handle_autorizar)
        app.router.add_post("/api/piezas/{pieza_id}/programar", self.handle_reprogramar)
        app.router.add_post("/api/piezas/{pieza_id}/ajustes", self.handle_ajustes)
        app.router.add_post("/api/piezas/{pieza_id}/descartar", self.handle_descartar)
        app.router.add_post("/api/piezas/{pieza_id}/produccion", self.handle_actualizar_produccion)
        app.router.add_get("/api/marketing/herramientas", self.handle_marketing_herramientas)
        app.router.add_post("/api/multired/probar", self.handle_multired_probar)
        app.router.add_get("/api/produccion/cola", self.handle_produccion_cola)
        app.router.add_post("/api/produccion/heartbeat", self.handle_produccion_heartbeat)
        app.router.add_post("/api/finanzas/movimientos", self.handle_crear_movimiento)
        app.router.add_delete("/api/finanzas/movimientos/{mov_id}", self.handle_eliminar_movimiento)
        app.router.add_post("/api/ventas/oportunidades", self.handle_crear_venta)
        app.router.add_post("/api/ventas/oportunidades/{op_id}/cerrar", self.handle_cerrar_venta)
        app.router.add_static("/ui/", UI_DIR)
        app.router.add_static("/assets/", ASSETS_DIR)
        app.router.add_static("/media/", RENDER_EXPORTS_DIR)

        async def sync_inicial() -> None:
            # En segundo plano: el puerto se abre de inmediato (Render exige responder rápido)
            try:
                await self.director.supabase.probar_y_sincronizar(self.memory)
            except Exception as exc:  # noqa: BLE001
                print(f"[supabase] sincronización inicial omitida: {type(exc).__name__}")
            try:
                self.director._sembrar_apps(portafolio=True)
                await self.director._emitir_sincronizacion()
            except Exception as exc:  # noqa: BLE001
                print(f"[portafolio] siembra omitida: {type(exc).__name__}: {exc}")

        async def iniciar_supervision(app_: web.Application) -> None:
            app_["sync_inicial"] = asyncio.create_task(sync_inicial())
            app_["supervision"] = asyncio.create_task(self.director.ciclo_supervision())
            app_["programador"] = asyncio.create_task(self.director.ciclo_programador())

        async def detener_supervision(app_: web.Application) -> None:
            app_["sync_inicial"].cancel()
            app_["supervision"].cancel()
            app_["programador"].cancel()

        async def no_cache_ui(request: web.Request, response: web.StreamResponse) -> None:
            if request.path == "/" or request.path.startswith("/ui/"):
                response.headers["Cache-Control"] = "no-cache, must-revalidate"

        app.on_response_prepare.append(no_cache_ui)
        app.on_startup.append(iniciar_supervision)
        app.on_cleanup.append(detener_supervision)
        return app


def main() -> None:
    if hasattr(time, "tzset") and os.environ.get("TZ"):
        time.tzset()
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("HOST", "0.0.0.0")
    oficina = OficinaApp()
    print(f"LEGATIX Oficina Multiagente activa en http://localhost:{port}")
    web.run_app(oficina.crear_web_app(), host=host, port=port, print=None)


if __name__ == "__main__":
    main()
