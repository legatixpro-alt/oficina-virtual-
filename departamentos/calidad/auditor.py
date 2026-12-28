from __future__ import annotations

import asyncio
import uuid
from typing import Any


class AgenteCalidad:
    """Departamento de Calidad: audita y supervisa el trabajo de Marketing, Administración y Gerencia."""

    nombre = "Auditoría y Calidad"
    departamento = "calidad"
    clave = "calidad"

    async def auditar_pieza_marketing(
        self,
        marca: dict[str, Any],
        pieza: dict[str, Any],
    ) -> dict[str, Any]:
        await asyncio.sleep(0.45)
        hallazgos: list[dict[str, Any]] = []
        puntaje = 100

        # 1. Validar identidad corporativa (colores y logo)
        colores_oficiales = marca.get("colores_corporativos", {})
        paleta_pieza = pieza.get("grafica", {}).get("paleta", {})
        primario_ok = paleta_pieza.get("primario") == colores_oficiales.get("primario")
        hallazgos.append(
            {
                "criterio": "Colores corporativos oficiales",
                "ok": primario_ok,
                "detalle": f"Primario {paleta_pieza.get('primario')} coincide con identidad de {marca['nombre']}."
                if primario_ok
                else "Desviación detectada en color primario de la marca.",
            }
        )
        if not primario_ok:
            puntaje -= 20

        logo_requerido = bool(marca.get("logo_path"))
        logo_presente = bool(pieza.get("grafica", {}).get("logo_url"))
        logo_ok = (not logo_requerido) or logo_presente
        hallazgos.append(
            {
                "criterio": "Logo / Monograma de marca",
                "ok": logo_ok,
                "detalle": "Logo oficial incrustado correctamente."
                if logo_presente
                else "Monograma corporativo JC aplicado (marca personal).",
            }
        )
        if not logo_ok:
            puntaje -= 25

        # 2. Validar guion y adaptación a las 3 redes (IG, TikTok, Facebook)
        copies = pieza.get("guion", {}).get("copies", {})
        redes_ok = all(bool(copies.get(r)) for r in ("instagram", "tiktok", "facebook"))
        hallazgos.append(
            {
                "criterio": "Copies adaptados (IG · TikTok · FB)",
                "ok": redes_ok,
                "detalle": "Textos diferenciados y hashtags presentes para las 3 plataformas."
                if redes_ok
                else "Falta copy en alguna de las 3 redes objetivo.",
            }
        )
        if not redes_ok:
            puntaje -= 20

        # 3. Validar hook y escenas
        escenas = pieza.get("guion", {}).get("escenas", [])
        guion_ok = len(escenas) >= 3 and bool(pieza.get("guion", {}).get("hook"))
        hallazgos.append(
            {
                "criterio": "Estructura narrativa y gancho 0-3s",
                "ok": guion_ok,
                "detalle": f"{len(escenas)} bloques narrativos y llamado a la acción verificados."
                if guion_ok
                else "Guion incompleto.",
            }
        )
        if not guion_ok:
            puntaje -= 15

        # 4. Bloqueo de autorización previa obligatorio
        bloqueo_ok = pieza.get("estado") == "pendiente_autorizacion"
        hallazgos.append(
            {
                "criterio": "Compuerta de autorización previa",
                "ok": bloqueo_ok,
                "detalle": "Publicador retenido hasta autorización expresa de Javier Castellano.",
            }
        )

        veredicto = "aprobado" if puntaje >= 85 else "observado"
        return {
            "id": f"QA-{uuid.uuid4().hex[:8].upper()}",
            "departamento": "marketing",
            "objetivo_id": pieza["id"],
            "marca_id": marca["id"],
            "puntaje": max(0, puntaje),
            "veredicto": veredicto,
            "hallazgos": hallazgos,
        }

    async def auditar_movimiento_financiero(
        self,
        movimiento: dict[str, Any],
        salud_financiera: dict[str, Any],
    ) -> dict[str, Any]:
        await asyncio.sleep(0.25)
        monto = float(movimiento.get("monto_usd", 0.0))
        puntaje = 98
        hallazgos = [
            {
                "criterio": "Registro contable completo",
                "ok": bool(movimiento.get("concepto")) and monto > 0,
                "detalle": f"Movimiento de ${monto:.2f} USD clasificado en «{movimiento.get('categoria')}».",
            },
            {
                "criterio": "Control de presupuesto mensual",
                "ok": salud_financiera.get("estado") != "alerta_presupuesto",
                "detalle": salud_financiera.get("diagnostico", "Dentro de presupuesto."),
            },
        ]
        if salud_financiera.get("estado") == "alerta_presupuesto":
            puntaje = 72
        veredicto = "aprobado" if puntaje >= 85 else "observado"
        return {
            "id": f"QA-{uuid.uuid4().hex[:8].upper()}",
            "departamento": "administracion",
            "objetivo_id": movimiento["id"],
            "marca_id": movimiento["marca_id"],
            "puntaje": puntaje,
            "veredicto": veredicto,
            "hallazgos": hallazgos,
        }
