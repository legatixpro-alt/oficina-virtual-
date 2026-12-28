from __future__ import annotations

import asyncio
from typing import Any


class AgenteGuionista:
    """Agente 2: Redacta guiones de Reels y copies adaptados a Instagram, TikTok y Facebook."""

    nombre = "Guionista"
    clave = "guionista"

    async def redactar(
        self,
        marca: dict[str, Any],
        tendencia: dict[str, Any],
        tipo: str,
        indice: int,
        nota_ajuste: str = "",
    ) -> dict[str, Any]:
        if self.llm is not None and self.llm.disponible:
            resultado_llm = await self.llm_redactar(marca, tendencia, tipo, indice, nota_ajuste)
            if resultado_llm:
                return resultado_llm
        await asyncio.sleep(0.6)
        nombre_marca = marca["nombre"]
        eslogan = marca.get("identidad", {}).get("eslogan", "")
        hashtags = " ".join(tendencia.get("hashtags", []))
        sufijo_ajuste = f" [Ajuste aplicado: {nota_ajuste}]" if nota_ajuste else ""
        pers = marca.get("personaje") or {}
        pers_nom = pers.get("nombre") or f"Presentador de {nombre_marca}"
        veh = f" con {pers['vehiculo_oficial']}" if pers.get("vehiculo_oficial") else ""

        if tipo in ("carrusel", "historia"):
            return self._otros_formatos(marca, tendencia, tipo, indice, nota_ajuste)

        if tipo == "reel":
            hook = f"¿Sabías esto sobre {tendencia['tema'].split('·')[0].strip()}? Quédate 15 segundos."
            escenas = [
                {
                    "tiempo": "00:00 - 00:03",
                    "visual": f"{pers_nom} a cámara con logo oficial de {nombre_marca}{veh}, fondo adaptado al tema y texto grande en pantalla.",
                    "locucion": f"{pers_nom}: «{hook}»",
                },
                {
                    "tiempo": "00:03 - 00:14",
                    "visual": f"{pers_nom} con vestimenta adaptada al tema (manteniendo logo de {nombre_marca}) aplicando: {tendencia['formato_viral']}.",
                    "locucion": f"{pers_nom}: «{tendencia['angulo']} En {nombre_marca} cuidamos cada detalle para entregar resultados reales.»{sufijo_ajuste}",
                },
                {
                    "tiempo": "00:14 - 00:22",
                    "visual": f"Cierre con {pers_nom}{veh}, logo oficial de {nombre_marca}, colores corporativos y contacto directo.",
                    "locucion": f"{pers_nom}: «Guarda este Reel y escríbenos hoy mismo. {eslogan}»".strip(),
                },
            ]
            titulo = f"Reel #{indice + 1} · {tendencia['tema'][:52]}"
        else:
            hook = f"{tendencia['tema'].split('·')[0].strip()}"
            escenas = [
                {
                    "tiempo": "Slide 1 (Portada)",
                    "visual": f"Titular potente con logo y paleta oficial de {nombre_marca}.",
                    "locucion": hook,
                },
                {
                    "tiempo": "Slide 2 (Valor clave)",
                    "visual": "Infografía clara y directa con los 3 puntos más importantes.",
                    "locucion": f"{tendencia['angulo']}{sufijo_ajuste}",
                },
                {
                    "tiempo": "Slide 3 (Cierre / CTA)",
                    "visual": f"Llamado a la acción limpio con identidad de {nombre_marca}.",
                    "locucion": f"Escríbenos por DM o WhatsApp para atención inmediata. {eslogan}".strip(),
                },
            ]
            titulo = f"Post #{indice + 1} · {tendencia['tema'][:52]}"

        copies = {
            "instagram": (
                f"{hook}\n\n"
                f"{tendencia['angulo']}\n"
                f"En {nombre_marca} mantenemos el nivel en cada entrega.{sufijo_ajuste}\n\n"
                f"Guarda esta publicación y escríbenos al DM.\n{hashtags}"
            ),
            "tiktok": (
                f"{hook} 👀 {tendencia['angulo'][:110]}{sufijo_ajuste} "
                f"¿Qué opinas? Te leemos en comentarios. {hashtags}"
            ),
            "facebook": (
                f"{nombre_marca} | {tendencia['tema']}\n\n"
                f"{tendencia['angulo']} {eslogan}{sufijo_ajuste}\n"
                f"Contáctanos hoy para más información y atención directa.\n{hashtags}"
            ),
        }

        return {
            "titulo": titulo,
            "hook": hook,
            "cta": f"Escríbenos hoy · {nombre_marca}",
            "duracion_estimada": "22 seg" if tipo == "reel" else "Carrusel / Post 4:5",
            "escenas": escenas,
            "copies": copies,
        }

    def _otros_formatos(
        self,
        marca: dict[str, Any],
        tendencia: dict[str, Any],
        tipo: str,
        indice: int,
        nota_ajuste: str = "",
    ) -> dict[str, Any]:
        nombre_marca = marca["nombre"]
        eslogan = marca.get("identidad", {}).get("eslogan", "")
        hashtags = " ".join(tendencia.get("hashtags", []))
        tema = tendencia["tema"].split("·")[0].strip()
        ajuste = f" [Ajuste aplicado: {nota_ajuste}]" if nota_ajuste else ""

        if tipo == "carrusel":
            hook = f"{tema}: guárdalo para después"
            escenas = [
                {"tiempo": "Slide 1 (Portada)", "visual": f"Titular de impacto con logo y paleta de {nombre_marca}.", "locucion": hook},
                {"tiempo": "Slide 2 (Problema)", "visual": "Gráfico simple que muestra el problema o error común.", "locucion": tendencia["angulo"]},
                {"tiempo": "Slide 3 (Solución)", "visual": "Paso a paso visual con iconos de la marca.", "locucion": f"Así lo resolvemos en {nombre_marca}.{ajuste}"},
                {"tiempo": "Slide 4 (Prueba)", "visual": "Antes/después, dato o testimonio de cliente.", "locucion": "Resultados reales que puedes ver."},
                {"tiempo": "Slide 5 (Cierre / CTA)", "visual": "Llamado a la acción con contacto directo.", "locucion": f"Guarda y comparte. Escríbenos hoy. {eslogan}".strip()},
            ]
            titulo = f"Carrusel #{indice + 1} · {tendencia['tema'][:50]}"
            duracion = "Carrusel 5 slides · 4:5"
        else:
            hook = f"{tema}: ¿tú qué opinas?"
            escenas = [
                {"tiempo": "Frame 1", "visual": f"Imagen vertical de {nombre_marca} con texto grande y sticker de encuesta.", "locucion": hook},
                {"tiempo": "Frame 2", "visual": "Detrás de cámara o dato rápido con sticker de pregunta.", "locucion": f"{tendencia['angulo']}{ajuste}"},
                {"tiempo": "Frame 3", "visual": "Cierre con botón/sticker de enlace y contacto.", "locucion": f"Escríbenos por DM hoy. {eslogan}".strip()},
            ]
            titulo = f"Historia #{indice + 1} · {tendencia['tema'][:48]}"
            duracion = "3 frames · 9:16 · 24 h"

        copies = {
            "instagram": f"{hook}\n\n{tendencia['angulo']}{ajuste}\nEscríbenos al DM.\n{hashtags}",
            "tiktok": f"{hook} 👀 {tendencia['angulo'][:110]}{ajuste} {hashtags}",
            "facebook": f"{nombre_marca} | {tendencia['tema']}\n\n{tendencia['angulo']}{ajuste}\n{hashtags}",
        }
        return {
            "titulo": titulo,
            "hook": hook,
            "cta": f"Escríbenos hoy · {nombre_marca}",
            "duracion_estimada": duracion,
            "escenas": escenas,
            "copies": copies,
        }

    llm = None  # lo inyecta el Director (capa de razonamiento Gemini)

    async def llm_redactar(
        self,
        marca: dict[str, Any],
        tendencia: dict[str, Any],
        tipo: str,
        indice: int,
        nota_ajuste: str = "",
    ) -> dict[str, Any] | None:
        import json as _json
        from pathlib import Path

        from core.llm import BASE_DIR

        formato = {
            "reel": "Reel vertical de 15-30 s: 4-6 escenas con tiempos (ej. «00:00 - 00:03»), gancho fuerte en los primeros 3 segundos y llamado a la acción al final.",
            "post": "Post de feed 4:5 de 3 slides o imagen única con titular, valor y llamado a la acción.",
            "carrusel": "Carrusel de exactamente 5 slides: portada con gancho, problema, solución, prueba y cierre con llamado a la acción.",
            "historia": "Historia de Instagram/Facebook de exactamente 3 frames verticales con stickers interactivos (encuesta, pregunta o enlace).",
        }.get(tipo, "Post de feed")
        plantilla = ""
        ruta = BASE_DIR / "config" / "plantilla_reel.json"
        if tipo == "reel" and ruta.exists():
            formato = "Reel vertical de 30-45 s siguiendo exactamente las 8 piezas de la plantilla obligatoria (8 escenas en orden: 1. Gancho, 2. Introducción, 3. Cuerpo 1, 4. Bucle abierto 1, 5. Cuerpo 2, 6. Bucle abierto 2, 7. Cuerpo 3, 8. Llamado a la acción)."
            plantilla = (
                "\nESTRUCTURA OBLIGATORIA DE REEL (plantilla aprobada por Javier; síguela fielmente):\n"
                + ruta.read_text(encoding="utf-8")
            )
        identidad = _json.dumps(marca.get("identidad", {}), ensure_ascii=False)
        personaje = marca.get("personaje") or {}
        bloque_personaje = ""
        if personaje:
            vehiculo = f" | Vehículo oficial a mostrar cuando aplique: {personaje['vehiculo_oficial']}" if personaje.get("vehiculo_oficial") else ""
            bloque_personaje = (
                f"\nPERSONAJE PRINCIPAL DE LA MARCA (OBLIGATORIO incluirlo como protagonista en escena): "
                f"{personaje.get('nombre', marca['nombre'])} — {personaje.get('descripcion', '')}. "
                f"Vestimenta base: {personaje.get('vestimenta_base', '')}{vehiculo}.\n"
                "REGLAS DE PERSONAJE Y ARTE: adapta la vestimenta del personaje y el fondo/escenario al concepto del contenido "
                "conservando SIEMPRE el logo corporativo visible. Si es Reel, escribe diálogo directo hablado por el personaje en primera persona."
            )
        ajuste = f"\nAJUSTE PEDIDO POR JAVIER (aplícalo): {nota_ajuste}" if nota_ajuste else ""
        sistema = (
            "Eres el Guionista del departamento de Marketing de LEGATIX. Escribes en español latino, con gancho, "
            "claro y listo para publicar. REGLA: usa solo los datos de la marca que te doy; no inventes precios, "
            "promociones, cifras, garantías ni testimonios. Incluye siempre al personaje oficial de la marca con diálogo "
            "natural y vestimenta/fondo adaptados al concepto sin perder el logo corporativo."
        )
        extra_prueba = ""
        if tipo == "reel":
            extra_prueba = (
                ', "variacion_prueba" (objeto para crear un Reel de Prueba / Trial Reel en paralelo para llegar a no seguidores '
                'sin gastar llamadas extra: {"hook_alternativo": "...", "angulo_prueba": "...", "copy_instagram": "...", "copy_facebook": "..."})'
            )
        prompt = (
            f"MARCA: {marca['nombre']}\nIDENTIDAD (datos reales): {identidad}{bloque_personaje}\n"
            f"TENDENCIA A USAR: tema={tendencia.get('tema')} | ángulo={tendencia.get('angulo')} | "
            f"formato viral={tendencia.get('formato_viral')} | hashtags={' '.join(tendencia.get('hashtags', []))}\n"
            f"FORMATO PEDIDO: {formato}{plantilla}{ajuste}\n\n"
            "Devuelve SOLO un JSON con exactamente estas claves: "
            '"titulo" (corto, con el número de pieza ' + str(indice + 1) + '), "hook", "cta", "duracion_estimada", '
            '"vestimenta_sugerida" (cómo vestir al personaje para este tema manteniendo el logo corporativo), '
            '"escenario_sugerido" (fondo/escenario ideal para este concepto), '
            '"escenas" (lista de objetos {"tiempo","visual","locucion"} donde "locucion" sea el diálogo hablado del personaje si es Reel), '
            '"copies" (objeto con "instagram", "tiktok" y "facebook"; cada uno adaptado a su red e incluyendo hashtags)'
            + extra_prueba + "."
        )
        datos = await self.llm.generar_json(sistema, prompt, temperatura=0.85, max_tokens=4096)
        if not isinstance(datos, dict):
            return None
        escenas = datos.get("escenas")
        copies = datos.get("copies")
        if not (isinstance(escenas, list) and len(escenas) >= 3 and isinstance(copies, dict)):
            return None
        if not all(isinstance(e, dict) and e.get("visual") and e.get("locucion") for e in escenas):
            return None
        if not all(str(copies.get(r, "")).strip() for r in ("instagram", "tiktok", "facebook")):
            return None
        etiqueta = {"reel": "Reel", "post": "Post", "carrusel": "Carrusel", "historia": "Historia"}.get(tipo, "Pieza")
        titulo = str(datos.get("titulo") or tendencia.get("tema", "")).strip()
        if not titulo.lower().startswith(etiqueta.lower()):
            titulo = f"{etiqueta} #{indice + 1} · {titulo}"
        var_p = datos.get("variacion_prueba") if isinstance(datos.get("variacion_prueba"), dict) else None
        return {
            "titulo": titulo[:110],
            "hook": str(datos.get("hook") or escenas[0].get("locucion", ""))[:200],
            "cta": str(datos.get("cta") or f"Escríbenos hoy · {marca['nombre']}")[:160],
            "duracion_estimada": str(datos.get("duracion_estimada") or ""),
            "personaje": personaje.get("nombre", ""),
            "vestimenta_sugerida": str(datos.get("vestimenta_sugerida") or personaje.get("vestimenta_base", ""))[:450],
            "escenario_sugerido": str(datos.get("escenario_sugerido") or f"Fondo dinámico adaptado al tema con branding de {marca['nombre']}")[:450],
            "escenas": [
                {"tiempo": str(e.get("tiempo", f"Escena {i + 1}")), "visual": str(e["visual"]), "locucion": str(e["locucion"])}
                for i, e in enumerate(escenas)
            ],
            "copies": {r: str(copies[r]) for r in ("instagram", "tiktok", "facebook")},
            "variacion_prueba": var_p,
            "generado_por": "Gemini",
        }
