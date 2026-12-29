(() => {
  const state = {
    marcas: [],
    marcasById: {},
    agentes: {},
    piezas: [],
    resumen: { totales: { reels: 0, posts: 0, pendientes: 0, publicadas: 0 }, por_marca: {} },
    gerencia: { cumplimiento_diario_pct: 0, piezas_generadas_hoy: 0, meta_diaria: 25, indice_calidad: 0, balance_neto_usd: 0, ordenes_recientes: [], alertas_estrategicas: [] },
    finanzas: { resumen: { ingresos_total: 0, gastos_total: 0, balance_neto: 0, presupuesto_total: 0, por_marca: {} }, movimientos: [] },
    ventas: { resumen: { abiertas: 0, ganadas: 0, pipeline_usd: 0, cerrado_usd: 0 }, oportunidades: [] },
    calidad: { resumen: { total: 0, promedio: 0, aprobadas: 0, observadas: 0 }, auditorias: [] },
    telemetria: [],
    filtroMarca: "todas",
    filtroEstado: "pendiente_autorizacion",
    deptActivo: "marketing",
    modalPiezaId: null,
    modalTab: "guion",
    ws: null,
  };

  const $ = (id) => document.getElementById(id);

  function esc(text) {
    return String(text ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function statusLabel(estado) {
    const map = {
      inactivo: "EN ESPERA",
      procesando: "TRABAJANDO",
      completado: "COMPLETADO",
      esperando: "BLOQUEADO",
      pendiente_autorizacion: "PENDIENTE OK",
      autorizado: "AUTORIZADO",
      programado: "PROGRAMADO",
      publicado: "PUBLICADO",
      descartado: "DESCARTADO",
      aprobado: "APROBADO",
      observado: "OBSERVADO",
      calificado: "EN SEGUIMIENTO",
      cerrada_ganada: "CERRADA ✓",
    };
    return map[estado] || estado;
  }

  function renderLlm() {
    const l = state.llm;
    const chip = $("llm-chip");
    if (!l || !chip) return;
    if (!l.disponible) {
      chip.textContent = "🧠 Razonamiento IA desconectado (falta la llave)";
      chip.className = "llm-chip llm-off";
    } else if (l.ultimo_error) {
      chip.textContent = `⚠️ ${l.proveedor} con problemas: ${l.ultimo_error.slice(0, 70)}`;
      chip.className = "llm-chip llm-warn";
    } else {
      chip.textContent = `🧠 ${l.proveedor} conectado · ${l.modelo} · ${l.llamadas_hoy}/${l.tope_diario} llamadas hoy`;
      chip.className = "llm-chip llm-on";
    }
  }

  function renderMeta() {
    const m = state.meta;
    const chip = $("meta-chip");
    if (!m || !chip) return;
    const cuentas = Object.values(m.marcas || {}).filter((c) => c.facebook || c.instagram).length;
    if (!m.token) {
      chip.textContent = "📣 Meta sin conectar · publicación simulada";
      chip.className = "llm-chip llm-off";
    } else {
      chip.textContent = `📣 Meta conectado · ${cuentas} marca(s) con cuentas`;
      chip.className = "llm-chip llm-on";
    }
  }

  function renderSupabase() {
    const s = state.supabase;
    const chip = $("supabase-chip");
    if (!s || !chip) return;
    if (!s.configurado) {
      chip.textContent = "☁️ Supabase sin configurar";
      chip.className = "llm-chip llm-off";
    } else if (s.tablas_listas) {
      chip.textContent = "☁️ Supabase DB activa";
      chip.className = "llm-chip llm-on";
    } else {
      chip.textContent = "☁️ Supabase conectado · falta aplicar SQL";
      chip.className = "llm-chip llm-warn";
    }
  }

  function renderGhl() {
    const g = state.ghl;
    const chip = $("ghl-chip");
    if (!g || !chip) return;
    if (!g.configurado) {
      chip.textContent = "🔁 GoHighLevel · falta webhook en .env";
      chip.className = "llm-chip llm-warn";
    } else {
      chip.textContent = `🔁 GoHighLevel conectado · ${g.marcas_activas || 5} marca(s)`;
      chip.className = "llm-chip llm-on";
    }
  }

  function cuota() {
    const c = state.config?.sistema?.cuota_diaria || {};
    return { r: c.reels_por_marca ?? 3, p: c.posts_por_marca ?? 1, c: c.carruseles_por_marca ?? 1, h: c.historias_por_marca ?? 2 };
  }

  function conectarWS() {
    const protocol = location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(`${protocol}//${location.host}/ws`);
    state.ws = ws;

    ws.onopen = () => {
      $("ws-dot").classList.add("online");
      $("ws-label").textContent = "EN VIVO · TIEMPO REAL";
    };

    ws.onclose = () => {
      $("ws-dot").classList.remove("online");
      $("ws-label").textContent = "RECONECTANDO...";
      setTimeout(conectarWS, 2000);
    };

    ws.onmessage = (event) => manejarEvento(JSON.parse(event.data));
  }

  function manejarEvento(msg) {
    if (msg.tipo === "estado_inicial") {
      state.marcas = msg.config.marcas || [];
      state.departamentos = msg.config.sistema?.departamentos || [];
      state.marcasById = {};
      state.marcas.forEach((m) => (state.marcasById[m.id] = m));
      state.agentes = msg.agentes || {};
      state.piezas = msg.piezas || [];
      state.resumen = msg.resumen || state.resumen;
      state.programacion = msg.programacion || state.programacion;
      state.gerencia = msg.gerencia || state.gerencia;
      state.personal = msg.personal || state.personal;
      state.config = msg.config;
      state.llm = msg.llm;
      state.meta = msg.meta;
      state.multired = msg.multired;
      state.herramientasMarketing = msg.herramientas_marketing;
      state.supabase = msg.supabase;
      state.ghl = msg.ghl;
      state.clientes = msg.clientes || [];
      state.ordenesGerencia = msg.ordenes_gerencia || [];
      state.apps = msg.apps || { apps: [], resumen: {} };
      state.finanzas = msg.finanzas || state.finanzas;
      state.ventas = msg.ventas || state.ventas;
      state.calidad = msg.calidad || state.calidad;
      state.telemetria = msg.telemetria || [];
      poblarSelectsMarcas();
      renderTodo(msg.conducto_activo || "");
      return;
    }

    if (msg.tipo === "estado_agente") {
      state.agentes[msg.agente] = msg.datos;
      renderAgente(msg.agente, msg.datos);
      actualizarBeams(msg.conducto_activo || "");
      return;
    }

    if (msg.tipo === "telemetria") {
      state.telemetria.push(msg.entrada);
      if (state.telemetria.length > 90) state.telemetria.shift();
      renderTelemetria();
      return;
    }

    if (msg.tipo === "pieza_nueva") {
      state.piezas.unshift(msg.pieza);
      if (msg.resumen) state.resumen = msg.resumen;
      renderHUD();
      renderMarcas();
      renderPiezas();
      return;
    }

    if (msg.tipo === "pieza_actualizada") {
      const idx = state.piezas.findIndex((p) => p.id === msg.pieza.id);
      if (idx >= 0) state.piezas[idx] = msg.pieza;
      else state.piezas.unshift(msg.pieza);
      if (msg.resumen) state.resumen = msg.resumen;
      renderHUD();
      renderMarcas();
      renderPiezas();
      if (state.modalPiezaId === msg.pieza.id) abrirModal(msg.pieza.id);
      return;
    }

    if (msg.tipo === "lead_web") {
      mostrarAviso(`📩 Nuevo mensaje de la web de Legatix: ${msg.cliente || "cliente"} — «${msg.mensaje || ""}». Revísalo en Ventas.`);
    }

    if (msg.tipo === "sincronizar") {
      if (msg.agentes) state.agentes = msg.agentes;
      if (msg.resumen) state.resumen = msg.resumen;
      if (msg.programacion) state.programacion = msg.programacion;
      if (msg.gerencia) state.gerencia = msg.gerencia;
      if (msg.ordenes_gerencia) state.ordenesGerencia = msg.ordenes_gerencia;
      if (msg.personal) state.personal = msg.personal;
      if (msg.clientes) state.clientes = msg.clientes;
      if (msg.apps) state.apps = msg.apps;
      if (msg.llm) state.llm = msg.llm;
      if (msg.meta) state.meta = msg.meta;
      if (msg.multired) state.multired = msg.multired;
      if (msg.herramientas_marketing) state.herramientasMarketing = msg.herramientas_marketing;
      if (msg.supabase) state.supabase = msg.supabase;
      if (msg.ghl) state.ghl = msg.ghl;
      if (msg.finanzas) state.finanzas = msg.finanzas;
      if (msg.ventas) state.ventas = msg.ventas;
      if (msg.calidad) state.calidad = msg.calidad;
      renderTodo(msg.conducto_activo || "");
    }
  }

  function renderTodo(conducto = "") {
    renderHUD();
    renderMarcas();
    Object.entries(state.agentes).forEach(([k, v]) => renderAgente(k, v));
    actualizarBeams(conducto);
    renderTelemetria();
    renderPiezas();
    renderGerencia();
    renderFinanzas();
    renderVentas();
    renderCalidad();
    renderDeptHero();
    renderPersonal();
    renderLegatix();
    renderClientes();
    renderClientesModulo();
    renderDesarrollo();
    renderMainScreens();
    renderLlm();
    renderMeta();
    renderSupabase();
    renderGhl();
    renderProgramacion();
    renderHerramientasMarketing();
  }

  function renderHerramientasMarketing() {
    const h = state.herramientasMarketing;
    const pills = $("mkt-tools-pills");
    const sum = $("mkt-tools-summary");
    if (!h || !pills || !sum) return;
    const w = h.worker_video || {};
    const cola = w.cola || {};
    const mr = h.multired || {};
    const metaOn = Boolean(h.meta?.activo);
    const workerOn = Boolean(w.en_linea);
    const herrsTxt = (w.herramientas && w.herramientas.length)
      ? w.herramientas.join(" · ")
      : "faster-whisper · librosa · ElevenLabs/Edge-TTS · HyperFrames · FFmpeg";
    const dirAislado = w.directorio_aislado || "data/render_queue";
    sum.textContent = workerOn
      ? `Worker Local EN LÍNEA (${w.host}) · ${cola.listos_con_video || 0} Reels con MP4 · ${cola.solicitados || 0} en cola · ${cola.pendientes_sin_video || 0} sin render.`
      : `Worker Local en reposo · ${cola.listos_con_video || 0} Reels con MP4 · ${cola.solicitados || 0} solicitados · ${cola.pendientes_sin_video || 0} pendientes de render 9:16.`;
    pills.innerHTML = [
      `<span class="tool-pill ${h.gemini?.activo ? "tool-on" : "tool-off"}">🧠 Gemini IA</span>`,
      `<span class="tool-pill ${metaOn ? "tool-on" : "tool-warn"}">📱 Meta IG/FB</span>`,
      `<span class="tool-pill ${mr.configurado ? "tool-on" : "tool-warn"}">🎵 TikTok / Multired (${esc(mr.configurado ? (mr.modo || mr.proveedor) : "pendiente .env")})</span>`,
      `<span class="tool-pill ${workerOn ? "tool-on" : "tool-idle"}">🎬 Worker Video 9:16 (${workerOn ? "EN LÍNEA" : "LOCAL"}: ${esc(herrsTxt)})</span>`,
      `<span class="tool-pill tool-idle" title="Carpeta aislada del entorno de edición local">🔒 Cola aislada: ${esc(dirAislado)}</span>`,
    ].join("");
  }

  if ($("btn-probar-multired")) {
    $("btn-probar-multired").addEventListener("click", async () => {
      const btn = $("btn-probar-multired");
      const fb = $("mkt-tools-feedback");
      btn.disabled = true;
      if (fb) fb.textContent = "Verificando conector multired TikTok...";
      try {
        const resp = await fetch("/api/multired/probar", { method: "POST" });
        const data = await resp.json();
        if (fb) fb.textContent = `${data.ok ? "✅" : "⚠️"} ${data.mensaje || "Sin respuesta"}`;
        await refrescarEstado();
      } catch (err) {
        if (fb) fb.textContent = `⚠️ Error probando multired: ${err.message}`;
      } finally {
        btn.disabled = false;
      }
    });
  }

  function poblarSelectsMarcas() {
    const orderSel = $("order-marca");
    const finSel = $("fin-marca");
    const ventaSel = $("venta-marca");
    const mktFilter = $("mkt-marca-filter");
    orderSel.innerHTML = `<option value="todas">Todas las marcas (5)</option>`;
    if (mktFilter) mktFilter.innerHTML = `<option value="todas">Todas las marcas</option>`;
    finSel.innerHTML = "";
    ventaSel.innerHTML = "";
    state.marcas.forEach((m) => {
      const o1 = document.createElement("option");
      o1.value = m.id;
      o1.textContent = m.nombre;
      orderSel.appendChild(o1);
      if (mktFilter) mktFilter.appendChild(o1.cloneNode(true));
      finSel.appendChild(o1.cloneNode(true));
      ventaSel.appendChild(o1.cloneNode(true));
    });
  }

  function renderHUD() {
    const t = state.resumen.totales || {};
    const q = cuota();
    const nm = state.marcas.length || 5;
    $("stat-reels").textContent = `${t.reels || 0} / ${q.r * nm}`;
    $("stat-posts").textContent = `${(t.posts || 0) + (t.carruseles || 0)} / ${(q.p + q.c) * nm}`;
    $("stat-historias").textContent = `${t.historias || 0} / ${q.h * nm}`;
    if ($("chip-cuota")) $("chip-cuota").textContent = `${q.r}R + ${q.p}P + ${q.c}C + ${q.h}H / DÍA`;
    $("stat-pendientes").textContent = `${t.pendientes || 0}`;
    const bal = state.finanzas.resumen?.balance_neto || 0;
    $("stat-balance").textContent = `${bal < 0 ? "-" : ""}$${Math.abs(bal).toFixed(2)}`;
    $("badge-pendientes").textContent = `${t.pendientes || 0}`;
    if ($("badge-programadas")) $("badge-programadas").textContent = `${t.programadas || 0}`;
    $("badge-publicadas").textContent = `${t.publicadas || 0}`;
    $("tab-cnt-mkt").textContent = `${t.pendientes || 0}`;
    $("tab-cnt-vta").textContent = `${state.ventas.resumen?.abiertas || 0}`;
    $("tab-cnt-qa").textContent = `${state.calidad.resumen?.total || 0}`;
    if ($("tab-cnt-dev")) $("tab-cnt-dev").textContent = `${state.apps?.resumen?.total || 0}`;
  }

  function renderMarcas() {
    if ($("mkt-marca-filter")) $("mkt-marca-filter").value = state.filtroMarca;
    if (!$("brands-list")) return;
    const porMarca = state.resumen.por_marca || {};
    const tt = state.resumen.totales || {};
    const totalHoy = (tt.reels || 0) + (tt.posts || 0) + (tt.carruseles || 0) + (tt.historias || 0);
    const qq = cuota();
    $("quota-todas").textContent = `${totalHoy} / ${(qq.r + qq.p + qq.c + qq.h) * (state.marcas.length || 5)}`;
    $("brand-all-btn").classList.toggle("active", state.filtroMarca === "todas");

    $("brands-list").innerHTML = state.marcas
      .map((m) => {
        const st = porMarca[m.id] || { reels: 0, posts: 0, carruseles: 0, historias: 0 };
        const qm = cuota();
        const colores = Object.values(m.colores_corporativos || {}).filter(Boolean).slice(0, 4);
        const prim = m.colores_corporativos?.primario || "#0F2B7A";
        const sec = m.colores_corporativos?.secundario || "#D4AF37";
        const thumb = m.logo_path
          ? `<img src="/${esc(m.logo_path)}" alt="${esc(m.nombre)}" />`
          : `<div class="brand-monogram" style="background:linear-gradient(135deg,${prim},${sec});color:#F2D272;">JC</div>`;

        return `
          <button class="brand-card ${state.filtroMarca === m.id ? "active" : ""}" data-marca="${esc(m.id)}" type="button">
            <div class="brand-thumb">${thumb}</div>
            <div class="brand-info">
              <div class="brand-top-row">
                <strong>${esc(m.nombre)}</strong>
                <span class="brand-quota">${st.reels}/${qm.r}R · ${(st.posts || 0) + (st.carruseles || 0)}/${qm.p + qm.c}P · ${st.historias || 0}/${qm.h}H</span>
              </div>
              <span class="brand-sub">${esc(m.identidad?.eslogan || m.identidad?.estilo_visual || "")}</span>
              <div class="swatches-row">
                ${colores.map((hex) => `<span class="swatch-dot" style="background:${hex}" title="${hex}"></span>`).join("")}
              </div>
            </div>
          </button>
        `;
      })
      .join("");

    $("brands-list").querySelectorAll(".brand-card").forEach((btn) => {
      btn.addEventListener("click", () => seleccionarMarca(btn.dataset.marca));
    });
  }

  function seleccionarMarca(marcaId) {
    state.filtroMarca = marcaId;
    const m = state.marcasById[marcaId];
    document.documentElement.style.setProperty("--accent-brand", m?.colores_corporativos?.primario || "#0ea5e9");
    if (marcaId !== "todas") {
      $("order-marca").value = marcaId;
      if ($("order-modo").value === "rutina_completa") $("order-modo").value = "rutina_marca";
    } else {
      $("order-marca").value = "todas";
    }
    renderMarcas();
    renderPiezas();
    renderFinanzas();
    renderVentas();
  }

  function buildHoverInfo(clave, datos) {
    const est = statusLabel(datos.estado || "inactivo");
    const tarea = datos.tarea || ROL_AGENTE[clave] || "En espera de instrucciones";
    const marca = datos.marca_nombre ? ` · ${datos.marca_nombre}` : "";
    const hora = datos.actualizado_en ? ` (${datos.actualizado_en})` : "";
    return `[${est}${marca}] ${tarea}${hora}`;
  }

  function renderAgente(clave, datos) {
    // 1. Hotspots en la escena 3D
    const desk = $(`desk-${clave}`);
    const led = $(`led-${clave}`);
    const dtask = $(`desk-task-${clave}`);
    if (desk) {
      desk.classList.remove("is-active", "is-done");
      if (datos.estado === "procesando") desk.classList.add("is-active");
      else if (datos.estado === "completado") desk.classList.add("is-done");
    }
    if (led) led.className = `node-led ${datos.estado}`;
    if (dtask) dtask.textContent = buildHoverInfo(clave, datos);

    // 2. Mini cards de Marketing
    const card = $(`card-${clave}`);
    const st = $(`st-${clave}`);
    const msg = $(`msg-${clave}`);
    const bar = $(`bar-${clave}`);
    if (card) card.classList.toggle("is-active", datos.estado === "procesando");
    if (st) {
      st.className = `st-pill st-${datos.estado}`;
      st.textContent = statusLabel(datos.estado);
    }
    if (msg) msg.textContent = datos.tarea || "";
    if (bar) bar.style.width = `${datos.progreso || 0}%`;
    renderMainScreens();
    if (state.departamentos && $("dept-office")) renderDeptHero();
  }

  function actualizarBeams(conducto) {
    document.querySelectorAll(".beam-path").forEach((b) => b.classList.remove("active"));
    const mapa = {
      "gerencia->coordinadores": ["beam-gerencia-marketing", "beam-gerencia-administracion", "beam-gerencia-ventas"],
      "gerencia->marketing": ["beam-gerencia-marketing"],
      "gerencia->administracion": ["beam-gerencia-administracion"],
      "gerencia->ventas": ["beam-gerencia-ventas"],
      "marketing->calidad": ["beam-marketing-calidad"],
      "administracion->calidad": ["beam-administracion-calidad"],
    };
    (mapa[conducto] || []).forEach((id) => {
      const el = $(id);
      if (el) el.classList.add("active");
    });

    const labels = {
      "gerencia->coordinadores": "GERENCIA DELEGANDO ORDEN ESTRATÉGICA → MARKETING · ADMINISTRACIÓN · VENTAS",
      "gerencia->marketing": "GERENCIA → COORDINADOR DE MARKETING → 4 ESPECIALISTAS EN PRODUCCIÓN",
      "gerencia->administracion": "GERENCIA → COORDINADOR DE ADMINISTRACIÓN (CONTROL FINANCIERO)",
      "gerencia->ventas": "GERENCIA → COORDINADOR DE VENTAS (EMBUDO COMERCIAL)",
      "marketing->calidad": "MARKETING → DEPARTAMENTO DE CALIDAD (AUDITORÍA PREVIA A TU AUTORIZACIÓN)",
      "administracion->calidad": "ADMINISTRACIÓN → DEPARTAMENTO DE CALIDAD (AUDITORÍA PRESUPUESTARIA)",
      "autorizacion->publicador": "AUTORIZACIÓN CONFIRMADA → PUBLICADOR EMITIENDO EN IG · TIKTOK · FACEBOOK",
    };
    $("conduit-label").textContent =
      labels[conducto] || "GERENCIA LISTA · HAZ CLIC EN CUALQUIER ESCRITORIO O EMITE UNA ORDEN ABAJO";
  }

  function renderTelemetria() {
    const feed = $("telemetry-feed");
    if (!feed) return;
    if (!state.telemetria.length) {
      feed.innerHTML = `<div class="empty-msg">Esperando actividad de los departamentos...</div>`;
      return;
    }
    feed.innerHTML = state.telemetria
      .map((item) => {
        const hora = (item.creado_en || "").split(" ")[1] || item.creado_en;
        return `
          <div class="log-item nivel-${esc(item.nivel)}">
            <div class="log-meta">
              <span>[${esc(item.agente.toUpperCase())}]</span>
              <span class="log-time">${esc(hora)}</span>
            </div>
            <div>${esc(item.mensaje)}</div>
          </div>
        `;
      })
      .join("");
    feed.scrollTop = feed.scrollHeight;
  }

  function renderProgramacion() {
    const p = state.programacion;
    if (!p || !$("schedule-summary")) return;
    const cm = p.conteo_manana || { total: 0, pendientes: 0, programadas: 0 };
    const ch = p.conteo_hoy || { total: 0, pendientes: 0, programadas: 0 };
    const prox = p.proxima_pieza
      ? ` · Próxima emisión: ${p.proxima_pieza.marca_nombre} (${p.proxima_pieza.programado_para})`
      : "";
    $("schedule-summary").textContent =
      `Mañana (${p.manana}): ${cm.total}/${p.meta_diaria} listas (${cm.programadas} programadas, ${cm.pendientes} pendientes) · ` +
      `Hoy (${p.hoy}): ${ch.programadas} programadas · Corte: ${p.hora_corte} (inicio auto ${p.hora_disparo_auto})${prox}`;
    if ($("sched-auto-chk")) $("sched-auto-chk").checked = Boolean(p.activo);
    if ($("sched-auto-hora") && document.activeElement !== $("sched-auto-hora")) {
      $("sched-auto-hora").value = p.hora_disparo_auto || "15:30";
    }
  }

  function formatProgLabel(dtStr) {
    if (!dtStr) return "";
    const parts = String(dtStr).split(" ");
    if (parts.length < 2) return dtStr;
    return `${parts[0]} · ${parts[1]}`;
  }

  function buildGraphicMarkup(pieza, compact = true) {
    const g = pieza.grafica || {};
    const pal = g.paleta || {};
    const bg = `linear-gradient(145deg, ${pal.fondo || "#090B12"} 0%, ${pal.primario || "#D9B166"} 135%)`;
    const accent = pal.acento || pal.secundario || "#F3D89B";
    const textColor = pal.texto || "#FFFFFF";
    const logoHtml = g.logo_url
      ? `<img class="preview-logo" src="${esc(g.logo_url)}" alt="${esc(pieza.marca_nombre)}" />`
      : `<div class="preview-monogram" style="background:${pal.primario || "#0F2B7A"};color:${pal.secundario || "#F2D272"};">${esc(g.monograma || "JC")}</div>`;
    const charThumb = g.personaje_url
      ? `<img class="piece-char-thumb" src="${esc(g.personaje_url)}" alt="${esc(g.personaje_nombre || "Personaje")}" title="Personaje principal: ${esc(g.personaje_nombre || "")}" />`
      : "";
    const horaPill = pieza.programado_para ? formatProgLabel(pieza.programado_para) : (g.hora_sugerida || "HOY");

    return {
      style: `background:${bg};color:${textColor};border-bottom:3px solid ${accent};`,
      html: `
        <div class="preview-top">
          <div class="preview-logo-wrap">
            ${logoHtml}
            ${charThumb}
            <span style="font-size:${compact ? "11px" : "13px"};font-weight:700;">${esc(pieza.marca_nombre)}</span>
          </div>
          <span class="preview-format-pill">${esc(g.badge || pieza.tipo.toUpperCase())}</span>
        </div>
        <div class="preview-headline" style="font-size:${compact ? "13.5px" : "19px"};">
          ${esc(g.titular_visual || pieza.titulo)}
        </div>
        <div class="preview-bottom">
          <span style="font-size:10px;opacity:0.92;max-width:60%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(g.subtitulo_visual || "")}</span>
          <span style="background:${accent};color:#08090c;padding:2px 7px;border-radius:6px;font-weight:700;font-size:9.5px;">🗓️ ${esc(horaPill)}</span>
        </div>
      `,
    };
  }

  function renderPiezas() {
    renderFormatTabs();
    const filtradas = state.piezas.filter((p) => {
      if (state.filtroMarca !== "todas" && p.marca_id !== state.filtroMarca) return false;
      if (state.filtroFormato === "post" && !["post", "carrusel"].includes(p.tipo)) return false;
      if (["reel", "historia"].includes(state.filtroFormato) && p.tipo !== state.filtroFormato) return false;
      if (state.filtroEstado === "todos") return p.estado !== "descartado";
      return p.estado === state.filtroEstado;
    });
    if (state.filtroEstado === "programado") {
      filtradas.sort((a, b) => String(a.programado_para || "").localeCompare(String(b.programado_para || "")));
    }

    if (!filtradas.length) {
      $("pieces-grid").innerHTML = `
        <div class="empty-pieces">
          <strong>Sin piezas en esta vista.</strong>
          <p>Envía una orden desde la <strong>Consola de Gerencia</strong> arriba o pulsa <strong>🗓️ Generar parrilla mañana</strong> para crear las piezas antes de las 5:00 PM.</p>
        </div>
      `;
      return;
    }

    $("pieces-grid").innerHTML = filtradas
      .map((p) => {
        const preview = buildGraphicMarkup(p, true);
        const pendiente = p.estado === "pendiente_autorizacion";
        const qaScore = p.calidad?.puntaje ? `QA ${p.calidad.puntaje}/100` : "QA OK";
        const esPrueba = p.grafica?.destino_reel === "prueba";
        const trialBadge = esPrueba ? `<span class="trial-tag">🧪 PRUEBA / TRIAL</span>` : "";
        const progTxt = p.programado_para ? `🗓️ ${esc(formatProgLabel(p.programado_para))}` : "Sin hora asignada";
        const redesProg = Object.entries(p.programacion || {})
          .filter(([, info]) => info && info.estado)
          .map(([red, info]) => `${red.toUpperCase()}: ${info.estado === "programado_meta" ? "Meta Calendar ✓" : info.estado === "programado_cola" ? "Cola auto" : info.estado === "enviado_ghl" ? "GHL ✓" : info.estado}`)
          .join(" · ");
        return `
          <article class="piece-card">
            <div class="piece-preview tipo-${esc(p.tipo)}" style="${preview.style}">${preview.html}</div>
            <div class="piece-content">
              <div class="piece-meta-row">
                <span class="piece-brand-label">${trialBadge}${esc(p.id)} · ${esc(p.grafica?.badge || p.tipo)} · ${qaScore}</span>
                <span class="st-pill st-${esc(p.estado)}">${statusLabel(p.estado)}</span>
              </div>
              <div class="piece-title">${esc(p.titulo)}</div>
              <div class="piece-schedule-bar">${progTxt}${redesProg ? ` · <em>${esc(redesProg)}</em>` : ""}</div>
              <div class="piece-trend">Tendencia ${esc(p.tendencia?.score_tendencia || 90)}%: ${esc(p.tendencia?.tema || "")}</div>
              <div class="piece-actions">
                <button class="btn-outline btn-inspect" data-id="${esc(p.id)}" type="button">Inspeccionar</button>
                ${pendiente ? `<button class="btn-gold btn-quick-ok" data-id="${esc(p.id)}" type="button">🗓️ Programar</button>` : ""}
              </div>
            </div>
          </article>
        `;
      })
      .join("");

    $("pieces-grid").querySelectorAll(".btn-inspect").forEach((b) => b.addEventListener("click", () => abrirModal(b.dataset.id)));
    $("pieces-grid").querySelectorAll(".btn-quick-ok").forEach((b) => b.addEventListener("click", () => autorizarPieza(b.dataset.id, false)));
  }

  function renderGerencia() {
    const g = state.gerencia || {};
    $("gerencia-kpis").innerHTML = `
      <div class="kpi-card"><span>CUMPLIMIENTO DIARIO</span><strong>${g.cumplimiento_diario_pct || 0}%</strong></div>
      <div class="kpi-card"><span>PIEZAS HOY / META</span><strong>${g.piezas_generadas_hoy || 0} / ${g.meta_diaria || 25}</strong></div>
      <div class="kpi-card"><span>ÍNDICE DE CALIDAD</span><strong>${g.indice_calidad || 0}/100</strong></div>
      <div class="kpi-card"><span>BALANCE FINANCIERO</span><strong>$${(g.balance_neto_usd || 0).toFixed(2)}</strong></div>
    `;
    $("gerencia-alertas").innerHTML = (g.alertas_estrategicas || []).map((a) => `<li>${esc(a)}</li>`).join("");
    renderCmd();
  }

  // ===== CENTRO DE MANDO DE GERENCIA: elegir departamento → destinatario → orden, con historial =====
  const CMD_DEPTS = [
    { id: "marketing", icono: "📣", nombre: "Marketing", coord: "coord_marketing", agentes: ["coord_marketing", "tendencias", "guionista", "graficas", "publicador"],
      aviso: "Orden al Coordinador de Marketing = rutina de producción completa de la marca (Reels, Posts, Carruseles, Historias). Nada se publica sin tu autorización." },
    { id: "administracion", icono: "💰", nombre: "Administración", coord: "coord_administracion", agentes: ["coord_administracion", "fin_personal", "fin_legatix", "presupuestos_clientes"],
      aviso: "Para registrar movimientos escribe: «gasto 25 almuerzo» o «ingreso 300 asesoría»." },
    { id: "ventas", icono: "💼", nombre: "Ventas", coord: "coord_ventas", agentes: ["coord_ventas", "ventas_digitales"], aviso: "" },
    { id: "calidad", icono: "🛡️", nombre: "Calidad", coord: "calidad", agentes: ["calidad"], aviso: "" },
    { id: "desarrollo", icono: "💻", nombre: "Desarrollo Tecnológico", coord: "coord_desarrollo", agentes: ["coord_desarrollo", "apps_portafolio", "planificador_dev"],
      aviso: "Para registrar una app escribe: «nueva app Nombre»." },
  ];
  state.cmdDept = state.cmdDept || "marketing";
  state.cmdFiltro = state.cmdFiltro || "todos";

  function deptDeOrden(o) {
    const modo = String(o.modo || "");
    if (modo.startsWith("directa:")) return (o.plan && o.plan.departamento) || "gerencia";
    return "marketing"; // rutinas despachadas por Gerencia bajan primero por Marketing
  }

  function nombreAgenteCmd(k) {
    const a = state.agentes[k] || {};
    return a.nombre || k;
  }

  function renderCmdForm(forzar = false) {
    const dep = CMD_DEPTS.find((d) => d.id === state.cmdDept) || CMD_DEPTS[0];
    const selA = $("cmd-agente");
    if (!selA) return;
    if (forzar || selA.dataset.dept !== dep.id) {
      selA.dataset.dept = dep.id;
      selA.innerHTML = dep.agentes
        .map((k, i) => `<option value="${esc(k)}">${i === 0 ? "👔 " : "👤 "}${esc(nombreAgenteCmd(k))}${i === 0 ? " (coordinador)" : ""}</option>`)
        .join("");
    }
    const selM = $("cmd-marca");
    if (selM && !selM.options.length) {
      selM.innerHTML = (state.marcas || []).map((m) => `<option value="${esc(m.id)}">${esc(m.nombre)}</option>`).join("");
    }
    $("cmd-target").innerHTML = `${dep.icono} <strong>${esc(dep.nombre)}</strong> · ${dep.agentes.length} integrante(s)`;
    const aviso = $("cmd-aviso");
    if (aviso) aviso.textContent = dep.aviso;
  }

  function renderCmd() {
    const cont = $("cmd-depts");
    if (!cont) return;
    const ords = state.ordenesGerencia || [];
    cont.innerHTML = CMD_DEPTS.map((d) => {
      const c = state.agentes[d.coord] || {};
      const delDept = ords.filter((o) => deptDeOrden(o) === d.id);
      const ult = delDept[0];
      const activa = state.cmdDept === d.id ? "active" : "";
      return `
        <button type="button" class="cmd-dept ${activa}" data-dept="${esc(d.id)}">
          <span class="cmd-dept-ico">${d.icono}</span>
          <strong>${esc(d.nombre)}</strong>
          <small>${esc(c.nombre || "Coordinador")} · ${esc(String(c.estado || "inactivo").toUpperCase())}</small>
          <em>${delDept.length} orden(es)${ult ? ` · última: ${esc(String(ult.instruccion).slice(0, 38))}` : ""}</em>
        </button>`;
    }).join("");
    cont.querySelectorAll(".cmd-dept").forEach((b) =>
      b.addEventListener("click", () => {
        state.cmdDept = b.dataset.dept;
        renderCmd();
        renderCmdForm();
        $("cmd-text").focus();
      })
    );
    renderCmdForm();

    // Filtro + historial
    const filtros = [{ id: "todos", nombre: "Todos" }, ...CMD_DEPTS.map((d) => ({ id: d.id, nombre: `${d.icono} ${d.nombre}` }))];
    $("cmd-filter").innerHTML = filtros
      .map((f) => `<button type="button" class="cmd-chip ${state.cmdFiltro === f.id ? "active" : ""}" data-f="${esc(f.id)}">${esc(f.nombre)}</button>`)
      .join("");
    $("cmd-filter").querySelectorAll(".cmd-chip").forEach((b) =>
      b.addEventListener("click", () => {
        state.cmdFiltro = b.dataset.f;
        renderCmd();
      })
    );
    const lista = ords.filter((o) => state.cmdFiltro === "todos" || deptDeOrden(o) === state.cmdFiltro).slice(0, 40);
    $("gerencia-ordenes").innerHTML = lista.length
      ? lista
          .map((o) => {
            const did = deptDeOrden(o);
            const dep = CMD_DEPTS.find((d) => d.id === did);
            const p = o.plan || {};
            const dest = p.agente_nombre || (dep ? `Coord. de ${dep.nombre} (rutina)` : "Gerencia");
            const marca = (state.marcasById[o.marca_id] || {}).nombre || o.marca_id;
            const det = (p.detalle || []).map((d) => `<div class="agent-line">• ${esc(d)}</div>`).join("");
            return `
              <details class="cmd-order">
                <summary>
                  <span class="cmd-order-dept">${dep ? dep.icono : "🏛️"} ${esc(dep ? dep.nombre : "Gerencia")}</span>
                  <span class="cmd-order-main"><strong>${esc(o.instruccion)}</strong><small>→ ${esc(dest)} · ${esc(marca)} · ${esc(o.creado_en)} · ${esc(o.id)}</small></span>
                  <span class="st-pill st-${esc(o.estado)}">${esc(String(o.estado).replace("_", " "))}</span>
                </summary>
                <div class="cmd-order-body">${p.resumen ? `<strong>${esc(p.resumen)}</strong>` : '<em>Sin resultado todavía.</em>'}${det}</div>
              </details>`;
          })
          .join("")
      : `<div class="empty-msg">Aún no has emitido órdenes${state.cmdFiltro === "todos" ? "" : " a este departamento"}. Elige un departamento arriba y envía la primera.</div>`;
  }

  if ($("cmd-form")) {
    $("cmd-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = $("cmd-send");
      const texto = $("cmd-text").value.trim();
      if (!texto) return;
      const agente = $("cmd-agente").value;
      btn.disabled = true;
      btn.textContent = "ENVIANDO...";
      $("cmd-result").innerHTML = `<div class="empty-msg">${esc(nombreAgenteCmd(agente))} está ejecutando tu orden...</div>`;
      try {
        const resp = await fetch(`/api/agentes/${encodeURIComponent(agente)}/orden`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ marca_id: $("cmd-marca").value, instruccion: texto }),
        });
        const data = await resp.json();
        if (!data.ok) throw new Error(data.error || "Error");
        const r = data.resultado;
        $("cmd-text").value = "";
        $("cmd-result").innerHTML = `
          <div class="scene-block">
            <div class="scene-time">✅ RESPUESTA DE ${esc(String(r.nombre).toUpperCase())} · ${esc(r.marca)}</div>
            <strong>${esc(r.resumen)}</strong>
            ${(r.detalle || []).map((d) => `<div class="agent-line">• ${esc(d)}</div>`).join("")}
          </div>`;
      } catch (err) {
        $("cmd-result").innerHTML = `<div class="scene-block">No se pudo ejecutar la orden: ${esc(err.message)}</div>`;
      } finally {
        btn.disabled = false;
        btn.textContent = "ENVIAR ORDEN →";
      }
    });
    acoplarBotonVoz($("cmd-text"), $("cmd-form"), false);
  }

  function renderFinanzas() {
    const r = state.finanzas.resumen || {};
    $("finanzas-kpis").innerHTML = `
      <div class="kpi-card"><span>INGRESOS TOTALES</span><strong style="color:var(--green)">+$${(r.ingresos_total || 0).toFixed(2)}</strong></div>
      <div class="kpi-card"><span>GASTOS TOTALES</span><strong style="color:var(--red)">-$${(r.gastos_total || 0).toFixed(2)}</strong></div>
      <div class="kpi-card"><span>BALANCE NETO</span><strong>$${(r.balance_neto || 0).toFixed(2)}</strong></div>
      <div class="kpi-card"><span>PRESUPUESTO MENSUAL</span><strong>$${(r.presupuesto_total || 0).toFixed(0)}</strong></div>
    `;

    $("finanzas-presupuestos").innerHTML = state.marcas
      .map((m) => {
        const d = (r.por_marca || {})[m.id] || { gastos: 0, ingresos: 0, presupuesto: m.presupuesto_mensual_usd || 400, uso_pct: 0 };
        return `
          <div class="budget-row">
            <div class="budget-head">
              <strong>${esc(m.nombre)}</strong>
              <span>Gasto $${d.gastos.toFixed(2)} / $${d.presupuesto.toFixed(0)} (${d.uso_pct}%) · Ingresos $${d.ingresos.toFixed(2)}</span>
            </div>
            <div class="budget-track"><div class="budget-fill" style="width:${Math.min(100, d.uso_pct)}%"></div></div>
          </div>
        `;
      })
      .join("");

    const movs = (state.finanzas.movimientos || []).filter(
      (m) => state.filtroMarca === "todas" || m.marca_id === state.filtroMarca
    );
    $("finanzas-movimientos").innerHTML = movs.length
      ? movs
          .map(
            (m) => `
          <div class="record-row">
            <div>
              <strong>${esc(m.concepto)}</strong>
              <small>${esc(m.marca_nombre)} · ${esc(m.categoria)} · ${esc(m.creado_en)}</small>
            </div>
            <span class="${m.tipo === "ingreso" ? "amount-pos" : "amount-neg"}">
              ${m.tipo === "ingreso" ? "+" : "-"}$${Number(m.monto_usd).toFixed(2)}
            </span>
          </div>
        `
          )
          .join("")
      : `<div class="empty-msg">Sin movimientos registrados. Registra un ingreso o gasto a la izquierda.</div>`;
  }

  function mostrarAviso(texto) {
    const t = document.createElement("div");
    t.className = "toast-lead";
    t.textContent = texto;
    t.addEventListener("click", () => t.remove());
    document.body.appendChild(t);
    setTimeout(() => t.remove(), 15000);
  }

  function renderVentas() {
    const r = state.ventas.resumen || {};
    $("ventas-kpis").innerHTML = `
      <div class="kpi-card"><span>LEADS EN SEGUIMIENTO</span><strong>${r.abiertas || 0}</strong></div>
      <div class="kpi-card"><span>PIPELINE ACTIVO</span><strong>$${(r.pipeline_usd || 0).toFixed(2)}</strong></div>
      <div class="kpi-card"><span>VENTAS CERRADAS</span><strong>${r.ganadas || 0}</strong></div>
      <div class="kpi-card"><span>INGRESO CERRADO</span><strong style="color:var(--green)">$${(r.cerrado_usd || 0).toFixed(2)}</strong></div>
    `;

    const ops = (state.ventas.oportunidades || []).filter(
      (o) => state.filtroMarca === "todas" || o.marca_id === state.filtroMarca
    );
    $("ventas-lista").innerHTML = ops.length
      ? ops
          .map(
            (o) => `
          <div class="record-row">
            <div>
              <strong>${esc(o.cliente)} · $${Number(o.valor_estimado_usd).toFixed(2)}</strong>
              <small>${esc(o.marca_nombre)} · ${esc(o.canal)} · ${esc(o.oferta)}</small>
              ${
                /MENSAJE DEL CLIENTE/.test(o.guion_cierre || "")
                  ? `<details class="lead-msg" ${o.etapa === "calificado" ? "open" : ""}><summary>📩 Ver mensaje y respuesta sugerida</summary><pre>${esc(o.guion_cierre)}</pre></details>`
                  : ""
              }
            </div>
            ${
              o.etapa !== "cerrada_ganada"
                ? `<button class="btn-gold btn-close-sale" data-id="${esc(o.id)}" type="button">✓ Cerrar Venta</button>`
                : `<span class="st-pill st-cerrada_ganada">CERRADA ✓</span>`
            }
          </div>
        `
          )
          .join("")
      : `<div class="empty-msg">Aún no hay oportunidades en el embudo. Despacha una orden o crea un lead.</div>`;

    $("ventas-lista").querySelectorAll(".btn-close-sale").forEach((b) => {
      b.addEventListener("click", async () => {
        await fetch(`/api/ventas/oportunidades/${encodeURIComponent(b.dataset.id)}/cerrar`, { method: "POST" });
      });
    });
  }

  function renderCalidad() {
    const r = state.calidad.resumen || {};
    $("calidad-kpis").innerHTML = `
      <div class="kpi-card"><span>AUDITORÍAS REALIZADAS</span><strong>${r.total || 0}</strong></div>
      <div class="kpi-card"><span>PUNTAJE PROMEDIO</span><strong>${r.promedio || 0}/100</strong></div>
      <div class="kpi-card"><span>APROBADAS QA</span><strong style="color:var(--green)">${r.aprobadas || 0}</strong></div>
      <div class="kpi-card"><span>OBSERVACIONES</span><strong style="color:var(--amber)">${r.observadas || 0}</strong></div>
    `;

    const auds = state.calidad.auditorias || [];
    $("calidad-auditorias").innerHTML = auds.length
      ? auds
          .map(
            (a) => `
          <div class="audit-card">
            <div class="audit-head">
              <strong>${esc(a.id)} · ${esc(a.departamento.toUpperCase())} (${esc(a.objetivo_id)})</strong>
              <span class="st-pill st-${esc(a.veredicto)}">${esc(a.puntaje)}/100 · ${statusLabel(a.veredicto)}</span>
            </div>
            ${(a.hallazgos || [])
              .map((h) => `<div class="audit-check">${h.ok ? "✅" : "⚠️"} <strong>${esc(h.criterio)}:</strong> ${esc(h.detalle)}</div>`)
              .join("")}
          </div>
        `
          )
          .join("")
      : `<div class="empty-msg">El Departamento de Calidad auditará automáticamente cada pieza y movimiento registrado.</div>`;
  }

  const COORD_POR_DEPTO = {
    gerencia: "director",
    marketing: "coord_marketing",
    administracion: "coord_administracion",
    ventas: "coord_ventas",
    calidad: "calidad",
    desarrollo: "coord_desarrollo",
  };

  const ROL_AGENTE = {
    director: "Dirección estratégica y órdenes a coordinadores",
    coord_marketing: "Coordina a los 4 especialistas de Marketing",
    tendencias: "Investiga tendencias y mercado por marca",
    guionista: "Guiones de Reels y copies IG · TikTok · FB",
    graficas: "Diseño con logo y colores corporativos",
    publicador: "Emite solo con tu autorización",
    coord_administracion: "Coordina finanzas y presupuestos",
    fin_personal: "Tu presupuesto y finanzas personales",
    fin_legatix: "Finanzas de Legatix como empresa",
    presupuestos_clientes: "Presupuestos de cada cliente",
    coord_ventas: "Coordina embudo y cierres comerciales",
    ventas_digitales: "Ventas por Instagram, Facebook y TikTok",
    calidad: "Supervisa que todos los departamentos trabajen sin errores",
    coord_desarrollo: "Coordina el portafolio y el desarrollo de tus aplicaciones",
    apps_portafolio: "Guarda y clasifica todas tus apps",
    planificador_dev: "Prioriza qué desarrollar a continuación",
  };

  // ===== PANTALLAS ANIMADAS EN VIVO Y OFICINAS ADYACENTES =====
  const MAIN_SCREENS = [
    { agente: "director", x: 45.4, y: 52.0, w: 6.2, h: 6.8, skew: 7 },
    { agente: "director", x: 54.6, y: 52.0, w: 6.2, h: 6.8, skew: -7 },
    { agente: "coord_marketing", x: 32.0, y: 60.2, w: 6.8, h: 7.8, skew: -11 },
    { agente: "coord_administracion", x: 68.0, y: 60.2, w: 6.8, h: 7.8, skew: 11 },
    { agente: "coord_ventas", x: 22.0, y: 71.2, w: 8.2, h: 9.8, skew: -13 },
    { agente: "calidad", x: 78.0, y: 71.2, w: 8.2, h: 9.8, skew: 13 },
    { agente: "coord_desarrollo", x: 49.8, y: 71.6, w: 15.5, h: 8.2, skew: 0 },
  ];

  // Posiciones compactas EN LA PARTE SUPERIOR de cada avatar (justo encima de su cabeza, sin taparlo)
  const DEPT_SCENES = {
    marketing: {
      img: "/assets/offices/marketing.jpg",
      nodes: {
        coord_marketing: { x: 50.0, y: 44.5 },
        tendencias: { x: 28.2, y: 52.5 },
        guionista: { x: 71.8, y: 52.5 },
        graficas: { x: 16.2, y: 61.5 },
        publicador: { x: 83.8, y: 61.5 },
      },
      screens: [
        { agente: "coord_marketing", x: 45.4, y: 52.2, w: 6.2, h: 6.6, skew: 7 },
        { agente: "coord_marketing", x: 54.6, y: 52.2, w: 6.2, h: 6.6, skew: -7 },
        { agente: "tendencias", x: 32.0, y: 60.2, w: 6.8, h: 7.6, skew: -11 },
        { agente: "guionista", x: 68.0, y: 60.2, w: 6.8, h: 7.6, skew: 11 },
        { agente: "graficas", x: 22.0, y: 71.2, w: 8.4, h: 9.8, skew: -13 },
        { agente: "publicador", x: 78.0, y: 71.2, w: 8.4, h: 9.8, skew: 13 },
      ],
    },
    administracion: {
      img: "/assets/offices/administracion.jpg",
      nodes: {
        coord_administracion: { x: 50.0, y: 44.5 },
        fin_personal: { x: 28.2, y: 52.5 },
        fin_legatix: { x: 71.8, y: 52.5 },
        presupuestos_clientes: { x: 50.0, y: 63.5 },
      },
      screens: [
        { agente: "coord_administracion", x: 45.4, y: 52.0, w: 6.0, h: 6.5, skew: 7 },
        { agente: "coord_administracion", x: 54.6, y: 52.0, w: 6.0, h: 6.5, skew: -7 },
        { agente: "fin_personal", x: 32.0, y: 60.2, w: 6.8, h: 7.6, skew: -11 },
        { agente: "fin_legatix", x: 68.0, y: 60.2, w: 6.8, h: 7.6, skew: 11 },
        { agente: "presupuestos_clientes", x: 50.0, y: 71.5, w: 14.5, h: 8.5, skew: 0 },
      ],
    },
    ventas: {
      img: "/assets/offices/ventas.jpg",
      nodes: {
        coord_ventas: { x: 50.0, y: 44.5 },
        ventas_digitales: { x: 50.0, y: 62.5 },
      },
      screens: [
        { agente: "coord_ventas", x: 45.4, y: 52.2, w: 6.2, h: 6.5, skew: 7 },
        { agente: "coord_ventas", x: 54.6, y: 52.2, w: 6.2, h: 6.5, skew: -7 },
        { agente: "ventas_digitales", x: 50.0, y: 70.8, w: 14.0, h: 8.6, skew: 0 },
      ],
    },
    desarrollo: {
      img: "/assets/offices/desarrollo.jpg",
      nodes: {
        coord_desarrollo: { x: 49.5, y: 54.0 },
        apps_portafolio: { x: 28.5, y: 65.5 },
        planificador_dev: { x: 69.5, y: 65.5 },
      },
      screens: [
        { agente: "coord_desarrollo", x: 45.5, y: 57.5, w: 5.8, h: 6.4, skew: 7 },
        { agente: "coord_desarrollo", x: 54.5, y: 57.5, w: 5.8, h: 6.4, skew: -7 },
        { agente: "apps_portafolio", x: 31.8, y: 68.5, w: 6.6, h: 7.5, skew: -11 },
        { agente: "planificador_dev", x: 68.2, y: 68.5, w: 6.6, h: 7.5, skew: 11 },
      ],
    },
    calidad: {
      img: "/assets/offices/calidad.jpg",
      nodes: {
        calidad: { x: 50.0, y: 47.5 },
      },
      screens: [
        { agente: "calidad", x: 41.6, y: 58.2, w: 8.2, h: 9.8, skew: 7 },
        { agente: "calidad", x: 58.4, y: 58.2, w: 8.2, h: 9.8, skew: -7 },
      ],
    },
  };

  function buildHoloScreensHtml(screens) {
    return (screens || [])
      .map((s, idx) => {
        const ag = state.agentes[s.agente] || {};
        const working = ag.estado === "procesando" ? "is-working" : "";
        const delay = ((idx * 0.37) % 1.8).toFixed(2);
        return `
          <div class="holo-screen-fx ${working}" style="left:${s.x}%;top:${s.y}%;width:${s.w}%;height:${s.h}%;--skew:${s.skew || 0}deg;--d:${delay}s">
            <span class="hs-scan"></span>
            <div class="hs-lines">
              <i style="--w:78%"></i>
              <i style="--w:54%"></i>
              <i style="--w:90%"></i>
              <i style="--w:64%"></i>
            </div>
            <span class="hs-cursor"></span>
          </div>`;
      })
      .join("");
  }

  function renderMainScreens() {
    const box = $("main-holo-screens");
    if (box) box.innerHTML = buildHoloScreensHtml(MAIN_SCREENS);
  }

  // A dónde lleva cada agente al hacer clic: módulo dedicado, estación de trabajo u orden directa
  const AGENT_DESTINO = {
    director: { dept: "gerencia" },
    coord_marketing: { dept: "marketing" },
    publicador: { dept: "marketing" },
    coord_administracion: { dept: "administracion", sub: "general" },
    fin_personal: { dept: "administracion", sub: "personal" },
    fin_legatix: { dept: "administracion", sub: "legatix" },
    presupuestos_clientes: { dept: "administracion", sub: "clientes" },
    coord_ventas: { dept: "ventas" },
    calidad: { dept: "calidad" },
    coord_desarrollo: { module: "desarrollo", devSub: "tablero" },
    apps_portafolio: { module: "desarrollo", devSub: "fichas" },
    planificador_dev: { module: "desarrollo", devSub: "planificador" },
  };

  function abrirModulo(modName, devSub = null) {
    document.querySelectorAll(".module-btn").forEach((x) => x.classList.toggle("active", x.dataset.module === modName));
    document.querySelectorAll(".module").forEach((m) => m.classList.toggle("active", m.id === `mod-${modName}`));
    closeDrawer();
    if (modName === "desarrollo" && devSub && $("dev-subtabs")) {
      const btn = $("dev-subtabs").querySelector(`.subtab[data-devsub="${devSub}"]`);
      if (btn) btn.click();
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function renderDeptHero() {
    const dept = state.officeDept;
    const sec = $("dept-office");
    if (!dept) {
      sec.classList.add("hidden");
      return;
    }
    const dep = (state.departamentos || []).find((d) => d.id === dept);
    const scene = DEPT_SCENES[dept];
    if (!dep || !scene) return;
    sec.classList.remove("hidden");
    const img = $("dept-scene-img");
    if (!img.getAttribute("src") || !img.getAttribute("src").endsWith(scene.img)) img.src = scene.img;

    const coordKey = COORD_POR_DEPTO[dept];
    const coord = state.agentes[coordKey] || {};
    const extraBtn = dept === "desarrollo"
      ? `<button class="btn-gold" id="btn-open-dev-mod" type="button">💻 Abrir Portafolio Detallado →</button>`
      : "";
    $("office-hero").innerHTML = `
      <div>
        <span class="eyebrow">${esc(dep.codigo)} · OFICINA ADYACENTE A GERENCIA</span>
        <h2>DEPARTAMENTO DE ${esc(dep.nombre.toUpperCase())}</h2>
        <p>${esc(dep.rol)}</p>
        <small class="office-hint">Coordina: <strong>${esc(coord.nombre || dep.coordinador)}</strong> · Haz clic en la etiqueta de cualquier escritorio para interactuar con ese agente.</small>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
        ${extraBtn}
        <button class="btn-back-office btn-back-gerencia" id="btn-back-office" type="button">↑ Volver a Gerencia</button>
      </div>
    `;
    $("btn-back-office").addEventListener("click", cerrarOficinaDept);
    if ($("btn-open-dev-mod")) $("btn-open-dev-mod").addEventListener("click", () => abrirModulo("desarrollo", "fichas"));

    if ($("dept-holo-screens")) {
      $("dept-holo-screens").innerHTML = buildHoloScreensHtml(scene.screens || []);
    }

    $("dept-nodes").innerHTML = Object.entries(scene.nodes)
      .map(([k, pos]) => {
        const a = state.agentes[k] || { nombre: k, estado: "inactivo", tarea: "" };
        const estadoCls = a.estado === "procesando" ? "is-active" : a.estado === "completado" ? "is-done" : "";
        return `
          <button class="desk-node dept-node ${estadoCls}" data-agente="${esc(k)}" style="left:${pos.x}%;top:${pos.y}%" type="button">
            <div class="node-head"><span class="node-led ${esc(a.estado)}"></span><strong>${esc(a.nombre)}</strong></div>
            <span class="node-task">${esc(buildHoverInfo(k, a))}</span>
          </button>`;
      })
      .join("");
  }

  function showDeptOffice(dept) {
    if (!DEPT_SCENES[dept]) return;
    state.officeDept = dept;
    renderDeptHero();
    const sec = $("dept-office");
    sec.classList.remove("flash");
    void sec.offsetWidth;
    sec.classList.add("flash");
    setTimeout(() => sec.scrollIntoView({ behavior: "smooth", block: "end" }), 60);
  }

  function cerrarOficinaDept() {
    state.officeDept = null;
    renderDeptHero();
    $("office-scene-frame").scrollIntoView({ behavior: "smooth", block: "center" });
  }

  function clickAgente(clave) {
    const destino = AGENT_DESTINO[clave];
    if (destino && destino.module) abrirModulo(destino.module, destino.devSub);
    else if (destino) openDrawer(destino.dept, destino.sub, clave);
    else abrirModalAgente(clave);
  }

  function openDrawer(dept, sub, agente) {
    activarDepartamento(dept);
    if (sub) {
      const tab = document.querySelector(`#admin-subtabs .subtab[data-sub="${sub}"]`);
      if (tab) tab.click();
    }
    state.drawerAgente = agente || COORD_POR_DEPTO[dept];
    const a = state.agentes[state.drawerAgente] || {};
    $("drawer-title").textContent = `${a.nombre || "Estación de trabajo"} · estación de trabajo`;
    $("departamentos-panel").classList.add("open");
    document.body.classList.add("no-scroll");
  }

  function closeDrawer() {
    $("departamentos-panel").classList.remove("open");
    document.body.classList.remove("no-scroll");
  }

  $("dept-nodes").addEventListener("click", (e) => {
    const n = e.target.closest(".dept-node");
    if (n) clickAgente(n.dataset.agente);
  });
  $("drawer-close").addEventListener("click", closeDrawer);
  $("drawer-order").addEventListener("click", () => {
    if (state.drawerAgente) abrirModalAgente(state.drawerAgente);
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeDrawer();
  });

  function abrirModalAgente(clave) {
    const a = state.agentes[clave];
    if (!a) return;
    state.agenteModal = clave;
    $("agent-modal-code").textContent = `ORDEN DIRECTA · ${(a.departamento || "").toUpperCase()}`;
    $("agent-modal-title").textContent = a.nombre;
    $("agent-modal-role").textContent = ROL_AGENTE[clave] || "";
    const sel = $("agent-order-marca");
    sel.innerHTML = state.marcas.map((m) => `<option value="${esc(m.id)}">${esc(m.nombre)}</option>`).join("");
    sel.value = state.filtroMarca !== "todas" ? state.filtroMarca : "legatix";
    const fija = { fin_personal: "javier_castellano", fin_legatix: "legatix" }[clave];
    if (fija) {
      sel.value = fija;
      sel.disabled = true;
    } else {
      sel.disabled = false;
    }
    const hints = {
      fin_personal: "Ej: gasto 25 almuerzo · ingreso 300 asesoría · o pide el resumen",
      fin_legatix: "Ej: ingreso 1200 contrato · gasto 80 hosting",
      presupuestos_clientes: "Ej: gasto 120 pauta (marca elegida) · o pide el estado de presupuestos",
      ventas_digitales: "Escribe el rubro o tipo de cliente a captar (ej. talleres mecánicos)",
      calidad: "Pídele una supervisión global de todos los departamentos",
    };
    $("agent-order-text").placeholder = hints[clave] || "Escribe la orden directa para este agente...";
    $("agent-order-text").required = clave !== "calidad";
    $("agent-order-text").value = "";
    $("agent-result").innerHTML = "";
    $("agent-modal").classList.remove("hidden");
    $("agent-order-text").focus();
  }

  $("agent-modal-close").addEventListener("click", () => $("agent-modal").classList.add("hidden"));
  $("agent-modal").addEventListener("click", (e) => {
    if (e.target === $("agent-modal")) $("agent-modal").classList.add("hidden");
  });
  $("agent-order-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = $("agent-order-send");
    btn.disabled = true;
    btn.textContent = "TRABAJANDO...";
    $("agent-result").innerHTML = `<div class="empty-msg">El agente está ejecutando tu orden...</div>`;
    try {
      const resp = await fetch(`/api/agentes/${encodeURIComponent(state.agenteModal)}/orden`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ marca_id: $("agent-order-marca").value, instruccion: $("agent-order-text").value }),
      });
      const data = await resp.json();
      if (!data.ok) throw new Error(data.error || "Error");
      const r = data.resultado;
      if (state.vozRespuestaActiva) hablarTexto(`${r.resumen}. ${(r.detalle || []).slice(0, 2).join(". ")}`);
      $("agent-result").innerHTML = `
        <div class="scene-block">
          <div class="scene-time">RESPUESTA DE ${esc(r.nombre.toUpperCase())} · ${esc(r.marca)}</div>
          <strong>${esc(r.resumen)}</strong>
          ${(r.detalle || []).map((d) => `<div class="agent-line">• ${esc(d)}</div>`).join("")}
        </div>`;
    } catch (err) {
      $("agent-result").innerHTML = `<div class="scene-block">No se pudo ejecutar la orden: ${esc(err.message)}</div>`;
    } finally {
      btn.disabled = false;
      btn.textContent = "ENVIAR ORDEN →";
    }
  });

  function activarDepartamento(dept) {
    state.deptActivo = dept;
    document.querySelectorAll(".dept-tab").forEach((t) => t.classList.toggle("active", t.dataset.dept === dept));
    document.querySelectorAll(".dept-view").forEach((v) => v.classList.toggle("active", v.id === `view-${dept}`));
  }

  function abrirModal(piezaId) {
    const pieza = state.piezas.find((p) => p.id === piezaId);
    if (!pieza) return;
    state.modalPiezaId = piezaId;

    const preview = buildGraphicMarkup(pieza, false);
    const g = pieza.grafica || {};
    const mediaUrl = String(g.media_url || "").trim();
    const esVideo = /\.(mp4|webm|mov)(\?.*)?$/i.test(mediaUrl);
    if (esVideo) {
      $("modal-canvas").setAttribute("style", "background:#000;padding:0;overflow:hidden;");
      $("modal-canvas").innerHTML = `<video src="${esc(mediaUrl)}" controls playsinline style="width:100%;height:100%;object-fit:contain;display:block;background:#000;"></video>`;
    } else {
      $("modal-canvas").setAttribute("style", preview.style);
      $("modal-canvas").innerHTML = preview.html;
    }

    const charItems = [];
    if (g.personaje_url) {
      charItems.push(`<div class="char-ref"><img src="${esc(g.personaje_url)}" alt="Personaje" /><span>${esc(g.personaje_nombre || "Personaje oficial")}</span></div>`);
    }
    if (g.vehiculo_url) {
      charItems.push(`<div class="char-ref"><img src="${esc(g.vehiculo_url)}" alt="Vehículo oficial" /><span>Unidad Grúa Oficial</span></div>`);
    }
    if ($("modal-char-strip")) {
      $("modal-char-strip").innerHTML = charItems.join("");
      $("modal-char-strip").style.display = charItems.length ? "flex" : "none";
    }

    const pal = g.paleta || {};
    $("modal-swatches").innerHTML = Object.entries(pal)
      .filter(([, v]) => Boolean(v))
      .map(([k, hex]) => `<span class="modal-swatch-chip"><i style="background:${hex}"></i>${esc(k)}: ${esc(hex)}</span>`)
      .join("");

    $("modal-piece-id").textContent = pieza.id;
    $("modal-piece-status").className = `st-pill st-${pieza.estado}`;
    $("modal-piece-status").textContent = statusLabel(pieza.estado);
    $("modal-qa-pill").textContent = `QA ${pieza.calidad?.puntaje || 100}/100`;
    $("modal-title").textContent = pieza.titulo;
    $("modal-brand-line").textContent = `${pieza.marca_nombre} · ${pieza.formato} · IG / TikTok / Facebook`;

    const pendiente = pieza.estado === "pendiente_autorizacion";
    const editableHora = pendiente || pieza.estado === "programado";
    if ($("modal-schedule-box")) {
      $("modal-schedule-box").style.display = editableHora ? "flex" : "none";
      $("modal-schedule-input").value = (pieza.programado_para || "").replace(" ", "T");
      $("modal-schedule-msg").textContent = "";
    }
    $("modal-revision-box").style.display = pendiente ? "flex" : "none";
    $("modal-actions").style.display = pendiente ? "flex" : "none";
    $("revision-input").value = "";

    renderModalTab(pieza);
    $("piece-modal").classList.remove("hidden");
  }

  function renderModalTab(pieza) {
    document.querySelectorAll(".m-tab").forEach((t) => t.classList.toggle("active", t.dataset.mtab === state.modalTab));
    const box = $("modal-tab-content");

    if (state.modalTab === "guion") {
      const g = pieza.grafica || {};
      const dirArte = (g.vestimenta_sugerida || g.escenario_sugerido || g.vehiculo_oficial)
        ? `<div class="scene-block">
            <div class="scene-time">DIRECCIÓN DE PERSONAJE Y ARTE</div>
            ${g.personaje_nombre ? `<div><strong>Protagonista:</strong> ${esc(g.personaje_nombre)}</div>` : ""}
            ${g.vestimenta_sugerida ? `<div><strong>Vestimenta adaptable:</strong> ${esc(g.vestimenta_sugerida)}</div>` : ""}
            ${g.escenario_sugerido ? `<div><strong>Fondo / Escenario:</strong> ${esc(g.escenario_sugerido)}</div>` : ""}
            ${g.vehiculo_oficial ? `<div><strong>Vehículo oficial:</strong> ${esc(g.vehiculo_oficial)}</div>` : ""}
          </div>`
        : "";
      box.innerHTML = dirArte + (pieza.guion?.escenas || [])
        .map(
          (e) => `
          <div class="scene-block">
            <div class="scene-time">${esc(e.tiempo)}</div>
            <div><strong>Visual:</strong> ${esc(e.visual)}</div>
            <div><strong>Diálogo / Voz:</strong> ${esc(e.locucion)}</div>
          </div>`
        )
        .join("");
      return;
    }

    if (state.modalTab === "produccion") {
      const g = pieza.grafica || {};
      const prod = g.produccion || {};
      const est = prod.estado || (g.media_url ? "listo" : "pendiente");
      const prompts = prod.prompts_flow || [];
      const stack = prod.stack || {
        voz: "ElevenLabs / Edge-TTS masterizado -16 LUFS",
        subtitulos: "faster-whisper (palabra por palabra)",
        ritmo: "librosa (beat sync)",
        edicion: "HyperFrames + FFmpeg + clips opcionales Google Flow (carpeta aislada)",
      };
      const metaRend = [
        prod.duracion_seg ? `Duración: ${prod.duracion_seg}s` : "",
        prod.peso_mb ? `Peso: ${prod.peso_mb} MB` : "",
        prod.motor_voz ? `Voz: ${prod.motor_voz}` : "",
        prod.palabras_subtituladas ? `Subtítulos: ${prod.palabras_subtituladas} palabras` : "",
        prod.bpm ? `Ritmo: ${prod.bpm} BPM` : "",
      ].filter(Boolean).join(" · ");

      box.innerHTML = `
        <div class="scene-block">
          <div class="scene-time">PLAN DE PRODUCCIÓN VIRAL 9:16 · ${esc(est.toUpperCase())}</div>
          <div><strong>Formato objetivo:</strong> ${esc(prod.formato_salida || "1080x1920 · 9:16 · H.264/yuv420p/AAC · <32MB")}</div>
          <div><strong>Stack local aislado:</strong> ${esc(stack.voz)} | ${esc(stack.subtitulos)} | ${esc(stack.ritmo)} | ${esc(stack.edicion)}</div>
          ${prod.directorio_aislado ? `<div><strong>Directorio aislado:</strong> <code>${esc(prod.directorio_aislado)}</code></div>` : ""}
          ${metaRend ? `<div><strong>Resultado render:</strong> ${esc(metaRend)}</div>` : ""}
          ${g.media_url ? `<div><strong>Archivo listo:</strong> <a href="${esc(g.media_url)}" target="_blank" rel="noopener" style="color:#f3d89b">${esc(g.media_url)}</a></div>` : ""}
          ${prod.error ? `<div style="color:#ff8080"><strong>Último error:</strong> ${esc(prod.error)}</div>` : ""}
          <div class="prod-actions-row">
            <button class="btn-gold" id="btn-encolar-render" type="button">🎬 Enviar a cola de render local</button>
          </div>
          <div class="prod-url-row">
            <input type="url" id="input-media-url" value="${esc(g.media_url || "")}" placeholder="Pegar URL pública del MP4/imagen (Supabase Storage, Flow, etc.)..." />
            <button class="btn-outline" id="btn-guardar-media-url" type="button">Guardar media_url</button>
          </div>
          <small id="prod-feedback" class="schedule-feedback"></small>
        </div>
        ${prompts.length ? `<div class="scene-block">
          <div class="scene-time">PROMPTS HIPERREALISTAS 9:16 (GOOGLE FLOW)</div>
          ${prompts.map((pr) => `<div class="flow-prompt-item"><strong>Escena ${esc(pr.escena)} (${esc(pr.tiempo)}):</strong><pre>${esc(pr.prompt_flow)}</pre></div>`).join("")}
        </div>` : `<div class="scene-block">Al enviar esta pieza a la cola (o en las piezas nuevas), se generan automáticamente el guion limpio de voz y los prompts hiperrealistas 9:16 por escena.</div>`}
      `;

      const btnEnc = $("btn-encolar-render");
      if (btnEnc) {
        btnEnc.addEventListener("click", async () => {
          btnEnc.disabled = true;
          const fb = $("prod-feedback");
          try {
            const resp = await fetch(`/api/piezas/${encodeURIComponent(pieza.id)}/produccion`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ estado: "solicitado" }),
            });
            const data = await resp.json();
            if (!resp.ok || !data.ok) throw new Error(data.error || "Error");
            if (data.pieza) {
              const idx = state.piezas.findIndex((x) => x.id === data.pieza.id);
              if (idx >= 0) state.piezas[idx] = data.pieza;
              abrirModal(data.pieza.id);
            }
            const fb2 = $("prod-feedback");
            if (fb2) fb2.textContent = "✅ Encolada en cola aislada. Ejecuta workers\\iniciar_worker_local.ps1 para renderizar el MP4 9:16.";
            await refrescarEstado();
          } catch (err) {
            if (fb) fb.textContent = `⚠️ ${err.message}`;
          } finally {
            btnEnc.disabled = false;
          }
        });
      }

      const btnUrl = $("btn-guardar-media-url");
      if (btnUrl) {
        btnUrl.addEventListener("click", async () => {
          const url = ($("input-media-url")?.value || "").trim();
          const fb = $("prod-feedback");
          if (!url) { if (fb) fb.textContent = "Pega primero una URL pública válida."; return; }
          btnUrl.disabled = true;
          try {
            const resp = await fetch(`/api/piezas/${encodeURIComponent(pieza.id)}/produccion`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ media_url: url, estado: "listo" }),
            });
            const data = await resp.json();
            if (!resp.ok || !data.ok) throw new Error(data.error || "Error");
            if (data.pieza) {
              const idx = state.piezas.findIndex((x) => x.id === data.pieza.id);
              if (idx >= 0) state.piezas[idx] = data.pieza;
              abrirModal(data.pieza.id);
            }
            const fb2 = $("prod-feedback");
            if (fb2) fb2.textContent = "✅ media_url guardada y lista para publicar en Instagram, Facebook y TikTok.";
            await refrescarEstado();
          } catch (err) {
            if (fb) fb.textContent = `⚠️ ${err.message}`;
          } finally {
            btnUrl.disabled = false;
          }
        });
      }
      return;
    }

    if (state.modalTab === "copies") {
      const copies = pieza.guion?.copies || {};
      box.innerHTML = ["instagram", "tiktok", "facebook"]
        .map(
          (red) => `
          <div class="copy-block">
            <div class="scene-time">${red.toUpperCase()}</div>
            <pre>${esc(copies[red] || "")}</pre>
          </div>`
        )
        .join("");
      return;
    }

    if (state.modalTab === "calidad") {
      const hallazgos = pieza.calidad?.hallazgos || [];
      box.innerHTML = hallazgos.length
        ? hallazgos
            .map(
              (h) => `
            <div class="scene-block">
              <div class="scene-time">${h.ok ? "✅ CUMPLIDO" : "⚠️ OBSERVADO"} · ${esc(h.criterio)}</div>
              <div>${esc(h.detalle)}</div>
            </div>`
            )
            .join("")
        : `<div class="scene-block">Sin observaciones de calidad.</div>`;
      return;
    }

    const t = pieza.tendencia || {};
    box.innerHTML = `
      <div class="scene-block">
        <div class="scene-time">TENDENCIA (${esc(t.score_tendencia || 90)}% RELEVANCIA)</div>
        <div><strong>Tema:</strong> ${esc(t.tema || "")}</div>
        <div><strong>Ángulo:</strong> ${esc(t.angulo || "")}</div>
        <div><strong>Formato viral:</strong> ${esc(t.formato_viral || "")}</div>
        <div><strong>Hora sugerida:</strong> ${esc(t.hora_pico_sugerida || "")}</div>
        <div><strong>Hashtags:</strong> ${esc((t.hashtags || []).join(" "))}</div>
      </div>
    `;
  }

  async function despacharOrden(marcaId, modo, instruccion, fechaObjetivo = "") {
    await fetch("/api/ordenes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ marca_id: marcaId, modo, instruccion, fecha_objetivo: fechaObjetivo }),
    });
  }

  async function autorizarPieza(piezaId, inmediato = false, programadoPara = null) {
    const body = { inmediato };
    if (programadoPara) body.programado_para = programadoPara;
    const resp = await fetch(`/api/piezas/${encodeURIComponent(piezaId)}/autorizar`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok && data.error) {
      if ($("modal-schedule-msg")) $("modal-schedule-msg").textContent = `⚠️ ${data.error}`;
      else alert(data.error);
    }
    return data;
  }

  // EVENTOS
  if ($("brand-all-btn")) $("brand-all-btn").addEventListener("click", () => seleccionarMarca("todas"));
  if ($("mkt-marca-filter")) $("mkt-marca-filter").addEventListener("change", (e) => seleccionarMarca(e.target.value));

  document.querySelectorAll("#office-scene-frame .desk-node").forEach((node) => {
    node.addEventListener("click", () => {
      if (node.dataset.dept === "gerencia") openDrawer("gerencia", null, "director");
      else showDeptOffice(node.dataset.dept);
    });
  });

  $("dept-tabs-bar").querySelectorAll(".dept-tab").forEach((tab) => {
    tab.addEventListener("click", () => activarDepartamento(tab.dataset.dept));
  });

  $("order-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const marcaId = $("order-marca").value;
    const modo = marcaId === "todas" ? "rutina_completa" : $("order-modo").value;
    const texto = $("order-text").value.trim() || "Rutina diaria interdepartamental";
    $("order-text").value = "";
    await despacharOrden(marcaId, modo, texto);
  });

  $("btn-rutina-total").addEventListener("click", async () => {
    await despacharOrden("todas", "rutina_completa", "Rutina diaria completa (todos los formatos) para cada una de las 5 marcas");
  });

  $("filter-tabs").querySelectorAll(".filter-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      state.filtroEstado = pill.dataset.estado;
      $("filter-tabs").querySelectorAll(".filter-pill").forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
      renderPiezas();
    });
  });

  $("fin-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button[type="submit"]');
    if (btn && btn.disabled) return;
    const origTxt = btn ? btn.textContent : "";
    if (btn) { btn.disabled = true; btn.textContent = "GUARDANDO..."; }
    try {
      await fetch("/api/finanzas/movimientos", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          marca_id: $("fin-marca").value,
          tipo: $("fin-tipo").value,
          categoria: $("fin-categoria").value,
          concepto: $("fin-concepto").value,
          monto_usd: Number($("fin-monto").value),
        }),
      });
      $("fin-concepto").value = "";
      $("fin-monto").value = "";
      await refrescarEstado();
    } finally {
      if (btn) { btn.disabled = false; btn.textContent = origTxt; }
    }
  });

  $("venta-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    await fetch("/api/ventas/oportunidades", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        marca_id: $("venta-marca").value,
        cliente: $("venta-cliente").value,
        canal: $("venta-canal").value,
        oferta: $("venta-oferta").value,
        valor_estimado_usd: Number($("venta-valor").value),
      }),
    });
    $("venta-cliente").value = "";
    $("venta-oferta").value = "";
    $("venta-valor").value = "";
  });

  document.querySelectorAll(".m-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      state.modalTab = tab.dataset.mtab;
      const p = state.piezas.find((x) => x.id === state.modalPiezaId);
      if (p) renderModalTab(p);
    });
  });

  $("modal-close").addEventListener("click", () => $("piece-modal").classList.add("hidden"));
  $("piece-modal").addEventListener("click", (e) => {
    if (e.target === $("piece-modal")) $("piece-modal").classList.add("hidden");
  });

  $("btn-autorizar-modal").addEventListener("click", async () => {
    if (!state.modalPiezaId) return;
    const val = $("modal-schedule-input")?.value?.replace("T", " ") || null;
    await autorizarPieza(state.modalPiezaId, false, val);
  });

  if ($("btn-publicar-ahora")) {
    $("btn-publicar-ahora").addEventListener("click", async () => {
      if (!state.modalPiezaId) return;
      await autorizarPieza(state.modalPiezaId, true, null);
    });
  }

  if ($("btn-save-schedule")) {
    $("btn-save-schedule").addEventListener("click", async () => {
      if (!state.modalPiezaId) return;
      const val = ($("modal-schedule-input").value || "").replace("T", " ");
      const resp = await fetch(`/api/piezas/${encodeURIComponent(state.modalPiezaId)}/programar`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ programado_para: val }),
      });
      const data = await resp.json().catch(() => ({}));
      $("modal-schedule-msg").textContent = resp.ok ? `✓ ${data.mensaje || "Hora guardada"}` : `⚠️ ${data.error || "Error"}`;
    });
  }

  if ($("btn-sched-save")) {
    $("btn-sched-save").addEventListener("click", async () => {
      const resp = await fetch("/api/programacion/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          activo: $("sched-auto-chk").checked,
          hora_disparo_auto: $("sched-auto-hora").value,
        }),
      });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok && data.error) alert(data.error);
    });
  }

  if ($("btn-generar-manana")) {
    $("btn-generar-manana").addEventListener("click", async () => {
      const manana = state.programacion?.manana || "";
      const marca = state.filtroMarca || "todas";
      const modo = marca === "todas" ? "rutina_completa" : "rutina_marca";
      await despacharOrden(
        marca,
        modo,
        `Parrilla diaria preparada antes de las 5:00 PM para ${manana || "mañana"} (franja 06:00–21:30)`,
        manana
      );
    });
  }

  $("btn-pedir-ajuste").addEventListener("click", async () => {
    if (!state.modalPiezaId) return;
    const nota = $("revision-input").value.trim() || "Reforzar gancho comercial y contraste visual";
    await fetch(`/api/piezas/${encodeURIComponent(state.modalPiezaId)}/ajustes`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ nota }),
    });
    $("revision-input").value = "";
  });

  $("btn-descartar").addEventListener("click", async () => {
    if (!state.modalPiezaId) return;
    await fetch(`/api/piezas/${encodeURIComponent(state.modalPiezaId)}/descartar`, { method: "POST" });
    $("piece-modal").classList.add("hidden");
  });

  // ===== ADMINISTRACIÓN: SUBPESTAÑAS FINANCIERAS =====
  const CLIENTES_IDS = ["servigrua_las_mercedes", "la_clinica_del_ring", "abba_import"];
  const usd = (n) => `${Number(n || 0) < 0 ? "-" : ""}$${Math.abs(Number(n || 0)).toFixed(2)}`;

  function filaMovimiento(m) {
    return `
      <div class="record-row">
        <div><strong>${esc(m.concepto)}</strong><small>${esc(m.marca_nombre)} · ${esc(m.categoria)} · ${esc(m.creado_en)}</small></div>
        <span class="${m.tipo === "ingreso" ? "amount-pos" : "amount-neg"}">${m.tipo === "ingreso" ? "+" : "-"}${usd(m.monto_usd)}</span>
      </div>`;
  }

  function renderPersonal() {
    const p = state.personal;
    if (!p || !p.plan) return;
    const pl = p.plan;
    $("personal-kpis").innerHTML = `
      <div class="kpi-card"><span>INGRESOS DEL MES</span><strong style="color:var(--green)">${usd(pl.ingreso_mes)}</strong></div>
      <div class="kpi-card"><span>GASTOS DEL MES</span><strong style="color:var(--red)">${usd(pl.gastos_mes)}</strong></div>
      <div class="kpi-card"><span>DISPONIBLE</span><strong>${usd(pl.disponible)}</strong></div>
      <div class="kpi-card"><span>DEUDA TOTAL</span><strong>${usd(pl.deuda_total)}</strong></div>`;

    const bloques = [];
    if (pl.alertas.length) bloques.push(`<div class="plan-alert">${pl.alertas.map((a) => `⚠️ ${esc(a)}`).join("<br>")}</div>`);
    if (pl.pagos.length) {
      bloques.push(`<div class="plan-line">Disponible ${usd(pl.disponible)} → reserva ${usd(pl.reserva)} · para deudas ${usd(pl.para_deudas)} · mínimas ${usd(pl.minimas_total)}</div>`);
      bloques.push(pl.pagos.map((x) => `
        <div class="record-row">
          <div><strong>${esc(x.acreedor)} · vence día ${x.dia_pago}</strong><small>Mínimo ${usd(x.pago_minimo)}${x.pago_extra ? ` + extra ${usd(x.pago_extra)}` : ""} · tasa ${x.tasa_pct}%</small></div>
          <span class="amount-neg">${usd(x.pago_minimo + x.pago_extra)}</span>
        </div>`).join(""));
    }
    bloques.push(`<ul class="clean-list">${pl.recomendaciones.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>`);
    if (pl.meses_libre_deuda) bloques.push(`<div class="plan-line">⏱ Libre de deudas en ~${pl.meses_libre_deuda} mes(es) · ahorro sugerido este mes ${usd(pl.ahorro_sugerido)}</div>`);
    $("plan-panel").innerHTML = bloques.join("");

    const movsPer = p.movimientos || [];
    if ($("personal-movs")) {
      $("personal-movs").innerHTML = movsPer.length
        ? movsPer.map((m) => `
          <div class="record-row">
            <div><strong>${esc(m.concepto)}</strong><small>${esc(m.categoria)} · ${esc(m.creado_en)}</small></div>
            <div class="row-actions">
              <span class="${m.tipo === "ingreso" ? "amount-pos" : "amount-neg"}">${m.tipo === "ingreso" ? "+" : "-"}${usd(m.monto_usd)}</span>
              <button class="btn-del-mini btn-del-mov" data-id="${esc(m.id)}" data-concepto="${esc(m.concepto)}" title="Eliminar movimiento" type="button">🗑️</button>
            </div>
          </div>`).join("")
        : `<div class="empty-msg">Sin ingresos ni gastos personales registrados todavía.</div>`;
      $("personal-movs").querySelectorAll(".btn-del-mov").forEach((b) =>
        b.addEventListener("click", async () => {
          if (!confirm(`¿Eliminar «${b.dataset.concepto}»?`)) return;
          b.disabled = true;
          await fetch(`/api/finanzas/movimientos/${encodeURIComponent(b.dataset.id)}`, { method: "DELETE" });
          await refrescarEstado();
        })
      );
    }

    const deudas = p.deudas || [];
    $("deudas-lista").innerHTML = deudas.length
      ? deudas.map((d) => `
        <div class="record-row">
          <div><strong>${esc(d.acreedor)} · ${esc(d.concepto)}</strong><small>Saldo ${usd(d.saldo)} de ${usd(d.monto_original)} · cuota ${usd(d.cuota_minima)} · día ${d.dia_pago} · ${d.tasa_pct}%</small></div>
          <div class="row-actions">
            ${d.estado === "activa"
              ? `<button class="btn-gold btn-pay-debt" data-id="${esc(d.id)}" data-acreedor="${esc(d.acreedor)}" type="button">Registrar pago</button>`
              : `<span class="st-pill st-completado">PAGADA ✓</span>`}
            <button class="btn-del-mini btn-del-debt" data-id="${esc(d.id)}" data-acreedor="${esc(d.acreedor)}" title="Eliminar deuda" type="button">🗑️</button>
          </div>
        </div>`).join("")
      : `<div class="empty-msg">Sin deudas registradas.</div>`;
    $("deudas-lista").querySelectorAll(".btn-pay-debt").forEach((b) =>
      b.addEventListener("click", async () => {
        const monto = Number(prompt(`¿Cuánto pagaste a ${b.dataset.acreedor}? (USD)`));
        if (!monto || monto <= 0) return;
        await fetch(`/api/finanzas/deudas/${encodeURIComponent(b.dataset.id)}/pago`, {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ monto }),
        });
        await refrescarEstado();
      })
    );
    $("deudas-lista").querySelectorAll(".btn-del-debt").forEach((b) =>
      b.addEventListener("click", async () => {
        if (!confirm(`¿Eliminar la deuda con ${b.dataset.acreedor}?`)) return;
        b.disabled = true;
        await fetch(`/api/finanzas/deudas/${encodeURIComponent(b.dataset.id)}`, { method: "DELETE" });
        await refrescarEstado();
      })
    );
  }

  function renderLegatix() {
    const r = state.finanzas.resumen || {};
    const d = (r.por_marca || {}).legatix || { ingresos: 0, gastos: 0, balance: 0, presupuesto: 0, uso_pct: 0 };
    $("legatix-kpis").innerHTML = `
      <div class="kpi-card"><span>INGRESOS</span><strong style="color:var(--green)">${usd(d.ingresos)}</strong></div>
      <div class="kpi-card"><span>GASTOS</span><strong style="color:var(--red)">${usd(d.gastos)}</strong></div>
      <div class="kpi-card"><span>BALANCE</span><strong>${usd(d.balance)}</strong></div>
      <div class="kpi-card"><span>PRESUPUESTO USADO</span><strong>${d.uso_pct}% de $${Number(d.presupuesto).toFixed(0)}</strong></div>`;
    const movs = (state.finanzas.movimientos || []).filter((m) => m.marca_id === "legatix");
    $("legatix-ledger").innerHTML = movs.length ? movs.map(filaMovimiento).join("") : `<div class="empty-msg">Sin movimientos de Legatix todavía.</div>`;
  }

  function renderClientes() {
    const r = state.finanzas.resumen || {};
    const sel = $("cli-marca");
    if (!sel.options.length) {
      sel.innerHTML = CLIENTES_IDS.map((id) => `<option value="${id}">${esc(state.marcasById[id]?.nombre || id)}</option>`).join("");
    }
    $("clientes-cards").innerHTML = CLIENTES_IDS.map((id) => {
      const m = state.marcasById[id] || { nombre: id };
      const d = (r.por_marca || {})[id] || { ingresos: 0, gastos: 0, balance: 0, presupuesto: 0, uso_pct: 0 };
      return `
        <div class="client-card">
          <div class="client-head"><strong>${esc(m.nombre)}</strong>
            <button class="btn-outline btn-edit-budget" data-id="${id}" data-nombre="${esc(m.nombre)}" type="button">Editar presupuesto</button></div>
          <div class="budget-track"><div class="budget-fill" style="width:${Math.min(100, d.uso_pct)}%"></div></div>
          <small>Presupuesto ${usd(d.presupuesto)} · usado ${d.uso_pct}% · gastos ${usd(d.gastos)} · ingresos ${usd(d.ingresos)} · balance ${usd(d.balance)}</small>
        </div>`;
    }).join("");
    $("clientes-cards").querySelectorAll(".btn-edit-budget").forEach((b) =>
      b.addEventListener("click", async () => {
        const monto = Number(prompt(`Nuevo presupuesto mensual (USD) para ${b.dataset.nombre}:`));
        if (!monto || monto <= 0) return;
        await fetch(`/api/marcas/${encodeURIComponent(b.dataset.id)}/presupuesto`, {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ monto }),
        });
      })
    );
    const movs = (state.finanzas.movimientos || []).filter((m) => CLIENTES_IDS.includes(m.marca_id));
    $("clientes-ledger").innerHTML = movs.length ? movs.map(filaMovimiento).join("") : `<div class="empty-msg">Sin movimientos de clientes todavía.</div>`;
  }

  async function refrescarEstado() {
    try {
      const resp = await fetch("/api/estado");
      if (!resp.ok) return;
      const msg = await resp.json();
      if (msg.personal) state.personal = msg.personal;
      if (msg.finanzas) state.finanzas = msg.finanzas;
      if (msg.gerencia) state.gerencia = msg.gerencia;
      if (msg.calidad) state.calidad = msg.calidad;
      if (msg.ventas) state.ventas = msg.ventas;
      if (msg.supabase) state.supabase = msg.supabase;
      if (msg.multired) state.multired = msg.multired;
      if (msg.herramientas_marketing) state.herramientasMarketing = msg.herramientas_marketing;
      if (msg.piezas) state.piezas = msg.piezas;
      renderTodo();
    } catch (_) {
      /* fallback silencioso si no hay red */
    }
  }

  async function enviarMovimiento(marca, tipo, categoria, concepto, monto) {
    const montoNum = Number(String(monto || "").replace(",", "."));
    if (!Number.isFinite(montoNum) || montoNum <= 0) {
      throw new Error("Ingresa un monto válido mayor a 0.");
    }
    const resp = await fetch("/api/finanzas/movimientos", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ marca_id: marca, tipo, categoria, concepto, monto_usd: montoNum }),
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok || !data.ok) throw new Error(data.error || "No se pudo guardar el movimiento.");
    return data.movimiento;
  }

  async function manejarSubmitMovimiento(form, marca, tipoEl, catEl, concEl, montoEl, feedbackEl = null) {
    const btn = form.querySelector('button[type="submit"]');
    if (btn && btn.disabled) return;
    const origTxt = btn ? btn.textContent : "";
    if (btn) { btn.disabled = true; btn.textContent = "GUARDANDO..."; }
    if (feedbackEl) { feedbackEl.textContent = ""; feedbackEl.className = "form-feedback"; }
    try {
      const mov = await enviarMovimiento(marca, tipoEl.value, catEl.value, concEl.value, montoEl.value);
      concEl.value = "";
      montoEl.value = "";
      await refrescarEstado();
      if (feedbackEl && mov) {
        feedbackEl.textContent = `✓ ${mov.tipo === "ingreso" ? "Ingreso" : "Gasto"} de ${usd(mov.monto_usd)} (${mov.concepto}) registrado.`;
        feedbackEl.className = "form-feedback ok";
      }
    } catch (err) {
      if (feedbackEl) {
        feedbackEl.textContent = `⚠️ ${err.message}`;
        feedbackEl.className = "form-feedback err";
      }
    } finally {
      if (btn) { btn.disabled = false; btn.textContent = origTxt; }
    }
  }

  $("pers-form").addEventListener("submit", (e) => {
    e.preventDefault();
    manejarSubmitMovimiento(e.target, "javier_castellano", $("pers-tipo"), $("pers-categoria"), $("pers-concepto"), $("pers-monto"), $("pers-feedback"));
  });
  $("leg-form").addEventListener("submit", (e) => {
    e.preventDefault();
    manejarSubmitMovimiento(e.target, "legatix", $("leg-tipo"), $("leg-categoria"), $("leg-concepto"), $("leg-monto"));
  });
  $("cli-form").addEventListener("submit", (e) => {
    e.preventDefault();
    manejarSubmitMovimiento(e.target, $("cli-marca").value, $("cli-tipo"), $("cli-categoria"), $("cli-concepto"), $("cli-monto"));
  });
  $("deuda-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button[type="submit"]');
    if (btn && btn.disabled) return;
    const origTxt = btn ? btn.textContent : "";
    if (btn) { btn.disabled = true; btn.textContent = "GUARDANDO..."; }
    try {
      await fetch("/api/finanzas/deudas", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          acreedor: $("deuda-acreedor").value, concepto: $("deuda-concepto").value,
          saldo: Number($("deuda-saldo").value), cuota_minima: Number($("deuda-cuota").value),
          tasa_pct: Number($("deuda-tasa").value || 0), dia_pago: Number($("deuda-dia").value),
        }),
      });
      e.target.reset();
      await refrescarEstado();
    } finally {
      if (btn) { btn.disabled = false; btn.textContent = origTxt; }
    }
  });

  $("admin-subtabs").querySelectorAll(".subtab").forEach((t) =>
    t.addEventListener("click", () => {
      $("admin-subtabs").querySelectorAll(".subtab").forEach((x) => x.classList.toggle("active", x === t));
      document.querySelectorAll("#view-administracion .subview").forEach((v) => v.classList.toggle("active", v.id === `sub-${t.dataset.sub}`));
    })
  );

  document.querySelectorAll(".agent-banner .nameplate").forEach((b) => b.addEventListener("click", () => abrirModalAgente(b.dataset.agente)));

  // Chat directo con el encargado de cada subpestaña
  document.querySelectorAll(".chat-box").forEach((box) => {
    const log = box.querySelector(".chat-log");
    const input = box.querySelector("input");
    const burbuja = (cls, txt) => {
      const d = document.createElement("div");
      d.className = `chat-msg ${cls}`;
      d.textContent = txt;
      log.appendChild(d);
      log.scrollTop = log.scrollHeight;
      return d;
    };
    burbuja("bot", "Hola Javier, ya tengo toda la información de esta sección. Pregúntame lo que necesites.");
    box.querySelector("form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const texto = input.value.trim();
      if (!texto) return;
      input.value = "";
      burbuja("user", texto);
      const espera = burbuja("bot", "…");
      try {
        const resp = await fetch(`/api/agentes/${box.dataset.agente}/chat`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ mensaje: texto, marca_id: box.dataset.marca || "" }),
        });
        const data = await resp.json();
        espera.textContent = data.ok ? data.respuesta : "No pude responder esa consulta.";
        if (data.ok && state.vozRespuestaActiva) hablarTexto(data.respuesta);
        if (data.ok && ["fin_personal", "fin_legatix", "presupuestos_clientes"].includes(box.dataset.agente)) {
          refrescarEstado();
        }
      } catch (err) {
        espera.textContent = "Sin conexión con el servidor.";
      }
      log.scrollTop = log.scrollHeight;
    });
  });

  // ===== MÓDULOS: OFICINA / CLIENTES =====
  state.filtroFormato = "reel";

  document.querySelectorAll(".module-btn").forEach((b) =>
    b.addEventListener("click", () => {
      document.querySelectorAll(".module-btn").forEach((x) => x.classList.toggle("active", x === b));
      document.querySelectorAll(".module").forEach((m) => m.classList.toggle("active", m.id === `mod-${b.dataset.module}`));
      closeDrawer();
      window.scrollTo({ top: 0, behavior: "smooth" });
    })
  );

  // ===== SALA DE AUTORIZACIÓN: PESTAÑAS POR FORMATO =====
  function renderFormatTabs() {
    const base = state.piezas.filter(
      (p) => p.estado === "pendiente_autorizacion" && (state.filtroMarca === "todas" || p.marca_id === state.filtroMarca)
    );
    $("fmt-reel").textContent = base.filter((p) => p.tipo === "reel").length;
    $("fmt-post").textContent = base.filter((p) => ["post", "carrusel"].includes(p.tipo)).length;
    $("fmt-historia").textContent = base.filter((p) => p.tipo === "historia").length;
  }

  $("format-tabs").querySelectorAll(".format-tab").forEach((t) =>
    t.addEventListener("click", () => {
      state.filtroFormato = t.dataset.formato;
      $("format-tabs").querySelectorAll(".format-tab").forEach((x) => x.classList.toggle("active", x === t));
      renderPiezas();
    })
  );

  // ===== MÓDULO DE CLIENTES =====
  const ESTADO_PAGO = { al_dia: "AL DÍA ✓", por_vencer: "POR VENCER", vencido: "VENCIDO", pendiente: "PENDIENTE", sin_configurar: "SIN CONFIGURAR" };
  const fmtFecha = (iso) =>
    iso ? new Date(`${iso}T00:00:00`).toLocaleDateString("es", { day: "2-digit", month: "long", year: "numeric" }) : "—";

  async function postJSON(url, body, method = "POST") {
    const r = await fetch(url, { method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
    return r.json().catch(() => ({}));
  }

  function renderClientesModulo() {
    const lista = state.clientes || [];
    if (!lista.length) return;
    if (!state.clienteSel || !lista.find((c) => c.id === state.clienteSel)) state.clienteSel = lista[0].id;
    const alertas = lista.filter((c) => ["vencido", "por_vencer"].includes(c.pago.estado)).length;
    $("cli-resumen-chip").textContent = `${lista.length} clientes · ${alertas} con pago por atender`;

    $("cliente-list").innerHTML = lista
      .map(
        (c) => `
        <button class="cliente-card ${c.id === state.clienteSel ? "active" : ""}" data-id="${esc(c.id)}" type="button">
          <img src="/${esc(c.logo_path)}" alt="${esc(c.nombre)}" />
          <div>
            <strong>${esc(c.nombre)}</strong>
            <small>${usd(c.pago.mensualidad_usd)} / mes · vence ${esc(fmtFecha(c.pago.proximo_vencimiento))}</small>
            <span class="st-pill st-${esc(c.pago.estado)}">${ESTADO_PAGO[c.pago.estado]}</span>
          </div>
        </button>`
      )
      .join("");
    $("cliente-list").querySelectorAll(".cliente-card").forEach((b) =>
      b.addEventListener("click", () => {
        state.clienteSel = b.dataset.id;
        state.clienteEdit = false;
        renderClientesModulo();
      })
    );
    renderFicha(lista.find((c) => c.id === state.clienteSel));
  }

  function renderFicha(c) {
    const f = c.ficha;
    const p = c.pago;
    const id = c.identidad || {};
    const colores = Object.entries(c.colores || {}).filter(([, v]) => v);

    if (state.clienteEdit) {
      const serviciosTxt = (f.servicios || []).map((s) => `${s.concepto} | ${s.monto_usd}`).join("\n");
      $("cliente-detail").innerHTML = `
        <div class="ficha-head"><div><h3>Editar ficha · ${esc(c.nombre)}</h3><small>Un servicio por línea: «Concepto | monto»</small></div></div>
        <form class="ficha-form" id="ficha-form">
          <label>Fecha de inicio de trabajo<input type="date" id="ff-inicio" value="${esc(f.fecha_inicio)}" /></label>
          <label>Día de pago mensual (1-31)<input type="number" min="1" max="31" id="ff-dia" value="${f.dia_pago || ""}" /></label>
          <label>Persona de contacto<input type="text" id="ff-nombre" value="${esc(f.contacto_nombre)}" placeholder="Nombre y apellido" /></label>
          <label>Cargo<input type="text" id="ff-cargo" value="${esc(f.contacto_cargo)}" placeholder="Gerente, dueño..." /></label>
          <label>Teléfono / WhatsApp<input type="text" id="ff-tel" value="${esc(f.contacto_telefono)}" /></label>
          <label>Correo<input type="text" id="ff-email" value="${esc(f.contacto_email)}" /></label>
          <label class="ff-wide">Servicios que paga mensualmente (desglose)
            <textarea id="ff-servicios" rows="6" placeholder="Gestión de redes | 150&#10;Pauta publicitaria | 80">${esc(serviciosTxt)}</textarea></label>
          <label class="ff-wide">Notas<textarea id="ff-notas" rows="3">${esc(f.notas)}</textarea></label>
          <div class="ff-actions">
            <button type="button" class="btn-outline" id="ff-cancel">Cancelar</button>
            <button type="submit" class="btn-gold">GUARDAR FICHA</button>
          </div>
        </form>`;
      $("ff-cancel").addEventListener("click", () => {
        state.clienteEdit = false;
        renderClientesModulo();
      });
      $("ficha-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const servicios = $("ff-servicios").value
          .split("\n")
          .map((l) => l.trim())
          .filter(Boolean)
          .map((l) => {
            const m = l.match(/^(.+?)\s*[|:]\s*\$?(\d+(?:[.,]\d+)?)\s*$/);
            return m ? { concepto: m[1].trim(), monto_usd: Number(m[2].replace(",", ".")) } : null;
          })
          .filter(Boolean);
        await postJSON(`/api/clientes/${encodeURIComponent(c.id)}/ficha`, {
          fecha_inicio: $("ff-inicio").value,
          dia_pago: Number($("ff-dia").value || 0),
          contacto_nombre: $("ff-nombre").value,
          contacto_cargo: $("ff-cargo").value,
          contacto_telefono: $("ff-tel").value,
          contacto_email: $("ff-email").value,
          servicios,
          notas: $("ff-notas").value,
        });
        state.clienteEdit = false;
      });
      return;
    }

    const filasServicios = (f.servicios || []).length
      ? f.servicios.map((s) => `<tr><td>${esc(s.concepto)}</td><td class="num">${usd(s.monto_usd)}</td></tr>`).join("")
      : `<tr><td colspan="2" class="empty-msg">Aún no hay servicios registrados. Usa «Editar ficha».</td></tr>`;
    const filasPagos = (c.pagos || []).length
      ? c.pagos.map((x) => `<tr><td>${esc(x.periodo)}</td><td>${esc((x.fecha_pago || "").split(" ")[0])}</td><td>${esc(x.metodo || "—")}</td><td class="num amount-pos">${usd(x.monto_usd)}</td></tr>`).join("")
      : `<tr><td colspan="4" class="empty-msg">Sin pagos registrados todavía.</td></tr>`;
    const diasTxt = p.dias_restantes === null ? "" : p.dias_restantes < 0 ? ` (venció hace ${Math.abs(p.dias_restantes)} día(s))` : p.dias_restantes === 0 ? " (vence hoy)" : ` (en ${p.dias_restantes} día(s))`;

    $("cliente-detail").innerHTML = `
      <div class="ficha-head">
        <img class="ficha-logo" src="/${esc(c.logo_path)}" alt="${esc(c.nombre)}" />
        <div class="ficha-title"><h3>${esc(c.nombre)}</h3><small>${esc(id.eslogan || id.estilo_visual || "")}</small></div>
        <span class="st-pill st-${esc(p.estado)}">${ESTADO_PAGO[p.estado]}</span>
        <button class="btn-outline" id="btn-edit-ficha" type="button">✎ Editar ficha</button>
      </div>
      <div class="ficha-grid">
        <section class="sub-card">
          <h3>Identidad corporativa</h3>
          <div class="swatch-chips">${colores.map(([k, v]) => `<span class="modal-swatch-chip"><i style="background:${esc(v)}"></i>${esc(k)}: ${esc(v)}</span>`).join("")}</div>
          <dl class="ficha-dl">
            ${id.rif ? `<dt>RIF</dt><dd>${esc(id.rif)}</dd>` : ""}
            ${id.eslogan ? `<dt>Eslogan</dt><dd>${esc(id.eslogan)}</dd>` : ""}
            ${id.estilo_visual ? `<dt>Estilo visual</dt><dd>${esc(id.estilo_visual)}</dd>` : ""}
            ${id.ubicacion ? `<dt>Ubicación</dt><dd>${esc(id.ubicacion)}</dd>` : ""}
            ${id.contacto ? `<dt>Contactos de la empresa</dt><dd>${esc([].concat(id.contacto).join(" · "))}</dd>` : ""}
          </dl>
        </section>
        <section class="sub-card">
          <h3>Contacto y relación</h3>
          <dl class="ficha-dl">
            <dt>Persona encargada</dt><dd>${esc(f.contacto_nombre || "Sin registrar")}</dd>
            <dt>Cargo</dt><dd>${esc(f.contacto_cargo || "—")}</dd>
            <dt>Teléfono / WhatsApp</dt><dd>${esc(f.contacto_telefono || "—")}</dd>
            <dt>Correo</dt><dd>${esc(f.contacto_email || "—")}</dd>
            <dt>Comenzamos a trabajar</dt><dd>${esc(fmtFecha(f.fecha_inicio))}${c.antiguedad_meses !== null ? ` · ${c.antiguedad_meses} mes(es)` : ""}</dd>
            ${f.notas ? `<dt>Notas</dt><dd>${esc(f.notas)}</dd>` : ""}
          </dl>
        </section>
        <section class="sub-card">
          <h3>Mensualidad desglosada</h3>
          <table class="ficha-table"><thead><tr><th>Servicio</th><th class="num">Monto / mes</th></tr></thead>
            <tbody>${filasServicios}</tbody>
            <tfoot><tr><th>TOTAL MENSUAL</th><th class="num">${usd(p.mensualidad_usd)}</th></tr></tfoot></table>
          <dl class="ficha-dl">
            <dt>Día de pago</dt><dd>${f.dia_pago ? `Día ${f.dia_pago} de cada mes` : "Sin configurar"}</dd>
            <dt>Próximo vencimiento</dt><dd>${esc(fmtFecha(p.proximo_vencimiento))}${esc(diasTxt)}</dd>
            <dt>Pagado en ${esc(p.periodo)}</dt><dd>${usd(p.pagado_mes_usd)}${p.saldo_mes_usd ? ` · saldo ${usd(p.saldo_mes_usd)}` : ""}</dd>
          </dl>
        </section>
        <section class="sub-card">
          <h3>Pagos recibidos</h3>
          ${
            p.mensualidad_usd > 0
              ? `<form class="inline-form" id="pago-form">
                  <input type="number" step="0.01" min="0.01" id="pago-monto" value="${(p.saldo_mes_usd || p.mensualidad_usd).toFixed(2)}" required />
                  <input type="month" id="pago-periodo" value="${esc(p.periodo)}" required />
                  <input type="text" id="pago-metodo" placeholder="Método (transferencia, efectivo...)" />
                  <button type="submit" class="btn-gold">REGISTRAR PAGO RECIBIDO</button>
                </form>`
              : `<div class="empty-msg">Registra primero los servicios y el día de pago en «Editar ficha».</div>`
          }
          <table class="ficha-table"><thead><tr><th>Periodo</th><th>Fecha</th><th>Método</th><th class="num">Monto</th></tr></thead><tbody>${filasPagos}</tbody></table>
        </section>
      </div>`;
    $("btn-edit-ficha").addEventListener("click", () => {
      state.clienteEdit = true;
      renderClientesModulo();
    });
    const pf = $("pago-form");
    if (pf) {
      pf.addEventListener("submit", async (e) => {
        e.preventDefault();
        await postJSON(`/api/clientes/${encodeURIComponent(c.id)}/pago`, {
          monto: Number($("pago-monto").value),
          periodo: $("pago-periodo").value,
          metodo: $("pago-metodo").value,
        });
      });
    }
  }

  // ===== DESARROLLO TECNOLÓGICO: MÓDULO DETALLADO DE APLICACIONES =====
  const COLUMNAS_APPS = [
    ["desarrollada", "✅ Ya desarrolladas"],
    ["en_desarrollo", "🛠️ En desarrollo"],
    ["por_hacer", "📝 Por hacer"],
    ["mantenimiento", "🔧 Mantenimiento"],
  ];
  const CATS_APP = [
    "SaaS / Plataforma B2B",
    "ERP / Gestión Comercial",
    "Automatización / IA",
    "App Móvil",
    "Web Corporativa / E-commerce",
    "Sector Salud / Clínicas",
    "Agro / Logística",
    "Herramienta Interna",
  ];
  const ETIQUETA_ESTADO_APP = {
    desarrollada: "YA DESARROLLADA",
    en_desarrollo: "EN DESARROLLO",
    por_hacer: "POR HACER",
    mantenimiento: "MANTENIMIENTO",
  };

  state.devSelectedId = null;
  state.devEditMode = false;
  state.devCreateMode = false;
  state.devSearch = "";
  state.devFilterEstado = "todos";
  state.devFilterMarca = "todas";

  if ($("dev-subtabs")) {
    $("dev-subtabs").querySelectorAll(".subtab").forEach((t) =>
      t.addEventListener("click", () => {
        $("dev-subtabs").querySelectorAll(".subtab").forEach((x) => x.classList.toggle("active", x === t));
        document.querySelectorAll("#mod-desarrollo .subview").forEach((v) =>
          v.classList.toggle("active", v.id === `dev-sub-${t.dataset.devsub}`)
        );
      })
    );
  }
  if ($("dev-search")) {
    $("dev-search").addEventListener("input", (e) => {
      state.devSearch = e.target.value.trim().toLowerCase();
      renderDesarrollo();
    });
  }
  if ($("dev-filter-estado")) {
    $("dev-filter-estado").addEventListener("change", (e) => {
      state.devFilterEstado = e.target.value;
      renderDesarrollo();
    });
  }
  if ($("dev-filter-marca")) {
    $("dev-filter-marca").addEventListener("change", (e) => {
      state.devFilterMarca = e.target.value;
      renderDesarrollo();
    });
  }
  if ($("btn-dev-nueva-app")) {
    $("btn-dev-nueva-app").addEventListener("click", () => {
      state.devCreateMode = true;
      state.devEditMode = false;
      const tabFichas = $("dev-subtabs")?.querySelector('.subtab[data-devsub="fichas"]');
      if (tabFichas) tabFichas.click();
      renderDesarrollo();
    });
  }

  function renderDesarrollo() {
    const data = state.apps;
    if (!data || !data.resumen) return;
    const r = data.resumen;
    const todas = data.apps || [];

    if ($("dev-resumen-chip")) {
      $("dev-resumen-chip").textContent = `${r.total} aplicación(es) · ${r.total_modulos || 0} módulos`;
    }
    if ($("dev-filter-marca") && $("dev-filter-marca").options.length <= 1 && state.marcas.length) {
      $("dev-filter-marca").innerHTML =
        `<option value="todas">Todas las empresas / marcas</option>` +
        state.marcas.map((m) => `<option value="${esc(m.id)}">${esc(m.nombre)}</option>`).join("");
      $("dev-filter-marca").value = state.devFilterMarca;
    }

    if ($("dev-kpis")) {
      $("dev-kpis").innerHTML = `
        <div class="kpi-card"><span>TOTAL APLICACIONES</span><strong>${r.total}</strong></div>
        <div class="kpi-card"><span>YA DESARROLLADAS</span><strong style="color:var(--green)">${r.desarrolladas}</strong></div>
        <div class="kpi-card"><span>EN DESARROLLO</span><strong style="color:#0369a1">${r.en_desarrollo} (${r.avance_promedio}%)</strong></div>
        <div class="kpi-card"><span>POR HACER</span><strong style="color:var(--amber)">${r.por_hacer}</strong></div>
        <div class="kpi-card"><span>MÓDULOS · PENDIENTES</span><strong>${r.total_modulos || 0} mód · ${r.tareas_pendientes} pend</strong></div>
        <div class="kpi-card"><span>VALOR REF. PORTAFOLIO</span><strong style="color:var(--green)">$${Number(r.valor_comercial_usd || 0).toFixed(0)}</strong></div>`;
    }

    if (!state.devSelectedId || !todas.some((a) => a.id === state.devSelectedId)) {
      state.devSelectedId = todas[0]?.id || null;
    }

    const filtradas = todas.filter((a) => {
      if (state.devFilterEstado !== "todos" && a.estado !== state.devFilterEstado) return false;
      if (state.devFilterMarca !== "todas" && a.marca_id !== state.devFilterMarca) return false;
      if (state.devSearch) {
        const blob = [
          a.nombre, a.descripcion, a.stack, a.base_datos, a.hosting, a.categoria, a.integraciones,
          a.publico_objetivo, ...(a.modulos || []).map((m) => m.nombre + " " + m.descripcion),
        ].join(" ").toLowerCase();
        if (!blob.includes(state.devSearch)) return false;
      }
      return true;
    });

    if ($("dev-app-list")) {
      $("dev-app-list").innerHTML = filtradas.length
        ? filtradas
            .map((a) => {
              const marca = state.marcasById[a.marca_id];
              const act = !state.devCreateMode && a.id === state.devSelectedId ? "active" : "";
              const nMod = (a.modulos || []).length;
              const nPend = (a.tareas || []).filter((t) => !t.hecha).length;
              return `
                <button class="dev-app-item ${act}" data-id="${esc(a.id)}" type="button">
                  <div class="dev-item-top">
                    <strong>${esc(a.nombre)}</strong>
                    <span class="dev-ver-pill">${esc(a.version || "v1.0")}</span>
                  </div>
                  <div class="dev-item-meta">
                    <span class="st-pill st-app-${esc(a.estado)}">${esc(ETIQUETA_ESTADO_APP[a.estado] || a.estado)}</span>
                    <span class="st-pill st-prio-${esc(a.prioridad)}">${esc(a.prioridad.toUpperCase())}</span>
                  </div>
                  <small>${esc(a.categoria || "Software")}${marca ? ` · ${esc(marca.nombre)}` : ""}</small>
                  <div class="budget-track" style="margin:5px 0 3px"><div class="budget-fill" style="width:${a.progreso_pct}%"></div></div>
                  <small>${a.progreso_pct}% · ${nMod} módulo(s) · ${nPend} pendiente(s)</small>
                </button>`;
            })
            .join("")
        : `<div class="empty-msg">No hay aplicaciones con ese filtro.</div>`;

      $("dev-app-list").querySelectorAll(".dev-app-item").forEach((b) =>
        b.addEventListener("click", () => {
          state.devSelectedId = b.dataset.id;
          state.devCreateMode = false;
          state.devEditMode = false;
          renderDesarrollo();
        })
      );
    }

    if ($("dev-app-detail")) {
      if (state.devCreateMode) {
        renderFormularioApp(null);
      } else {
        const sel = todas.find((a) => a.id === state.devSelectedId) || filtradas[0];
        if (!sel) {
          $("dev-app-detail").innerHTML = `<div class="empty-msg">Pulsa <strong>＋ NUEVA APLICACIÓN</strong> arriba para registrar tu primera ficha técnica detallada.</div>`;
        } else if (state.devEditMode) {
          renderFormularioApp(sel);
        } else {
          renderFichaApp(sel);
        }
      }
    }

    if ($("dev-kanban")) {
      $("dev-kanban").innerHTML = COLUMNAS_APPS.map(([estKey, titulo]) => {
        const colApps = todas.filter((a) => a.estado === estKey);
        return `
          <div class="app-col">
            <div class="app-col-head">${titulo} <span class="tab-count">${colApps.length}</span></div>
            ${
              colApps.length
                ? colApps
                    .map((a) => {
                      const marca = state.marcasById[a.marca_id];
                      return `
                        <article class="app-card prio-${esc(a.prioridad)}">
                          <div class="app-card-head">
                            <strong>${esc(a.nombre)} <small class="dev-ver-pill">${esc(a.version || "v1.0")}</small></strong>
                            <span class="st-pill st-prio-${esc(a.prioridad)}">${esc(a.prioridad.toUpperCase())}</span>
                          </div>
                          ${a.descripcion ? `<p>${esc(a.descripcion.slice(0, 120))}${a.descripcion.length > 120 ? "…" : ""}</p>` : ""}
                          <small>${esc(a.categoria || "")}${marca ? ` · 🏷️ ${esc(marca.nombre)}` : ""}</small>
                          <small>⚙️ ${esc(a.stack || "Sin stack")} ${a.base_datos ? `· 🗄️ ${esc(a.base_datos)}` : ""}</small>
                          <div class="budget-track"><div class="budget-fill" style="width:${a.progreso_pct}%"></div></div>
                          <div class="app-row" style="justify-content:space-between">
                            <small><b>${a.progreso_pct}%</b> · ${(a.modulos || []).length} mód.</small>
                            <button class="btn-outline btn-jump-app" data-id="${esc(a.id)}" type="button">Abrir ficha →</button>
                          </div>
                        </article>`;
                    })
                    .join("")
                : `<div class="empty-msg">Sin aplicaciones en este estado.</div>`
            }
          </div>`;
      }).join("");
      $("dev-kanban").querySelectorAll(".btn-jump-app").forEach((b) =>
        b.addEventListener("click", () => {
          state.devSelectedId = b.dataset.id;
          state.devCreateMode = false;
          state.devEditMode = false;
          $("dev-subtabs")?.querySelector('.subtab[data-devsub="fichas"]')?.click();
          renderDesarrollo();
        })
      );
    }

    if ($("dev-roadmap-global")) {
      const items = [];
      todas.forEach((a) => {
        if (a.estado === "desarrollada") return;
        const peso = { alta: 0, media: 1, baja: 2 }[a.prioridad] ?? 1;
        (a.tareas || []).forEach((t, idx) => {
          if (!t.hecha) items.push({ peso, prog: a.progreso_pct, app: a, tarea: t, idx });
        });
      });
      items.sort((x, y) => x.peso - y.peso || y.prog - x.prog);
      $("dev-roadmap-global").innerHTML = items.length
        ? items
            .map(
              (it) => `
              <div class="record-row">
                <div>
                  <strong>[${esc(it.app.nombre)}] ${esc(it.tarea.tarea)}</strong>
                  <small>Tipo: ${esc((it.tarea.tipo || "feature").toUpperCase())} · Prioridad ${esc(it.app.prioridad.toUpperCase())} · Avance app ${it.app.progreso_pct}%</small>
                </div>
                <button class="btn-outline btn-jump-app" data-id="${esc(it.app.id)}" type="button">Ver app</button>
              </div>`
            )
            .join("")
        : `<div class="empty-msg">No hay tareas pendientes en tus aplicaciones activas.</div>`;
      $("dev-roadmap-global").querySelectorAll(".btn-jump-app").forEach((b) =>
        b.addEventListener("click", () => {
          state.devSelectedId = b.dataset.id;
          $("dev-subtabs")?.querySelector('.subtab[data-devsub="fichas"]')?.click();
          renderDesarrollo();
        })
      );
    }
  }

  function renderFormularioApp(app) {
    const a = app || {
      nombre: "", categoria: "SaaS / Plataforma B2B", version: "v1.0", estado: "en_desarrollo",
      prioridad: "alta", marca_id: "legatix", progreso_pct: 0, stack: "", base_datos: "",
      hosting: "", integraciones: "", url_repo: "", url_produccion: "", url_staging: "",
      modelo_negocio: "SaaS / Suscripción mensual", precio_referencia_usd: 0, publico_objetivo: "",
      fecha_inicio: "", fecha_lanzamiento: "", descripcion: "", notas: "",
    };
    const optsMarca = `<option value="">Producto propio / General</option>` +
      state.marcas.map((m) => `<option value="${esc(m.id)}" ${a.marca_id === m.id ? "selected" : ""}>${esc(m.nombre)}</option>`).join("");
    const optsCat = CATS_APP.map((c) => `<option value="${esc(c)}" ${a.categoria === c ? "selected" : ""}>${esc(c)}</option>`).join("");

    $("dev-app-detail").innerHTML = `
      <div class="sub-card">
        <h3>${app ? `✎ Editar Ficha Técnica · ${esc(a.nombre)}` : "＋ Registrar Nueva Aplicación en el Portafolio"}</h3>
        <form class="ficha-form" id="dev-ficha-form">
          <label>Nombre de la aplicación *<input type="text" id="df-nombre" value="${esc(a.nombre)}" placeholder="Ej: Legatix Comerc / Sistema de..." required /></label>
          <label>Versión actual<input type="text" id="df-version" value="${esc(a.version || "v1.0")}" placeholder="Ej: v1.0, v2.4, MVP" /></label>
          <label>Categoría<select id="df-categoria">${optsCat}</select></label>
          <label>Empresa / Marca asociada<select id="df-marca">${optsMarca}</select></label>
          <label>Estado actual
            <select id="df-estado">
              <option value="en_desarrollo" ${a.estado === "en_desarrollo" ? "selected" : ""}>🛠️ En desarrollo (seguir desarrollando)</option>
              <option value="desarrollada" ${a.estado === "desarrollada" ? "selected" : ""}>✅ Ya desarrollada</option>
              <option value="por_hacer" ${a.estado === "por_hacer" ? "selected" : ""}>📝 Por hacer (idea / planificada)</option>
              <option value="mantenimiento" ${a.estado === "mantenimiento" ? "selected" : ""}>🔧 En mantenimiento / producción</option>
            </select>
          </label>
          <label>Prioridad
            <select id="df-prioridad">
              <option value="alta" ${a.prioridad === "alta" ? "selected" : ""}>Alta</option>
              <option value="media" ${a.prioridad === "media" ? "selected" : ""}>Media</option>
              <option value="baja" ${a.prioridad === "baja" ? "selected" : ""}>Baja</option>
            </select>
          </label>
          <label class="ff-wide">Descripción ejecutiva y problema que resuelve
            <textarea id="df-descripcion" rows="2" placeholder="Explica qué hace la aplicación, para quién sirve y sus funciones clave...">${esc(a.descripcion)}</textarea>
          </label>
          <label>Stack tecnológico (Frontend / Backend / IA)<input type="text" id="df-stack" value="${esc(a.stack)}" placeholder="Ej: Next.js · Python · Tailwind · Gemini" /></label>
          <label>Base de datos<input type="text" id="df-db" value="${esc(a.base_datos)}" placeholder="Ej: Supabase Postgres · SQLite · MySQL" /></label>
          <label>Hosting / Despliegue<input type="text" id="df-hosting" value="${esc(a.hosting)}" placeholder="Ej: Render · Vercel · VPS · Local" /></label>
          <label>Integraciones / APIs conectadas<input type="text" id="df-integraciones" value="${esc(a.integraciones)}" placeholder="Ej: Meta API, WhatsApp, Stripe, Gemini" /></label>
          <label>URL Repositorio (GitHub / Git)<input type="text" id="df-repo" value="${esc(a.url_repo)}" placeholder="https://github.com/..." /></label>
          <label>URL en Producción<input type="text" id="df-prod" value="${esc(a.url_produccion)}" placeholder="https://..." /></label>
          <label>URL Demo / Staging / Docs<input type="text" id="df-staging" value="${esc(a.url_staging)}" placeholder="https://..." /></label>
          <label>Avance actual (%)<input type="number" min="0" max="100" id="df-progreso" value="${Number(a.progreso_pct || 0)}" /></label>
          <label>Modelo de comercialización<input type="text" id="df-modelo" value="${esc(a.modelo_negocio)}" placeholder="Ej: Suscripción SaaS mensual / Licencia única" /></label>
          <label>Precio / Mensualidad ref. (USD)<input type="number" min="0" step="1" id="df-precio" value="${Number(a.precio_referencia_usd || 0)}" /></label>
          <label class="ff-wide">Público objetivo / Rubros ideales (usado por Ventas Digitales)<input type="text" id="df-publico" value="${esc(a.publico_objetivo)}" placeholder="Ej: Clínicas, consultorios, farmacias, tiendas por departamento, talleres..." /></label>
          <label>Fecha de inicio<input type="date" id="df-inicio" value="${esc(a.fecha_inicio)}" /></label>
          <label>Fecha lanzamiento / entrega<input type="date" id="df-lanzamiento" value="${esc(a.fecha_lanzamiento)}" /></label>
          <label class="ff-wide">Notas técnicas y nombres de variables de entorno (no pegues claves secretas aquí)
            <textarea id="df-notas" rows="2" placeholder="Ej: Variables requeridas: DATABASE_URL, API_KEY · Puerto 8000 · Notas de arquitectura...">${esc(a.notas)}</textarea>
          </label>
          <div class="ff-actions">
            <button type="button" class="btn-outline" id="btn-df-cancel">Cancelar</button>
            <button type="submit" class="btn-gold">${app ? "GUARDAR CAMBIOS EN FICHA" : "CREAR APLICACIÓN"}</button>
          </div>
        </form>
      </div>`;

    $("btn-df-cancel").addEventListener("click", () => {
      state.devCreateMode = false;
      state.devEditMode = false;
      renderDesarrollo();
    });
    $("dev-ficha-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const payload = {
        nombre: $("df-nombre").value,
        version: $("df-version").value,
        categoria: $("df-categoria").value,
        marca_id: $("df-marca").value,
        estado: $("df-estado").value,
        prioridad: $("df-prioridad").value,
        descripcion: $("df-descripcion").value,
        stack: $("df-stack").value,
        base_datos: $("df-db").value,
        hosting: $("df-hosting").value,
        integraciones: $("df-integraciones").value,
        url_repo: $("df-repo").value,
        url_produccion: $("df-prod").value,
        url_staging: $("df-staging").value,
        progreso_pct: Number($("df-progreso").value || 0),
        modelo_negocio: $("df-modelo").value,
        precio_referencia_usd: Number($("df-precio").value || 0),
        publico_objetivo: $("df-publico").value,
        fecha_inicio: $("df-inicio").value,
        fecha_lanzamiento: $("df-lanzamiento").value,
        notas: $("df-notas").value,
      };
      if (app) {
        await postJSON(`/api/apps/${encodeURIComponent(app.id)}`, payload);
      } else {
        const res = await postJSON("/api/apps", payload);
        if (res.app?.id) state.devSelectedId = res.app.id;
      }
      state.devCreateMode = false;
      state.devEditMode = false;
    });
  }

  function renderFichaApp(a) {
    const marca = state.marcasById[a.marca_id];
    const modulos = a.modulos || [];
    const tareas = a.tareas || [];
    const bitacora = a.bitacora || [];
    const estModLabel = { listo: "✅ Listo", en_curso: "🛠️ En curso", pendiente: "📝 Pendiente" };
    const nextEstMod = { listo: "pendiente", pendiente: "en_curso", en_curso: "listo" };

    $("dev-app-detail").innerHTML = `
      <div class="dev-dossier">
        <div class="sub-card">
          <div class="ficha-head">
            <div class="ficha-title">
              <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
                <h3>${esc(a.nombre)}</h3>
                <span class="dev-ver-pill">${esc(a.version || "v1.0")}</span>
                <span class="st-pill st-app-${esc(a.estado)}">${esc(ETIQUETA_ESTADO_APP[a.estado] || a.estado)}</span>
                <span class="st-pill st-prio-${esc(a.prioridad)}">PRIORIDAD ${esc(a.prioridad.toUpperCase())}</span>
              </div>
              <small>${esc(a.id)} · ${esc(a.categoria || "Software")}${marca ? ` · Empresa: ${esc(marca.nombre)}` : " · Producto propio"}</small>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              ${a.url_repo ? `<a class="btn-outline" href="${esc(a.url_repo)}" target="_blank" rel="noopener">Repositorio ↗</a>` : ""}
              ${a.url_produccion ? `<a class="btn-outline" href="${esc(a.url_produccion)}" target="_blank" rel="noopener">Producción ↗</a>` : ""}
              ${a.url_staging ? `<a class="btn-outline" href="${esc(a.url_staging)}" target="_blank" rel="noopener">Demo / Docs ↗</a>` : ""}
              <button class="btn-gold" id="btn-dev-edit" type="button">✎ Editar ficha completa</button>
              <button class="btn-danger-ghost" id="btn-dev-del" type="button">Eliminar</button>
            </div>
          </div>

          ${a.descripcion ? `<p class="dev-desc">${esc(a.descripcion)}</p>` : ""}

          <div class="dev-prog-bar-row">
            <label>Avance global: <input type="range" min="0" max="100" step="5" value="${a.progreso_pct}" id="dev-quick-prog" /> <strong>${a.progreso_pct}%</strong></label>
            <select id="dev-quick-estado">
              <option value="en_desarrollo" ${a.estado === "en_desarrollo" ? "selected" : ""}>🛠️ En desarrollo</option>
              <option value="desarrollada" ${a.estado === "desarrollada" ? "selected" : ""}>✅ Ya desarrollada</option>
              <option value="por_hacer" ${a.estado === "por_hacer" ? "selected" : ""}>📝 Por hacer</option>
              <option value="mantenimiento" ${a.estado === "mantenimiento" ? "selected" : ""}>🔧 Mantenimiento</option>
            </select>
          </div>
          <div class="budget-track"><div class="budget-fill" style="width:${a.progreso_pct}%"></div></div>
        </div>

        <div class="ficha-grid" style="margin-top:14px">
          <!-- ARQUITECTURA TÉCNICA -->
          <section class="sub-card">
            <h3>⚙️ Arquitectura Técnica y Despliegue</h3>
            <dl class="ficha-dl">
              <dt>Stack principal</dt><dd>${esc(a.stack || "—")}</dd>
              <dt>Base de datos</dt><dd>${esc(a.base_datos || "—")}</dd>
              <dt>Hosting / Nube</dt><dd>${esc(a.hosting || "—")}</dd>
              <dt>Integraciones / APIs</dt><dd>${esc(a.integraciones || "—")}</dd>
              <dt>Inicio / Entrega</dt><dd>${esc(a.fecha_inicio || "—")} → ${esc(a.fecha_lanzamiento || "En curso")}</dd>
              <dt>Notas técnicas</dt><dd>${esc(a.notas || "—")}</dd>
            </dl>
          </section>

          <!-- FICHA COMERCIAL (CONECTADA A VENTAS DIGITALES) -->
          <section class="sub-card">
            <h3>💼 Ficha Comercial y Monetización</h3>
            <dl class="ficha-dl">
              <dt>Modelo de negocio</dt><dd>${esc(a.modelo_negocio || "—")}</dd>
              <dt>Precio referencia</dt><dd><strong>${a.precio_referencia_usd > 0 ? `$${Number(a.precio_referencia_usd).toFixed(2)} USD` : "Uso interno / Por definir"}</strong></dd>
              <dt>Clientes / Rubros objetivo</dt><dd>${esc(a.publico_objetivo || "—")}</dd>
            </dl>
            <small style="display:block;margin-top:10px;color:var(--ink-soft)">💡 El Especialista en Ventas Digitales lee automáticamente esta ficha para buscar prospectos con Gemini.</small>
          </section>
        </div>

        <div class="ficha-grid" style="margin-top:14px">
          <!-- MÓDULOS CONSTRUIDOS / EN CONSTRUCCIÓN -->
          <section class="sub-card">
            <h3>🧩 Módulos y Componentes (${modulos.length})</h3>
            <div class="records-list">
              ${
                modulos.length
                  ? modulos
                      .map(
                        (m, idx) => `
                        <div class="record-row">
                          <div>
                            <strong>${esc(m.nombre)}</strong>
                            ${m.descripcion ? `<small>${esc(m.descripcion)}</small>` : ""}
                          </div>
                          <div style="display:flex;gap:6px;align-items:center">
                            <button class="btn-outline btn-mod-cycle" data-i="${idx}" type="button" title="Cambiar estado">${estModLabel[m.estado] || m.estado}</button>
                            <button class="btn-danger-ghost btn-mod-del" data-i="${idx}" type="button" style="padding:4px 8px">✕</button>
                          </div>
                        </div>`
                      )
                      .join("")
                  : `<div class="empty-msg">Documenta aquí cada módulo que compone esta aplicación.</div>`
              }
            </div>
            <form class="inline-form" id="dev-mod-form" style="margin-top:10px">
              <input type="text" id="dm-nombre" placeholder="Nombre del módulo (ej. Facturación, Inventario...)" required />
              <input type="text" id="dm-desc" placeholder="Qué hace este módulo..." />
              <select id="dm-estado">
                <option value="listo">✅ Listo</option>
                <option value="en_curso">🛠️ En curso</option>
                <option value="pendiente">📝 Pendiente</option>
              </select>
              <button type="submit" class="btn-gold">＋ AGREGAR MÓDULO</button>
            </form>
          </section>

          <!-- HOJA DE RUTA / TAREAS / MEJORAS / BUGS -->
          <section class="sub-card">
            <h3>🛠️ Hoja de Ruta: Qué falta o qué seguir desarrollando (${tareas.filter((t) => !t.hecha).length} pend.)</h3>
            <div class="records-list">
              ${
                tareas.length
                  ? tareas
                      .map(
                        (t, idx) => `
                        <div class="record-row">
                          <label class="app-tarea" style="flex:1;cursor:pointer">
                            <input type="checkbox" class="dev-task-chk" data-i="${idx}" ${t.hecha ? "checked" : ""} />
                            <span class="dev-task-tag tipo-${esc(t.tipo || "feature")}">${esc((t.tipo || "feature").toUpperCase())}</span>
                            <span class="${t.hecha ? "hecha" : ""}">${esc(t.tarea)}</span>
                          </label>
                          <button class="btn-danger-ghost btn-task-del" data-i="${idx}" type="button" style="padding:3px 7px">✕</button>
                        </div>`
                      )
                      .join("")
                  : `<div class="empty-msg">Agrega funcionalidades nuevas, mejoras o correcciones pendientes.</div>`
              }
            </div>
            <form class="inline-form" id="dev-task-form" style="margin-top:10px">
              <select id="dt-tipo">
                <option value="feature">✨ Nueva función</option>
                <option value="mejora">⚡ Mejora</option>
                <option value="bug">🐞 Corrección / Bug</option>
              </select>
              <input type="text" id="dt-texto" placeholder="Qué sigue por desarrollar en esta app..." required />
              <button type="submit" class="btn-gold">＋ AGREGAR TAREA</button>
            </form>
          </section>
        </div>

        <!-- BITÁCORA DE VERSIONES Y AVANCES -->
        <section class="sub-card" style="margin-top:14px">
          <h3>📜 Bitácora de Versiones y Avances (${bitacora.length})</h3>
          <div class="records-list">
            ${
              bitacora.length
                ? bitacora
                    .map(
                      (b) => `
                      <div class="record-row">
                        <div>
                          <strong>${esc(b.version)} · ${esc(b.fecha)}</strong>
                          <small>${esc(b.nota)}</small>
                        </div>
                      </div>`
                    )
                    .join("")
                : `<div class="empty-msg">Registra aquí cada avance o actualización importante que hagas en esta aplicación.</div>`
            }
          </div>
          <form class="inline-form" id="dev-log-form" style="margin-top:10px">
            <input type="text" id="dl-ver" value="${esc(a.version || "v1.0")}" placeholder="Versión" style="max-width:110px" />
            <input type="text" id="dl-nota" placeholder="Describe qué desarrollaste o actualizaste hoy..." required />
            <button type="submit" class="btn-outline">＋ REGISTRAR AVANCE</button>
          </form>
        </section>
      </div>`;

    $("btn-dev-edit").addEventListener("click", () => {
      state.devEditMode = true;
      renderDesarrollo();
    });
    $("btn-dev-del").addEventListener("click", async () => {
      if (confirm(`¿Eliminar definitivamente «${a.nombre}» del portafolio?`)) {
        await postJSON(`/api/apps/${encodeURIComponent(a.id)}`, null, "DELETE");
      }
    });
    $("dev-quick-prog").addEventListener("change", (e) => postJSON(`/api/apps/${encodeURIComponent(a.id)}`, { progreso_pct: Number(e.target.value) }));
    $("dev-quick-estado").addEventListener("change", (e) => postJSON(`/api/apps/${encodeURIComponent(a.id)}`, { estado: e.target.value }));

    $("dev-app-detail").querySelectorAll(".btn-mod-cycle").forEach((b) =>
      b.addEventListener("click", () => {
        const i = Number(b.dataset.i);
        const nuevos = modulos.map((m, idx) => (idx === i ? { ...m, estado: nextEstMod[m.estado] || "listo" } : m));
        postJSON(`/api/apps/${encodeURIComponent(a.id)}`, { modulos: nuevos });
      })
    );
    $("dev-app-detail").querySelectorAll(".btn-mod-del").forEach((b) =>
      b.addEventListener("click", () => {
        const i = Number(b.dataset.i);
        postJSON(`/api/apps/${encodeURIComponent(a.id)}`, { modulos: modulos.filter((_, idx) => idx !== i) });
      })
    );
    $("dev-mod-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const nuevo = { nombre: $("dm-nombre").value.trim(), descripcion: $("dm-desc").value.trim(), estado: $("dm-estado").value };
      if (!nuevo.nombre) return;
      await postJSON(`/api/apps/${encodeURIComponent(a.id)}`, { modulos: [...modulos, nuevo] });
    });

    $("dev-app-detail").querySelectorAll(".dev-task-chk").forEach((chk) =>
      chk.addEventListener("change", () => {
        const i = Number(chk.dataset.i);
        const nuevas = tareas.map((t, idx) => (idx === i ? { ...t, hecha: chk.checked } : t));
        postJSON(`/api/apps/${encodeURIComponent(a.id)}`, { tareas: nuevas });
      })
    );
    $("dev-app-detail").querySelectorAll(".btn-task-del").forEach((b) =>
      b.addEventListener("click", () => {
        const i = Number(b.dataset.i);
        postJSON(`/api/apps/${encodeURIComponent(a.id)}`, { tareas: tareas.filter((_, idx) => idx !== i) });
      })
    );
    $("dev-task-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const txt = $("dt-texto").value.trim();
      if (!txt) return;
      await postJSON(`/api/apps/${encodeURIComponent(a.id)}`, { tareas: [...tareas, { tarea: txt, hecha: false, tipo: $("dt-tipo").value }] });
    });

    $("dev-log-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const nota = $("dl-nota").value.trim();
      if (!nota) return;
      const ver = $("dl-ver").value.trim() || a.version || "v1.0";
      const hoy = new Date().toISOString().slice(0, 10);
      await postJSON(`/api/apps/${encodeURIComponent(a.id)}`, {
        version: ver,
        bitacora: [{ fecha: hoy, version: ver, nota }, ...bitacora],
      });
    });
  }

  if ($("meta-chip")) {
    $("meta-chip").addEventListener("click", async () => {
      const r = await postJSON("/api/meta/probar", {});
      const lineas = Object.entries(r.pruebas || {}).map(
        ([id, f]) => `${state.marcasById[id]?.nombre || id}\n   Facebook: ${f.facebook}\n   Instagram: ${f.instagram}`
      );
      alert("Prueba de conexión con Meta (no publica nada):\n\n" + lineas.join("\n\n"));
    });
  }

  if ($("supabase-chip")) {
    $("supabase-chip").addEventListener("click", async () => {
      const r = await postJSON("/api/supabase/probar", {});
      alert(`Supabase (${r.estado?.proyecto || "sin proyecto"}):\n\n${r.mensaje || ""}`);
    });
  }

  if ($("ghl-chip")) {
    $("ghl-chip").addEventListener("click", async () => {
      const r = await postJSON("/api/ghl/probar", {});
      alert(`GoHighLevel (flujo dual Feed + Reels de prueba):\n\n${r.mensaje || ""}`);
    });
  }

  // ===== COMANDOS DE VOZ BAJO DEMANDA (SOLO ACTIVO AL HACER CLIC · DESACTIVADO EL RESTO DEL TIEMPO) =====
  state.vozRespuestaActiva = false;
  let sesionVozActiva = null; // { detener: fn }

  function hablarTexto(texto) {
    if (!state.vozRespuestaActiva || !("speechSynthesis" in window) || !texto) return;
    try {
      window.speechSynthesis.cancel();
      const limpio = String(texto).replace(/[*#`_~>•]/g, " ").replace(/\s+/g, " ").trim().slice(0, 520);
      const u = new SpeechSynthesisUtterance(limpio);
      u.lang = "es-ES";
      const voces = window.speechSynthesis.getVoices() || [];
      const vozEs = voces.find((v) => /^es(-|_)/i.test(v.lang));
      if (vozEs) u.voice = vozEs;
      u.rate = 1.04;
      window.speechSynthesis.speak(u);
    } catch (_) {}
  }

  function acoplarBotonVoz(inputEl, formEl, autoEnviar = true) {
    if (!inputEl || inputEl.dataset.voiceReady) return;
    inputEl.dataset.voiceReady = "1";
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn-mic-voice";
    btn.title = "Clic para activar micrófono · Vuelve a dar clic para detener y enviar";
    btn.innerHTML = "🎙️";

    if (inputEl.id === "agent-order-text") {
      const wrap = document.createElement("div");
      wrap.className = "agent-input-row";
      inputEl.parentNode.insertBefore(wrap, inputEl);
      wrap.appendChild(inputEl);
      wrap.appendChild(btn);
    } else {
      inputEl.parentNode.insertBefore(btn, inputEl.nextSibling);
    }

    btn.addEventListener("click", async () => {
      // Si ya está grabando en este botón, el clic lo DETIENE y apaga el micrófono por completo
      if (sesionVozActiva && sesionVozActiva.btn === btn) {
        sesionVozActiva.detener();
        return;
      }
      // Si otro botón estaba activo, cerrarlo primero
      if (sesionVozActiva) {
        sesionVozActiva.cancelar();
      }

      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || typeof MediaRecorder === "undefined") {
        alert("Este navegador no permite captura de micrófono.");
        return;
      }

      let stream = null;
      try {
        stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      } catch (err) {
        alert("Permiso de micrófono bloqueado o micrófono ocupado. Autoriza el micrófono en el navegador al pulsar 🎙️.");
        return;
      }

      const mime = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus", "audio/mp4"].find((m) =>
        MediaRecorder.isTypeSupported ? MediaRecorder.isTypeSupported(m) : false
      ) || "";
      const recorder = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
      const chunks = [];
      let cancelado = false;
      const placeholderOriginal = inputEl.placeholder;

      const apagarHardwareMic = () => {
        try {
          stream.getTracks().forEach((t) => t.stop());
        } catch (_) {}
      };

      recorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) chunks.push(e.data);
      };

      recorder.onstop = async () => {
        apagarHardwareMic();
        btn.classList.remove("is-listening");
        if (sesionVozActiva && sesionVozActiva.btn === btn) sesionVozActiva = null;
        if (cancelado || !chunks.length) {
          btn.innerHTML = "🎙️";
          inputEl.placeholder = placeholderOriginal;
          return;
        }
        btn.disabled = true;
        btn.innerHTML = "⏳";
        inputEl.placeholder = "Transcribiendo tu voz...";
        try {
          const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
          const resp = await fetch("/api/voz/transcribir", {
            method: "POST",
            headers: { "Content-Type": blob.type || "audio/webm" },
            body: blob,
          });
          const data = await resp.json().catch(() => ({}));
          if (resp.ok && data.texto && data.texto.trim()) {
            const base = inputEl.value.trim();
            inputEl.value = base ? `${base} ${data.texto.trim()}` : data.texto.trim();
            if (autoEnviar && formEl) {
              formEl.requestSubmit ? formEl.requestSubmit() : formEl.dispatchEvent(new Event("submit", { cancelable: true }));
            }
          } else if (!resp.ok) {
            alert(data.error || "No se pudo transcribir el audio.");
          }
        } catch (_) {
          alert("Error enviando el audio al servidor.");
        } finally {
          btn.disabled = false;
          btn.innerHTML = "🎙️";
          inputEl.placeholder = placeholderOriginal;
        }
      };

      sesionVozActiva = {
        btn,
        detener: () => {
          if (recorder.state !== "inactive") recorder.stop();
        },
        cancelar: () => {
          cancelado = true;
          if (recorder.state !== "inactive") recorder.stop();
          else apagarHardwareMic();
        },
      };

      btn.classList.add("is-listening");
      btn.innerHTML = "⏹️";
      inputEl.placeholder = "🔴 Escuchando... da clic en ⏹️ cuando termines de hablar";
      recorder.start();
    });
  }

  // Acoplar micrófono 🎙️ bajo demanda (100% apagado mientras no le des clic)
  acoplarBotonVoz($("order-text"), $("order-form"), true);
  acoplarBotonVoz($("agent-order-text"), $("agent-order-form"), true);
  acoplarBotonVoz($("revision-input"), null, false);
  document.querySelectorAll(".chat-box").forEach((box) => {
    const head = box.querySelector(".chat-head");
    if (head) {
      head.style.display = "flex";
      head.style.alignItems = "center";
      head.style.gap = "8px";
      const ttsBtn = document.createElement("button");
      ttsBtn.type = "button";
      ttsBtn.className = "btn-tts-toggle";
      ttsBtn.textContent = "🔇 Voz OFF";
      ttsBtn.title = "Clic para activar respuesta hablada del agente";
      ttsBtn.addEventListener("click", () => {
        state.vozRespuestaActiva = !state.vozRespuestaActiva;
        if (!state.vozRespuestaActiva && "speechSynthesis" in window) window.speechSynthesis.cancel();
        document.querySelectorAll(".btn-tts-toggle").forEach((b) => {
          b.classList.toggle("is-on", state.vozRespuestaActiva);
          b.textContent = state.vozRespuestaActiva ? "🔊 Voz ON" : "🔇 Voz OFF";
        });
      });
      head.appendChild(ttsBtn);
    }
    acoplarBotonVoz(box.querySelector(".chat-form input"), box.querySelector(".chat-form"), true);
  });

  conectarWS();
})();
