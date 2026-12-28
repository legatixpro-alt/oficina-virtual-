from __future__ import annotations

import asyncio
import uuid
from typing import Any


class AgenteAdministracion:
    """Departamento de Administración: controla finanzas, ingresos, gastos y presupuestos por marca."""

    nombre = "Administración y Finanzas"
    departamento = "administracion"
    clave = "administracion"

    async def registrar_costo_produccion(
        self,
        marca: dict[str, Any],
        tipo_pieza: str,
        pieza_id: str,
    ) -> dict[str, Any]:
        await asyncio.sleep(0.25)
        costo = 0.05 if tipo_pieza == "reel" else 0.03
        return {
            "id": f"FIN-{uuid.uuid4().hex[:8].upper()}",
            "marca_id": marca["id"],
            "marca_nombre": marca["nombre"],
            "tipo": "gasto",
            "categoria": "Operación IA / Marketing",
            "concepto": f"Consumo estimado de agentes ({tipo_pieza.upper()} · {pieza_id})",
            "monto_usd": costo,
            "estado": "verificado",
            "origen": "automatico_marketing",
        }

    def crear_movimiento_manual(
        self,
        marca: dict[str, Any],
        tipo: str,
        categoria: str,
        concepto: str,
        monto_usd: float,
    ) -> dict[str, Any]:
        tipo_limpio = "ingreso" if tipo.lower() == "ingreso" else "gasto"
        return {
            "id": f"FIN-{uuid.uuid4().hex[:8].upper()}",
            "marca_id": marca["id"],
            "marca_nombre": marca["nombre"],
            "tipo": tipo_limpio,
            "categoria": categoria.strip() or ("Ventas / Servicios" if tipo_limpio == "ingreso" else "Gasto Operativo"),
            "concepto": concepto.strip(),
            "monto_usd": round(abs(float(monto_usd)), 2),
            "estado": "registrado",
            "origen": "manual_usuario",
        }

    async def evaluar_salud_financiera(
        self,
        marca: dict[str, Any],
        resumen_fin: dict[str, Any],
    ) -> dict[str, Any]:
        await asyncio.sleep(0.2)
        datos = resumen_fin.get("por_marca", {}).get(marca["id"], {})
        presupuesto = float(datos.get("presupuesto", marca.get("presupuesto_mensual_usd", 400)))
        gastos = float(datos.get("gastos", 0.0))
        ingresos = float(datos.get("ingresos", 0.0))
        uso_pct = round((gastos / presupuesto) * 100, 1) if presupuesto > 0 else 0.0

        if uso_pct >= 90:
            estado = "alerta_presupuesto"
            diagnostico = f"Gasto al {uso_pct}% del presupuesto mensual (${gastos:.2f}/${presupuesto:.2f})."
        elif uso_pct >= 70:
            estado = "precaucion"
            diagnostico = f"Consumo moderado-alto ({uso_pct}%). Mantener control en pauta."
        else:
            estado = "saludable"
            diagnostico = f"Presupuesto bajo control ({uso_pct}% utilizado · Balance ${ingresos - gastos:.2f})."

        return {
            "marca_id": marca["id"],
            "estado": estado,
            "uso_pct": uso_pct,
            "diagnostico": diagnostico,
        }
