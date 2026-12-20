# Sefarim · Tanaj, Mishná, Talmud y Zohar

Biblioteca judía para leer en el navegador o instalada como app (PWA), **con todo el texto incluido en el propio sitio** para leer sin conexión. Interfaz en español; textos en hebreo/arameo con traducciones de dominio público o licencia libre.

| Obra | Original | Traducciones (solo si son libres) |
|---|---|---|
| Tanaj (39 libros) | hebreo masorético | español (Reina-Valera 1909, dominio público) · inglés (p. ej. JPS 1917) |
| Mishná (63 tratados) | hebreo | las versiones libres que haya en Sefaria |
| Talmud Bavlí (37 tratados) | hebreo/arameo | las versiones libres que haya en Sefaria |
| Zohar | arameo | las versiones libres que haya en Sefaria |

> **Ojo con las expectativas de traducción.** Para Mishná, Talmud y Zohar casi no existe traducción *libre* al español, y las mejores traducciones al inglés (p. ej. la edición William Davidson del Talmud, Koren) son **CC BY-NC** (no comerciales) o tienen copyright. El constructor las **excluye** automáticamente. Donde no haya traducción libre, la app muestra solo el original y lo avisa. El informe `build-report.txt` lista, tras cada construcción, qué se incluyó y qué se omitió y por qué.

## Cómo publicarlo en GitHub Pages (una sola vez)

1. Crea un repositorio en GitHub y sube **el contenido** de esta carpeta, de modo que `src/`, `tools/`, `tests/`, `.github/` y `README.md` queden en la raíz del repo (la carpeta `.github` debe subirse también; es la que contiene el flujo de publicación).
2. En el repo: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
3. Ve a la pestaña **Actions**. El flujo «Construir y publicar en GitHub Pages» se lanza solo con cada *push* a `main` (o pulsa *Run workflow*). Descarga de Sefaria solo los textos necesarios, filtra las licencias, **incrusta el texto** en archivos `data/…js`, genera el service worker y publica. Tarda unos minutos.
4. Al terminar, la dirección aparece en el paso *deploy* (algo como `https://tu-usuario.github.io/tu-repo/`). Ábrela en el móvil o el ordenador y elige «Instalar» / «Añadir a pantalla de inicio».
5. En la página de inicio, pulsa **«Guardar todo para leer sin conexión»** (también se intenta solo la primera vez, salvo con ahorro de datos). Cuando diga «Toda la biblioteca está guardada», funciona sin internet.

En la pestaña del flujo, el **resumen del trabajo** muestra el informe: obras incluidas y versiones omitidas por licencia. Ese mismo informe queda publicado en `/build-report.txt` del sitio.

### Si algo falla
El constructor solo usa la biblioteca estándar de Python y no necesita `pip`. Si el flujo falla o falta algún corpus, abre el registro del paso «Construir el sitio»: ahí se lista qué carpetas encontró y qué avisos dio (por ejemplo, un tratado con nombre no reconocido, o un Talmud que no empieza en el folio 2a). Esos avisos indican exactamente qué ajustar en `tools/build.py` o `tools/names.py`.

## Construir en tu ordenador

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/Sefaria/Sefaria-Export.git
git -C Sefaria-Export sparse-checkout set json/Tanakh json/Mishnah json/Talmud json/Kabbalah
python3 tools/build.py --export Sefaria-Export          # genera dist/
python3 -m http.server -d dist 8000                     # http://localhost:8000
```

Opciones: `--no-spanish` (no descarga la Reina-Valera), `--only tanaj,talmud`, `--strict` (falla si falta algún corpus), `--out carpeta`.

Prueba rápida sin descargar nada (textos de muestra):

```bash
python3 tests/make_fixtures.py          # ya incluido en tests/fixtures
python3 tools/build.py --export tests/fixtures --no-spanish --out dist-demo
python3 tests/e2e.py dist-demo capturas # requiere playwright
python3 tests/test_build.py
```

## Cómo está hecho

- `src/index.html`: la aplicación (HTML+CSS+JS sin dependencias ni fuentes externas). Estilo y enfoque como tus otras bibliotecas (Biblia Testamentum, SUHUF).
- `tools/build.py`: lee Sefaria-Export, **solo acepta dominio público, CC0, CC BY y CC BY-SA** (se rechazan NC, ND, copyright y licencias desconocidas), limpia el HTML, normaliza a un formato común y escribe un archivo `data/<corpus>/<obra>.<hash>.js` por libro o tratado.
- `src/sw.template.js` → `sw.js`: service worker. Guarda la aplicación al instalar y, cuando lo pides (o la primera vez), **todos** los textos. Los archivos de datos llevan el hash de su contenido, así que una actualización solo vuelve a descargar lo que cambió.
- Búsqueda en el dispositivo: por referencia («Génesis 1:1», «Berajot 2a», «Avot 3:1») o por palabras, sin acentos ni vocales hebreas.
- Lector: original / traducción / ambos en paralelo, quitar vocales y cantilación, tamaño de letra, retomar donde lo dejaste.

### Por qué los textos son archivos `data/*.js` y no un único `index.html`
Tus otros proyectos incrustan los datos en un solo HTML. Aquí el volumen (Talmud + Zohar + Mishná + Tanaj en hebreo) ronda las decenas de MB: en un solo archivo cada apertura tendría que analizar todo, y GitHub limita los archivos a 100 MB. Con un archivo por libro la app abre al instante y, tras «Guardar todo», todo queda en el dispositivo igualmente (no hay llamadas a servidores externos).

## Licencias y atribución
- **Código** de este proyecto: úsalo como quieras.
- **Textos**: cada versión conserva su licencia, visible en cada página y en «Fuentes y licencias». Las versiones CC BY-SA obligan a conservar atribución y a compartir bajo la misma licencia.
- La **Reina-Valera 1909** es una traducción cristiana del Antiguo Testamento (dominio público); su numeración puede diferir de la hebrea en algunos pasajes.
- Textos de [Sefaria](https://www.sefaria.org) (exportación pública) y [HelloAO Bible API](https://bible.helloao.org).


## Funciones de lectura comunes (kit compartido)

Los cuatro proyectos comparten el mismo kit, incrustado en `index.html`: **toca un versículo, aleya o párrafo** para marcarlo, copiar la cita (con enlace) o añadir una nota; panel ★ con marcadores, notas, copia de seguridad (exportar/importar JSON) y «continuar leyendo»; tema automático/claro/oscuro; atajos (`/` buscar, `B` marcadores, `T` tema, `←` `→` anterior/siguiente); impresión limpia. Todo se guarda solo en este dispositivo.
