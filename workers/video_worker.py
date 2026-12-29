"""
LEGATIX // Conector de Renderizado Local Aislado (DEP-MKT · Video Viral 9:16)

Procesa la cola de videos de la Oficina Virtual (local o Render) usando el stack instalado en este PC:
  - Voz: ElevenLabs (si existe ELEVENLABS_API_KEY + ELEVENLABS_VOICE_ID) o Edge-TTS masterizado (-16 LUFS)
  - Subtítulos dinámicos palabra por palabra: faster-whisper (CPU int8)
  - Detección de ritmo musical: librosa (beat sync)
  - Composición y exportación: FFmpeg (1080x1920, H.264/yuv420p/AAC/+faststart, < 32 MB)
  - Publicación de media_url: Supabase Storage (bucket público 'piezas-media') o /media/<pieza_id>.mp4

AISLAMIENTO ESTRICTO DEL ENTORNO DE EDICIÓN LOCAL:
  - Todos los temporales, escenas de entrada, logs y MP4 exportados viven exclusivamente dentro de
    RENDER_OUTPUT_DIR (por defecto: <Bucefalo V3.0>/data/render_queue/, excluido de Git).
  - El worker verifica antes de arrancar que RENDER_OUTPUT_DIR NO esté dentro del entorno de edición
    local (p. ej. Desktop\\Legatix pro\\Videos ni carpetas con Escenas/Exportados/AGENTS.md).

Ejecución recomendada (con el entorno Python 3.12 aislado):
  .\\workers\\iniciar_worker_local.ps1 -Once
  .\\workers\\iniciar_worker_local.ps1 -Url https://oficina-virtual-bu4u.onrender.com -Watch
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

REPO_DIR = Path(__file__).resolve().parent.parent
DEFAULT_RENDER_ROOT = REPO_DIR / "data" / "render_queue"


def cargar_env_local() -> dict[str, str]:
    env = dict(os.environ)
    env_file = REPO_DIR / ".env"
    if env_file.exists():
        for raw in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            env.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return env


def _es_subruta(candidata: Path, prohibida: Path) -> bool:
    try:
        candidata.resolve().relative_to(prohibida.resolve())
        return True
    except ValueError:
        return False


def resolver_entorno_aislado(env: dict[str, str], override_dir: str = "") -> dict[str, Path]:
    """Valida y prepara el espacio aislado de renderizado sin mezclar archivos con el editor local."""
    raw = (override_dir or env.get("RENDER_OUTPUT_DIR", "")).strip()
    root = Path(raw).expanduser().resolve() if raw else DEFAULT_RENDER_ROOT.resolve()

    # Carpetas protegidas del entorno de edición local (nunca mezclar archivos aquí)
    prohibidas: list[Path] = []
    home = Path.home()
    for candidata in (
        home / "OneDrive" / "Desktop" / "Legatix pro" / "Videos",
        home / "Desktop" / "Legatix pro" / "Videos",
    ):
        prohibidas.append(candidata)
    for extra in env.get("RENDER_FORBIDDEN_DIRS", "").split(";"):
        if extra.strip():
            prohibidas.append(Path(extra.strip()).expanduser())

    for p in prohibidas:
        if _es_subruta(root, p):
            raise RuntimeError(
                f"Bloqueo de aislamiento: RENDER_OUTPUT_DIR ({root}) coincide con el entorno de edición local ({p}). "
                "Usa una carpeta dedicada (por defecto data/render_queue)."
            )

    # Detección defensiva adicional: rechazar cualquier carpeta que ya sea un espacio de edición Google Flow
    for padre in (root, *root.parents[:3]):
        if (padre / "AGENTS.md").exists() and (padre / "Escenas").is_dir() and (padre / "Exportados").is_dir():
            raise RuntimeError(
                f"Bloqueo de aislamiento: {padre} es un entorno de edición local (Escenas/Exportados/AGENTS.md). "
                "El conector de renderizado no mezclará archivos ahí."
            )

    rutas = {
        "root": root,
        "exports": root / "exports",
        "escenas": root / "escenas",
        "tmp": root / "tmp",
        "logs": root / "logs",
    }
    for d in rutas.values():
        d.mkdir(parents=True, exist_ok=True)
    return rutas


def detectar_herramientas() -> list[str]:
    herrs: list[str] = []
    for mod, label in (
        ("faster_whisper", "faster-whisper"),
        ("librosa", "librosa"),
        ("edge_tts", "edge-tts"),
        ("elevenlabs", "elevenlabs"),
        ("kokoro_onnx", "kokoro-onnx"),
    ):
        if importlib.util.find_spec(mod):
            herrs.append(label)
    if shutil.which("ffmpeg"):
        herrs.append("ffmpeg")
    if shutil.which("yt-dlp"):
        herrs.append("yt-dlp")
    hf_bin = Path(os.environ.get("APPDATA", "")) / "npm" / "node_modules" / "hyperframes" / "bin" / "hyperframes.mjs"
    if hf_bin.exists():
        herrs.append("hyperframes")
    return herrs


def _auth_headers(env: dict[str, str]) -> dict[str, str]:
    h = {"Content-Type": "application/json", "Accept": "application/json"}
    wtok = env.get("WORKER_VIDEO_TOKEN", "").strip()
    if wtok:
        h["X-Worker-Token"] = wtok
    pwd = env.get("APP_PASSWORD", "").strip()
    if pwd:
        usr = env.get("APP_USER", "javier").strip()
        b64 = base64.b64encode(f"{usr}:{pwd}".encode()).decode()
        h["Authorization"] = f"Basic {b64}"
    return h


def api_json(base_url: str, path: str, env: dict[str, str], data: dict[str, Any] | None = None) -> dict[str, Any]:
    url = base_url.rstrip("/") + path
    body = json.dumps(data, ensure_ascii=False).encode("utf-8") if data is not None else None
    req = urllib.request.Request(
        url,
        data=body,
        headers=_auth_headers(env),
        method="POST" if data is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def probe_duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())


def _hex_to_ass_bgr(hex_color: str, fallback: str = "&H00221BE0") -> str:
    h = str(hex_color or "").strip().lstrip("#")
    if len(h) != 6 or not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        return fallback
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H00{b.upper()}{g.upper()}{r.upper()}"


def _ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    cs = int(round(sec * 100))
    h = cs // 360000
    cs %= 360000
    m = cs // 6000
    cs %= 6000
    s = cs // 100
    c = cs % 100
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def generar_voz(texto: str, voz_edge: str, out_mp3: Path, env: dict[str, str]) -> str:
    raw_mp3 = out_mp3.with_suffix(".raw.mp3")
    motor = f"edge-tts ({voz_edge})"
    el_key = env.get("ELEVENLABS_API_KEY", "").strip()
    el_voice = env.get("ELEVENLABS_VOICE_ID", "").strip()

    if el_key and el_voice and importlib.util.find_spec("elevenlabs"):
        from elevenlabs.client import ElevenLabs  # type: ignore

        client = ElevenLabs(api_key=el_key)
        stream = client.text_to_speech.convert(
            voice_id=el_voice,
            model_id="eleven_multilingual_v2",
            text=texto,
            output_format="mp3_44100_128",
        )
        with open(raw_mp3, "wb") as f:
            for chunk in stream:
                if chunk:
                    f.write(chunk)
        motor = f"ElevenLabs ({el_voice[:8]})"
    elif importlib.util.find_spec("edge_tts"):
        import edge_tts  # type: ignore

        asyncio.run(edge_tts.Communicate(texto, voz_edge, rate="+0%", pitch="+0Hz").save(str(raw_mp3)))
    else:
        # Respaldo seguro si se ejecuta fuera del venv de video: pista silenciosa calibrada por longitud de guion
        dur_est = max(8.0, min(42.0, len(texto.split()) * 0.42))
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", str(dur_est), "-b:a", "192k", str(out_mp3)],
            check=True,
        )
        return "pista-base (instala edge-tts o usa .venvs\\legatix-video)"

    af = (
        "highpass=f=75,"
        "equalizer=f=180:width_type=o:width=1.2:g=1.5,"
        "equalizer=f=3200:width_type=o:width=1.4:g=2.0,"
        "acompressor=threshold=-20dB:ratio=2.4:attack=12:release=140:makeup=2,"
        "loudnorm=I=-16:TP=-1.5:LRA=9"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_mp3), "-af", af, "-ar", "48000", "-ac", "2", "-b:a", "192k", str(out_mp3)],
        check=True,
    )
    raw_mp3.unlink(missing_ok=True)
    return motor


def transcribir_palabras(audio_path: Path, texto_respaldo: str, dur_total: float, model_size: str = "base") -> list[dict[str, Any]]:
    if importlib.util.find_spec("faster_whisper") and importlib.util.find_spec("librosa"):
        import librosa  # type: ignore
        import numpy as np  # type: ignore
        from faster_whisper import WhisperModel  # type: ignore

        audio_16k, _ = librosa.load(str(audio_path), sr=16000, mono=True)
        audio_16k = np.asarray(audio_16k, dtype=np.float32)

        model = WhisperModel(model_size, device="cpu", compute_type="int8")
        segments, _ = model.transcribe(audio_16k, language="es", word_timestamps=True, vad_filter=True)
        palabras: list[dict[str, Any]] = []
        for seg in segments:
            for w in seg.words or []:
                tok = (w.word or "").strip()
                if tok:
                    palabras.append({"word": tok, "start": float(w.start), "end": float(w.end)})
        if palabras:
            return palabras

    # Respaldo proporcional si no hay faster-whisper o la pista está vacía
    tokens = [t for t in re.split(r"\s+", texto_respaldo.strip()) if t]
    if not tokens:
        return []
    paso = max(0.18, (dur_total - 0.8) / len(tokens))
    return [{"word": tok, "start": round(0.4 + i * paso, 2), "end": round(0.4 + (i + 1) * paso, 2)} for i, tok in enumerate(tokens)]


def construir_ass_dinamico(palabras: list[dict[str, Any]], color_hex: str, ass_path: Path) -> None:
    highlight_bgr = _hex_to_ass_bgr(color_hex, "&H0022D9F5")
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 1080\n"
        "PlayResY: 1920\n"
        "WrapStyle: 2\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Viral,Arial,68,&H00FFFFFF,&H0000FFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,5,2,5,90,140,420,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    events: list[str] = []
    chunk_size = 3
    for i in range(0, len(palabras), chunk_size):
        grupo = palabras[i : i + chunk_size]
        for j, w in enumerate(grupo):
            t0 = w["start"]
            t1 = max(w["end"], t0 + 0.08)
            partes = []
            for k, gw in enumerate(grupo):
                txt = gw["word"].replace("{", "").replace("}", "").upper()
                if k == j:
                    partes.append(f"{{\\c{highlight_bgr}\\fscx112\\fscy112}}{txt}{{\\c&H00FFFFFF&\\fscx100\\fscy100}}")
                else:
                    partes.append(txt)
            linea = " ".join(partes)
            events.append(f"Dialogue: 0,{_ass_time(t0)},{_ass_time(t1)},Viral,,0,0,0,,{{\\pos(540,1240)}}{linea}\n")

    ass_path.write_text(header + "".join(events), encoding="utf-8")


def detectar_bpm(audio_path: Path) -> float | None:
    if not importlib.util.find_spec("librosa"):
        return None
    try:
        import librosa  # type: ignore
        import numpy as np  # type: ignore

        y, sr = librosa.load(str(audio_path), sr=16000, duration=45)
        tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
        val = float(np.atleast_1d(tempo)[0])
        return round(val, 1) if val > 0 else None
    except Exception:
        return None


def subir_a_supabase_storage(mp4_path: Path, pieza_id: str, env: dict[str, str]) -> str | None:
    url = env.get("SUPABASE_URL", "").strip().rstrip("/")
    key = env.get("SUPABASE_SECRET_KEY", "").strip()
    bucket = env.get("SUPABASE_STORAGE_BUCKET", "piezas-media").strip() or "piezas-media"
    if not (url and key):
        return None
    obj_path = f"reels/{pieza_id}.mp4"
    upload_url = f"{url}/storage/v1/object/{bucket}/{obj_path}"
    data = mp4_path.read_bytes()
    req = urllib.request.Request(
        upload_url,
        data=data,
        headers={
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": "video/mp4",
            "x-upsert": "true",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            if 200 <= resp.status < 300:
                return f"{url}/storage/v1/object/public/{bucket}/{obj_path}"
    except Exception as exc:
        print(f"[storage] aviso: no se pudo subir a Supabase Storage ({exc}); se usará ruta local /media/")
    return None


def renderizar_pieza(
    item: dict[str, Any],
    env: dict[str, str],
    rutas: dict[str, Path],
    whisper_model: str = "base",
    bgm_path: Path | None = None,
) -> dict[str, Any]:
    pieza_id = item["id"]
    marca = item.get("marca") or {}
    graf = item.get("grafica") or {}
    prod = graf.get("produccion") or {}
    guion = item.get("guion") or {}

    texto = str(prod.get("guion_locucion") or "").strip()
    if not texto:
        partes = []
        for esc in guion.get("escenas") or []:
            loc = re.sub(r"^[^:«\"]{2,45}:\s*", "", str(esc.get("locucion") or "").strip())
            loc = loc.replace("«", "").replace("»", "").strip()
            if loc:
                partes.append(loc)
        texto = " ".join(partes) or str(guion.get("hook") or item.get("titulo") or "Contenido oficial.")

    voz_edge = (prod.get("voz_sugerida") or {}).get("edge_tts") or "es-CO-GonzaloNeural"
    paleta = graf.get("paleta") or marca.get("colores_corporativos") or {}
    color_acento = paleta.get("acento") or paleta.get("primario") or "#F5D000"
    color_fondo = (paleta.get("fondo") or paleta.get("fondo_oscuro") or "#0A0A0B").lstrip("#")

    with tempfile.TemporaryDirectory(prefix=f"legatix_{pieza_id}_", dir=str(rutas["tmp"])) as tmp_s:
        tmp = Path(tmp_s)
        voz_mp3 = tmp / "voz.mp3"
        ass_file = tmp / "subs.ass"
        audio_final = tmp / "audio_final.m4a"
        out_mp4 = rutas["exports"] / f"{pieza_id}.mp4"

        print(f"[{pieza_id}] 1/4 Generando voz ({voz_edge})...")
        motor_voz = generar_voz(texto, voz_edge, voz_mp3, env)
        dur_voz = probe_duration(voz_mp3)
        dur_total = round(dur_voz + 1.4, 2)

        print(f"[{pieza_id}] 2/4 Transcribiendo palabra por palabra con faster-whisper ({whisper_model})...")
        palabras = transcribir_palabras(voz_mp3, texto, dur_total, model_size=whisper_model)
        construir_ass_dinamico(palabras, color_acento, ass_file)

        bpm = None
        if bgm_path and bgm_path.exists():
            print(f"[{pieza_id}] 3/4 Detectando ritmo con librosa y mezclando música...")
            bpm = detectar_bpm(bgm_path)
            subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-i", str(voz_mp3), "-stream_loop", "-1", "-i", str(bgm_path),
                    "-filter_complex",
                    f"[0:a]adelay=500|500,apad=whole_dur={dur_total}[v];"
                    f"[1:a]atrim=0:{dur_total},volume=0.14,afade=t=out:st={max(0, dur_total-1.2)}:d=1.2[m];"
                    f"[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]",
                    "-map", "[a]", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", str(audio_final),
                ],
                check=True,
            )
        else:
            print(f"[{pieza_id}] 3/4 Analizando cadencia con librosa y preparando pista maestra...")
            bpm = detectar_bpm(voz_mp3)
            subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error", "-i", str(voz_mp3),
                    "-af", f"adelay=500|500,apad=whole_dur={dur_total}",
                    "-c:a", "aac", "-b:a", "160k", "-ar", "48000", str(audio_final),
                ],
                check=True,
            )

        # Clips opcionales exclusivamente dentro de la carpeta aislada data/render_queue/escenas/<pieza_id>/
        escenas_dir = rutas["escenas"] / pieza_id
        clips_flow = sorted(escenas_dir.glob("*.mp4")) if escenas_dir.exists() else []
        pers_rel = (marca.get("personaje_path") or "").lstrip("/")
        logo_rel = (marca.get("logo_path") or "").lstrip("/")
        pers_path = REPO_DIR / pers_rel if pers_rel else None
        logo_path = REPO_DIR / logo_rel if logo_rel else None

        ass_escaped = str(ass_file).replace("\\", "/").replace(":", "\\:")

        print(f"[{pieza_id}] 4/4 Renderizando MP4 9:16 (1080x1920, H.264/AAC, <32MB) en {out_mp4}...")
        if clips_flow:
            concat_txt = tmp / "clips.txt"
            concat_txt.write_text(
                "".join(f"file '{str(c).replace(chr(92), '/')}'\n" for c in clips_flow),
                encoding="utf-8",
            )
            vf = (
                f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
                f"fps=30,ass='{ass_escaped}',format=yuv420p"
            )
            subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-f", "concat", "-safe", "0", "-stream_loop", "-1", "-i", str(concat_txt),
                    "-i", str(audio_final),
                    "-t", str(dur_total),
                    "-vf", vf,
                    "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
                    "-c:a", "copy", "-movflags", "+faststart", str(out_mp4),
                ],
                check=True,
            )
        else:
            cmd = ["ffmpeg", "-y", "-loglevel", "error"]
            if pers_path and pers_path.exists():
                cmd += ["-loop", "1", "-t", str(dur_total), "-i", str(pers_path)]
                bg_filter = (
                    f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920:(iw-1080)/2:0,"
                    f"zoompan=z='min(zoom+0.0004,1.06)':d={int(dur_total*30)}:x='iw/2-(iw/zoom/2)':y='0':s=1080x1920:fps=30,"
                    f"eq=brightness=-0.05:contrast=1.06[bg]"
                )
            else:
                cmd += ["-f", "lavfi", "-t", str(dur_total), "-i", f"color=c=0x{color_fondo}:s=1080x1920:r=30"]
                bg_filter = "[0:v]format=yuv420p[bg]"

            if logo_path and logo_path.exists():
                cmd += ["-i", str(logo_path), "-i", str(audio_final)]
                fc = (
                    f"{bg_filter};"
                    f"[1:v]scale=136:136:force_original_aspect_ratio=decrease[lg];"
                    f"[bg][lg]overlay=W-w-68:165,ass='{ass_escaped}',format=yuv420p[v]"
                )
                audio_map = "2:a:0"
            else:
                cmd += ["-i", str(audio_final)]
                fc = f"{bg_filter};[bg]ass='{ass_escaped}',format=yuv420p[v]"
                audio_map = "1:a:0"

            cmd += [
                "-filter_complex", fc,
                "-map", "[v]", "-map", audio_map,
                "-t", str(dur_total),
                "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
                "-c:a", "copy", "-movflags", "+faststart", str(out_mp4),
            ]
            subprocess.run(cmd, check=True)

        peso_mb = round(out_mp4.stat().st_size / (1024 * 1024), 2)
        if peso_mb >= 31.5:
            tmp_cmp = tmp / "cmp.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error", "-i", str(out_mp4),
                    "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(tmp_cmp),
                ],
                check=True,
            )
            shutil.move(str(tmp_cmp), str(out_mp4))
            peso_mb = round(out_mp4.stat().st_size / (1024 * 1024), 2)

        supa_url = subir_a_supabase_storage(out_mp4, pieza_id, env)
        media_url = supa_url or f"/media/{pieza_id}.mp4"
        return {
            "estado": "listo",
            "media_url": media_url,
            "duracion_seg": round(probe_duration(out_mp4), 1),
            "peso_mb": peso_mb,
            "motor_voz": motor_voz,
            "palabras_subtituladas": len(palabras),
            "bpm": bpm,
            "directorio_aislado": str(rutas["root"]),
            "archivo_local": str(out_mp4),
        }


def procesar_ciclo(
    base_url: str,
    env: dict[str, str],
    rutas: dict[str, Path],
    solo_solicitados: bool,
    pieza_id_filtro: str,
    whisper_model: str,
    bgm_path: Path | None,
) -> int:
    herrs = detectar_herramientas()
    api_json(
        base_url,
        "/api/produccion/heartbeat",
        env,
        {
            "host": socket.gethostname(),
            "herramientas": herrs,
            "directorio_aislado": str(rutas["root"]),
        },
    )
    qs = f"?tipo=reel&solo_solicitados={'1' if solo_solicitados else '0'}&limite=10"
    cola = api_json(base_url, f"/api/produccion/cola{qs}", env).get("cola", [])
    if pieza_id_filtro:
        cola = [c for c in cola if c["id"] == pieza_id_filtro]
    if not cola:
        return 0

    item = cola[0]
    pid = item["id"]
    api_json(base_url, f"/api/piezas/{pid}/produccion", env, {"estado": "en_render"})
    try:
        res = renderizar_pieza(item, env, rutas, whisper_model=whisper_model, bgm_path=bgm_path)
        api_json(base_url, f"/api/piezas/{pid}/produccion", env, res)
        print(
            f"[{pid}] COMPLETADO -> {res['media_url']} "
            f"({res['duracion_seg']}s · {res['peso_mb']} MB · {res['palabras_subtituladas']} palabras)"
        )
        return 1
    except Exception as exc:
        api_json(base_url, f"/api/piezas/{pid}/produccion", env, {"estado": "error", "error": str(exc)[:220]})
        print(f"[{pid}] ERROR: {exc}", file=sys.stderr)
        return 0


def main() -> None:
    p = argparse.ArgumentParser(description="LEGATIX Worker Local de Renderizado Aislado 9:16")
    p.add_argument("--url", default="http://localhost:8000", help="URL de la Oficina Virtual (local o Render)")
    p.add_argument("--output-dir", default="", help="Carpeta aislada de renderizado (por defecto data/render_queue)")
    p.add_argument("--once", action="store_true", help="Procesa una pieza de la cola y termina")
    p.add_argument("--watch", action="store_true", help="Escucha la cola continuamente")
    p.add_argument("--all-pending", action="store_true", help="Toma también piezas sin marcar como solicitadas")
    p.add_argument("--pieza", default="", help="Procesar un ID de pieza específico (ej. PZA-XXXX)")
    p.add_argument("--whisper-model", default="base", help="Modelo faster-whisper (tiny, base, small)")
    p.add_argument("--bgm", default="", help="Ruta opcional de música de fondo MP3/WAV")
    p.add_argument("--interval", type=int, default=15, help="Segundos entre sondeos en modo --watch")
    p.add_argument("--ping-only", action="store_true", help="Solo envía heartbeat y verifica aislamiento sin renderizar")
    args = p.parse_args()

    env = cargar_env_local()
    rutas = resolver_entorno_aislado(env, override_dir=args.output_dir)
    bgm = Path(args.bgm) if args.bgm else None
    solo_sol = not args.all_pending and not bool(args.pieza)

    print(f"LEGATIX Video Worker (aislado) -> {args.url}")
    print(f"Espacio de renderizado aislado: {rutas['root']} (sin tocar entorno de edición local)")
    print("Herramientas detectadas:", ", ".join(detectar_herramientas()))

    if args.ping_only:
        res = api_json(
            args.url,
            "/api/produccion/heartbeat",
            env,
            {
                "host": socket.gethostname(),
                "herramientas": detectar_herramientas(),
                "directorio_aislado": str(rutas["root"]),
            },
        )
        print("Heartbeat OK:", json.dumps(res.get("herramientas", {}).get("worker_video", {}), ensure_ascii=False))
        return

    if args.watch:
        while True:
            try:
                procesar_ciclo(args.url, env, rutas, solo_sol, args.pieza, args.whisper_model, bgm)
            except Exception as exc:
                print(f"[worker] aviso de conexión: {exc}", file=sys.stderr)
            time.sleep(max(5, args.interval))
    else:
        n = procesar_ciclo(args.url, env, rutas, solo_sol, args.pieza, args.whisper_model, bgm)
        if n == 0:
            print("No había piezas pendientes que coincidieran en la cola.")


if __name__ == "__main__":
    main()
