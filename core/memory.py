from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "oficina.db"

try:
    TZ_CARACAS = ZoneInfo("America/Caracas")
except Exception:
    TZ_CARACAS = timezone(timedelta(hours=-4))


def _now_dt() -> datetime:
    return datetime.now(TZ_CARACAS)


def _now() -> str:
    return _now_dt().strftime("%Y-%m-%d %H:%M:%S")


class OfficeMemory:
    """Persistencia local SQLite para los 4 departamentos: Gerencia, Marketing, Administración y Calidad."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS ordenes (
                    id TEXT PRIMARY KEY,
                    marca_id TEXT NOT NULL,
                    instruccion TEXT NOT NULL,
                    modo TEXT NOT NULL,
                    plan_json TEXT DEFAULT '{}',
                    estado TEXT NOT NULL,
                    creado_en TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS piezas (
                    id TEXT PRIMARY KEY,
                    orden_id TEXT NOT NULL,
                    marca_id TEXT NOT NULL,
                    marca_nombre TEXT NOT NULL,
                    tipo TEXT NOT NULL,
                    formato TEXT NOT NULL,
                    titulo TEXT NOT NULL,
                    tendencia_json TEXT NOT NULL,
                    guion_json TEXT NOT NULL,
                    grafica_json TEXT NOT NULL,
                    redes_json TEXT NOT NULL,
                    calidad_json TEXT DEFAULT '{}',
                    estado TEXT NOT NULL,
                    nota_revision TEXT DEFAULT '',
                    publicado_en TEXT DEFAULT '',
                    creado_en TEXT NOT NULL,
                    actualizado_en TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS movimientos_financieros (
                    id TEXT PRIMARY KEY,
                    marca_id TEXT NOT NULL,
                    marca_nombre TEXT NOT NULL,
                    tipo TEXT NOT NULL,
                    categoria TEXT NOT NULL,
                    concepto TEXT NOT NULL,
                    monto_usd REAL NOT NULL,
                    estado TEXT NOT NULL,
                    origen TEXT DEFAULT 'manual',
                    creado_en TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS auditorias_calidad (
                    id TEXT PRIMARY KEY,
                    departamento TEXT NOT NULL,
                    objetivo_id TEXT NOT NULL,
                    marca_id TEXT NOT NULL,
                    puntaje INTEGER NOT NULL,
                    veredicto TEXT NOT NULL,
                    hallazgos_json TEXT NOT NULL,
                    creado_en TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS deudas (
                    id TEXT PRIMARY KEY,
                    acreedor TEXT NOT NULL,
                    concepto TEXT NOT NULL,
                    monto_original REAL NOT NULL,
                    saldo REAL NOT NULL,
                    cuota_minima REAL NOT NULL,
                    tasa_pct REAL NOT NULL DEFAULT 0,
                    dia_pago INTEGER NOT NULL DEFAULT 30,
                    estado TEXT NOT NULL DEFAULT 'activa',
                    creado_en TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS aplicaciones (
                    id TEXT PRIMARY KEY,
                    nombre TEXT NOT NULL,
                    descripcion TEXT DEFAULT '',
                    estado TEXT NOT NULL DEFAULT 'por_hacer',
                    marca_id TEXT DEFAULT '',
                    stack TEXT DEFAULT '',
                    url_repo TEXT DEFAULT '',
                    url_produccion TEXT DEFAULT '',
                    progreso_pct INTEGER DEFAULT 0,
                    prioridad TEXT DEFAULT 'media',
                    tareas_json TEXT DEFAULT '[]',
                    notas TEXT DEFAULT '',
                    creado_en TEXT NOT NULL,
                    actualizado_en TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS clientes_fichas (
                    marca_id TEXT PRIMARY KEY,
                    fecha_inicio TEXT DEFAULT '',
                    contacto_nombre TEXT DEFAULT '',
                    contacto_cargo TEXT DEFAULT '',
                    contacto_telefono TEXT DEFAULT '',
                    contacto_email TEXT DEFAULT '',
                    dia_pago INTEGER DEFAULT 0,
                    notas TEXT DEFAULT '',
                    servicios_json TEXT DEFAULT '[]',
                    actualizado_en TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS pagos_clientes (
                    id TEXT PRIMARY KEY,
                    marca_id TEXT NOT NULL,
                    periodo TEXT NOT NULL,
                    monto_usd REAL NOT NULL,
                    metodo TEXT DEFAULT '',
                    nota TEXT DEFAULT '',
                    fecha_pago TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS oportunidades_ventas (
                    id TEXT PRIMARY KEY,
                    orden_id TEXT NOT NULL,
                    marca_id TEXT NOT NULL,
                    marca_nombre TEXT NOT NULL,
                    cliente TEXT NOT NULL,
                    canal TEXT NOT NULL,
                    oferta TEXT NOT NULL,
                    guion_cierre TEXT DEFAULT '',
                    valor_estimado_usd REAL NOT NULL,
                    etapa TEXT NOT NULL,
                    creado_en TEXT NOT NULL,
                    actualizado_en TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS telemetria (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agente TEXT NOT NULL,
                    departamento TEXT DEFAULT 'gerencia',
                    marca_id TEXT DEFAULT '',
                    nivel TEXT NOT NULL,
                    mensaje TEXT NOT NULL,
                    creado_en TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS estado_sistema (
                    clave TEXT PRIMARY KEY,
                    valor TEXT NOT NULL,
                    actualizado_en TEXT NOT NULL
                );
                """
            )
            # Migraciones suaves si ya existía la DB previa
            cols_ordenes = {r["name"] for r in conn.execute("PRAGMA table_info(ordenes)").fetchall()}
            if "plan_json" not in cols_ordenes:
                conn.execute("ALTER TABLE ordenes ADD COLUMN plan_json TEXT DEFAULT '{}'")

            cols_piezas = {r["name"] for r in conn.execute("PRAGMA table_info(piezas)").fetchall()}
            if "calidad_json" not in cols_piezas:
                conn.execute("ALTER TABLE piezas ADD COLUMN calidad_json TEXT DEFAULT '{}'")
            if "programado_para" not in cols_piezas:
                conn.execute("ALTER TABLE piezas ADD COLUMN programado_para TEXT DEFAULT ''")
            if "programacion_json" not in cols_piezas:
                conn.execute("ALTER TABLE piezas ADD COLUMN programacion_json TEXT DEFAULT '{}'")

            cols_tel = {r["name"] for r in conn.execute("PRAGMA table_info(telemetria)").fetchall()}
            if "departamento" not in cols_tel:
                conn.execute("ALTER TABLE telemetria ADD COLUMN departamento TEXT DEFAULT 'gerencia'")

            cols_apps = {r["name"] for r in conn.execute("PRAGMA table_info(aplicaciones)").fetchall()}
            nuevas_cols_apps = [
                ("categoria", "TEXT DEFAULT 'SaaS / Plataforma B2B'"),
                ("version", "TEXT DEFAULT 'v1.0'"),
                ("base_datos", "TEXT DEFAULT ''"),
                ("hosting", "TEXT DEFAULT ''"),
                ("url_staging", "TEXT DEFAULT ''"),
                ("integraciones", "TEXT DEFAULT ''"),
                ("modulos_json", "TEXT DEFAULT '[]'"),
                ("bitacora_json", "TEXT DEFAULT '[]'"),
                ("modelo_negocio", "TEXT DEFAULT ''"),
                ("precio_referencia_usd", "REAL DEFAULT 0"),
                ("publico_objetivo", "TEXT DEFAULT ''"),
                ("fecha_inicio", "TEXT DEFAULT ''"),
                ("fecha_lanzamiento", "TEXT DEFAULT ''"),
            ]
            for col_name, col_def in nuevas_cols_apps:
                if col_name not in cols_apps:
                    conn.execute(f"ALTER TABLE aplicaciones ADD COLUMN {col_name} {col_def}")

    # --- ÓRDENES (GERENCIA) ---
    def crear_orden(
        self,
        orden_id: str,
        marca_id: str,
        instruccion: str,
        modo: str,
        plan: dict[str, Any] | None = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ordenes (id, marca_id, instruccion, modo, plan_json, estado, creado_en)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    orden_id,
                    marca_id,
                    instruccion,
                    modo,
                    json.dumps(plan or {}, ensure_ascii=False),
                    "en_proceso",
                    _now(),
                ),
            )

    def actualizar_orden(self, orden_id: str, estado: str, plan: dict[str, Any] | None = None) -> None:
        with self._connect() as conn:
            if plan is not None:
                conn.execute(
                    "UPDATE ordenes SET estado = ?, plan_json = ? WHERE id = ?",
                    (estado, json.dumps(plan, ensure_ascii=False), orden_id),
                )
            else:
                conn.execute("UPDATE ordenes SET estado = ? WHERE id = ?", (estado, orden_id))

    def listar_ordenes(self, limite: int = 20) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM ordenes ORDER BY creado_en DESC LIMIT ?",
                (limite,),
            ).fetchall()
        salida = []
        for r in rows:
            item = dict(r)
            item["plan"] = json.loads(item.pop("plan_json") or "{}")
            salida.append(item)
        return salida

    # --- PIEZAS (MARKETING) ---
    def guardar_pieza(self, pieza: dict[str, Any]) -> dict[str, Any]:
        ahora = _now()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO piezas (
                    id, orden_id, marca_id, marca_nombre, tipo, formato, titulo,
                    tendencia_json, guion_json, grafica_json, redes_json, calidad_json,
                    estado, nota_revision, publicado_en, programado_para, programacion_json,
                    creado_en, actualizado_en
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pieza["id"],
                    pieza["orden_id"],
                    pieza["marca_id"],
                    pieza["marca_nombre"],
                    pieza["tipo"],
                    pieza["formato"],
                    pieza["titulo"],
                    json.dumps(pieza["tendencia"], ensure_ascii=False),
                    json.dumps(pieza["guion"], ensure_ascii=False),
                    json.dumps(pieza["grafica"], ensure_ascii=False),
                    json.dumps(pieza["redes"], ensure_ascii=False),
                    json.dumps(pieza.get("calidad", {}), ensure_ascii=False),
                    pieza["estado"],
                    pieza.get("nota_revision", ""),
                    pieza.get("publicado_en", ""),
                    pieza.get("programado_para", ""),
                    json.dumps(pieza.get("programacion", {}), ensure_ascii=False),
                    ahora,
                    ahora,
                ),
            )
        return self.obtener_pieza(pieza["id"]) or pieza

    def _row_to_pieza(self, row: sqlite3.Row) -> dict[str, Any]:
        keys = row.keys()
        return {
            "id": row["id"],
            "orden_id": row["orden_id"],
            "marca_id": row["marca_id"],
            "marca_nombre": row["marca_nombre"],
            "tipo": row["tipo"],
            "formato": row["formato"],
            "titulo": row["titulo"],
            "tendencia": json.loads(row["tendencia_json"]),
            "guion": json.loads(row["guion_json"]),
            "grafica": json.loads(row["grafica_json"]),
            "redes": json.loads(row["redes_json"]),
            "calidad": json.loads(row["calidad_json"] or "{}"),
            "estado": row["estado"],
            "nota_revision": row["nota_revision"],
            "publicado_en": row["publicado_en"],
            "programado_para": row["programado_para"] if "programado_para" in keys else "",
            "programacion": json.loads((row["programacion_json"] if "programacion_json" in keys else "{}") or "{}"),
            "creado_en": row["creado_en"],
            "actualizado_en": row["actualizado_en"],
        }

    def obtener_pieza(self, pieza_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM piezas WHERE id = ?", (pieza_id,)).fetchone()
            return self._row_to_pieza(row) if row else None

    def listar_piezas(self, marca_id: str | None = None, estado: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM piezas WHERE 1=1"
        params: list[Any] = []
        if marca_id and marca_id != "todas":
            query += " AND marca_id = ?"
            params.append(marca_id)
        if estado and estado != "todos":
            query += " AND estado = ?"
            params.append(estado)
        query += " ORDER BY creado_en DESC, rowid DESC LIMIT 200"
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [self._row_to_pieza(r) for r in rows]

    def actualizar_estado_pieza(
        self,
        pieza_id: str,
        estado: str,
        nota_revision: str | None = None,
        publicado_en: str | None = None,
        guion: dict[str, Any] | None = None,
        grafica: dict[str, Any] | None = None,
        calidad: dict[str, Any] | None = None,
        programado_para: str | None = None,
        programacion: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        pieza = self.obtener_pieza(pieza_id)
        if not pieza:
            return None
        ahora = _now()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE piezas
                SET estado = ?,
                    nota_revision = ?,
                    publicado_en = ?,
                    guion_json = ?,
                    grafica_json = ?,
                    calidad_json = ?,
                    programado_para = ?,
                    programacion_json = ?,
                    actualizado_en = ?
                WHERE id = ?
                """,
                (
                    estado,
                    nota_revision if nota_revision is not None else pieza["nota_revision"],
                    publicado_en if publicado_en is not None else pieza["publicado_en"],
                    json.dumps(guion if guion is not None else pieza["guion"], ensure_ascii=False),
                    json.dumps(grafica if grafica is not None else pieza["grafica"], ensure_ascii=False),
                    json.dumps(calidad if calidad is not None else pieza["calidad"], ensure_ascii=False),
                    programado_para if programado_para is not None else pieza.get("programado_para", ""),
                    json.dumps(programacion if programacion is not None else pieza.get("programacion", {}), ensure_ascii=False),
                    ahora,
                    pieza_id,
                ),
            )
        return self.obtener_pieza(pieza_id)

    def listar_piezas_vencidas(self, ahora_hm: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM piezas
                WHERE estado = 'programado' AND programado_para != '' AND programado_para <= ?
                ORDER BY programado_para ASC
                """,
                (ahora_hm,),
            ).fetchall()
        return [self._row_to_pieza(r) for r in rows]

    def contar_piezas_para_fecha(self, fecha_str: str) -> dict[str, int]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT estado, COUNT(*) as total
                FROM piezas
                WHERE programado_para LIKE ? AND estado != 'descartado'
                GROUP BY estado
                """,
                (f"{fecha_str}%",),
            ).fetchall()
        out = {"total": 0, "pendientes": 0, "programadas": 0, "publicadas": 0}
        for r in rows:
            n = int(r["total"])
            out["total"] += n
            if r["estado"] == "pendiente_autorizacion":
                out["pendientes"] += n
            elif r["estado"] == "programado":
                out["programadas"] += n
            elif r["estado"] == "publicado":
                out["publicadas"] += n
        return out

    def obtener_kv(self, clave: str, default: str = "") -> str:
        with self._connect() as conn:
            row = conn.execute("SELECT valor FROM estado_sistema WHERE clave = ?", (clave,)).fetchone()
        return str(row["valor"]) if row else default

    def guardar_kv(self, clave: str, valor: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO estado_sistema (clave, valor, actualizado_en)
                VALUES (?, ?, ?)
                ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor, actualizado_en = excluded.actualizado_en
                """,
                (clave, str(valor), _now()),
            )

    # --- FINANZAS (ADMINISTRACIÓN) ---
    def registrar_movimiento(self, mov: dict[str, Any]) -> dict[str, Any]:
        ahora = _now()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO movimientos_financieros (
                    id, marca_id, marca_nombre, tipo, categoria, concepto,
                    monto_usd, estado, origen, creado_en
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    mov["id"],
                    mov["marca_id"],
                    mov["marca_nombre"],
                    mov["tipo"],
                    mov["categoria"],
                    mov["concepto"],
                    float(mov["monto_usd"]),
                    mov.get("estado", "registrado"),
                    mov.get("origen", "manual"),
                    ahora,
                ),
            )
            row = conn.execute("SELECT * FROM movimientos_financieros WHERE id = ?", (mov["id"],)).fetchone()
        return dict(row)

    def listar_movimientos(self, marca_id: str | None = None, limite: int = 80) -> list[dict[str, Any]]:
        query = "SELECT * FROM movimientos_financieros WHERE 1=1"
        params: list[Any] = []
        if marca_id and marca_id != "todas":
            query += " AND marca_id = ?"
            params.append(marca_id)
        query += " ORDER BY creado_en DESC, rowid DESC LIMIT ?"
        params.append(limite)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def resumen_financiero(self, marcas: list[dict[str, Any]]) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT marca_id, tipo, SUM(monto_usd) as total
                FROM movimientos_financieros
                GROUP BY marca_id, tipo
                """
            ).fetchall()

        por_marca: dict[str, dict[str, float]] = {}
        presupuesto_total = 0.0
        for m in marcas:
            ppto = float(m.get("presupuesto_mensual_usd", 400))
            presupuesto_total += ppto
            por_marca[m["id"]] = {
                "ingresos": 0.0,
                "gastos": 0.0,
                "balance": 0.0,
                "presupuesto": ppto,
                "uso_pct": 0.0,
            }

        ingresos_total = 0.0
        gastos_total = 0.0
        for r in rows:
            mid = r["marca_id"]
            monto = round(float(r["total"] or 0.0), 2)
            if mid not in por_marca:
                por_marca[mid] = {"ingresos": 0.0, "gastos": 0.0, "balance": 0.0, "presupuesto": 0.0, "uso_pct": 0.0}
            if r["tipo"] == "ingreso":
                por_marca[mid]["ingresos"] = monto
                ingresos_total += monto
            else:
                por_marca[mid]["gastos"] = monto
                gastos_total += monto

        for mid, vals in por_marca.items():
            vals["balance"] = round(vals["ingresos"] - vals["gastos"], 2)
            vals["uso_pct"] = round((vals["gastos"] / vals["presupuesto"]) * 100, 1) if vals["presupuesto"] > 0 else 0.0

        return {
            "ingresos_total": round(ingresos_total, 2),
            "gastos_total": round(gastos_total, 2),
            "balance_neto": round(ingresos_total - gastos_total, 2),
            "presupuesto_total": round(presupuesto_total, 2),
            "por_marca": por_marca,
        }

    # --- AUDITORÍAS (CALIDAD) ---
    def registrar_auditoria(self, aud: dict[str, Any]) -> dict[str, Any]:
        ahora = _now()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO auditorias_calidad (
                    id, departamento, objetivo_id, marca_id, puntaje, veredicto, hallazgos_json, creado_en
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    aud["id"],
                    aud["departamento"],
                    aud["objetivo_id"],
                    aud["marca_id"],
                    int(aud["puntaje"]),
                    aud["veredicto"],
                    json.dumps(aud["hallazgos"], ensure_ascii=False),
                    ahora,
                ),
            )
            row = conn.execute("SELECT * FROM auditorias_calidad WHERE id = ?", (aud["id"],)).fetchone()
        data = dict(row)
        data["hallazgos"] = json.loads(data.pop("hallazgos_json") or "[]")
        return data

    def listar_auditorias(self, limite: int = 50) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM auditorias_calidad ORDER BY creado_en DESC, rowid DESC LIMIT ?",
                (limite,),
            ).fetchall()
        salida = []
        for r in rows:
            item = dict(r)
            item["hallazgos"] = json.loads(item.pop("hallazgos_json") or "[]")
            salida.append(item)
        return salida

    def resumen_calidad(self) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT COUNT(*) as total,
                       AVG(puntaje) as promedio,
                       SUM(CASE WHEN veredicto = 'aprobado' THEN 1 ELSE 0 END) as aprobadas,
                       SUM(CASE WHEN veredicto != 'aprobado' THEN 1 ELSE 0 END) as observadas
                FROM auditorias_calidad
                """
            ).fetchone()
        return {
            "total": int(row["total"] or 0),
            "promedio": round(float(row["promedio"] or 0.0), 1),
            "aprobadas": int(row["aprobadas"] or 0),
            "observadas": int(row["observadas"] or 0),
        }

    # --- FINANZAS PERSONALES: DEUDAS ---
    def registrar_deuda(self, deuda: dict[str, Any]) -> dict[str, Any]:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO deudas (id, acreedor, concepto, monto_original, saldo, cuota_minima, tasa_pct, dia_pago, estado, creado_en)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'activa', ?)
                """,
                (
                    deuda["id"],
                    deuda["acreedor"],
                    deuda["concepto"],
                    float(deuda["saldo"]),
                    float(deuda["saldo"]),
                    float(deuda["cuota_minima"]),
                    float(deuda.get("tasa_pct", 0)),
                    int(deuda.get("dia_pago", 30)),
                    _now(),
                ),
            )
            row = conn.execute("SELECT * FROM deudas WHERE id = ?", (deuda["id"],)).fetchone()
        return dict(row)

    def listar_deudas(self, solo_activas: bool = False) -> list[dict[str, Any]]:
        query = "SELECT * FROM deudas"
        if solo_activas:
            query += " WHERE estado = 'activa'"
        query += " ORDER BY dia_pago ASC, creado_en ASC"
        with self._connect() as conn:
            rows = conn.execute(query).fetchall()
        return [dict(r) for r in rows]

    def pagar_deuda(self, deuda_id: str, monto: float) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM deudas WHERE id = ?", (deuda_id,)).fetchone()
            if not row:
                return None
            pago = min(abs(float(monto)), float(row["saldo"]))
            nuevo_saldo = round(float(row["saldo"]) - pago, 2)
            estado = "pagada" if nuevo_saldo <= 0.005 else "activa"
            conn.execute("UPDATE deudas SET saldo = ?, estado = ? WHERE id = ?", (max(0.0, nuevo_saldo), estado, deuda_id))
            actualizado = conn.execute("SELECT * FROM deudas WHERE id = ?", (deuda_id,)).fetchone()
        data = dict(actualizado)
        data["pago_aplicado"] = round(pago, 2)
        return data

    def listar_movimientos_personales(self, marca_id: str = "javier_castellano", limite: int = 100) -> list[dict[str, Any]]:
        """Movimientos reales del usuario (excluye costos simulados de producción IA de marketing)."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM movimientos_financieros
                WHERE marca_id = ? AND COALESCE(origen, '') != 'automatico_marketing'
                ORDER BY creado_en DESC, rowid DESC LIMIT ?
                """,
                (marca_id, limite),
            ).fetchall()
        return [dict(r) for r in rows]

    def eliminar_movimiento(self, mov_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM movimientos_financieros WHERE id = ?", (mov_id,)).fetchone()
            if not row:
                return None
            conn.execute("DELETE FROM movimientos_financieros WHERE id = ?", (mov_id,))
        return dict(row)

    def eliminar_deuda(self, deuda_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM deudas WHERE id = ?", (deuda_id,)).fetchone()
            if not row:
                return None
            conn.execute("DELETE FROM deudas WHERE id = ?", (deuda_id,))
        return dict(row)

    def totales_mes(self, marca_id: str, incluir_marketing_ia: bool = False) -> dict[str, float]:
        mes = _now_dt().strftime("%Y-%m")
        filtro_origen = "" if incluir_marketing_ia else " AND COALESCE(origen, '') != 'automatico_marketing'"
        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT tipo, SUM(monto_usd) as total FROM movimientos_financieros
                WHERE marca_id = ? AND creado_en LIKE ?{filtro_origen}
                GROUP BY tipo
                """,
                (marca_id, f"{mes}%"),
            ).fetchall()
        out = {"ingreso": 0.0, "gasto": 0.0}
        for r in rows:
            out[r["tipo"]] = round(float(r["total"] or 0.0), 2)
        return out

    # --- DESARROLLO TECNOLÓGICO: APLICACIONES ---
    def _row_to_app(self, row: sqlite3.Row) -> dict[str, Any]:
        app = dict(row)
        app["tareas"] = json.loads(app.pop("tareas_json", "[]") or "[]")
        app["modulos"] = json.loads(app.pop("modulos_json", "[]") or "[]")
        app["bitacora"] = json.loads(app.pop("bitacora_json", "[]") or "[]")
        app.setdefault("categoria", "SaaS / Plataforma B2B")
        app.setdefault("version", "v1.0")
        app.setdefault("base_datos", "")
        app.setdefault("hosting", "")
        app.setdefault("url_staging", "")
        app.setdefault("integraciones", "")
        app.setdefault("modelo_negocio", "")
        app["precio_referencia_usd"] = float(app.get("precio_referencia_usd") or 0.0)
        app.setdefault("publico_objetivo", "")
        app.setdefault("fecha_inicio", "")
        app.setdefault("fecha_lanzamiento", "")
        return app

    def guardar_app(self, app: dict[str, Any]) -> dict[str, Any]:
        ahora = _now()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO aplicaciones (
                    id, nombre, descripcion, estado, marca_id, stack, url_repo, url_produccion,
                    progreso_pct, prioridad, tareas_json, notas,
                    categoria, version, base_datos, hosting, url_staging, integraciones,
                    modulos_json, bitacora_json, modelo_negocio, precio_referencia_usd,
                    publico_objetivo, fecha_inicio, fecha_lanzamiento,
                    creado_en, actualizado_en
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    nombre = excluded.nombre, descripcion = excluded.descripcion, estado = excluded.estado,
                    marca_id = excluded.marca_id, stack = excluded.stack, url_repo = excluded.url_repo,
                    url_produccion = excluded.url_produccion, progreso_pct = excluded.progreso_pct,
                    prioridad = excluded.prioridad, tareas_json = excluded.tareas_json, notas = excluded.notas,
                    categoria = excluded.categoria, version = excluded.version, base_datos = excluded.base_datos,
                    hosting = excluded.hosting, url_staging = excluded.url_staging, integraciones = excluded.integraciones,
                    modulos_json = excluded.modulos_json, bitacora_json = excluded.bitacora_json,
                    modelo_negocio = excluded.modelo_negocio, precio_referencia_usd = excluded.precio_referencia_usd,
                    publico_objetivo = excluded.publico_objetivo, fecha_inicio = excluded.fecha_inicio,
                    fecha_lanzamiento = excluded.fecha_lanzamiento, actualizado_en = excluded.actualizado_en
                """,
                (
                    app["id"], app["nombre"], app.get("descripcion", ""), app.get("estado", "por_hacer"),
                    app.get("marca_id", ""), app.get("stack", ""), app.get("url_repo", ""), app.get("url_produccion", ""),
                    int(app.get("progreso_pct", 0)), app.get("prioridad", "media"),
                    json.dumps(app.get("tareas", []), ensure_ascii=False), app.get("notas", ""),
                    app.get("categoria", "SaaS / Plataforma B2B"), app.get("version", "v1.0"),
                    app.get("base_datos", ""), app.get("hosting", ""), app.get("url_staging", ""),
                    app.get("integraciones", ""),
                    json.dumps(app.get("modulos", []), ensure_ascii=False),
                    json.dumps(app.get("bitacora", []), ensure_ascii=False),
                    app.get("modelo_negocio", ""), float(app.get("precio_referencia_usd") or 0.0),
                    app.get("publico_objetivo", ""), app.get("fecha_inicio", ""), app.get("fecha_lanzamiento", ""),
                    ahora, ahora,
                ),
            )
            row = conn.execute("SELECT * FROM aplicaciones WHERE id = ?", (app["id"],)).fetchone()
        return self._row_to_app(row)

    def obtener_app(self, app_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM aplicaciones WHERE id = ?", (app_id,)).fetchone()
        return self._row_to_app(row) if row else None

    def listar_apps(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM aplicaciones ORDER BY actualizado_en DESC, rowid DESC").fetchall()
        return [self._row_to_app(r) for r in rows]

    def eliminar_app(self, app_id: str) -> bool:
        with self._connect() as conn:
            return conn.execute("DELETE FROM aplicaciones WHERE id = ?", (app_id,)).rowcount > 0

    # --- CLIENTES: FICHA TÉCNICA Y PAGOS ---
    def obtener_ficha(self, marca_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM clientes_fichas WHERE marca_id = ?", (marca_id,)).fetchone()
        if not row:
            return {
                "marca_id": marca_id, "fecha_inicio": "", "contacto_nombre": "", "contacto_cargo": "",
                "contacto_telefono": "", "contacto_email": "", "dia_pago": 0, "notas": "", "servicios": [],
            }
        ficha = dict(row)
        ficha["servicios"] = json.loads(ficha.pop("servicios_json") or "[]")
        return ficha

    def guardar_ficha(self, marca_id: str, datos: dict[str, Any]) -> dict[str, Any]:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO clientes_fichas (marca_id, fecha_inicio, contacto_nombre, contacto_cargo, contacto_telefono,
                    contacto_email, dia_pago, notas, servicios_json, actualizado_en)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(marca_id) DO UPDATE SET
                    fecha_inicio = excluded.fecha_inicio, contacto_nombre = excluded.contacto_nombre,
                    contacto_cargo = excluded.contacto_cargo, contacto_telefono = excluded.contacto_telefono,
                    contacto_email = excluded.contacto_email, dia_pago = excluded.dia_pago, notas = excluded.notas,
                    servicios_json = excluded.servicios_json, actualizado_en = excluded.actualizado_en
                """,
                (
                    marca_id,
                    datos.get("fecha_inicio", ""),
                    datos.get("contacto_nombre", ""),
                    datos.get("contacto_cargo", ""),
                    datos.get("contacto_telefono", ""),
                    datos.get("contacto_email", ""),
                    int(datos.get("dia_pago") or 0),
                    datos.get("notas", ""),
                    json.dumps(datos.get("servicios", []), ensure_ascii=False),
                    _now(),
                ),
            )
        return self.obtener_ficha(marca_id)

    def registrar_pago_cliente(self, pago: dict[str, Any]) -> dict[str, Any]:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO pagos_clientes (id, marca_id, periodo, monto_usd, metodo, nota, fecha_pago) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (pago["id"], pago["marca_id"], pago["periodo"], float(pago["monto_usd"]), pago.get("metodo", ""), pago.get("nota", ""), _now()),
            )
            row = conn.execute("SELECT * FROM pagos_clientes WHERE id = ?", (pago["id"],)).fetchone()
        return dict(row)

    def listar_pagos_cliente(self, marca_id: str, limite: int = 24) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM pagos_clientes WHERE marca_id = ? ORDER BY fecha_pago DESC, rowid DESC LIMIT ?",
                (marca_id, limite),
            ).fetchall()
        return [dict(r) for r in rows]

    # --- VENTAS ---
    def registrar_oportunidad(self, op: dict[str, Any]) -> dict[str, Any]:
        ahora = _now()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO oportunidades_ventas (
                    id, orden_id, marca_id, marca_nombre, cliente, canal,
                    oferta, guion_cierre, valor_estimado_usd, etapa, creado_en, actualizado_en
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    op["id"],
                    op.get("orden_id", "MANUAL"),
                    op["marca_id"],
                    op["marca_nombre"],
                    op["cliente"],
                    op["canal"],
                    op["oferta"],
                    op.get("guion_cierre", ""),
                    float(op["valor_estimado_usd"]),
                    op.get("etapa", "calificado"),
                    ahora,
                    ahora,
                ),
            )
            row = conn.execute("SELECT * FROM oportunidades_ventas WHERE id = ?", (op["id"],)).fetchone()
        return dict(row)

    def obtener_oportunidad(self, op_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM oportunidades_ventas WHERE id = ?", (op_id,)).fetchone()
        return dict(row) if row else None

    def listar_oportunidades(self, marca_id: str | None = None, limite: int = 80) -> list[dict[str, Any]]:
        query = "SELECT * FROM oportunidades_ventas WHERE 1=1"
        params: list[Any] = []
        if marca_id and marca_id != "todas":
            query += " AND marca_id = ?"
            params.append(marca_id)
        query += " ORDER BY creado_en DESC, rowid DESC LIMIT ?"
        params.append(limite)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def actualizar_etapa_oportunidad(self, op_id: str, etapa: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE oportunidades_ventas SET etapa = ?, actualizado_en = ? WHERE id = ?",
                (etapa, _now(), op_id),
            )
            row = conn.execute("SELECT * FROM oportunidades_ventas WHERE id = ?", (op_id,)).fetchone()
        return dict(row) if row else None

    def resumen_ventas(self) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT etapa, COUNT(*) as total, SUM(valor_estimado_usd) as monto
                FROM oportunidades_ventas
                GROUP BY etapa
                """
            ).fetchall()
        pipeline = 0.0
        cerrado = 0.0
        abiertas = 0
        ganadas = 0
        for r in rows:
            monto = float(r["monto"] or 0.0)
            cnt = int(r["total"] or 0)
            if r["etapa"] == "cerrada_ganada":
                cerrado += monto
                ganadas += cnt
            elif r["etapa"] != "perdida":
                pipeline += monto
                abiertas += cnt
        return {
            "abiertas": abiertas,
            "ganadas": ganadas,
            "pipeline_usd": round(pipeline, 2),
            "cerrado_usd": round(cerrado, 2),
        }

    # --- TELEMETRÍA ---
    def registrar_telemetria(
        self,
        agente: str,
        mensaje: str,
        marca_id: str = "",
        nivel: str = "info",
        departamento: str = "gerencia",
    ) -> dict[str, Any]:
        ahora = _now()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO telemetria (agente, departamento, marca_id, nivel, mensaje, creado_en)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (agente, departamento, marca_id, nivel, mensaje, ahora),
            )
            log_id = cursor.lastrowid
        return {
            "id": log_id,
            "agente": agente,
            "departamento": departamento,
            "marca_id": marca_id,
            "nivel": nivel,
            "mensaje": mensaje,
            "creado_en": ahora,
        }

    def listar_telemetria(self, limite: int = 80) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM telemetria ORDER BY id DESC LIMIT ?",
                (limite,),
            ).fetchall()
        return [dict(r) for r in reversed(rows)]

    def resumen_hoy(self) -> dict[str, Any]:
        hoy = datetime.now().strftime("%Y-%m-%d")
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT marca_id, tipo, estado, COUNT(*) as total
                FROM piezas
                WHERE creado_en LIKE ? AND estado != 'descartado'
                GROUP BY marca_id, tipo, estado
                """,
                (f"{hoy}%",),
            ).fetchall()

        por_marca: dict[str, dict[str, int]] = {}
        totales = {
            "reels": 0,
            "posts": 0,
            "carruseles": 0,
            "historias": 0,
            "pendientes": 0,
            "programadas": 0,
            "autorizadas": 0,
            "publicadas": 0,
        }

        for r in rows:
            mid = r["marca_id"]
            if mid not in por_marca:
                por_marca[mid] = {"reels": 0, "posts": 0, "carruseles": 0, "historias": 0, "pendientes": 0, "programadas": 0, "publicadas": 0}
            count = int(r["total"])
            clave_tipo = {"reel": "reels", "post": "posts", "carrusel": "carruseles", "historia": "historias"}.get(r["tipo"], "posts")
            por_marca[mid][clave_tipo] += count
            totales[clave_tipo] += count

            if r["estado"] == "pendiente_autorizacion":
                por_marca[mid]["pendientes"] += count
                totales["pendientes"] += count
            elif r["estado"] == "programado":
                por_marca[mid]["programadas"] += count
                totales["programadas"] += count
            elif r["estado"] == "autorizado":
                totales["autorizadas"] += count
            elif r["estado"] == "publicado":
                por_marca[mid]["publicadas"] += count
                totales["publicadas"] += count

        # Contadores globales de pendientes y programadas (incluyen piezas agendadas para mañana)
        with self._connect() as conn:
            totales["pendientes"] = int(
                conn.execute("SELECT COUNT(*) FROM piezas WHERE estado = 'pendiente_autorizacion'").fetchone()[0]
            )
            totales["programadas"] = int(
                conn.execute("SELECT COUNT(*) FROM piezas WHERE estado = 'programado'").fetchone()[0]
            )

        return {"fecha": hoy, "totales": totales, "por_marca": por_marca}
