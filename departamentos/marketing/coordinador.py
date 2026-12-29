from __future__ import annotations

import asyncio
from typing import Any

from departamentos.marketing.graficas import AgenteGraficas
from departamentos.marketing.guionista import AgenteGuionista
from departamentos.marketing.productor import AgenteProductorVideo
from departamentos.marketing.publicador import AgentePublicador
from departamentos.marketing.tendencias import AgenteTendencias


class CoordinadorMarketing:
    """Coordinador del Departamento de Marketing: recibe órdenes de Gerencia y dirige a los especialistas."""

    nombre = "Coordinador de Marketing"
    departamento = "marketing"
    clave = "coord_marketing"

    def __init__(self) -> None:
        self.tendencias = AgenteTendencias()
        self.guionista = AgenteGuionista()
        self.graficas = AgenteGraficas()
        self.productor = AgenteProductorVideo()
        self.publicador = AgentePublicador()

    async def preparar_brief_operativo(
        self,
        marca: dict[str, Any],
        instruccion: str,
        lote_tipos: list[str],
    ) -> dict[str, Any]:
        await asyncio.sleep(0.25)
        reels = sum(1 for t in lote_tipos if t == "reel")
        posts = sum(1 for t in lote_tipos if t == "post")
        carruseles = sum(1 for t in lote_tipos if t == "carrusel")
        historias = sum(1 for t in lote_tipos if t == "historia")
        partes = [
            f"{n} {nombre}" for n, nombre in ((reels, "Reel(s)"), (posts, "Post(s)"), (carruseles, "Carrusel(es)"), (historias, "Historia(s)")) if n
        ]
        return {
            "marca_id": marca["id"],
            "marca_nombre": marca["nombre"],
            "reels_asignados": reels,
            "posts_asignados": posts,
            "carruseles_asignados": carruseles,
            "historias_asignadas": historias,
            "resumen_formatos": ", ".join(partes),
            "instruccion_gerencia": instruccion,
            "cadena_especialistas": [
                "1. Investigador de Tendencias",
                "2. Guionista (IG · TikTok · FB)",
                "3. Creador de Gráficas (Logo + Colores Oficiales)",
                "4. Auditoría de Calidad -> Compuerta Javier -> Publicador",
            ],
        }
