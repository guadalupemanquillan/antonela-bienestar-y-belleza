// Panel de Antonela. Todo el texto se pone con textContent (nunca HTML armado con datos).
(function () {
  "use strict";
  var API = "/api/v1";
  var DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"];
  var PAUTAS = { sena: "Seña", cancelacion: "Cancelaciones", cambios: "Cambios de turno", llegadas_tarde: "Llegadas tarde", otra: "Otra" };
  var ESTADOS = { pendiente: ["Pendiente", "pend"], confirmado: ["Confirmado", "ok"], movido: ["Movido", "pend"],
                  cancelado: ["Cancelado", "mal"], ausente: ["No vino", "mal"] };
  var diaAgenda = manana();

  // ---------- ayudas ----------
  function $(id) { return document.getElementById(id); }
  function el(tag, props, hijos) {
    var e = document.createElement(tag);
    Object.keys(props || {}).forEach(function (k) {
      if (k === "texto") e.textContent = props[k];
      else if (k === "clase") e.className = props[k];
      else if (k === "click") e.addEventListener("click", props[k]);
      else e.setAttribute(k, props[k]);
    });
    (hijos || []).forEach(function (h) { if (h) e.appendChild(h); });
    return e;
  }
  function limpiar(nodo) { while (nodo.firstChild) nodo.removeChild(nodo.firstChild); return nodo; }
  function vacio(texto, extra) {
    return el("div", { clase: "tarjeta vacio" }, [el("div", { clase: "loto", texto: "❀" }), el("p", { texto: texto }),
      extra ? el("p", { texto: extra, style: "font-size:13px" }) : null]);
  }
  function aviso(texto) {
    var a = $("aviso"); a.textContent = texto; a.hidden = false;
    clearTimeout(aviso.t); aviso.t = setTimeout(function () { a.hidden = true; }, 3500);
  }
  function fechaISO(d) {
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }
  function hoy() { return fechaISO(new Date()); }
  function manana() { var d = new Date(); d.setDate(d.getDate() + 1); return fechaISO(d); }
  function lindo(iso) {
    var p = iso.split("-"), d = new Date(+p[0], +p[1] - 1, +p[2]);
    var t = d.toLocaleDateString("es-AR", { weekday: "long", day: "numeric", month: "long" });
    return t.charAt(0).toUpperCase() + t.slice(1);
  }
  function plata(n) { return n == null ? "a definir" : "$" + Number(n).toLocaleString("es-AR"); }

  // ---------- conexión con la API ----------
  function token() { return localStorage.getItem("token"); }
  function pedir(metodo, ruta, cuerpo) {
    var op = { method: metodo, headers: { "Content-Type": "application/json" } };
    if (token()) op.headers.Authorization = "Bearer " + token();
    if (cuerpo !== undefined) op.body = JSON.stringify(cuerpo);
    return fetch(API + ruta, op).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (datos) {
        if (r.status === 401 && ruta !== "/auth/login") { salir(); throw new Error("Tu sesión venció. Entrá de nuevo."); }
        if (!r.ok) throw new Error(datos.message || "Algo falló. No se perdió nada. Probá de nuevo.");
        return datos;
      });
    }, function () { throw new Error("No hay conexión con el sistema. Probá de nuevo en un rato."); });
  }

  // ---------- entrar y salir ----------
  function mostrar(logueada) { $("vista-login").hidden = logueada; $("vista-panel").hidden = !logueada; }
  function salir() { localStorage.removeItem("token"); mostrar(false); }
  $("form-login").addEventListener("submit", function (e) {
    e.preventDefault();
    $("error-login").hidden = true;
    pedir("POST", "/auth/login", { usuario: $("usuario").value.trim(), contrasena: $("contrasena").value })
      .then(function (d) { localStorage.setItem("token", d.token); $("contrasena").value = ""; mostrar(true); ir("inicio"); })
      .catch(function (err) { $("error-login").textContent = err.message; $("error-login").hidden = false; });
  });
  $("salir").addEventListener("click", salir);

  // ---------- navegación ----------
  var CARGAR = { inicio: cargarInicio, estetica: cargarEstetica, aprobar: cargarAprobar, agenda: cargarAgenda, clientas: cargarClientas, mas: cargarMas };
  function ir(pantalla) {
    document.querySelectorAll("nav button").forEach(function (b) { b.classList.toggle("activo", b.dataset.ir === pantalla); });
    document.querySelectorAll(".pantalla").forEach(function (s) { s.classList.toggle("activa", s.id === pantalla); });
    window.scrollTo(0, 0);
    if (CARGAR[pantalla]) CARGAR[pantalla]();
  }
  document.querySelectorAll("[data-ir]").forEach(function (b) { b.addEventListener("click", function () { ir(b.dataset.ir); }); });
  $("ir-mas").addEventListener("click", function () { ir("mas"); });

  // ---------- modo claro / oscuro ----------
  function aplicarModo(oscuro) {
    document.body.classList.toggle("oscuro", oscuro);
    document.querySelectorAll("img.logo").forEach(function (i) { i.src = "/static/logo-fondo-" + (oscuro ? "oscuro" : "claro") + ".jpg"; });
    $("modo").innerHTML = oscuro ? "&#9728;" : "&#9790;";
    $("modo").setAttribute("aria-label", oscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro");
  }
  $("modo").addEventListener("click", function () {
    var o = !document.body.classList.contains("oscuro"); localStorage.setItem("oscuro", o ? "1" : ""); aplicarModo(o);
  });

  // ---------- inicio ----------
  function cargarInicio() {
    $("hoy").textContent = lindo(hoy());
    $("error-inicio").hidden = true;
    pedir("GET", "/reporte").then(function (r) {
      $("r-aprobar").textContent = r.esperando_ok;
      $("r-aprobar-nota").textContent = r.esperando_ok ? "Tocá para verlos." : "Todo tranquilo por ahora.";
      $("r-manana").textContent = r.turnos_manana;
      $("r-senas").textContent = r.senas_pendientes;
      $("r-consultas").textContent = r.consultas_hoy;
      $("r-sin-confirmar").textContent = r.sin_confirmar.join(", ");
      $("r-sin-confirmar-caja").hidden = !r.sin_confirmar.length;
      $("badge").textContent = r.esperando_ok; $("badge").hidden = !r.esperando_ok;
    }).catch(function () { $("error-inicio").hidden = false; });
  }
  $("reintentar").addEventListener("click", cargarInicio);

  // ---------- chat ----------
  function burbuja(clase, texto, quien) {
    var c = $("conversacion");
    var b = el("div", { clase: "msj " + clase }, [quien ? el("span", { clase: "quien", texto: quien }) : null]);
    b.appendChild(document.createTextNode(texto));
    c.appendChild(b); b.scrollIntoView({ behavior: "smooth", block: "end" });
  }
  function charlar(texto) {
    texto = (texto || "").trim(); if (!texto) return;
    burbuja("ella", texto);
    pedir("POST", "/chat", { texto: texto }).then(function (r) {
      var quien = r.agente === "reporte" ? "Reporte del día" : r.nombre_agente ? "Se lo pasé a: " + r.nombre_agente : "Orquestador";
      burbuja("orq", r.respuesta, quien);
    }).catch(function (err) { burbuja("orq", err.message, "Orquestador"); });
  }
  $("form-chat").addEventListener("submit", function (e) { e.preventDefault(); charlar($("texto-chat").value); $("texto-chat").value = ""; });
  document.querySelectorAll("[data-rapido]").forEach(function (b) { b.addEventListener("click", function () { charlar(b.dataset.rapido); }); });
  // ---------- micrófono (voz a texto) ----------
  // El audio va a nuestro servidor (la llave nunca llega al celu), se pasa a texto y se descarta.
  // El texto queda en la cajita: Antonela lo revisa y lo manda ella con ➤.
  var voz = { conectada: false, max: 60, grabadora: null, partes: [], corte: null, reloj: null, inicio: 0 };
  var puedeGrabar = !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder);
  function estadoMic(t) { var p = $("estado-mic"); p.textContent = t || ""; p.hidden = !t; }
  function botonMic(modo) {
    var b = $("microfono");
    b.classList.toggle("grabando", modo === "grabando");
    b.classList.toggle("pensando", modo === "pensando");
    b.setAttribute("aria-pressed", modo === "grabando" ? "true" : "false");
    b.setAttribute("aria-label", modo === "grabando" ? "Terminar de grabar" : "Hablar: tocá para grabar");
    b.disabled = modo === "pensando";
  }
  function revisarVoz() {
    $("microfono").hidden = !puedeGrabar;
    if (!puedeGrabar) return;
    pedir("GET", "/voz").then(function (d) { voz.conectada = !!d.conectada; voz.max = d.max_segundos || 60; }).catch(function () {});
  }
  function tipoAudio() {
    var tipos = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"];
    for (var i = 0; i < tipos.length; i++) if (MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(tipos[i])) return tipos[i];
    return "";
  }
  function empezarGrabar() {
    if (!voz.conectada) { estadoMic("Falta conectar la voz: cargá la llave en Más → Claves. Mientras tanto usá el micrófono del teclado."); return; }
    navigator.mediaDevices.getUserMedia({ audio: true }).then(function (flujo) {
      var tipo = tipoAudio(), g;
      try { g = tipo ? new MediaRecorder(flujo, { mimeType: tipo }) : new MediaRecorder(flujo); } catch (e) { g = new MediaRecorder(flujo); }
      voz.grabadora = g; voz.partes = [];
      g.ondataavailable = function (e) { if (e.data && e.data.size) voz.partes.push(e.data); };
      g.onstop = function () {
        flujo.getTracks().forEach(function (t) { t.stop(); });
        clearTimeout(voz.corte); clearInterval(voz.reloj);
        var audio = new Blob(voz.partes, { type: g.mimeType || tipo || "audio/webm" });
        voz.partes = []; voz.grabadora = null;
        mandarAudio(audio);
      };
      g.start();
      voz.inicio = Date.now(); botonMic("grabando");
      estadoMic("Te escucho… Tocá el micrófono de nuevo para terminar.");
      voz.corte = setTimeout(terminarGrabar, voz.max * 1000);
      voz.reloj = setInterval(function () {
        estadoMic("Te escucho… " + Math.round((Date.now() - voz.inicio) / 1000) + " s. Tocá el micrófono para terminar.");
      }, 1000);
    }).catch(function () {
      estadoMic("No tengo permiso para usar el micrófono. Permitilo en el candadito de arriba y probá de nuevo.");
    });
  }
  function terminarGrabar() { if (voz.grabadora && voz.grabadora.state !== "inactive") voz.grabadora.stop(); }
  function mandarAudio(audio) {
    botonMic("pensando"); estadoMic("Pasando tu audio a texto…");
    var op = { method: "POST", headers: { "Content-Type": (audio.type || "audio/webm").split(";")[0] }, body: audio };
    if (token()) op.headers.Authorization = "Bearer " + token();
    fetch(API + "/voz/texto", op).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (d) {
        if (r.status === 401) { salir(); throw new Error("Tu sesión venció. Entrá de nuevo."); }
        if (r.status === 409) voz.conectada = false;
        if (!r.ok) throw new Error(d.message || "No pude pasar el audio a texto. Probá de nuevo o escribilo.");
        return d.texto;
      });
    }, function () { throw new Error("No hay conexión con el sistema. Probá de nuevo en un rato."); })
      .then(function (texto) {
        var caja = $("texto-chat"), antes = caja.value.trim();
        caja.value = ((antes ? antes + " " : "") + texto).slice(0, 1000);
        estadoMic("Revisalo y tocá ➤ para mandarlo.");
      })
      .catch(function (e) { estadoMic(e.message); })
      .then(function () { botonMic(""); });
  }
  $("microfono").addEventListener("click", function () {
    if (voz.grabadora) terminarGrabar(); else if (!$("microfono").disabled) empezarGrabar();
  });
  $("form-chat").addEventListener("submit", function () { estadoMic(""); });
  CARGAR.chat = revisarVoz;

  // ---------- aprobar ----------
  // Contenido para Instagram: el texto del posteo va entre "TEXTO DEL POSTEO" y las placas o el guion.
  function textoPosteo(t) {
    var i = t.indexOf("TEXTO DEL POSTEO");
    if (i < 0) return t.trim();
    var r = t.slice(i + "TEXTO DEL POSTEO".length);
    ["PLACAS PARA CANVA", "TEXTO DE LAS PLACAS", "PANTALLAS DEL REEL", "GUION PARA GRABAR"].forEach(function (h) { var j = r.indexOf(h); if (j >= 0) r = r.slice(0, j); });
    return r.trim();
  }
  // Placas del carrusel (imágenes terminadas) y foto sugerida: se piden con el login y se ven o descargan en el celu.
  function imagenConLogin(ruta) {
    return fetch(API + ruta, { headers: { Authorization: "Bearer " + token() } }).then(function (r) {
      if (!r.ok) throw new Error("No se pudo traer la imagen.");
      return r.blob();
    });
  }
  function bajar(blob, nombre) {
    var url = URL.createObjectURL(blob), a = el("a", { href: url, download: nombre });
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
  }
  function verPieza(id, caja) {
    pedir("GET", "/contenido/" + id).then(function (p) {
      if (p.placas && p.placas.length) {
        var blobs = [], tira = el("div", { clase: "placas", role: "list", "aria-label": "Placas del carrusel" });
        p.placas.forEach(function (x) {
          var img = el("img", { alt: "Placa " + x.n + ": " + x.titulo, width: "216", height: "270" });
          imagenConLogin("/contenido/" + id + "/placas/" + x.n).then(function (b) {
            blobs[x.n - 1] = b; img.src = URL.createObjectURL(b);
          }).catch(function () { img.alt = "No se pudo mostrar la placa " + x.n; });
          tira.appendChild(el("figure", { role: "listitem" }, [img,
            el("button", { clase: "btn suave chico", type: "button", texto: "Descargar " + x.n, click: function () {
              if (blobs[x.n - 1]) bajar(blobs[x.n - 1], "placa-" + x.n + ".png"); else aviso("Esperá que termine de cargar.");
            } })]));
        });
        var listas = function () { return blobs.length === p.placas.length && blobs.every(Boolean); };
        var botones = [el("button", { clase: "btn", type: "button", texto: "Descargar las " + p.placas.length + " placas", click: function () {
          if (!listas()) { aviso("Esperá que terminen de cargar las placas."); return; }
          blobs.forEach(function (b, i) { setTimeout(function () { bajar(b, "placa-" + (i + 1) + ".png"); }, i * 500); });
          aviso("Descargando las placas. Quedan en tu celu, en Descargas.");
        } })];
        if (navigator.canShare && window.File) botones.push(el("button", { clase: "btn suave", type: "button", texto: "Compartir (Instagram)", click: function () {
          if (!listas()) { aviso("Esperá que terminen de cargar las placas."); return; }
          var archivos = blobs.map(function (b, i) { return new File([b], "placa-" + (i + 1) + ".png", { type: "image/png" }); });
          if (!navigator.canShare({ files: archivos })) { aviso("Tu celu no deja compartir imágenes desde acá: usá Descargar."); return; }
          navigator.share({ files: archivos }).catch(function () {});
        } }));
        caja.appendChild(el("p", { clase: "nota", texto: "Las placas ya están armadas. Deslizá para verlas." }));
        caja.appendChild(tira);
        caja.appendChild(el("div", { clase: "botones", style: "grid-template-columns:1fr" }, botones));
      } else if (p.foto) {
        caja.appendChild(el("p", { clase: "nota", texto: p.formato === "video_hablado" ? "La foto para intercalar en el video:" : "La foto que podés usar:" }));
        caja.appendChild(el("img", { clase: "foto-pieza", src: p.foto, alt: "Foto sugerida para esta publicación" }));
        caja.appendChild(el("a", { clase: "btn suave", href: p.foto, download: "foto-" + id + ".jpg", texto: "Descargar la foto" }));
      }
    }).catch(function () { /* publicaciones viejas: solo texto */ });
  }
  function copiarALaVieja(t) {
    var area = el("textarea", { style: "position:fixed;top:0;opacity:0", readonly: "" }); area.value = t;
    document.body.appendChild(area); area.select(); area.setSelectionRange(0, t.length);
    var ok = false; try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(area);
    return ok;
  }
  function copiar(t) {
    // Primero a la vieja (anda en el mismo toque, también en celulares viejos); si no, la forma nueva.
    if (copiarALaVieja(t)) return Promise.resolve();
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(t);
    return Promise.reject(new Error("no se pudo copiar"));
  }
  function cargarAprobar() {
    var lista = $("lista-aprobar");
    pedir("GET", "/aprobaciones").then(function (filas) {
      limpiar(lista);
      if (!filas.length) { lista.appendChild(vacio("No hay mensajes esperando tu OK.", "Cuando un agente prepare una respuesta, aparece acá.")); return; }
      filas.forEach(function (a) {
        var insta = a.tipo === "instagram";
        var texto = el("textarea", { "aria-label": "Texto del mensaje", maxlength: "4000" }); texto.value = a.borrador; texto.hidden = true;
        if (insta) texto.style.minHeight = "60vh";
        var actual = function () { return texto.hidden ? a.borrador : texto.value; };
        var cuerpo = el("p", { texto: a.borrador, style: "white-space:pre-line" });
        var corregir = el("button", { clase: "btn suave", texto: "Corregir" });
        corregir.addEventListener("click", function () { texto.hidden = false; cuerpo.hidden = true; corregir.hidden = true; texto.focus(); });
        var vista = insta ? el("div", { clase: "vista-pieza" }) : null;
        if (insta) verPieza(a.id, vista);
        lista.appendChild(el("div", { clase: "tarjeta" }, [
          el("div", { clase: "etq", texto: (a.tipo === "web" ? "Para la web · " : insta ? "Para Instagram · " : a.clienta ? "Para " + a.clienta.nombre + " · " : "") + a.nombre_agente }),
          insta ? el("p", { clase: "nota", texto: "Aprobar no publica nada: copia el texto del posteo para que lo pegues en Instagram." }) : null,
          vista, cuerpo, texto,
          insta ? el("button", { clase: "btn suave", texto: "Copiar texto del posteo", click: function () {
            copiar(textoPosteo(actual())).then(function () { aviso("Copiado. Pegalo en Instagram."); },
              function () { aviso("No se pudo copiar. Tocá Corregir y copialo a mano."); });
          } }) : null,
          el("div", { clase: "botones" }, [
            el("button", { clase: "btn", texto: "Aprobar", click: function () {
              // Se copia en el mismo toque (el celular solo deja copiar justo cuando tocás).
              var copiado = insta ? copiar(textoPosteo(actual())).then(function () { return true; }, function () { return false; }) : null;
              pedir("POST", "/aprobaciones/" + a.id + "/aprobar", { texto_final: texto.hidden ? null : texto.value })
                .then(function () { return copiado; })
                .then(function (ok) {
                  aviso(!insta ? "Aprobado." : ok ? "Aprobado. Copié el texto del posteo: pegalo en Instagram." : "Aprobado.");
                  cargarAprobar();
                }).catch(function (e) { aviso(e.message); });
            } }),
            corregir,
            el("button", { clase: "btn peligro", texto: "Descartar", click: function () {
              if (!confirm("¿Descartar este mensaje? No va a salir.")) return;
              pedir("POST", "/aprobaciones/" + a.id + "/descartar").then(function () { aviso("Descartado."); cargarAprobar(); })
                .catch(function (e) { aviso(e.message); });
            } })
          ])
        ]));
      });
    }).catch(function (e) { limpiar(lista).appendChild(vacio(e.message)); });
    cargarListasInstagram();
  }
  // Lo ya aprobado para Instagram: queda a mano para copiar el texto y armar las placas en Canva.
  function cargarListasInstagram() {
    var lista = $("lista-instagram");
    pedir("GET", "/instagram/aprobadas").then(function (filas) {
      limpiar(lista);
      $("titulo-listas").hidden = !filas.length;
      filas.forEach(function (f) {
        var cuerpo = el("p", { texto: f.texto, style: "white-space:pre-line", hidden: "" });
        var ver = el("button", { clase: "btn suave", texto: "Ver placas y guía" });
        ver.addEventListener("click", function () { cuerpo.hidden = !cuerpo.hidden; ver.textContent = cuerpo.hidden ? "Ver placas y guía" : "Ocultar"; });
        var vista = el("div", { clase: "vista-pieza" });
        verPieza(f.id, vista);
        lista.appendChild(el("div", { clase: "tarjeta" }, [
          el("div", { clase: "etq", texto: "Aprobada · Para Instagram" }),
          el("p", { texto: f.texto.split("\n").slice(0, 2).join(" · ") }),
          vista, cuerpo,
          el("div", { clase: "botones", style: "grid-template-columns:1fr 1fr" }, [
            el("button", { clase: "btn", texto: "Copiar texto", click: function () {
              copiar(textoPosteo(f.texto)).then(function () { aviso("Copiado. Pegalo en Instagram."); },
                function () { aviso("No se pudo copiar. Tocá Ver y copialo a mano."); });
            } }),
            ver
          ])
        ]));
      });
    }).catch(function () { $("titulo-listas").hidden = true; limpiar(lista); });
  }

  // ---------- mi estética: los agentes trabajando ----------
  var ESTADO_AGENTE = {
    trabajando: "Trabajando ahora",
    trabajo_hoy: null,              // "Hizo N cosas hoy"
    tranquilo: "Esperando un pedido",
    no_llega: "Todavía no llega"
  };
  function iniciales(nombre) {
    var p = nombre.split(" ").filter(function (x) { return x.length > 2 || x === nombre; });
    return ((p[0] || nombre).charAt(0) + (p.length > 1 ? p[p.length - 1].charAt(0) : "")).toUpperCase();
  }
  function textoEstado(a) {
    if (a.estado === "trabajo_hoy") return a.cosas_hoy === 1 ? "Hizo 1 cosa hoy" : "Hizo " + a.cosas_hoy + " cosas hoy";
    return ESTADO_AGENTE[a.estado] || "";
  }
  function avatar(a, grande) {
    return el("span", { clase: "avatar" + (grande ? " grande" : ""), "aria-hidden": "true", texto: iniciales(a.nombre) },
      [a.estado !== "no_llega" ? el("span", { clase: "punto" }) : null]);
  }
  // ---------- Equipo en vivo (arriba de las salas) ----------
  var vivo = { datos: null, desfase: 0, filtro: null, pausado: false, sim: null, vistos: {} };
  function msDe(iso) {
    var p = String(iso).split(/[-T: ]/);
    return new Date(+p[0], +p[1] - 1, +p[2], +p[3] || 0, +p[4] || 0, +p[5] || 0).getTime();
  }
  function isoDe(ms) {
    var d = new Date(ms), dos = function (n) { return String(n).padStart(2, "0"); };
    return fechaISO(d) + "T" + dos(d.getHours()) + ":" + dos(d.getMinutes()) + ":" + dos(d.getSeconds());
  }
  function ahoraServidor() { return Date.now() - vivo.desfase; }   // la hora del servidor, aunque el celu tenga otra
  function reloj(iso) {
    var s = Math.max(0, Math.floor((ahoraServidor() - msDe(iso)) / 1000));
    if (s >= 3600) return String(iso).slice(11, 16);
    return String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0");
  }
  function relojEl(iso) { return el("span", { clase: "reloj", "data-iso": iso, texto: reloj(iso) }); }
  function agentesDe(d) { var t = []; d.salas.forEach(function (s) { t = t.concat(s.agentes); }); return t; }
  function cargarEstetica() {
    if (vivo.sim) { dibujarEstetica(vivo.sim.datos); return; }
    pedir("GET", "/estetica").then(function (d) {
      vivo.desfase = Date.now() - msDe(d.ahora);
      vivo.datos = d;
      dibujarEstetica(d);
    }).catch(function (e) { limpiar($("vivo-feed")).appendChild(vacio(e.message)); });
  }
  function dibujarEstetica(d) { dibujarVivo(d); dibujarSalas(d); }
  function dibujarVivo(d) {
    var todos = agentesDe(d), porId = {}, r = d.resumen, sim = !!vivo.sim;
    todos.forEach(function (a) { porId[a.id] = a; });
    var c = limpiar($("vivo-contador"));
    if (r.trabajando) c.appendChild(el("span", { clase: "verde", "aria-hidden": "true" }));
    c.appendChild(document.createTextNode((r.trabajando ? r.trabajando + " trabajando ahora" : "Nadie trabajando ahora") +
      (r.esperan_ok ? " · " + r.esperan_ok + " esperan tu OK" : "")));
    $("aviso-sim").hidden = !sim;
    // historias: la cara de cada uno, con su anillo y su estado
    var maximo = 1;
    todos.forEach(function (a) { maximo = Math.max(maximo, a.cosas_hoy); });
    var hist = limpiar($("historias"));
    todos.slice().sort(function (a, b) { return (a.estado === "no_llega") - (b.estado === "no_llega"); }).forEach(function (a) {
      var espera = a.para_aprobar > 0, clase = espera ? "espera" : a.estado;
      var p = a.estado === "trabajando" || espera ? 100 : Math.round(a.cosas_hoy / maximo * 100);
      var insignia = { trabajando: "En vivo", trabajo_hoy: a.cosas_hoy + " hoy", tranquilo: "Libre", no_llega: "Pronto" }[a.estado];
      var b = el("button", { clase: "historia " + clase, type: "button", "aria-pressed": vivo.filtro === a.id ? "true" : "false",
        "aria-label": a.nombre + ": " + (espera ? "espera tu OK" : textoEstado(a)) }, [
        el("span", { clase: "aro", style: "--p:" + p }, [avatar(a),
          a.estado === "trabajando" ? el("span", { clase: "pulso", "aria-hidden": "true" }) : null,
          el("span", { clase: "insignia", texto: espera ? "Tu OK" : insignia })]),
        el("span", { clase: "n", texto: a.nombre })]);
      b.addEventListener("click", function () { vivo.filtro = vivo.filtro === a.id ? null : a.id; dibujarVivo(d); });
      hist.appendChild(b);
    });
    var f = limpiar($("vivo-filtro"));
    f.hidden = !vivo.filtro;
    if (vivo.filtro && porId[vivo.filtro]) {
      f.appendChild(document.createTextNode("Mostrando solo: " + porId[vivo.filtro].nombre));
      f.appendChild(el("button", { type: "button", texto: "Ver todos", click: function () { vivo.filtro = null; dibujarVivo(d); } }));
    }
    var mostrar = function (id) { return !vivo.filtro || vivo.filtro === id; };
    // lo que espera su OK: borde ámbar y botones grandes para el pulgar
    var esp = limpiar($("vivo-espera"));
    todos.forEach(function (a) {
      if (!mostrar(a.id)) return;
      a.esperando.forEach(function (x) {
        var tipo = x.tipo === "instagram" ? "Para Instagram" : x.tipo === "web" ? "Para la web" : "Mensaje para una clienta";
        esp.appendChild(el("article", { clase: "vivo espera" }, [
          el("div", { clase: "fila-av" }, [el("span", { clase: "foto-av" }, [avatar(a)]), el("div", { clase: "cuerpo" }, [
            el("div", { clase: "quien-es" }, [el("span", {}, [el("b", { texto: a.nombre }), document.createTextNode(" · espera tu OK")]), relojEl(x.creado)]),
            el("p", { clase: "que", texto: tipo + ": " + x.resumen })])]),
          el("div", { clase: "botones" }, [
            el("button", { clase: "btn", type: "button", texto: "Aprobar", click: function () {
              if (sim) { aviso("Es una simulación: no se aprobó nada."); return; }
              var copiado = x.posteo ? copiar(x.posteo).then(function () { return true; }, function () { return false; }) : null;
              pedir("POST", "/aprobaciones/" + x.id + "/aprobar", { texto_final: null }).then(function () { return copiado; })
                .then(function (ok) { aviso(ok ? "Aprobado. Copié el texto del posteo: pegalo en Instagram." : "Aprobado."); cargarEstetica(); })
                .catch(function (e) { aviso(e.message); });
            } }),
            el("button", { clase: "btn suave", type: "button", texto: "Corregir", click: function () {
              if (sim) { aviso("Es una simulación: no hay nada para corregir."); return; }
              ir("aprobar");
            } })])]));
      });
    });
    // el feed: lo que va pasando, lo más nuevo arriba
    var feed = limpiar($("vivo-feed")), yaVisto = {}, hay = false, nuevos = {};
    d.feed.forEach(function (x) {
      if (!mostrar(x.agente) && !(x.pasa_a && mostrar(x.pasa_a.id))) return;
      var a = porId[x.agente] || { nombre: x.nombre, puesto: "", estado: "tranquilo" };
      var clave = x.agente + x.fecha + x.texto, primero = !yaVisto[x.agente];
      yaVisto[x.agente] = true;
      var trabajando = primero && a.estado === "trabajando" && x.texto.indexOf("Te dejó") !== 0;
      var enVivo = primero && a.estado === "trabajando";
      nuevos[clave] = true;
      hay = true;
      feed.appendChild(el("article", { clase: "vivo" + (vivo.vistos[clave] ? "" : " entra") }, [
        el("span", { clase: "foto-av" }, [avatar(a), enVivo ? el("span", { clase: "pulso", "aria-hidden": "true" }) : null]),
        el("div", { clase: "cuerpo" }, [
          el("div", { clase: "quien-es" }, [el("span", {}, [el("b", { texto: a.nombre }), document.createTextNode(a.puesto ? " · " + a.puesto : "")]), relojEl(x.fecha)]),
          el("p", { clase: "que", texto: x.texto }),
          x.pasa_a ? el("span", { clase: "traspaso" }, [document.createTextNode(a.nombre), el("span", { clase: "flecha", texto: "➔", "aria-label": "le pasó a" }),
            document.createTextNode(x.pasa_a.nombre)]) : null,
          trabajando ? el("div", { clase: "barrita" + (x.progreso == null ? " sin-fin" : ""), style: x.progreso == null ? "" : "--p:" + x.progreso + "%" }, [el("i")]) : null,
          trabajando ? el("span", { clase: "escribiendo", "aria-label": "trabajando" }, [el("i"), el("i"), el("i")]) : null])]));
    });
    vivo.vistos = nuevos;
    if (!hay) feed.appendChild(el("p", { clase: "vacio-vivo", texto: vivo.filtro ? "Hoy todavía no hizo nada." :
      "Hoy todavía no pasó nada. Cuando le pidas algo a tu equipo en el Chat, lo vas a ver acá en vivo." }));
  }
  function dibujarSalas(d) {
    var salas = $("salas");
    (function () {
      var r = d.resumen;
      limpiar($("resumen-estetica"));
      [r.armados + " de " + r.total + " en el equipo",
       r.trabajando ? r.trabajando + " trabajando ahora" : "Nadie trabajando ahora",
       r.cosas_hoy === 1 ? "1 cosa hecha hoy" : r.cosas_hoy + " cosas hechas hoy"].forEach(function (t) {
        $("resumen-estetica").appendChild(el("span", { texto: t }));
      });
      limpiar(salas);
      d.salas.forEach(function (s) {
        var puestos = el("div", { clase: "puestos" });
        s.agentes.forEach(function (a) {
          var b = el("button", { clase: "puesto " + a.estado, type: "button",
            "aria-label": a.nombre + ": " + textoEstado(a) + (a.para_aprobar ? ", te dejó " + a.para_aprobar + " para aprobar" : "") },
            [avatar(a),
             a.equipo.length ? el("span", { clase: "mini-equipo", "aria-hidden": "true" },
               a.equipo.map(function (m) { return el("span", { texto: m.charAt(0), title: m }); })) : null,
             el("span", { clase: "nom", texto: a.nombre }),
             el("span", { clase: "est", texto: textoEstado(a) }),
             a.para_aprobar ? el("span", { clase: "pidiendo", texto: a.para_aprobar + " para vos" }) : null]);
          b.addEventListener("click", function () { abrirFicha(a); });
          puestos.appendChild(b);
        });
        salas.appendChild(el("section", { clase: "sala", "aria-label": s.nombre }, [
          el("h2", { texto: s.nombre }), el("p", { clase: "frase-sala", texto: s.frase }), puestos]));
      });
    })();
  }
  function abrirFicha(a) {
    var f = limpiar($("ficha"));
    var hoyLista = a.hoy.length ? a.hoy.map(function (h) {
      return el("div", { clase: "hoy-item" }, [el("span", { clase: "h", texto: h.hora }), el("span", { texto: h.texto })]);
    }) : [el("p", { clase: "nota", texto: a.estado === "no_llega" ? "Todavía no lo armamos. Llega pronto." : "Hoy todavía no hizo nada." })];
    if (a.tareas_automaticas_hoy) hoyLista.push(el("p", { clase: "nota", texto: "Hoy hizo su tarea automática." }));
    var cerrar = el("button", { clase: "btn suave", type: "button", texto: "Cerrar" });
    cerrar.addEventListener("click", cerrarFicha);
    f.appendChild(el("div", { clase: "cabeza " + a.estado }, [avatar(a, true), el("div", {}, [
      el("h2", { id: "ficha-nombre", texto: a.nombre }), el("p", { clase: "nota", texto: a.puesto }),
      el("span", { clase: "estado" + (a.estado === "trabajando" ? " ok" : ""), texto: textoEstado(a) })])]));
    f.appendChild(el("h3", { texto: "Qué hace" })); f.appendChild(el("p", { texto: a.hace }));
    f.appendChild(el("h3", { texto: "Lo que nunca hace" })); f.appendChild(el("p", { texto: a.nunca }));
    f.appendChild(el("h3", { texto: "Hoy" }));
    hoyLista.forEach(function (x) { f.appendChild(x); });
    if (a.para_aprobar) f.appendChild(el("button", { clase: "btn", type: "button",
      texto: "Ver lo que te dejó para aprobar (" + a.para_aprobar + ")", click: function () { cerrarFicha(); ir("aprobar"); } }));
    else if (a.estado !== "no_llega") f.appendChild(el("button", { clase: "btn", type: "button",
      texto: "Pedirle algo en el Chat", click: function () { cerrarFicha(); ir("chat"); } }));
    f.appendChild(cerrar);
    $("fondo-ficha").hidden = false;
    cerrar.focus();
  }
  function cerrarFicha() { $("fondo-ficha").hidden = true; }
  $("fondo-ficha").addEventListener("click", function (e) { if (e.target === $("fondo-ficha")) cerrarFicha(); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") cerrarFicha(); });
  function mirandoEstetica() { return $("estetica").classList.contains("activa") && !document.hidden && token(); }
  // Los relojes corren cada segundo; los datos se traen de nuevo cada 15 segundos (si no está en pausa).
  setInterval(function () {
    if (!mirandoEstetica()) return;
    document.querySelectorAll("#estetica .reloj[data-iso]").forEach(function (r) { r.textContent = reloj(r.dataset.iso); });
  }, 1000);
  setInterval(function () {
    if (mirandoEstetica() && !vivo.pausado && !vivo.sim && $("fondo-ficha").hidden) cargarEstetica();
  }, 15000);
  $("vivo-pausa").addEventListener("click", function () {
    vivo.pausado = !vivo.pausado;
    this.textContent = vivo.pausado ? "Reanudar" : "Pausar";
    this.setAttribute("aria-pressed", vivo.pausado ? "true" : "false");
    aviso(vivo.pausado ? "Pausé la vista en vivo. Tu equipo sigue trabajando igual." : "La vista en vivo sigue.");
    if (!vivo.pausado) cargarEstetica();
  });

  // ---------- Simulador: para ver la pantalla en movimiento (no toca nada real) ----------
  var GUION_SIM = [
    ["orquestador", "Recibió tu pedido y se lo pasó a Equipo de contenido", "contenido"],
    ["contenido", "Radar: eligiendo el tema del día…"],
    ["contenido", "Guionista: escribiendo el posteo con tu voz…"],
    ["contenido", "Editora: revisando que no haya precios ni promesas…"],
    ["contenido", "Diseñadora: armando las placas con tu marca…"],
    ["contenido", "Te dejó algo para aprobar", null, "instagram", "Publicación del día (simulada)"],
    ["orquestador", "Recibió tu pedido y se lo pasó a Jefe de web", "jefe_web"],
    ["jefe_web", "Revisando tu web y cómo aparecés en Google…"],
    ["orquestador", "Recibió tu pedido y se lo pasó a Actualización de la web", "actualizacion_web"],
    ["actualizacion_web", "Preparando la promo para la web…"],
    ["actualizacion_web", "Te dejó algo para aprobar", null, "web", "Promo de la semana (simulada)"]
  ];
  function pasoSim() {
    var s = vivo.sim, d = s.datos, todos = agentesDe(d), porId = {};
    todos.forEach(function (a) { porId[a.id] = a; });
    var g = GUION_SIM[s.paso % GUION_SIM.length], a = porId[g[0]];
    s.paso++;
    if (!a) return;
    var ahora = isoDe(ahoraServidor());
    todos.forEach(function (x) { if (x.estado === "trabajando") x.estado = "trabajo_hoy"; });
    a.estado = "trabajando";
    a.cosas_hoy++;
    s.seguidos = s.ultimo === a.id ? s.seguidos + 1 : 1;
    s.ultimo = a.id;
    var item = { agente: a.id, nombre: a.nombre, fecha: ahora, hora: ahora.slice(11, 16), texto: g[1],
      pasa_a: g[2] && porId[g[2]] ? { id: g[2], nombre: porId[g[2]].nombre } : null, progreso: Math.min(100, s.seguidos * 20) };
    if (g[3]) {
      a.esperando.unshift({ id: -s.paso, tipo: g[3], resumen: g[4], creado: ahora, posteo: null });
      a.para_aprobar++;
      item.progreso = 100;
    }
    d.feed.unshift(item);
    d.feed = d.feed.slice(0, 30);
    d.resumen.trabajando = todos.filter(function (x) { return x.estado === "trabajando"; }).length;
    d.resumen.esperan_ok = todos.reduce(function (n, x) { return n + x.para_aprobar; }, 0);
    d.resumen.cosas_hoy++;
    dibujarEstetica(d);
  }
  function pararSim() {
    if (!vivo.sim) return;
    clearInterval(vivo.sim.reloj);
    vivo.sim = null;
    $("vivo-simular").textContent = "Simular flujo en vivo";
    cargarEstetica();
  }
  $("vivo-simular").addEventListener("click", function () {
    if (vivo.sim) { pararSim(); return; }
    if (!vivo.datos) { aviso("Esperá un segundo a que cargue tu equipo."); return; }
    var copia = JSON.parse(JSON.stringify(vivo.datos));
    copia.feed = [];
    agentesDe(copia).forEach(function (a) {
      if (a.estado !== "no_llega") { a.estado = "tranquilo"; a.cosas_hoy = 0; }
      a.esperando = []; a.para_aprobar = 0;
    });
    copia.resumen.cosas_hoy = 0;
    vivo.sim = { datos: copia, paso: 0, seguidos: 0, ultimo: null };
    vivo.sim.reloj = setInterval(function () { if (!vivo.pausado && mirandoEstetica()) pasoSim(); }, 3000);
    this.textContent = "Detener simulación";
    window.scrollTo(0, 0);
    pasoSim();
  });

  // ---------- agenda ----------
  function moverDia(n) { var p = diaAgenda.split("-"), d = new Date(+p[0], +p[1] - 1, +p[2]); d.setDate(d.getDate() + n); diaAgenda = fechaISO(d); }
  document.querySelectorAll("[data-dia]").forEach(function (b) {
    b.addEventListener("click", function () {
      var v = b.dataset.dia;
      if (v === "hoy") diaAgenda = hoy(); else if (v === "manana") diaAgenda = manana(); else moverDia(+v);
      cargarAgenda();
    });
  });
  function accionTurno(t, estado, nuevo) {
    var cuerpo = { estado: estado }; if (nuevo) cuerpo.nuevo_inicio = nuevo;
    return pedir("POST", "/turnos/" + t.id + "/estado", cuerpo).then(function () { aviso("Listo."); cargarAgenda(); })
      .catch(function (e) { aviso(e.message); });
  }
  function cargarAgenda() {
    $("agenda-dia").textContent = lindo(diaAgenda);
    var lista = $("lista-turnos");
    pedir("GET", "/turnos?dia=" + diaAgenda).then(function (turnos) {
      limpiar(lista);
      if (!turnos.length) { lista.appendChild(vacio("Ese día no tenés turnos.")); return; }
      turnos.forEach(function (t) {
        var e = ESTADOS[t.estado] || [t.estado, ""];
        var acciones = el("div", { clase: "botones" }, [
          el("button", { clase: "btn", texto: "Confirmar", click: function () { accionTurno(t, "confirmado"); } }),
          el("button", { clase: "btn suave", texto: "Mover", click: function () {
            var n = prompt("Nueva fecha y hora (AAAA-MM-DD HH:MM)", t.inicio.replace("T", " "));
            if (n && /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/.test(n.trim())) accionTurno(t, "movido", n.trim().replace(" ", "T"));
            else if (n) aviso("Escribila así: 2026-12-05 11:00");
          } }),
          el("button", { clase: "btn peligro", texto: "Cancelar", click: function () { if (confirm("¿Cancelar este turno?")) accionTurno(t, "cancelado"); } }),
          el("button", { clase: "btn suave", texto: "No vino", click: function () { if (confirm("¿Marcar que no vino?")) accionTurno(t, "ausente"); } }),
          t.sena === "recibida" ? null : el("button", { clase: "btn suave", texto: "Llegó la seña", click: function () {
            pedir("POST", "/turnos/" + t.id + "/sena").then(function () { aviso("Seña marcada."); cargarAgenda(); }).catch(function (x) { aviso(x.message); });
          } })
        ]);
        acciones.hidden = true;
        lista.appendChild(el("div", { clase: "tarjeta tocable", click: function (ev) { if (ev.target.tagName !== "BUTTON") acciones.hidden = !acciones.hidden; } }, [
          el("div", { clase: "renglon" }, [
            el("div", {}, [el("div", { clase: "dato", texto: t.inicio.slice(11, 16), style: "font-size:28px" }), el("div", { texto: t.clienta_nombre || "Sin nombre" })]),
            el("div", { clase: "der" }, [el("span", { clase: "estado " + e[1], texto: e[0] }), el("div", { texto: t.sena === "recibida" ? "Seña recibida" : "Seña pendiente" }),
              el("div", { texto: t.confirmo_clienta ? "Ella confirmó" : "Sin confirmar" })])
          ]), acciones
        ]));
      });
    }).catch(function (e) { limpiar(lista).appendChild(vacio(e.message)); });
  }

  // ---------- clientas ----------
  function cargarClientas() {
    var lista = $("lista-clientas");
    pedir("GET", "/clientas?buscar=" + encodeURIComponent($("buscar").value.trim())).then(function (filas) {
      limpiar(lista);
      if (!filas.length) {
        lista.appendChild(vacio($("buscar").value.trim() ? "No encontré a nadie con eso." : "Todavía no cargaste clientas.",
          "Pronto vas a poder importar los contactos de tu celu de una sola vez."));
        return;
      }
      var caja = el("div", { clase: "tarjeta" });
      filas.forEach(function (c) {
        caja.appendChild(el("div", { clase: "renglon" }, [el("div", { texto: c.nombre || "Sin nombre" }),
          el("div", { clase: "der", texto: c.telefono })]));
      });
      lista.appendChild(caja);
    }).catch(function (e) { limpiar(lista).appendChild(vacio(e.message)); });
  }
  $("form-buscar").addEventListener("submit", function (e) { e.preventDefault(); cargarClientas(); });
  $("abrir-nueva").addEventListener("click", function () { $("form-clienta").hidden = false; $("c-nombre").focus(); });
  $("form-clienta").addEventListener("submit", function (e) {
    e.preventDefault(); $("error-clienta").hidden = true;
    pedir("POST", "/clientas", { nombre: $("c-nombre").value.trim(), telefono: $("c-telefono").value.trim(), origen: "panel" })
      .then(function () { aviso("Clienta guardada."); $("form-clienta").reset(); $("form-clienta").hidden = true; cargarClientas(); })
      .catch(function (x) { $("error-clienta").textContent = x.message; $("error-clienta").hidden = false; });
  });

  // ---------- más ----------
  function cargarMas() {
    pedir("GET", "/negocio").then(function (n) {
      var s = limpiar($("lista-servicios"));
      if (!n.servicios.length) s.appendChild(el("p", { clase: "nota", texto: "Todavía no hay servicios cargados." }));
      n.servicios.forEach(function (x) {
        var packs = n.packs.filter(function (p) { return p.servicio_id === x.id; })
          .map(function (p) { return p.sesiones + " sesiones -" + p.descuento_pct + "%"; }).join(" · ");
        s.appendChild(el("div", { clase: "renglon" }, [
          el("div", {}, [el("div", { texto: x.nombre }), el("div", { clase: "nota", texto: (x.duracion_min ? x.duracion_min + " min" : "") + (packs ? " · Packs: " + packs : "") })]),
          el("div", { clase: "der", texto: plata(x.precio) })]));
      });
      var pa = limpiar($("lista-pautas"));
      Object.keys(PAUTAS).forEach(function (tema) {
        if (!(tema in n.pautas) && tema === "otra") return;
        var caja = el("textarea", { "aria-label": PAUTAS[tema], maxlength: "1000" }); caja.value = n.pautas[tema] || "";
        pa.appendChild(el("div", { clase: "tarjeta" }, [el("div", { clase: "etq", texto: PAUTAS[tema] }), caja,
          el("button", { clase: "btn suave", texto: "Guardar", click: function () {
            pedir("PUT", "/pautas/" + tema, { texto: caja.value }).then(function () { aviso("Pauta guardada."); }).catch(function (x) { aviso(x.message); });
          } })]));
      });
      var h = limpiar($("lista-horario"));
      if (!n.horario.length) h.appendChild(el("p", { clase: "nota", texto: "Todavía no hay horario cargado." }));
      n.horario.forEach(function (x) {
        h.appendChild(el("div", { clase: "renglon" }, [el("div", { texto: DIAS[x.dia_semana] }), el("div", { clase: "der", texto: x.desde + " a " + x.hasta })]));
      });
    }).catch(function (e) { aviso(e.message); });

    pedir("GET", "/cierres").then(function (filas) {
      var c = limpiar($("lista-cierres"));
      if (!filas.length) c.appendChild(el("p", { clase: "nota", texto: "No cerraste ningún horario." }));
      filas.forEach(function (x) {
        c.appendChild(el("div", { clase: "renglon" }, [
          el("div", {}, [el("div", { texto: lindo(x.fecha) }), el("div", { clase: "nota", texto: x.desde ? x.desde + " a " + x.hasta : "Todo el día" })]),
          el("button", { clase: "chip", texto: "Volver a abrir", click: function () {
            pedir("POST", "/cierres/" + x.id + "/abrir").then(function () { aviso("Listo, volvió a la web."); cargarMas(); }).catch(function (e) { aviso(e.message); });
          } })]));
      });
    }).catch(function () {});

    pedir("GET", "/novedades").then(function (filas) {
      var c = limpiar($("lista-novedades"));
      var activas = filas.filter(function (x) { return x.activo; });
      if (!activas.length) c.appendChild(el("p", { clase: "nota", texto: "La web no tiene novedades ahora." }));
      activas.forEach(function (x) {
        c.appendChild(el("div", { clase: "renglon" }, [el("div", { texto: (x.clase === "promo" ? "Promo" + (x.vence ? " (hasta " + x.vence.slice(8, 10) + "/" + x.vence.slice(5, 7) + ")" : "") + ": " : "") + x.texto }),
          el("button", { clase: "chip", texto: "Sacar de la web", click: function () {
            if (!confirm("¿Sacar esta novedad de la web?")) return;
            pedir("POST", "/novedades/" + x.id + "/sacar").then(function () { aviso("Listo, ya no está en la web."); cargarMas(); }).catch(function (e) { aviso(e.message); });
          } })]));
      });
    }).catch(function () {});

    pedir("GET", "/crons").then(function (d) {
      var c = limpiar($("lista-crons"));
      d.crons.forEach(function (x) {
        c.appendChild(el("div", { clase: "renglon" }, [
          el("div", {}, [el("div", { texto: x.tarea }), el("div", { clase: "nota", texto: x.hora + " · " + (x.activo ? "Prendida" : "Apagada") })]),
          el("button", { clase: "chip", texto: "Probar", click: function () {
            pedir("POST", "/crons/" + x.id + "/probar").then(function (r) {
              aviso(r.estado === "ok" ? "Corrió bien." : r.estado === "salteado" ? "Todavía no: " + r.resumen + "." : "Falló. Avisale a Guada.");
            }).catch(function (e) { aviso(e.message); });
          } })]));
      });
    }).catch(function () {});

    cargarGiftCards();

    pedir("GET", "/credenciales").then(function (filas) {
      var c = limpiar($("lista-claves"));
      filas.forEach(function (x) {
        c.appendChild(el("div", { clase: "renglon" }, [el("div", {}, [el("div", { texto: NOMBRES_CLAVES[x.nombre] || x.nombre }),
          NOMBRES_CLAVES[x.nombre] ? el("div", { clase: "nota", texto: x.nombre }) : null]),
          el("button", { clase: "chip", texto: x.cargada ? "Cargada · cambiar" : "Falta · cargar", click: function () {
            var v = prompt("Pegá el valor de " + x.nombre + " (no se va a mostrar después):");
            if (v) pedir("PUT", "/credenciales/" + x.nombre, { valor: v }).then(function () { aviso("Clave guardada."); cargarMas(); }).catch(function (e) { aviso(e.message); });
          } })]));
      });
    }).catch(function () {});

    pedir("GET", "/actividad?limite=30").then(function (filas) {
      var c = limpiar($("lista-actividad"));
      if (!filas.length) c.appendChild(el("p", { clase: "nota", texto: "Todavía no hay actividad." }));
      filas.forEach(function (x) {
        c.appendChild(el("div", { clase: "renglon" }, [el("div", {}, [el("div", { texto: x.actor + ": " + x.accion }), el("div", { clase: "nota", texto: x.referencia })]),
          el("div", { clase: "der", texto: x.fecha.slice(5, 16).replace("T", " ") })]));
      });
    }).catch(function () {});
  }

  // ---------- gift cards (DEC-12): valores, modo prueba/real y las vendidas ----------
  var NOMBRES_CLAVES = {
    MP_ACCESS_TOKEN_PRUEBA: "Mercado Pago · Access Token de PRUEBA",
    MP_ACCESS_TOKEN: "Mercado Pago · Access Token REAL",
    MP_WEBHOOK_SECRET: "Mercado Pago · clave secreta de los avisos (opcional)",
    VOZ_API_KEY: "Voz · llave de ElevenLabs (micrófono del chat)"
  };
  var ESTADOS_GIFT = { pendiente: ["Sin pagar", "pend"], pagada: ["Pagada", "ok"], canjeada: ["Canjeada", ""], vencida: ["Vencida", "mal"] };
  var filtroGift = "pagada";

  function cargarGiftCards() {
    pedir("GET", "/giftcards").then(function (d) {
      pintarEstadoGift(d.estado);
      pintarAjustesGift(d.estado, d.servicios);
      pintarListaGift(d.tarjetas);
    }).catch(function (e) { aviso(e.message); });
  }

  function pintarEstadoGift(e) {
    var c = limpiar($("gift-estado"));
    c.appendChild(el("div", { clase: "renglon" }, [el("div", { texto: "En la web" }),
      el("span", { clase: "estado " + (e.lista ? "ok" : "pend"), texto: e.lista ? "Se puede comprar" : "Dice \"Escribinos\"" })]));
    c.appendChild(el("div", { clase: "renglon" }, [el("div", { texto: "Modo" }),
      el("span", { clase: "estado " + (e.modo === "real" ? "ok" : "pend"), texto: e.modo === "real" ? "Real: cobra de verdad" : "Prueba: no cobra" })]));
    if (e.falta.length) c.appendChild(el("p", { clase: "nota", texto: "Para vender online falta: " + e.falta.join(", ") + "." }));
    if (!e.base_fija) c.appendChild(el("p", { clase: "nota", texto: "Ojo: en el link de prueba la base se borra con cada reinicio. Para cobrar de verdad hace falta la base fija (VPS o Supabase)." }));
  }

  function pintarAjustesGift(e, servicios) {
    var c = limpiar($("gift-ajustes")), opciones = e.opciones.map(function (o) { return { tipo: o.tipo, nombre: o.nombre, monto: o.monto }; });
    var lista = el("div");
    function dibujar() {
      limpiar(lista);
      if (!opciones.length) lista.appendChild(el("p", { clase: "nota", texto: "Todavía no cargaste valores." }));
      opciones.forEach(function (o, i) {
        lista.appendChild(el("div", { clase: "renglon" }, [
          el("div", {}, [el("div", { texto: o.tipo === "monto" ? "Monto" : "Servicio: " + o.nombre }), el("div", { clase: "nota", texto: plata(o.monto) })]),
          el("button", { clase: "chip", texto: "Sacar", click: function () { opciones.splice(i, 1); dibujar(); } })]));
      });
    }
    dibujar();
    c.appendChild(el("div", { clase: "etq", texto: "Valores que se pueden regalar" }));
    c.appendChild(lista);

    var tipo = el("select", { "aria-label": "Qué se regala" }, [el("option", { value: "monto", texto: "Un monto en pesos" })].concat(
      servicios.map(function (s) { return el("option", { value: "s:" + s.nombre, texto: "Servicio: " + s.nombre }); })));
    var monto = el("input", { type: "number", inputmode: "numeric", min: "1000", step: "500", placeholder: "Monto en pesos", "aria-label": "Monto en pesos" });
    tipo.addEventListener("change", function () {
      var s = servicios.filter(function (x) { return "s:" + x.nombre === tipo.value; })[0];
      if (s && s.precio) monto.value = s.precio;
    });
    c.appendChild(el("div", { clase: "gift-sumar" }, [tipo, monto, el("button", { clase: "btn suave", texto: "Sumar este valor", click: function () {
      var m = parseInt(monto.value, 10);
      if (!(m >= 1000 && m <= 5000000)) { aviso("Poné un monto entre $1.000 y $5.000.000."); return; }
      if (opciones.length >= 12) { aviso("Hasta 12 valores."); return; }
      opciones.push(tipo.value === "monto" ? { tipo: "monto", nombre: "", monto: m } : { tipo: "servicio", nombre: tipo.value.slice(2), monto: m });
      monto.value = ""; dibujar();
    } })]));

    var vig = el("input", { type: "number", inputmode: "numeric", min: "1", max: "24", placeholder: "Meses", "aria-label": "Vigencia en meses" });
    if (e.vigencia_meses) vig.value = e.vigencia_meses;
    c.appendChild(el("label", { clase: "etq gift-etq", texto: "Vigencia (meses desde que se paga)" }));
    c.appendChild(vig);

    var modo = el("input", { type: "checkbox", role: "switch", "aria-label": "Cobrar de verdad" });
    modo.checked = e.modo === "real";
    c.appendChild(el("label", { clase: "interruptor" }, [modo, el("span", { texto: "Cobrar de verdad (apagado = modo prueba)" })]));

    c.appendChild(el("button", { clase: "btn", texto: "Guardar gift card", click: function () {
      var v = vig.value ? parseInt(vig.value, 10) : null;
      if (v !== null && !(v >= 1 && v <= 24)) { aviso("La vigencia va de 1 a 24 meses."); return; }
      if (modo.checked && e.modo !== "real" && !confirm("Con el modo real, las clientas pagan de verdad y la plata va a tu Mercado Pago. ¿Seguimos?")) return;
      pedir("PUT", "/giftcards/ajustes", { opciones: opciones, vigencia_meses: v, modo: modo.checked ? "real" : "prueba" })
        .then(function () { aviso("Gift card guardada."); cargarGiftCards(); })
        .catch(function (x) { aviso(x.message); });
    } }));
  }

  function dma(iso) { var p = (iso || "").slice(0, 10).split("-"); return p.length === 3 ? p[2] + "/" + p[1] + "/" + p[0] : ""; }

  function pintarListaGift(tarjetas) {
    var f = limpiar($("gift-filtros"));
    [["pagada", "Para usar"], ["canjeada", "Canjeadas"], ["pendiente", "Sin pagar"], ["vencida", "Vencidas"], ["todas", "Todas"]].forEach(function (x) {
      var n = x[0] === "todas" ? tarjetas.length : tarjetas.filter(function (t) { return t.estado === x[0]; }).length;
      f.appendChild(el("button", { clase: "chip" + (filtroGift === x[0] ? " activo" : ""), texto: x[1] + " (" + n + ")", click: function () {
        filtroGift = x[0]; pintarListaGift(tarjetas);
      } }));
    });
    var c = limpiar($("lista-gift"));
    var filas = tarjetas.filter(function (t) { return filtroGift === "todas" || t.estado === filtroGift; });
    if (!filas.length) { c.appendChild(vacio("No hay gift cards acá.", "Cuando alguien compre una desde la web, aparece en \"Para usar\".")); return; }
    filas.forEach(function (t) {
      var e = ESTADOS_GIFT[t.estado] || [t.estado, ""];
      var datos = [
        el("div", { clase: "renglon" }, [el("div", { clase: "gift-cod", texto: t.codigo }), el("span", { clase: "estado " + e[1], texto: e[0] })]),
        el("div", { texto: "Para " + t.para_nombre + " · de " + t.de_nombre }),
        el("div", { clase: "nota", texto: t.opcion + (/^Gift card de/.test(t.opcion) ? "" : " · " + plata(t.monto)) + (t.modo === "prueba" ? " · PRUEBA" : "") }),
        el("div", { clase: "nota", texto: "Contacto: " + t.contacto }),
        t.mensaje ? el("div", { clase: "nota", texto: "Mensaje: " + t.mensaje }) : null,
        el("div", { clase: "nota", texto: t.estado === "pendiente" ? "Pedida el " + dma(t.creada) + (t.mp_estado ? " · último intento: " + t.mp_estado : "") :
          t.estado === "canjeada" ? "Canjeada el " + dma(t.canjeada) : "Pagada el " + dma(t.pagada) + " · vence el " + dma(t.vence) })
      ];
      if (t.estado === "pagada") datos.push(el("button", { clase: "btn", texto: "Marcar como canjeada", click: function () {
        if (!confirm("¿Marcar la gift card " + t.codigo + " como canjeada? No se puede deshacer.")) return;
        pedir("POST", "/giftcards/" + t.id + "/canjear").then(function () { aviso("Listo, quedó canjeada."); cargarGiftCards(); })
          .catch(function (x) { aviso(x.message); });
      } }));
      c.appendChild(el("div", { clase: "tarjeta" }, datos));
    });
  }

  // ---------- arranque ----------
  aplicarModo(localStorage.getItem("oscuro") === "1");
  if (token()) { mostrar(true); ir("inicio"); } else { mostrar(false); }
})();
