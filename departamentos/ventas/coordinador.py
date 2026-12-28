from __future__ import annotations

import asyncio
import uuid
from typing import Any

EMBUDO_POR_MARCA: dict[str, dict[str, Any]] = {
    "servigrua_las_mercedes": {
        "canal_principal": "WhatsApp 24h (0414-6369723)",
        "ticket_promedio_usd": 85.0,
        "oferta": "Auxilio vial inmediato y traslado nacional en plataforma",
        "guion_cierre": "Hola, somos Servigrúa Las Mercedes 24h. Envíanos tu ubicación y tipo de vehículo para cotizar y despachar unidad de inmediato.",
    },
    "la_clinica_del_ring": {
        "canal_principal": "Instagram DM / WhatsApp Taller",
        "ticket_promedio_usd": 140.0,
        "oferta": "Rectificación, diamantado y pintura personalizada de rines",
        "guion_cierre": "Envíanos foto de tus rines y medida; te damos diagnóstico y presupuesto exacto hoy mismo en La Clínica del Ring.",
    },
    "abba_import": {
        "canal_principal": "WhatsApp Catálogo / DM",
        "ticket_promedio_usd": 195.0,
        "oferta": "Lotes importados garantizados con despacho nacional",
        "guion_cierre": "Tenemos inventario disponible en ABBA Import CA. Indícanos cantidad y ciudad para reservar tu pedido hoy.",
    },
    "legatix": {
        "canal_principal": "Agenda Ejecutiva / DM",
        "ticket_promedio_usd": 650.0,
        "oferta": "Implementación de sistemas y estándar empresarial Legatix",
        "guion_cierre": "En Legatix definimos el estándar definitivo de tu operación. Agendemos una sesión diagnóstica de 20 minutos.",
    },
    "javier_castellano": {
        "canal_principal": "DM Directo / Mentoría Ejecutiva",
        "ticket_promedio_usd": 300.0,
        "oferta": "Asesoría estratégica, negocios y automatización con IA",
        "guion_cierre": "Gracias por escribirle a Javier Castellano. Cuéntanos tu proyecto principal para evaluar la mejor ruta de trabajo.",
    },
}


class CoordinadorVentas:
    """Coordinador del Departamento de Ventas: recibe directivas de Gerencia y gestiona oportunidades comerciales."""

    nombre = "Coordinador de Ventas"
    departamento = "ventas"
    clave = "coord_ventas"

    async def activar_campana_comercial(
        self,
        marca: dict[str, Any],
        instruccion: str,
        orden_id: str,
    ) -> dict[str, Any]:
        await asyncio.sleep(0.35)
        perfil = EMBUDO_POR_MARCA.get(
            marca["id"],
            {
                "canal_principal": "WhatsApp / Instagram DM",
                "ticket_promedio_usd": 120.0,
                "oferta": f"Propuesta comercial {marca['nombre']}",
                "guion_cierre": f"Hola, gracias por contactar a {marca['nombre']}. ¿Cómo podemos ayudarte hoy?",
            },
        )
        return {
            "id": f"VTA-{uuid.uuid4().hex[:8].upper()}",
            "orden_id": orden_id,
            "marca_id": marca["id"],
            "marca_nombre": marca["nombre"],
            "cliente": f"Lead orgánico · {marca['nombre']}",
            "canal": perfil["canal_principal"],
            "oferta": f"{perfil['oferta']} ({instruccion[:45]})" if instruccion else perfil["oferta"],
            "guion_cierre": perfil["guion_cierre"],
            "valor_estimado_usd": float(perfil["ticket_promedio_usd"]),
            "etapa": "calificado",
        }

    def crear_oportunidad_manual(
        self,
        marca: dict[str, Any],
        cliente: str,
        canal: str,
        oferta: str,
        valor_estimado_usd: float,
    ) -> dict[str, Any]:
        return {
            "id": f"VTA-{uuid.uuid4().hex[:8].upper()}",
            "orden_id": "MANUAL",
            "marca_id": marca["id"],
            "marca_nombre": marca["nombre"],
            "cliente": cliente.strip() or f"Prospecto {marca['nombre']}",
            "canal": canal.strip() or "Instagram / WhatsApp",
            "oferta": oferta.strip() or f"Servicio {marca['nombre']}",
            "guion_cierre": "Seguimiento comercial directo activado por Coordinador de Ventas.",
            "valor_estimado_usd": round(abs(float(valor_estimado_usd)), 2),
            "etapa": "calificado",
        }
