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
  var CARGAR = { inicio: cargarInicio, aprobar: cargarAprobar, agenda: cargarAgenda, clientas: cargarClientas, mas: cargarMas };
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

  // ---------- aprobar ----------
  function cargarAprobar() {
    var lista = $("lista-aprobar");
    pedir("GET", "/aprobaciones").then(function (filas) {
      limpiar(lista);
      if (!filas.length) { lista.appendChild(vacio("No hay mensajes esperando tu OK.", "Cuando un agente prepare una respuesta, aparece acá.")); return; }
      filas.forEach(function (a) {
        var texto = el("textarea", { "aria-label": "Texto del mensaje", maxlength: "4000" }); texto.value = a.borrador; texto.hidden = true;
        var cuerpo = el("p", { texto: a.borrador, style: "white-space:pre-line" });
        var corregir = el("button", { clase: "btn suave", texto: "Corregir" });
        corregir.addEventListener("click", function () { texto.hidden = false; cuerpo.hidden = true; corregir.hidden = true; texto.focus(); });
        lista.appendChild(el("div", { clase: "tarjeta" }, [
          el("div", { clase: "etq", texto: (a.tipo === "web" ? "Para la web · " : a.clienta ? "Para " + a.clienta.nombre + " · " : "") + a.nombre_agente }),
          cuerpo, texto,
          el("div", { clase: "botones" }, [
            el("button", { clase: "btn", texto: "Aprobar", click: function () {
              pedir("POST", "/aprobaciones/" + a.id + "/aprobar", { texto_final: texto.hidden ? null : texto.value })
                .then(function () { aviso("Aprobado."); cargarAprobar(); }).catch(function (e) { aviso(e.message); });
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
  }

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

    pedir("GET", "/credenciales").then(function (filas) {
      var c = limpiar($("lista-claves"));
      filas.forEach(function (x) {
        c.appendChild(el("div", { clase: "renglon" }, [el("div", { texto: x.nombre }),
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

  // ---------- arranque ----------
  aplicarModo(localStorage.getItem("oscuro") === "1");
  if (token()) { mostrar(true); ir("inicio"); } else { mostrar(false); }
})();
