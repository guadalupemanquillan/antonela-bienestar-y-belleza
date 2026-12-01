# Style Guide: Bienestar y belleza (marca de Antonela)

Fuente: sus logos (`Contexto/marca/logo-fondo-claro.jpg`, `logo-fondo-oscuro.jpg`), el folleto y la lámina de equipos (`Contexto/folleto/`). Los colores son aproximados, tomados a ojo de los logos: se ajustan con el archivo original si aparece.

## Marca
- **Logo:** silueta de mujer de perfil con pelo largo, rama de hojas y dos destellos, dentro de un círculo. "Antonela" en cursiva elegante; debajo "BIENESTAR Y BELLEZA" en mayúsculas espaciadas, con una flor de loto chica.
- **Versiones:** fondo claro (rosa suave) para el panel en modo claro y la web; fondo negro para el modo oscuro.
- **Nombre:** en los materiales aparece como "Antonela · Bienestar y belleza" y como "Bienestar y Belleza · Estética". En el sistema y la web usamos **"Antonela · Bienestar y belleza"** (el del logo) hasta que ella diga otra cosa.
- **Frases propias** (del folleto): "Cuidar tu cuerpo también es bienestar" · "Tu bienestar también se trabaja con criterio profesional" · "Evaluación objetiva · seguimiento profesional" · "Tecnología y bienestar para vos".

## Visual Design System
- **Estilo:** glassmorphism suave sobre rosa (tarjetas blancas translúcidas, bordes redondeados, sombras muy livianas), con hojas finas de adorno. Modo claro y oscuro.
- **Colores:**
  - Rosa de marca (líneas del logo, botones principales): `#E07A9B`
  - Rosa suave (fondos): `#FBE4EA` · rosa medio (etiquetas, chips): `#F4C6D3`
  - Bordó (títulos, como en el folleto): `#6E2A3A`
  - Gris de texto (como "Antonela" en el logo): `#5F5F5F`
  - Fondo oscuro (logo negro): `#111111` con tarjetas `rgba(255,255,255,0.06)`
  - Estados: confirmado `#4E9F7A` (verde suave) · pendiente `#D9A441` (ámbar) · cancelado o error `#C0504D` (rojo apagado). Siempre con palabra al lado, nunca solo color.
- **Tipografía:** títulos con serif elegante (Cormorant Garamond o Playfair Display); texto con sans clara (Montserrat o Inter); toques en cursiva (Great Vibes) solo para frases de marca, nunca para datos.
- **Tamaños (celular primero):** texto 16 px mínimo, títulos 22 a 28 px, etiquetas en mayúsculas espaciadas 12 a 13 px.
- **Espaciado:** escala de 4 px (8, 12, 16, 24, 32).
- **Bordes redondeados:** tarjetas 20 px, botones y chips 999 px (píldora, como en las láminas), campos 12 px.
- **Vidrio:** `background: rgba(255,255,255,0.6); backdrop-filter: blur(14px); border: 1px solid rgba(224,122,155,0.25)`.

## Component Patterns
- **Botón principal:** píldora rosa de marca, texto blanco, 48 px de alto, ancho completo en el celular.
- **Tarjetas:** vidrio, título en bordó, dato grande en gris oscuro.
- **Chips de estado:** píldora con color de estado + palabra ("Pendiente", "Confirmado").
- **Barra de abajo:** 5 botones con ícono de línea fina (como los íconos del folleto) y palabra.
- **Accesibilidad:** contraste AA (el rosa de marca no se usa para texto chico sobre rosa suave: ahí va bordó o gris), foco visible, botones de 44 px como mínimo, textos alternativos en las imágenes.

## Para los mensajes a clientas
- De vos, profesional y cálido. Algunos emojis con moderación (dato del workbook), nunca en los avisos a Antonela.
- Nada de promesas de resultados ni palabras médicas ("curar"). Los resultados "son progresivos y dependen de la evaluación".
