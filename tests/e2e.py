# -*- coding: utf-8 -*-
"""Prueba de extremo a extremo con Playwright. Uso: python3 tests/e2e.py <carpeta-dist> [carpeta-capturas]"""
import subprocess, sys, time, os, re
from pathlib import Path
from playwright.sync_api import sync_playwright

dist = sys.argv[1]; shots = Path(sys.argv[2] if len(sys.argv) > 2 else "/tmp"); shots.mkdir(parents=True, exist_ok=True)
PORT = 8765
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "-d", dist], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
base = f"http://localhost:{PORT}/"
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (" · " + str(extra) if extra and not cond else ""))
    if not cond: fails.append(name)

try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 1100, "height": 900}, device_scale_factor=1, service_workers="allow")
        pg = ctx.new_page(); errors = []
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(base); pg.wait_for_selector(".card")
        check("home: 4 tarjetas", pg.locator(".card").count() == 4)
        pg.screenshot(path=str(shots / "home.png"))

        # --- Tanaj / Génesis
        pg.goto(base + "#/c/tanaj"); pg.wait_for_selector(".worklist li")
        check("tanaj: 2 obras (Targum excluido)", pg.locator(".worklist li").count() == 2)
        pg.click("text=Génesis"); pg.wait_for_selector(".seg-row")
        txt = pg.inner_text("#texto")
        check("génesis: hebreo presente", "בְּרֵאשִׁית" in txt)
        check("génesis: inglés presente", "In the beginning God created" in txt)
        check("génesis: texto NC/copyright ausente", "MUST-NOT-APPEAR" not in pg.content())
        check("génesis: modo paralelo en columnas", pg.locator(".both").count() == 1)
        pg.screenshot(path=str(shots / "genesis-both.png"))
        pg.select_option("#nik", "none"); pg.wait_for_selector(".seg-row")
        t2 = pg.inner_text("#texto")
        check("nikud: sin signos", "בראשית ברא אלהים" in t2 and "בְּ" not in t2)
        pg.select_option("#nik", "all")
        pg.click("[data-mode=orig]"); pg.wait_for_selector(".seg-row")
        check("modo solo original", "In the beginning" not in pg.inner_text("#texto"))
        pg.click("[data-mode=tr]"); pg.wait_for_selector(".seg-row")
        check("modo solo traducción", "בְּרֵאשִׁית" not in pg.inner_text("#texto"))
        pg.goto(base + "#/r/tanaj/genesis/2"); pg.wait_for_selector(".seg-row")
        html = pg.inner_html("#texto")
        check("sanitizado: nota al pie fuera, <b> y <br> dentro", "nota que debe desaparecer" not in html and "<b>Fish &amp; fowl</b>" in html and "<br>" in html)
        check("navegación: siguiente obra", pg.locator(".nextbook a", has_text="Salmos").count() == 1 or pg.locator(".nextbook a").count() >= 1)

        # --- Talmud
        pg.goto(base + "#/c/talmud"); pg.wait_for_selector(".worklist li")
        pg.click("text=Berajot"); pg.wait_for_selector(".seg-row")
        check("talmud: abre en 2a", "2a" in pg.inner_text("h1.title"), pg.inner_text("h1.title"))
        pg.goto(base + "#/r/talmud/berakhot/2"); pg.wait_for_selector(".seg-row")
        check("talmud: '2' se resuelve a 2a", "2a" in pg.inner_text("h1.title"))
        pg.goto(base + "#/r/talmud/berakhot/2b"); pg.wait_for_selector(".seg-row")
        check("talmud 2b sin traducción: aviso", "no cubre" in pg.inner_text("#app"))

        # --- Zohar
        pg.goto(base + "#/c/zohar"); pg.wait_for_selector(".worklist li")
        names = pg.locator(".worklist .nm").all_inner_texts()
        check("zohar: prólogo y volúmenes", any("Prólogo" in n for n in names) and any("Volumen 1" in n for n in names), names)

        # --- Búsqueda
        def buscar(q):
            pg.fill("#q", q); pg.press("#q", "Enter")
            pg.wait_for_function("document.querySelector('#sstat') && /Fin de la|Sin resultados|Mostrando/.test(document.querySelector('#sstat').textContent)", timeout=10000)
        pg.click("#btn-search"); pg.fill("#q", "shema"); pg.press("#q", "Enter")
        pg.wait_for_function("document.querySelector('#sstat') && /Fin de la/.test(document.querySelector('#sstat').textContent)")
        res = pg.inner_text("#results")
        check("buscar 'shema' halla Mishná y Talmud", "Mishná" in res and "Talmud" in res, res[:200])
        buscar("אור")
        check("buscar hebreo sin vocales", "Génesis" in pg.inner_text("#results"))
        buscar("berajot 2a")
        first = pg.locator("#results a").first.get_attribute("href")
        check("referencia 'berajot 2a'", "talmud/berakhot/2a" in first or "mishna/berakhot/2a" in first, first)
        buscar("génesis 1:2")
        pg.locator("#results a").first.click(); pg.wait_for_selector(".seg-row.flash")
        check("referencia con versículo resalta", pg.locator(".seg-row.flash").count() == 1)
        pg.screenshot(path=str(shots / "genesis-verse.png"))

        # --- Fuentes
        pg.goto(base + "#/fuentes"); pg.wait_for_selector("table.src")
        check("fuentes: lista de licencias", pg.locator("table.src tbody tr").count() >= 5)

        # --- Sin conexión
        pg.evaluate("localStorage.clear()")
        pg.goto(base); pg.wait_for_selector("#offcard")
        pg.wait_for_function("navigator.serviceWorker.controller || true")
        pg.evaluate("navigator.serviceWorker.ready")
        pg.wait_for_selector("#btn-offline, #offcard:has-text('guardada')", timeout=8000)
        if pg.locator("#btn-offline").count():
            pg.click("#btn-offline")
        pg.wait_for_selector("#offcard:has-text('Toda la biblioteca está guardada')", timeout=15000)
        check("offline: biblioteca guardada", True)
        pg.reload(); pg.wait_for_selector(".card")   # ahora controlado por el SW
        ctx.set_offline(True)
        pg.goto(base + "#/r/zohar/zohar-volumen-1/1a"); pg.reload(); pg.wait_for_selector(".seg-row", timeout=8000)
        check("offline: Zohar se lee sin red", "פסקה 1" in pg.inner_text("#texto"), pg.inner_text("#app")[:200])
        pg.goto(base + "#/r/mishna/avot"); pg.wait_for_selector(".seg-row", timeout=8000)
        check("offline: Mishná se lee sin red", "משֶׁה" in pg.inner_text("#texto"))
        pg.goto(base + "#/r/talmud/berakhot/2a"); pg.reload(); pg.wait_for_selector(".seg-row", timeout=8000)
        check("offline: recarga de página con SW", "מאימתי" in pg.inner_text("#texto"), pg.inner_text("#app")[:200])
        ctx.set_offline(False)
        check("sin errores de consola", not errors, errors[:5])

        # --- móvil
        m = b.new_context(viewport={"width": 390, "height": 800}, device_scale_factor=2, is_mobile=True)
        mp = m.new_page(); mp.goto(base + "#/r/tanaj/genesis/1"); mp.wait_for_selector(".seg-row")
        sw = mp.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        check("móvil: sin scroll horizontal", sw)
        mp.screenshot(path=str(shots / "mobile-genesis.png"))
        mp.goto(base + "#/"); mp.wait_for_selector(".card"); mp.screenshot(path=str(shots / "mobile-home.png"))
        b.close()
finally:
    srv.terminate()
print("\nFALLOS:", fails if fails else "ninguno"); sys.exit(1 if fails else 0)
