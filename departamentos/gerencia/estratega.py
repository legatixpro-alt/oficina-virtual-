from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any


class AgenteGerencia:
    """Departamento de Gerencia: fija dirección estratégica, prioridades y coordina Marketing, Administración y Calidad."""

    nombre = "Gerencia General"
    departamento = "gerencia"
    clave = "director"

    async def planificar_orden(
        self,
        instruccion: str,
        marcas_objetivo: list[dict[str, Any]],
        lote_tipos: list[str],
        resumen_financiero: dict[str, Any],
    ) -> dict[str, Any]:
        await asyncio.sleep(0.35)
        total_piezas = len(marcas_objetivo) * len(lote_tipos)
        costo_ia_estimado = round(total_piezas * 0.04, 2)
        prioridad = "ALTA" if len(marcas_objetivo) >= 3 or "urgent" in instruccion.lower() else "NORMAL"

        directivas = [
            f"Marketing: producir {len(lote_tipos)} pieza(s) por marca respetando identidad oficial y logos.",
            f"Administración: reservar costo operativo estimado (${costo_ia_estimado:.2f} USD en tokens/IA) y vigilar presupuestos.",
            "Calidad: auditar 100% de las piezas (paleta, guion y copies) antes de pasarlas a autorización de Javier Castellano.",
        ]

        return {
            "fecha": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "prioridad": prioridad,
            "objetivo_estrategico": instruccion,
            "marcas_asignadas": [m["nombre"] for m in marcas_objetivo],
            "total_piezas": total_piezas,
            "costo_operativo_estimado_usd": costo_ia_estimado,
            "balance_oficina_actual_usd": resumen_financiero.get("balance_neto", 0.0),
            "directivas": directivas,
        }

    def generar_tablero_ejecutivo(
        self,
        resumen_hoy: dict[str, Any],
        resumen_financiero: dict[str, Any],
        resumen_calidad: dict[str, Any],
        ordenes: list[dict[str, Any]],
        meta: int = 25,
    ) -> dict[str, Any]:
        totales = resumen_hoy.get("totales", {})
        piezas_hoy = sum(int(totales.get(k, 0)) for k in ("reels", "posts", "carruseles", "historias"))
        cumplimiento_pct = min(100, round((piezas_hoy / max(meta, 1)) * 100)) if piezas_hoy else 0

        alertas: list[str] = []
        if totales.get("pendientes", 0) > 0:
            alertas.append(f"{totales['pendientes']} pieza(s) esperan autorización de Javier Castellano para emitir.")
        for mid, fin in resumen_financiero.get("por_marca", {}).items():
            if fin.get("uso_pct", 0) >= 85:
                alertas.append(f"Presupuesto de {mid} al {fin['uso_pct']}% de uso.")
        if resumen_calidad.get("observadas", 0) > 0:
            alertas.append(f"Calidad registró {resumen_calidad['observadas']} observación(es) bajo seguimiento.")

        if not alertas:
            alertas.append("Operación estable en todos los departamentos. Sin desviaciones.")

        return {
            "cumplimiento_diario_pct": cumplimiento_pct,
            "piezas_generadas_hoy": piezas_hoy,
            "meta_diaria": meta,
            "indice_calidad": resumen_calidad.get("promedio", 0.0),
            "balance_neto_usd": resumen_financiero.get("balance_neto", 0.0),
            "ordenes_recientes": ordenes[:6],
            "alertas_estrategicas": alertas,
        }
