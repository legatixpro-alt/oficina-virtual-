from __future__ import annotations

import asyncio
from typing import Any

# Base de inteligencia sectorial lista para complementarse con búsqueda web / LLM en vivo
TENDENCIAS_POR_MARCA: dict[str, list[dict[str, Any]]] = {
    "servigrua_las_mercedes": [
        {
            "tema": "Rescate real en 30 segundos en el occidente del país (POV nocturno 24/7)",
            "angulo": "Mostrar la rapidez de respuesta en carretera con la Unidad 02 y seguridad total del vehículo sobre plataforma en todo el occidente.",
            "formato_viral": "POV nocturno con corte rápido + subtítulos palabra por palabra de alto contraste",
            "hashtags": ["#ServigruaLasMercedes", "#Gruas24Horas", "#AuxilioVial", "#Occidente", "#Venezuela"],
            "score_tendencia": 95,
        },
        {
            "tema": "3 errores que dañan tu caja automática al remolcar mal en carretera",
            "angulo": "Educación vial de alto guardado que posiciona a Servigrúa como el auxilio seguro en todo el occidente del país.",
            "formato_viral": "Lista rápida 3 puntos + comparación visual correcta vs incorrecta en plataforma",
            "hashtags": ["#TipsAutomotrices", "#GruaPlataforma", "#ServigruaLasMercedes", "#SeguridadVial"],
            "score_tendencia": 92,
        },
        {
            "tema": "Traslado de vehículos en todo el occidente sin estrés",
            "angulo": "Demostración visual de carga asegurada con eslingas en la Chevrolet Unidad 02 y entrega puerta a puerta en el occidente.",
            "formato_viral": "Timelapse de carga + ruta por el occidente + CTA directo a WhatsApp",
            "hashtags": ["#TrasladoVehicular", "#GruasVenezuela", "#ServigruaLasMercedes", "#24Horas"],
            "score_tendencia": 90,
        },
    ],
    "la_clinica_del_ring": [
        {
            "tema": "Antes y después extremo: rin de carro, camión o moto rescatado de golpe fuerte",
            "angulo": "Satisfacción visual inmediata mostrando restauración, reparación y adaptación de precisión para carros, camiones y motocicletas.",
            "formato_viral": "Transición antes/después al golpe del beat + zoom al acabado perfecto",
            "hashtags": ["#LaClinicaDelRing", "#RestauracionDeRines", "#RinesCarrosMotosCamiones", "#Rectificacion"],
            "score_tendencia": 97,
        },
        {
            "tema": "¿Tu carro, moto o camión vibra al rodar? Así reparamos y adaptamos el rin",
            "angulo": "Diagnóstico técnico directo en taller para clientes que necesitan reparar o adaptar sus rines hoy mismo.",
            "formato_viral": "Gancho de problema común + proceso real en máquina de precisión",
            "hashtags": ["#ReparacionDeRines", "#AdaptacionDeRines", "#LaClinicaDelRing", "#TallerAutomotriz"],
            "score_tendencia": 93,
        },
        {
            "tema": "Adaptación de rines a medida: de carros deportivos a camiones y motocicletas",
            "angulo": "Mostrar versatilidad real del taller restaurando y adaptando distintos tipos de vehículos para disparar consultas.",
            "formato_viral": "Reel comparativo 3 vehículos en 30 segundos + pregunta directa en comentarios",
            "hashtags": ["#RinesPersonalizados", "#LaClinicaDelRing", "#Motos", "#Camiones", "#Autos"],
            "score_tendencia": 94,
        },
    ],
    "abba_import": [
        {
            "tema": "Recorrido relámpago: 5 hallazgos de hogar, ferretería y quincallería que te resuelven el día",
            "angulo": "Mostrar la variedad real de ABBA Import como tienda por departamentos de sector popular donde encuentras todo en un solo lugar.",
            "formato_viral": "Recorrido dinámico por pasillos + subtítulos rápidos + pregunta de cuál departamento visitas primero",
            "hashtags": ["#ABBAImport", "#TiendaPorDepartamentos", "#Hogar", "#Ferreteria", "#Quincalleria"],
            "score_tendencia": 95,
        },
        {
            "tema": "Reto de 30 segundos en juguetería y hogar: lo más buscado de la semana",
            "angulo": "Formato viral de 'qué te llevas hoy' para familias y compradores del sector popular buscando variedad y soluciones prácticas.",
            "formato_viral": "Presentador recorriendo estantes + cortes rápidos + encuesta en comentarios",
            "hashtags": ["#ABBAImportCA", "#Jugueteria", "#Hogar", "#ComprasInteligentes", "#SectorPopular"],
            "score_tendencia": 93,
        },
        {
            "tema": "De ferretería a quincallería en 10 pasos: todo lo que necesitas sin dar vueltas",
            "angulo": "Posicionar a ABBA Import como la mega tienda popular donde resuelves reparaciones, detalles, regalos y artículos del hogar.",
            "formato_viral": "Transición rápida entre los 4 departamentos (Quincallería, Ferretería, Juguetería y Hogar)",
            "hashtags": ["#ABBAImport", "#Ferreteria", "#Quincalleria", "#Jugueteria", "#Hogar"],
            "score_tendencia": 91,
        },
    ],
    "legatix": [
        {
            "tema": "Cómo automatizar tu comercio, finca o clínica sin caos con software a medida",
            "angulo": "Presentar el ecosistema Legatix (Comerc, Agro, Med y Public) resolviendo cuellos de botella reales en empresas.",
            "formato_viral": "Gancho B2B directo + demo visual de 4 industrias + CTA comenta 'SISTEMA'",
            "hashtags": ["#Legatix", "#AutomatizacionB2B", "#SoftwareEmpresarial", "#ElEstandarDefinitivo"],
            "score_tendencia": 96,
        },
        {
            "tema": "Por qué los comercios y clínicas que automatizan escalan más rápido (Legatix Comerc & Med)",
            "angulo": "Contraste entre llevar inventarios, cajas o pacientes a mano vs operar con infraestructura digital de grado bancario.",
            "formato_viral": "Comparativa 'Antes manual vs Con Legatix' + narrativa ejecutiva en oro/negro",
            "hashtags": ["#LegatixComerc", "#LegatixMed", "#TransformacionDigital", "#SoftwareB2B"],
            "score_tendencia": 95,
        },
        {
            "tema": "Del campo a la web: trazabilidad rural (Legatix Agro) y presencia digital (Legatix Public)",
            "angulo": "Autoridad tecnológica mostrando soluciones reales para productoras agropecuarias y diseño web corporativo.",
            "formato_viral": "Carrusel/Reel de autoridad ejecutiva + guardado para dueños de negocio",
            "hashtags": ["#LegatixAgro", "#LegatixPublic", "#Legatix", "#InnovacionEmpresarial"],
            "score_tendencia": 92,
        },
    ],
    "javier_castellano": [
        {
            "tema": "Cómo dirijo 4 empresas usando mi propia oficina de agentes IA",
            "angulo": "Historia real en primera persona mostrando liderazgo moderno, control y productividad.",
            "formato_viral": "Cámara frontal directa + capturas reales del centro de comando",
            "hashtags": ["#JavierCastellano", "#Emprendimiento", "#Liderazgo", "#AgentesIA", "#Negocios"],
            "score_tendencia": 96,
        },
        {
            "tema": "La lección más cara al escalar un equipo (y cómo la resolví)",
            "angulo": "Storytelling honesto de fundador que construye confianza y comunidad orgánica.",
            "formato_viral": "Gancho confesional 0-3s + 3 aprendizajes aplicables hoy",
            "hashtags": ["#JavierCastellano", "#MarcaPersonal", "#MentalidadEmpresarial", "#Crecimiento"],
            "score_tendencia": 93,
        },
        {
            "tema": "Mi rutina de decisión en 15 minutos antes de aprobar campañas",
            "angulo": "Framework práctico de control ejecutivo (autorización previa y estándares de calidad).",
            "formato_viral": "Guía paso a paso en pantalla con paleta azul rey y dorado",
            "hashtags": ["#JavierCastellano", "#Productividad", "#Gestion", "#Estrategia"],
            "score_tendencia": 90,
        },
    ],
}


