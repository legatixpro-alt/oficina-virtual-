from __future__ import annotations

from typing import Any


def _simular_meses(deudas: list[dict[str, Any]], presupuesto: float) -> int | None:
    """Meses estimados para quedar libre de deudas pagando `presupuesto` al mes (mínimos primero, luego avalancha)."""
    ds = [
        {"saldo": float(d["saldo"]), "tasa": float(d.get("tasa_pct", 0)), "minima": float(d.get("cuota_minima", 0))}
        for d in deudas
        if d["saldo"] > 0
    ]
    if not ds:
        return 0
    if presupuesto <= 0:
        return None
    for mes in range(1, 601):
        for d in ds:
            d["saldo"] += d["saldo"] * d["tasa"] / 1200
        bolsa = presupuesto
        for d in ds:
            pago = min(d["minima"], d["saldo"], bolsa)
            d["saldo"] -= pago
            bolsa -= pago
        for d in sorted(ds, key=lambda x: (-x["tasa"], x["saldo"])):
            pago = min(d["saldo"], bolsa)
            d["saldo"] -= pago
            bolsa -= pago
        if all(d["saldo"] <= 0.01 for d in ds):
            return mes
    return None


def plan_pago(
    ingreso_mes: float,
    gastos_mes: float,
    deudas: list[dict[str, Any]],
    reserva_pct: float = 0.10,
) -> dict[str, Any]:
    """Plan recomendado: cubre cuotas mínimas por fecha de vencimiento y aplica el excedente a la deuda más cara (avalancha)."""
    activas = [d for d in deudas if float(d["saldo"]) > 0]
    deuda_total = round(sum(float(d["saldo"]) for d in activas), 2)
    minimas_total = round(sum(min(float(d["cuota_minima"]), float(d["saldo"])) for d in activas), 2)
    disponible = round(max(0.0, ingreso_mes - gastos_mes), 2)
    reserva = round(disponible * reserva_pct, 2)
    para_deudas = round(disponible - reserva, 2)

    alertas: list[str] = []
    recomendaciones: list[str] = []
    pagos: dict[str, dict[str, Any]] = {}
    restante = para_deudas

    for d in sorted(activas, key=lambda x: int(x.get("dia_pago", 30))):
        minimo = round(min(float(d["cuota_minima"]), float(d["saldo"])), 2)
        pago = round(min(minimo, restante), 2)
        restante = round(restante - pago, 2)
        pagos[d["id"]] = {
            "id": d["id"],
            "acreedor": d["acreedor"],
            "concepto": d["concepto"],
            "dia_pago": int(d.get("dia_pago", 30)),
            "tasa_pct": float(d.get("tasa_pct", 0)),
            "pago_minimo": pago,
            "pago_extra": 0.0,
            "saldo": float(d["saldo"]),
        }
        if pago < minimo:
            alertas.append(
                f"No alcanza para la cuota mínima de {d['acreedor']} (faltan ${minimo - pago:.2f}). "
                "Contacta al acreedor para reestructurar o negociar la fecha."
            )

    objetivo = None
    for d in sorted(activas, key=lambda x: (-float(x.get("tasa_pct", 0)), float(x["saldo"]))):
        p = pagos[d["id"]]
        capacidad = round(float(d["saldo"]) - p["pago_minimo"], 2)
        extra = round(min(capacidad, restante), 2)
        if extra > 0:
            p["pago_extra"] = extra
            restante = round(restante - extra, 2)
            objetivo = objetivo or d

    ahorro = round(reserva + max(0.0, restante), 2)
    meses = _simular_meses(deudas, para_deudas)

    if not activas:
        recomendaciones.append("No tienes deudas activas: destina tu disponible a ahorro e inversión.")
    else:
        if disponible <= 0:
            alertas.append("Tus gastos igualan o superan tus ingresos este mes: no hay margen para pagar deudas.")
            recomendaciones.append("Reduce gastos no esenciales o aumenta ingresos antes de asumir nuevas deudas.")
        if objetivo:
            tasa_obj = float(objetivo.get("tasa_pct", 0))
            if tasa_obj > 0:
                recomendaciones.append(
                    f"Estrategia avalancha: paga primero el extra a {objetivo['acreedor']} "
                    f"({tasa_obj:.1f}% anual), la deuda más cara."
                )
            else:
                recomendaciones.append(
                    f"Estrategia bola de nieve (0% de interés): aplica el extra primero a {objetivo['acreedor']} "
                    f"(${float(objetivo['saldo']):.2f}) para liquidar saldos menores cuanto antes."
                )
        recomendaciones.append("Paga siempre las cuotas mínimas antes de la fecha de vencimiento para evitar mora.")
        recomendaciones.append(f"Mantén una reserva de emergencia: ${reserva:.2f} este mes ({int(reserva_pct * 100)}% de tu disponible).")
        if meses is not None and meses > 0:
            recomendaciones.append(f"Con este ritmo quedarías libre de deudas en aproximadamente {meses} mes(es).")
        elif activas:
            alertas.append("Con el presupuesto actual no se alcanza a cubrir el crecimiento de intereses.")

    return {
        "ingreso_mes": round(ingreso_mes, 2),
        "gastos_mes": round(gastos_mes, 2),
        "disponible": disponible,
        "reserva": reserva,
        "para_deudas": para_deudas,
        "deuda_total": deuda_total,
        "minimas_total": minimas_total,
        "pagos": list(pagos.values()),
        "ahorro_sugerido": ahorro,
        "meses_libre_deuda": meses,
        "alertas": alertas,
        "recomendaciones": recomendaciones,
    }
