// Web de Antonela: movimiento + datos en vivo (precios, packs, horario, días cerrados, novedades y contacto salen de la base).
// Todo el texto que viene de la base se pone con textContent.
(function () {
  "use strict";
  var quieto = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function $(id) { return document.getElementById(id); }
  function el(tag, props, hijos) {
    var e = document.createElement(tag);
    Object.keys(props || {}).forEach(function (k) {
      if (k === "texto") e.textContent = props[k];
      else if (k === "clase") e.className = props[k];
      else e.setAttribute(k, props[k]);
    });
    (hijos || []).forEach(function (h) { if (h) e.appendChild(h); });
    return e;
  }

  // ---------- contenido fijo (sale del folleto del local) ----------
  var ZONAS = {
    rostro: ["Papada", "Contorno submentoniano"],
    cuerpo: ["Brazos", "Abdomen y flancos", "Caderas", "Espalda", "Muslos", "Zona superior de rodillas"]
  };
  // Centro de cada equipo en la lámina "Nuestros equipos" (1024 x 1536).
  var EQUIPOS = [
    ["Radiofrecuencia", 209, 549], ["Lipoláser", 514, 549], ["Criolipólisis", 816, 549],
    ["Electrodos", 209, 889], ["Ondas rusas", 514, 889], ["Vela", 816, 889],
    ["Ultrasonido", 354, 1212], ["Presoterapia", 670, 1212]
  ];
  var PAUTAS = { sena: ["Seña", "◇"], cancelacion: ["Cancelaciones", "○"], cambios: ["Cambios de turno", "↻"], llegadas_tarde: ["Llegadas tarde", "◷"], otra: ["Importante", "✦"] };
  var DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"];

  // ---------- portada: título palabra por palabra y destellos ----------
  var titulo = $("titulo-portada");
  var palabras = titulo.textContent.trim().split(/\s+/);
  titulo.textContent = "";
  palabras.forEach(function (p, i) {
    var envoltura = el("span", { clase: "palabra" }, [el("span", { texto: p, style: "--d:" + (0.25 + i * 0.12) + "s" })]);
    titulo.appendChild(envoltura);
    if (i < palabras.length - 1) titulo.appendChild(document.createTextNode(" "));
  });
  if (!quieto) {
    var caja = $("destellos");
    for (var i = 0; i < 16; i++) {
      caja.appendChild(el("span", { texto: i % 3 ? "✦" : "❀", style:
        "left:" + (Math.random() * 100) + "%;top:" + (10 + Math.random() * 80) + "%;font-size:" + (8 + Math.random() * 16) +
        "px;--d:" + (4 + Math.random() * 5) + "s;--r:" + (Math.random() * 6) + "s" }));
    }
  }

  // ---------- cinta de equipos ----------
  ["cinta-1", "cinta-2"].forEach(function (id, n) {
    var pista = $(id);
    var nombres = n ? ["Evaluación objetiva", "Seguimiento profesional", "Rostro y cuerpo", "Trelew"] : EQUIPOS.map(function (e) { return e[0]; });
    nombres.concat(nombres).concat(nombres).concat(nombres).forEach(function (t) { pista.appendChild(el("span", { texto: t })); });
  });

  // ---------- tratamientos (escritos en la página; acá solo el "Ver más") ----------
  document.querySelectorAll(".tratamiento").forEach(function (tarjeta) {
    var boton = tarjeta.querySelector("button");
    if (!boton) return;
    var texto = boton.textContent;
    boton.addEventListener("click", function () {
      var abierta = tarjeta.classList.toggle("abierta");
      boton.textContent = abierta ? "Ver menos" : texto;
      boton.setAttribute("aria-expanded", abierta ? "true" : "false");
    });
  });

  // ---------- zonas ----------
  var selector = document.querySelector(".selector");
  function mostrarZonas(zona) {
    selector.setAttribute("data-zona", zona);
    selector.querySelectorAll("button").forEach(function (b) { b.setAttribute("aria-selected", b.dataset.zona === zona ? "true" : "false"); });
    var lista = $("lista-zonas");
    while (lista.firstChild) lista.removeChild(lista.firstChild);
    ZONAS[zona].forEach(function (z, i) { lista.appendChild(el("li", { texto: z, style: "--d:" + (i * 0.07) + "s" })); });
  }
  selector.querySelectorAll("button").forEach(function (b) { b.addEventListener("click", function () { mostrarZonas(b.dataset.zona); }); });
  mostrarZonas("rostro");

  // ---------- equipos (recorte de la lámina) ----------
  var grilla = $("grilla-equipos");
  EQUIPOS.forEach(function (e, i) {
    grilla.appendChild(el("figure", { clase: "equipo revelar", style: "margin:0;--retraso:" + (i % 4 * 0.08) + "s" }, [
      el("div", { clase: "equipo-foto", role: "img", "aria-label": "Equipo de " + e[0], "data-x": e[1], "data-y": e[2] }),
      el("p", { texto: e[0] })
    ]));
  });
  // equipos con foto real de Antonela (no están en la lámina)
  [["Maderoterapia", "/web/fotos/herramientas-de-madera.jpg", "50% 45%"],
   ["Depilación láser", "/web/fotos/maquina-laser.jpg", "62% 40%"]].forEach(function (e, i) {
    grilla.appendChild(el("figure", { clase: "equipo revelar", style: "margin:0;--retraso:" + ((EQUIPOS.length + i) % 4 * 0.08) + "s" }, [
      el("div", { clase: "equipo-foto real", role: "img", "aria-label": "Equipo de " + e[0],
        style: "background-image:url('" + e[1] + "');background-size:cover;background-position:" + e[2] }),
      el("p", { texto: e[0] })
    ]));
  });
  function recortar() {
    document.querySelectorAll(".equipo-foto:not(.real)").forEach(function (f) {
      var lado = f.offsetWidth || 140, escala = lado / 236;
      f.style.backgroundSize = (1024 * escala) + "px auto";
      f.style.backgroundPosition = -(f.dataset.x * escala - lado / 2) + "px " + -(f.dataset.y * escala - lado / 2) + "px";
    });
  }
  recortar();
  window.addEventListener("resize", recortar);

  // ---------- gift card ----------
  var gift = $("gift");
  gift.addEventListener("click", function () { gift.classList.toggle("girada"); });

  // ---------- datos en vivo ----------
  function plata(n) { return "$" + Number(n).toLocaleString("es-AR"); }
  function limpiar(n) { while (n.firstChild) n.removeChild(n.firstChild); return n; }

  // ---------- comprar una gift card (se paga en Mercado Pago; acá nunca se cargan datos de tarjeta) ----------
  var regalo = { opciones: [], direccion: "" };
  var vRegalo = $("v-regalo"), formRegalo = $("form-regalo"), errorRegalo = $("regalo-error");

  fetch("/api/v1/publico/regalo").then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (d) {
    if (!d.venta || !d.opciones.length) return;          // sin claves o sin valores: queda "Escribinos para comprarla"
    regalo.opciones = d.opciones;
    var caja = limpiar($("opciones-regalo"));
    d.opciones.forEach(function (o, i) {
      var input = el("input", { type: "radio", name: "opcion", value: String(o.id) });
      if (i === 0) input.checked = true;
      caja.appendChild(el("label", { clase: "opcion-regalo" }, [input,
        el("span", { clase: "opcion-nombre", texto: o.nombre }), el("span", { clase: "opcion-monto", texto: plata(o.monto) })]));
    });
    $("regalo-condiciones").textContent = "Vale por " + d.vigencia_meses + (d.vigencia_meses === 1 ? " mes" : " meses") +
      " desde el pago. Se usa en el local, con turno. Pagás en la página de Mercado Pago." +
      (d.modo === "prueba" ? " MODO PRUEBA: no se cobra de verdad." : "");
    $("regalar").hidden = false;
    $("regalo-escribinos").hidden = true;
  }).catch(function () { /* queda "Escribinos para comprarla" */ });

  $("regalar").addEventListener("click", function () {
    errorRegalo.textContent = "";
    if (vRegalo.showModal) vRegalo.showModal(); else vRegalo.setAttribute("open", "");
  });

  function validarRegalo(f) {
    if (!f.de.value.trim()) return [f.de, "Poné tu nombre."];
    if (!f.para.value.trim()) return [f.para, "Poné para quién es."];
    if (!formRegalo.querySelector("input[name=opcion]:checked")) return [null, "Elegí qué querés regalar."];
    var c = f.contacto.value.trim(), digitos = c.replace(/\D/g, "");
    var esMail = /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(c);
    var esTel = /^[\d\s()+\-]{8,25}$/.test(c) && digitos.length >= 8 && digitos.length <= 15;
    if (!esMail && !esTel) return [f.contacto, "Poné un mail o un WhatsApp válido."];
    return null;
  }

  formRegalo.addEventListener("submit", function (ev) {
    ev.preventDefault();
    var f = formRegalo.elements, mal = validarRegalo(f), boton = $("regalo-pagar");
    formRegalo.querySelectorAll("[aria-invalid]").forEach(function (n) { n.removeAttribute("aria-invalid"); });
    if (mal) {
      errorRegalo.textContent = mal[1];
      if (mal[0]) { mal[0].setAttribute("aria-invalid", "true"); mal[0].focus(); }
      return;
    }
    errorRegalo.textContent = "";
    boton.disabled = true; boton.textContent = "Te llevamos a Mercado Pago…";
    fetch("/api/v1/publico/regalo", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ de: f.de.value.trim(), para: f.para.value.trim(), mensaje: f.mensaje.value.trim(),
        contacto: f.contacto.value.trim(), opcion_id: +formRegalo.querySelector("input[name=opcion]:checked").value })
    }).then(function (r) {
      return r.json().then(function (d) { if (!r.ok) throw new Error(d.message || "No se pudo."); return d; });
    }).then(function (d) {
      if (/^https:\/\//.test(d.url_pago)) window.location.href = d.url_pago;
      else throw new Error("No se pudo abrir Mercado Pago.");
    }).catch(function (e) {
      errorRegalo.textContent = e && e.message && e.message.length < 200 ? e.message : "No se pudo. Probá de nuevo en un rato.";
      boton.disabled = false; boton.textContent = "Pagar con Mercado Pago";
    });
  });

  // Al volver de Mercado Pago: "?regalo=<link secreto>&payment_id=..."
  function fechaLinda(iso) { var p = (iso || "").split("-"); return p.length === 3 ? p[2] + "/" + p[1] + "/" + p[0] : ""; }

  function dibujarTarjeta(g) {
    // Imagen para descargar (1200 x 760), con los colores y las letras de la marca.
    var cv = document.createElement("canvas"), W = 1200, H = 760, x = cv.getContext("2d"), cx = (W - 120) / 2 + 20;
    cv.width = W; cv.height = H;
    var fondo = x.createLinearGradient(0, 0, W, H);
    fondo.addColorStop(0, "#FFF7F9"); fondo.addColorStop(0.55, "#FBE4EA"); fondo.addColorStop(1, "#F4C6D3");
    x.fillStyle = fondo; x.fillRect(0, 0, W, H);
    x.fillStyle = "rgba(240,181,198,.9)"; x.fillRect(W - 120, 0, 44, H);           // cinta del moño
    x.strokeStyle = "rgba(201,92,128,.45)"; x.lineWidth = 3; x.strokeRect(28, 28, W - 56, H - 56);
    x.textAlign = "center";
    x.fillStyle = "#C95C80"; x.font = "600 40px 'Cormorant Garamond', Georgia, serif"; x.fillText("Bienestar y Belleza", cx, 110);
    x.fillStyle = "#9A4E62"; x.font = "600 104px 'Cormorant Garamond', Georgia, serif"; x.fillText("GIFT CARD", cx, 220);
    x.fillStyle = "#6E2A3A"; x.font = "64px 'Great Vibes', cursive"; x.fillText("para " + g.para, cx, 320);
    x.font = "500 30px Montserrat, sans-serif"; x.fillText(g.regalo, cx, 385);
    if (g.mensaje) {
      x.font = "italic 500 30px 'Cormorant Garamond', Georgia, serif"; x.fillStyle = "#5F5F5F";
      x.fillText("“" + g.mensaje.slice(0, 70) + (g.mensaje.length > 70 ? "…" : "") + "”", cx, 440);
    }
    x.fillStyle = "#6E2A3A"; x.font = "500 26px Montserrat, sans-serif"; x.fillText("de " + g.de, cx, 490);
    x.fillStyle = "#fff"; x.fillRect(cx - 270, 520, 540, 92);
    x.strokeStyle = "#C95C80"; x.lineWidth = 2; x.strokeRect(cx - 270, 520, 540, 92);
    x.fillStyle = "#6E2A3A"; x.font = "600 50px Montserrat, monospace"; x.fillText(g.codigo, cx, 584);
    x.fillStyle = "#5F5F5F"; x.font = "400 22px Montserrat, sans-serif";
    x.fillText("Válida hasta el " + fechaLinda(g.vence) + " · Se usa con turno" + (regalo.direccion ? " · " + regalo.direccion : ""), cx, 668);
    return cv;
  }

  function mostrarRegalo(g) {
    var caja = limpiar($("regalo-listo"));
    caja.hidden = false;
    if (g.codigo) {
      var tarjeta = el("div", { clase: "gift-hecha" }, [
        el("span", { clase: "gift-marca", texto: "Bienestar y Belleza" }),
        el("span", { clase: "gift-titulo", texto: "GIFT CARD" }),
        el("span", { clase: "gift-para", texto: "para " + g.para }),
        el("span", { clase: "gift-regalo", texto: g.regalo }),
        g.mensaje ? el("span", { clase: "gift-mensaje", texto: "“" + g.mensaje + "”" }) : null,
        el("span", { clase: "gift-de", texto: "de " + g.de }),
        el("span", { clase: "gift-codigo", texto: g.codigo }),
        el("span", { clase: "gift-vence", texto: g.estado === "pagada" ? "Válida hasta el " + fechaLinda(g.vence) :
          g.estado === "canjeada" ? "Ya fue usada. ¡Gracias!" : "Venció el " + fechaLinda(g.vence) })
      ]);
      var bajar = el("button", { type: "button", clase: "boton", texto: "Descargar la gift card" });
      bajar.addEventListener("click", function () {
        var listo = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
        listo.then(function () {
          dibujarTarjeta(g).toBlob(function (b) {
            var a = el("a", { href: URL.createObjectURL(b), download: "gift-card-" + g.codigo + ".png" });
            document.body.appendChild(a); a.click(); a.remove();
            setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
          }, "image/png");
        });
      });
      caja.appendChild(el("h3", { texto: g.estado === "pagada" ? "¡Listo! Tu gift card está pagada" : "Tu gift card" }));
      caja.appendChild(tarjeta);
      caja.appendChild(el("p", { clase: "nota", texto: "Guardala o mandásela a " + g.para + ". Para usarla, se pide turno y se muestra el código." +
        (g.modo === "prueba" ? " (Modo prueba: no se cobró de verdad.)" : "") }));
      caja.appendChild(bajar);
    } else {
      var rechazado = g.ultimo_intento === "rejected" || g.ultimo_intento === "cancelled";
      caja.appendChild(el("h3", { texto: rechazado ? "El pago no se aprobó" : "Esperando la confirmación del pago" }));
      caja.appendChild(el("p", { clase: "nota", texto: rechazado ? "No se cobró nada. Podés probar de nuevo con otro medio de pago." :
        "Mercado Pago todavía no nos confirmó el pago. Esta parte se actualiza sola; si tarda, volvé a entrar más tarde con este mismo link." }));
      if (rechazado && !$("regalar").hidden) {
        var otra = el("button", { type: "button", clase: "boton", texto: "Probar de nuevo" });
        otra.addEventListener("click", function () { $("regalar").click(); });
        caja.appendChild(otra);
      }
    }
    caja.scrollIntoView({ behavior: quieto ? "auto" : "smooth", block: "center" });
  }

  (function volverDeMercadoPago() {
    var q = new URLSearchParams(window.location.search), token = q.get("regalo");
    if (!token || !/^[A-Za-z0-9_\-]{20,64}$/.test(token)) return;
    var pago = (q.get("payment_id") || q.get("collection_id") || "").replace(/\D/g, "").slice(0, 20), vueltas = 0;
    // se saca el número de pago de la dirección: queda solo el link de la gift card
    try { history.replaceState(null, "", "/?regalo=" + token + "#regalo"); } catch (e) { /* no pasa nada */ }
    function consultar() {
      fetch("/api/v1/publico/regalo/" + token + (pago ? "?pago=" + pago : "")).then(function (r) {
        if (!r.ok) throw 0; return r.json();
      }).then(function (g) {
        mostrarRegalo(g);
        if (g.estado === "pendiente" && g.ultimo_intento !== "rejected" && ++vueltas < 6) setTimeout(consultar, 5000);
      }).catch(function () {
        var caja = limpiar($("regalo-listo")); caja.hidden = false;
        caja.appendChild(el("p", { clase: "nota", texto: "No encontramos esa gift card. Si pagaste, escribinos y lo vemos." }));
      });
    }
    consultar();
  })();
  function ahoraArgentina() { var d = new Date(); return new Date(d.getTime() + d.getTimezoneOffset() * 60000 - 3 * 3600000); }
  function aMinutos(hhmm) { var p = hhmm.split(":"); return +p[0] * 60 + +p[1]; }

  function pintar(datos) {
    // precios
    var lista = $("lista-precios");
    while (lista.firstChild) lista.removeChild(lista.firstChild);
    var conPrecio = datos.servicios.filter(function (s) { return s.precio != null; });
    if (!conPrecio.length) lista.appendChild(el("p", { clase: "nota", texto: "Escribinos y te pasamos los valores." }));
    conPrecio.forEach(function (s, i) {
      var tarjeta = el("div", { clase: "precio revelar", style: "--retraso:" + (i * 0.1) + "s" }, [
        el("div", {}, [el("h3", { texto: s.nombre }), s.duracion_min ? el("small", { texto: "Sesión de " + s.duracion_min + " min aprox." }) : null]),
        el("div", { clase: "monto", texto: plata(s.precio) })
      ]);
      lista.appendChild(tarjeta);
      observar(tarjeta);
    });
    // packs
    if (datos.packs.length) {
      var sesiones = Array.from(new Set(datos.packs.map(function (p) { return p.sesiones; }))).sort(function (a, b) { return a - b; });
      var descuentos = Array.from(new Set(datos.packs.map(function (p) { return p.descuento_pct; })));
      $("pack-texto").textContent = (sesiones.length > 1 ? sesiones.slice(0, -1).join(", ") + " u " + sesiones.slice(-1) : sesiones[0]) +
        " sesiones" + (descuentos.length === 1 ? " con " + descuentos[0] + "% de descuento" : " con descuento");
      $("pack").hidden = false;
    }
    // pautas
    var pautas = $("lista-pautas");
    Object.keys(PAUTAS).forEach(function (tema, i) {
      if (!datos.pautas[tema]) return;
      var p = el("div", { clase: "pauta revelar", style: "--retraso:" + (i * 0.08) + "s" }, [
        el("span", { clase: "pauta-icono", texto: PAUTAS[tema][1], "aria-hidden": "true" }),
        el("div", {}, [el("h3", { texto: PAUTAS[tema][0] }), el("p", { texto: datos.pautas[tema] })])
      ]);
      pautas.appendChild(p); observar(p);
    });
    // horario + abierto ahora
    var ahora = ahoraArgentina(), hoy = (ahora.getDay() + 6) % 7, min = ahora.getHours() * 60 + ahora.getMinutes();
    var porDia = {}; datos.horario.forEach(function (h) { porDia[h.dia_semana] = h; });
    var ul = $("horario");
    DIAS.forEach(function (d, i) {
      var h = porDia[i];
      ul.appendChild(el("li", { clase: i === hoy ? "hoy" : "" }, [el("span", { texto: d + (i === hoy ? " (hoy)" : "") }),
        el("span", { texto: h ? h.desde + " a " + h.hasta : "Cerrado" })]));
    });
    // "abierto ahora" y "próximos días": horario de siempre menos los cierres que pidió Antonela (lo calcula el servidor)
    var dias = datos.proximos_dias || [], vivo = $("en-vivo");
    if (dias.length) {
      var abiertaAhora = (dias[0].franjas || []).filter(function (f) { return min >= aMinutos(f.desde) && min < aMinutos(f.hasta); })[0];
      if (abiertaAhora) {
        $("en-vivo-texto").textContent = "Abierto ahora · hasta las " + abiertaAhora.hasta;
      } else {
        var texto = "Cerrado ahora";
        for (var k = 0; k < dias.length; k++) {
          var prox = (dias[k].franjas || []).filter(function (f) { return k > 0 || aMinutos(f.desde) > min; })[0];
          if (prox) {
            texto += " · abrimos " + (k === 0 ? "hoy" : k === 1 ? "mañana" : "el " + dias[k].dia) + " a las " + prox.desde;
            break;
          }
        }
        $("en-vivo-texto").textContent = texto;
        vivo.classList.add("cerrado");
      }
      vivo.hidden = false;
      var cajaDias = $("proximos");
      dias.slice(0, 7).forEach(function (d, i) {
        var p = d.fecha.split("-");
        var nombre = i === 0 ? "Hoy" : i === 1 ? "Mañana" : d.dia.charAt(0).toUpperCase() + d.dia.slice(1, 3);
        var detalle = d.estado === "cerrado" ? "Cerrado" : d.franjas.map(function (f) { return f.desde.replace(":00", "") + " a " + f.hasta.replace(":00", ""); }).join(" · ");
        cajaDias.appendChild(el("div", { clase: "dia-chip " + d.estado + (d.cerrado_por_antonela ? " especial" : "") }, [
          el("span", { clase: "dia-nombre", texto: nombre + " " + +p[2] + "/" + +p[1] }),
          el("span", { clase: "dia-detalle", texto: detalle })
        ]));
      });
    }
    // promociones (con el OK de Antonela; las vencidas ya no llegan)
    if (datos.promociones && datos.promociones.length) {
      var lp = $("lista-promos");
      var hoyIso = datos.hoy, cierreHoy = dias.length && dias[0].franjas.length ? dias[0].franjas[dias[0].franjas.length - 1].hasta : null;
      datos.promociones.forEach(function (pr, i) {
        var soloHoy = pr.vence === hoyIso;
        var partes = (pr.vence || "").split("-");
        var etiqueta = !pr.vence ? "Promo" : soloHoy ? "Solo por hoy" : "Hasta el " + DIAS[(new Date(+partes[0], +partes[1] - 1, +partes[2]).getDay() + 6) % 7].toLowerCase() + " " + +partes[2] + "/" + +partes[1];
        var reloj = el("span", { clase: "promo-reloj" });
        var boton = el("a", { clase: "boton", href: "#visitanos", "data-turno": "", "data-promo": pr.texto, target: "_blank", rel: "noopener", texto: "La quiero" });
        var tarjeta = el("article", { clase: "promo", style: "--retraso:" + (i * 0.1) + "s" }, [
          el("span", { clase: "promo-brillo", "aria-hidden": "true" }),
          el("span", { clase: "promo-etiqueta", texto: etiqueta }),
          el("p", { clase: "promo-texto", texto: pr.texto }),
          reloj, boton
        ]);
        lp.appendChild(tarjeta);
        if (soloHoy && cierreHoy) {
          var tic = function () {
            var falta = aMinutos(cierreHoy) - (ahoraArgentina().getHours() * 60 + ahoraArgentina().getMinutes());
            reloj.textContent = falta > 0 ? "Termina hoy en " + (falta >= 60 ? Math.floor(falta / 60) + " h " : "") + (falta % 60) + " min" : "";
          };
          tic(); setInterval(tic, 30000);
        }
      });
      $("promociones").hidden = false;
    }
    // novedades (publicadas con el OK de Antonela)
    if (datos.novedades && datos.novedades.length) {
      var lnov = $("lista-novedades");
      datos.novedades.forEach(function (n) { lnov.appendChild(el("p", { clase: "novedad", texto: n.texto })); });
      $("novedades").hidden = false;
    }
    // contacto: WhatsApp si ya está el número del sistema; si no, Instagram
    var c = datos.contacto || {};
    var ig = c.instagram ? "https://www.instagram.com/" + encodeURIComponent(c.instagram) + "/" : null;
    var wa = (c.whatsapp || "").replace(/\D/g, "");
    var destino = wa ? "https://wa.me/" + wa + "?text=" + encodeURIComponent("Hola! Quiero pedir un turno.") : ig;
    if (destino) document.querySelectorAll("[data-turno]").forEach(function (a) {
      a.href = wa && a.dataset.promo ? "https://wa.me/" + wa + "?text=" + encodeURIComponent("Hola! Quiero la promo: " + a.dataset.promo) : destino;
    });
    if (c.google_maps && /^https:\/\//.test(c.google_maps)) $("como-llegar").dataset.mapa = c.google_maps;
    if (ig) { $("instagram").href = ig; $("instagram").textContent = "@" + c.instagram; }
    // pie legal: habilitación, contacto para datos y arrepentimiento, pautas reales
    if (c.habilitacion) { $("pie-habilitacion").textContent = "Habilitación municipal: " + c.habilitacion; $("pie-habilitacion").hidden = false; }
    var contactoChat = wa ? "https://wa.me/" + wa : ig;
    if (contactoChat) $("escribinos").href = contactoChat;
    var pedirRegalo = wa ? "https://wa.me/" + wa + "?text=" + encodeURIComponent("Hola! Quiero comprar una gift card.") : ig;
    if (pedirRegalo) $("regalo-escribinos").href = pedirRegalo;
    regalo.direccion = [c.direccion, c.ciudad].filter(Boolean).join(", ");
    var arrep = wa ? "https://wa.me/" + wa + "?text=" + encodeURIComponent("Hola! Quiero usar el botón de arrepentimiento. Mi nombre es: ... Fecha del pago: ... Qué pagué: ...") : ig;
    if (arrep) $("arrepentirme").href = arrep;
    if (c.email_datos) document.querySelectorAll(".contacto-datos").forEach(function (s) { s.textContent = "escribinos a " + c.email_datos; });
    var lp = $("legal-pautas"), hayPautas = false;
    while (lp.firstChild) lp.removeChild(lp.firstChild);
    Object.keys(PAUTAS).forEach(function (tema) {
      if (!datos.pautas[tema]) return;
      hayPautas = true;
      lp.appendChild(el("li", {}, [el("strong", { texto: PAUTAS[tema][0] + ": " }), document.createTextNode(datos.pautas[tema])]));
    });
    if (!hayPautas) lp.appendChild(el("li", { texto: "Escribinos y te contamos cómo reservar." }));
    if (c.direccion) {
      $("direccion").textContent = c.direccion + (c.ciudad ? " · " + c.ciudad : "");
      $("como-llegar").href = $("como-llegar").dataset.mapa ||
        "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(c.direccion + " " + (c.ciudad || "Trelew"));
    }
  }
  fetch("/api/v1/publico").then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(pintar).catch(function () {
    var lista = $("lista-precios");
    while (lista.firstChild) lista.removeChild(lista.firstChild);
    lista.appendChild(el("p", { clase: "nota", texto: "Escribinos y te pasamos los valores." }));
  });

  // ---------- ventanitas legales ----------
  document.querySelectorAll("[data-ventana]").forEach(function (b) {
    b.addEventListener("click", function () {
      var v = $(b.dataset.ventana);
      if (v && v.showModal) v.showModal(); else if (v) v.setAttribute("open", "");
    });
  });
  document.querySelectorAll(".ventana").forEach(function (v) {
    v.addEventListener("click", function (ev) { if (ev.target === v && v.close) v.close(); });   // tocar afuera cierra
    v.querySelectorAll("[data-cerrar]").forEach(function (b) {
      b.addEventListener("click", function () { if (v.close) v.close(); else v.removeAttribute("open"); });
    });
  });

  // ---------- contar los clics en "Pedí tu turno" y "La quiero" (sin datos de la persona) ----------
  document.addEventListener("click", function (ev) {
    var a = ev.target.closest ? ev.target.closest("[data-turno]") : null;
    if (!a) return;
    var donde = a.dataset.promo ? "promo" : a.classList.contains("turno-flotante") ? "flotante" : a.closest(".barra") ? "barra" : "portada";
    try {
      navigator.sendBeacon("/api/v1/publico/clic", new Blob([JSON.stringify({ donde: donde })], { type: "application/json" }));
    } catch (e) { /* si no se puede contar, igual se abre el enlace */ }
  });

  // ---------- aparecer al bajar ----------
  var vigia = "IntersectionObserver" in window && !quieto ? new IntersectionObserver(function (entradas) {
    entradas.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("visible"); vigia.unobserve(e.target); } });
  }, { threshold: 0.15 }) : null;
  function observar(n) { if (vigia) vigia.observe(n); else n.classList.add("visible"); }
  document.querySelectorAll(".revelar").forEach(observar);

  // ---------- barra, progreso, camino y botón flotante (al hacer scroll) ----------
  var barra = $("barra"), progreso = $("progreso"), camino = $("camino-lista"), pasos = camino.querySelectorAll(".paso");
  var flotante = document.querySelector(".turno-flotante"), pie = document.querySelector(".pie"), pendiente = false;
  function alMover() {
    pendiente = false;
    var y = window.scrollY, alto = document.documentElement.scrollHeight - window.innerHeight;
    progreso.style.transform = "scaleX(" + (alto > 0 ? y / alto : 0) + ")";
    barra.classList.toggle("solida", y > 40);
    var r = camino.getBoundingClientRect(), medio = window.innerHeight * 0.6;
    var avance = Math.max(0, Math.min(1, (medio - r.top) / r.height));
    camino.style.setProperty("--avance", avance.toFixed(3));
    pasos.forEach(function (p) { p.classList.toggle("activo", p.getBoundingClientRect().top < medio); });
    var finPie = pie.getBoundingClientRect().top < window.innerHeight;
    flotante.classList.toggle("ver", y > window.innerHeight * 0.8 && !finPie);
  }
  window.addEventListener("scroll", function () { if (!pendiente) { pendiente = true; requestAnimationFrame(alMover); } }, { passive: true });
  alMover();
})();
