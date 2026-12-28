from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import time
from datetime import date
from pathlib import Path
from typing import Any

import aiohttp

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"
API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"


def _cargar_env() -> dict[str, str]:
    """Carga variables desde .env local y las combina con os.environ (necesario para Render / producción)."""
    env: dict[str, str] = {}
    if ENV_PATH.exists():
        for linea in ENV_PATH.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                k, v = linea.split("=", 1)
                env[k.strip()] = v.strip()
    for k, v in os.environ.items():
        if v != "" or k not in env:
            env[k] = v
    return env


def extraer_json(texto: str) -> Any | None:
    """Extrae el primer objeto/lista JSON de una respuesta (tolera ```json ... ```)."""
    if not texto:
        return None
    limpio = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto.strip(), flags=re.IGNORECASE)
    for candidato in (limpio, *re.findall(r"(\{.*\}|\[.*\])", limpio, re.DOTALL)):
        try:
            return json.loads(candidato)
        except (json.JSONDecodeError, TypeError):
            continue
    return None


class GeminiLLM:
    """Capa desacoplada de razonamiento: hoy Gemini; mañana puede cambiarse sin tocar los departamentos."""

    def __init__(self) -> None:
        env = _cargar_env()
        self._key = env.get("GEMINI_API_KEY", "")
        self.modelo = env.get("GEMINI_MODEL", "gemini-flash-latest")
        self.tope_diario = int(env.get("GEMINI_TOPE_DIARIO", "600"))
        self.min_intervalo = float(env.get("GEMINI_MIN_INTERVALO", "1.5"))
        self.disponible = bool(self._key)
        self.ultimo_error = ""
        self.llamadas_hoy = 0
        self._fecha = date.today()
        self._lock = asyncio.Lock()
        self._ultimo_uso = 0.0

    def estado(self) -> dict[str, Any]:
        return {
            "disponible": self.disponible,
            "proveedor": "Gemini",
            "modelo": self.modelo,
            "llamadas_hoy": self.llamadas_hoy,
            "tope_diario": self.tope_diario,
            "ultimo_error": self.ultimo_error,
        }

    async def generar(
        self,
        sistema: str,
        prompt: str,
        *,
        json_mode: bool = False,
        buscar_web: bool = False,
        temperatura: float = 0.8,
        max_tokens: int = 4096,
    ) -> str | None:
        if not self.disponible:
            return None
        if date.today() != self._fecha:
            self._fecha, self.llamadas_hoy = date.today(), 0
        if self.llamadas_hoy >= self.tope_diario:
            self.ultimo_error = f"Tope diario de {self.tope_diario} llamadas alcanzado."
            return None

        cuerpo: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": sistema}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperatura, "maxOutputTokens": max_tokens},
        }
        if json_mode and not buscar_web:
            cuerpo["generationConfig"]["responseMimeType"] = "application/json"
        if buscar_web:
            cuerpo["tools"] = [{"google_search": {}}]

        async with self._lock:  # respeta el límite de peticiones por minuto de la capa gratuita
            espera = self.min_intervalo - (time.monotonic() - self._ultimo_uso)
            if espera > 0:
                await asyncio.sleep(espera)
            for intento in range(3):
                try:
                    async with aiohttp.ClientSession() as s:
                        async with s.post(
                            API_URL.format(modelo=self.modelo),
                            json=cuerpo,
                            headers={"x-goog-api-key": self._key, "Content-Type": "application/json"},
                            timeout=aiohttp.ClientTimeout(total=90),
                        ) as r:
                            datos = await r.json(content_type=None)
                            self._ultimo_uso = time.monotonic()
                            if r.status == 200:
                                self.llamadas_hoy += 1
                                self.ultimo_error = ""
                                partes = datos.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                                texto = "".join(p.get("text", "") for p in partes if not p.get("thought")).strip()
                                return texto or None
                            msg = (datos.get("error", {}) or {}).get("message", f"HTTP {r.status}")
                            self.ultimo_error = f"HTTP {r.status}: {msg[:160]}"
                            if r.status in (429, 500, 503):
                                await asyncio.sleep(4 * (intento + 1))
                                continue
                            return None
                except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                    self.ultimo_error = f"Conexión: {type(exc).__name__}"
                    await asyncio.sleep(2 * (intento + 1))
            return None

    async def generar_json(self, sistema: str, prompt: str, **kw: Any) -> Any | None:
        texto = await self.generar(sistema, prompt, json_mode=True, **kw)
        return extraer_json(texto or "")

    async def transcribir_audio(self, audio_bytes: bytes, mime_type: str = "audio/webm") -> str | None:
        """Transcribe un clip corto de voz en español usando Gemini multimodal."""
        if not self.disponible or not audio_bytes:
            return None
        if date.today() != self._fecha:
            self._fecha, self.llamadas_hoy = date.today(), 0
        if self.llamadas_hoy >= self.tope_diario:
            self.ultimo_error = f"Tope diario de {self.tope_diario} llamadas alcanzado."
            return None

        mime_limpio = (mime_type or "audio/webm").split(";")[0].strip() or "audio/webm"
        b64 = base64.b64encode(audio_bytes).decode("ascii")
        cuerpo: dict[str, Any] = {
            "systemInstruction": {
                "parts": [
                    {
                        "text": (
                            "Eres un transcriptor exacto de voz en español latino. "
                            "Devuelve ÚNICAMENTE las palabras exactas dichas por el hablante, sin comillas ni explicaciones. "
                            "Si no hay voz humana audible, devuelve exactamente una cadena vacía."
                        )
                    }
                ]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"inline_data": {"mime_type": mime_limpio, "data": b64}},
                        {"text": "Transcribe este audio en español."},
                    ],
                }
            ],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 512},
        }
        async with self._lock:
            try:
                async with aiohttp.ClientSession() as s:
                    async with s.post(
                        API_URL.format(modelo=self.modelo),
                        json=cuerpo,
                        headers={"x-goog-api-key": self._key, "Content-Type": "application/json"},
                        timeout=aiohttp.ClientTimeout(total=45),
                    ) as r:
                        datos = await r.json(content_type=None)
                        self._ultimo_uso = time.monotonic()
                        if r.status == 200:
                            self.llamadas_hoy += 1
                            partes = datos.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                            return "".join(p.get("text", "") for p in partes if not p.get("thought")).strip()
                        msg = (datos.get("error", {}) or {}).get("message", f"HTTP {r.status}")
                        self.ultimo_error = f"HTTP {r.status}: {msg[:160]}"
            except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                self.ultimo_error = f"Conexión voz: {type(exc).__name__}"
        return None
