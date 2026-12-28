from __future__ import annotations

import calendar
from datetime import date
from typing import Any

CLIENTES_IDS = ["servigrua_las_mercedes", "la_clinica_del_ring", "abba_import"]


def _fecha_venc(anio: int, mes: int, dia: int) -> date:
    ultimo = calendar.monthrange(anio, mes)[1]
    return date(anio, mes, min(max(dia, 1), ultimo))


def calcular_estado_pago(ficha: dict[str, Any], pagos: list[dict[str, Any]], hoy: date | None = None) -> dict[str, Any]:
    """Estado de la mensualidad de un cliente: monto, próximo vencimiento y si está al día."""
    hoy = hoy or date.today()
    mensualidad = round(sum(float(s["monto_usd"]) for s in ficha.get("servicios", [])), 2)
    dia = int(ficha.get("dia_pago") or 0)
    periodo = hoy.strftime("%Y-%m")
    pagado_mes = round(sum(float(p["monto_usd"]) for p in pagos if p["periodo"] == periodo), 2)

    base = {"mensualidad_usd": mensualidad, "pagado_mes_usd": pagado_mes, "periodo": periodo}
    if not dia or mensualidad <= 0:
        return {**base, "estado": "sin_configurar", "proximo_vencimiento": None, "dias_restantes": None}

    if pagado_mes >= mensualidad - 0.005:
        anio, mes = (hoy.year + 1, 1) if hoy.month == 12 else (hoy.year, hoy.month + 1)
        proximo = _fecha_venc(anio, mes, dia)
        estado = "al_dia"
    else:
        proximo = _fecha_venc(hoy.year, hoy.month, dia)
        dias = (proximo - hoy).days
        estado = "vencido" if dias < 0 else ("por_vencer" if dias <= 5 else "pendiente")

    return {
        **base,
        "estado": estado,
        "proximo_vencimiento": proximo.isoformat(),
        "dias_restantes": (proximo - hoy).days,
        "saldo_mes_usd": round(max(0.0, mensualidad - pagado_mes), 2),
    }


def antiguedad_meses(fecha_inicio: str | None, hoy: date | None = None) -> int | None:
    if not fecha_inicio:
        return None
    hoy = hoy or date.today()
    try:
        d = date.fromisoformat(fecha_inicio)
    except ValueError:
        return None
    return max(0, (hoy.year - d.year) * 12 + hoy.month - d.month)