class AgenteTendencias:
    """Agente 1: Investiga información de mercado y tendencias partiendo de la marca y orden."""

    nombre = "Investigador de Tendencias"
    clave = "tendencias"

    async def investigar(
        self,
        marca: dict[str, Any],
        instruccion: str,
        tipo: str,
        indice: int,
    ) -> dict[str, Any]:
        await asyncio.sleep(0.55)
        catalogo = TENDENCIAS_POR_MARCA.get(marca["id"], [])
        base = catalogo[indice % len(catalogo)] if catalogo else {
            "tema": f"Tendencia principal para {marca['nombre']}",
            "angulo": "Enfoque práctico de alto impacto orientado a conversión.",
            "formato_viral": "Video corto con gancho en 3 segundos",
            "hashtags": [f"#{marca['id']}", "#MarketingDigital"],
            "score_tendencia": 90,
        }

        enfoque_usuario = instruccion.strip()
        tema_final = base["tema"]
        if enfoque_usuario and enfoque_usuario.lower() not in {
            "rutina diaria",
            "ejecutar rutina diaria",
            "produccion diaria",
            "producción diaria",
        }:
            tema_final = f"{base['tema']} · Enfoque: {enfoque_usuario[:70]}"

        return {
            "tema": tema_final,
            "angulo": base["angulo"],
            "formato_viral": base["formato_viral"],
            "score_tendencia": base["score_tendencia"],
            "hashtags": base["hashtags"],
            "hora_pico_sugerida": ["09:30 AM", "01:00 PM", "06:30 PM", "08:00 PM", "09:00 PM"][indice % 5],
            "tipo_pieza": tipo,
            "fuente": "Radar de Mercado Marketing · IG / TikTok / FB",
        }

    llm = None  # lo inyecta el Director (capa de razonamiento Gemini)

    async def investigar_lote(
        self,
        marca: dict[str, Any],
        instruccion: str,
        lote_tipos: list[str],
    ) -> list[dict[str, Any]] | None:
        """Una sola consulta a Gemini (con búsqueda web) devuelve una tendencia por pieza del lote."""
        if self.llm is None or not self.llm.disponible:
            return None
        identidad = marca.get("identidad", {})
        giro = identidad.get("giro_comercial") or identidad.get("estilo_visual", "")
        oferta_lista = (
            identidad.get("soluciones")
            or identidad.get("departamentos_tienda")
            or identidad.get("productos_servicios")
            or []
        )
        oferta_txt = ", ".join(str(x) for x in oferta_lista)
        cobertura = identidad.get("cobertura") or identidad.get("ubicacion") or "Venezuela / Latinoamérica"
        publico = identidad.get("publico_objetivo") or "Clientes potenciales del rubro"
        sitio = f" | Web oficial: {identidad['sitio_web']}" if identidad.get("sitio_web") else ""
        prompt = (
            f"MARCA: {marca['nombre']} (tipo: {marca.get('tipo')}){sitio}\n"
            f"GIRO COMERCIAL REAL (respétalo estrictamente): {giro}\n"
            f"OFERTA / DEPARTAMENTOS / SOLUCIONES: {oferta_txt}\n"
            f"COBERTURA / MERCADO: {cobertura} | PÚBLICO: {publico}\n"
            f"ESLOGAN: {identidad.get('eslogan', '')} | ESTILO: {identidad.get('estilo_visual', '')}\n"
            f"ENFOQUE PEDIDO POR JAVIER: {instruccion or 'rutina diaria de contenido viral y trade marketing'}.\n\n"
            f"Misión especialista: busca en la web en vivo qué Reels, ganchos, audios y dinámicas de contenido están siendo "
            f"MÁS VIRALES AHORA MISMO en Instagram, TikTok y Facebook en este rubro o formatos adaptables de alta retención, "
            f"y ADÁPTALOS específicamente al negocio real de {marca['nombre']}.\n"
            f"Propón {len(lote_tipos)} ideas DISTINTAS, una por pieza, con este orden de formatos: {', '.join(lote_tipos)}.\n"
            "Responde SOLO con una lista JSON de objetos con las claves: "
            '"tema", "angulo", "formato_viral" (explica el formato/dinámica viral real que estás adaptando), '
            '"hashtags" (lista de 4-6 con #), "score_tendencia" (entero 75-99), '
            '"hora_pico_sugerida" (dentro de 06:00 a 21:30, ej. "19:30" o "20:40"). '
            "No inventes precios, descuentos ni cifras falsas."
        )
        sistema = (
            "Eres un Investigador Especialista en Tendencias Virales y Trade Marketing para LEGATIX. "
            "Validas qué Reels y contenidos están funcionando ahora mismo en el mercado y los adaptas con precisión al "
            "giro comercial exacto de cada empresa (sin confundir nunca su rubro). Respondes en español latino."
        )
        texto = await self.llm.generar(sistema, prompt, buscar_web=True, temperatura=0.9, max_tokens=4096)
        from core.llm import extraer_json

        datos = extraer_json(texto or "")
        if not isinstance(datos, list) or not datos:
            return None
        salida: list[dict[str, Any]] = []
        for i, tipo in enumerate(lote_tipos):
            d = datos[i % len(datos)]
            if not isinstance(d, dict) or not d.get("tema"):
                return None
            try:
                score = max(60, min(99, int(d.get("score_tendencia", 90))))
            except (TypeError, ValueError):
                score = 90
            salida.append(
                {
                    "tema": str(d["tema"])[:140],
                    "angulo": str(d.get("angulo", ""))[:400],
                    "formato_viral": str(d.get("formato_viral", ""))[:200],
                    "score_tendencia": score,
                    "hashtags": [str(h) for h in (d.get("hashtags") or [])][:6],
                    "hora_pico_sugerida": str(d.get("hora_pico_sugerida", "06:30 PM")),
                    "tipo_pieza": tipo,
                    "fuente": "Gemini + búsqueda web en vivo",
                }
            )
        return salida
