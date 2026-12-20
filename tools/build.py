#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SEFARIM · constructor del sitio.

Lee una copia de Sefaria-Export (https://github.com/Sefaria/Sefaria-Export),
se queda SOLO con las versiones de licencia libre (dominio público, CC0,
CC BY, CC BY-SA), normaliza Tanaj, Mishná, Talmud Bavlí y Zohar a un formato
común y genera un sitio estático en dist/ con todo el texto incluido
(data/*.js) más el service worker que lo guarda para leer sin conexión.

Solo usa la biblioteca estándar de Python (no hace falta pip).

Uso:
    python3 tools/build.py --export Sefaria-Export            # sitio completo
    python3 tools/build.py --export tests/fixtures --no-spanish --out dist-demo
"""
import argparse
import concurrent.futures
import hashlib
import html
import json
import os
import re
import shutil
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from names import (CORPORA, SEDARIM, TANAJ_GROUPS, ZOHAR_HE, ZOHAR_KEYS, key, slug)  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LANGS = {"Hebrew": "he", "English": "en", "Spanish": "es", "French": "fr",
         "he": "he", "en": "en", "es": "es", "fr": "fr"}
MAX_PER_LANG = {"he": 1, "en": 3, "es": 2, "fr": 1}
ALLOWED_TAGS = {"b", "i", "strong", "em", "small", "big", "sup", "sub", "br"}

WARN = []
SKIPPED = {}   # (título versión, licencia) -> nº de obras omitidas


def warn(msg):
    WARN.append(msg)
    print("  ! " + msg, file=sys.stderr)


# --------------------------------------------------------------------------- licencias
def license_ok(lic):
    """Acepta dominio público, CC0, CC BY y CC BY-SA. Rechaza NC, ND, copyright y desconocidas."""
    t = (lic or "").strip().lower().replace("_", " ")
    if not t:
        return False
    if re.search(r"(^|[\s-])nc($|[\s-])|non-?commercial|(^|[\s-])nd($|[\s-])|no ?deriv", t):
        return False
    return bool(re.search(r"public domain|\bcc0\b|\bcc[- ]by\b|creative commons attribution|^pd\b", t))


# --------------------------------------------------------------------------- limpieza de texto
TAG_RE = re.compile(r"<(/?)\s*([a-zA-Z][a-zA-Z0-9]*)([^>]*)>")
FOOT_RE = re.compile(r"<sup[^>]*footnote-marker[^>]*>.*?</sup>|<i[^>]*class=\"footnote\"[^>]*>.*?</i>", re.S)


def clean(s):
    """Quita notas al pie y etiquetas no permitidas; deja <b>, <i>, <small>, <br>…"""
    if not isinstance(s, str):
        return ""
    s = FOOT_RE.sub("", s)
    out, pos = [], 0
    for m in TAG_RE.finditer(s):
        out.append(html.escape(html.unescape(s[pos:m.start()]), quote=False))
        name = m.group(2).lower()
        if name in ALLOWED_TAGS:
            out.append("<br>" if name == "br" else ("</%s>" % name if m.group(1) else "<%s>" % name))
        pos = m.end()
    out.append(html.escape(html.unescape(s[pos:]), quote=False))
    r = "".join(out).replace("\u00a0", " ")
    r = re.sub(r"[ \t\r\n]+", " ", r).strip()
    return r


def flat(x):
    """Aplana cualquier anidamiento extra en una sola cadena."""
    if isinstance(x, str):
        return clean(x)
    if isinstance(x, list):
        return " ".join(p for p in (flat(i) for i in x) if p)
    return ""


def depth(t):
    if isinstance(t, list):
        return 1 + max((depth(i) for i in t), default=0)
    if isinstance(t, dict):
        return max((depth(i) for i in t.values()), default=0)
    return 0


def coverage(t):
    if isinstance(t, str):
        return 1 if t.strip() else 0
    if isinstance(t, list):
        return sum(coverage(i) for i in t)
    if isinstance(t, dict):
        return sum(coverage(i) for i in t.values())
    return 0


def unit_label(addr, i):
    if addr == "talmud":      # índice 0 = 1a, 1 = 1b, 2 = 2a …
        n = i + 1
        return "%d%s" % ((n + 1) // 2, "a" if n % 2 else "b")
    return str(i + 1)


# --------------------------------------------------------------------------- lectura de Sefaria-Export
def find_works(root):
    for dirpath, dirnames, _ in os.walk(root):
        if any(d in LANGS for d in dirnames):
            yield Path(dirpath)
            dirnames[:] = [d for d in dirnames if d not in LANGS]
        dirnames.sort()


def read_versions(work_dir):
    out = []
    for ld, code in LANGS.items():
        d = work_dir / ld
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.json")):
            if f.name.lower() == "merged.json":
                continue
            try:
                j = json.loads(f.read_text(encoding="utf-8"))
            except Exception as e:  # noqa: BLE001
                warn("No se pudo leer %s: %s" % (f, e))
                continue
            if not isinstance(j, dict) or "text" not in j:
                continue
            prio = j.get("priority")
            try:
                prio = float(prio)
            except (TypeError, ValueError):
                prio = 0.0
            out.append(dict(lang=code, title=(j.get("versionTitle") or f.stem).strip(),
                            lic=(j.get("license") or "").strip(),
                            src=(j.get("versionSource") or "").strip(),
                            prio=prio, text=j["text"], cov=coverage(j["text"])))
    return out


def choose(versions, work_name):
    """Filtra por licencia y elige las mejores versiones por idioma."""
    chosen = []
    for lang in ("he", "en", "es", "fr"):
        cand = [v for v in versions if v["lang"] == lang and v["cov"] > 0]
        free = []
        for v in cand:
            if license_ok(v["lic"]):
                free.append(v)
            else:
                SKIPPED.setdefault((v["title"], v["lic"] or "sin licencia", lang), set()).add(work_name)
        if not free:
            continue
        top = max(v["cov"] for v in free)
        free.sort(key=lambda v: (v["cov"] >= 0.9 * top, v["prio"], v["cov"]), reverse=True)
        chosen += free[:MAX_PER_LANG[lang]]
    # id de versión: he, en, en2, en3, es …
    seen = {}
    for v in chosen:
        seen[v["lang"]] = seen.get(v["lang"], 0) + 1
        v["vid"] = v["lang"] if seen[v["lang"]] == 1 else "%s%d" % (v["lang"], seen[v["lang"]])
    return chosen


def split_parts(versions):
    """Obras complejas (dict) y obras de 3 niveles (p. ej. Zohar: volumen/folio/párrafo) → partes de 2 niveles."""
    if not any(isinstance(v["text"], dict) for v in versions):
        parts = [(None, {v["vid"]: v["text"] for v in versions})]
    else:
        keys = []
        for v in sorted(versions, key=lambda v: v["lang"] != "he"):
            if isinstance(v["text"], dict):
                keys += [k for k in v["text"] if k not in keys]
        parts = [(k, {v["vid"]: v["text"][k] for v in versions
                      if isinstance(v["text"], dict) and k in v["text"]}) for k in keys]
    final = []
    for k, texts in parts:
        d = max(depth(t) for t in texts.values())
        if d >= 3:
            n = max(len(t) for t in texts.values() if isinstance(t, list))
            for i in range(n):
                sub = {vid: t[i] for vid, t in texts.items() if isinstance(t, list) and i < len(t)}
                if any(coverage(s) for s in sub.values()):
                    final.append(((k, "Volumen %d" % (i + 1)), sub))
        else:
            final.append(((k, None), texts))
    return final


def build_units(texts, addr):
    """texts: {vid: lista de 2 niveles} → [[etiqueta, {vid: [segmentos]}], …]"""
    if max((depth(t) for t in texts.values()), default=0) <= 1:   # texto plano: una sola unidad
        segs = {vid: [flat(x) for x in t if flat(x)] for vid, t in texts.items() if isinstance(t, list)}
        segs = {vid: a for vid, a in segs.items() if a}
        return [["1", segs]] if segs else []
    n = max((len(t) for t in texts.values() if isinstance(t, list)), default=0)
    units = []
    for i in range(n):
        segs = {}
        for vid, t in texts.items():
            if not isinstance(t, list) or i >= len(t):
                continue
            node = t[i]
            arr = [flat(x) for x in node] if isinstance(node, list) else [flat(node)]
            while arr and not arr[-1]:
                arr.pop()
            if arr:
                segs[vid] = arr
        if segs:
            units.append([unit_label(addr, i), segs])
    return units


# --------------------------------------------------------------------------- español libre (Tanaj)
HELLOAO = "https://bible.helloao.org/api"
SPA = dict(tr="spa_r09", title="Reina-Valera 1909 (traducción cristiana del Antiguo Testamento; la numeración "
           "de algunos capítulos puede diferir de la hebrea)", lic="Public Domain",
           src="https://bible.helloao.org/")
HELLO_IDS = {
    "Genesis": "GEN", "Exodus": "EXO", "Leviticus": "LEV", "Numbers": "NUM", "Deuteronomy": "DEU",
    "Joshua": "JOS", "Judges": "JDG", "Ruth": "RUT", "I Samuel": "1SA", "II Samuel": "2SA",
    "I Kings": "1KI", "II Kings": "2KI", "I Chronicles": "1CH", "II Chronicles": "2CH", "Ezra": "EZR",
    "Nehemiah": "NEH", "Esther": "EST", "Job": "JOB", "Psalms": "PSA", "Proverbs": "PRO",
    "Ecclesiastes": "ECC", "Song of Songs": "SNG", "Isaiah": "ISA", "Jeremiah": "JER", "Lamentations": "LAM",
    "Ezekiel": "EZK", "Daniel": "DAN", "Hosea": "HOS", "Joel": "JOL", "Amos": "AMO", "Obadiah": "OBA",
    "Jonah": "JON", "Micah": "MIC", "Nahum": "NAM", "Habakkuk": "HAB", "Zephaniah": "ZEP", "Haggai": "HAG",
    "Zechariah": "ZEC", "Malachi": "MAL",
}


def http_json(url, cache_file=None, tries=5):
    if cache_file and cache_file.exists():
        return json.loads(cache_file.read_text(encoding="utf-8"))
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "sefarim-build/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read().decode("utf-8"))
            if cache_file:
                cache_file.parent.mkdir(parents=True, exist_ok=True)
                cache_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return data
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError("%s: %s" % (url, err))


def plain(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return "".join(plain(i) for i in c)
    if isinstance(c, dict):
        if "noteId" in c:
            return " "
        if isinstance(c.get("text"), str):
            return c["text"]
        if "content" in c:
            return plain(c["content"])
    return ""


def fetch_spanish(cache):
    """{título Sefaria: {capítulo: {versículo: texto}}} desde la API libre HelloAO."""
    tr = SPA["tr"]
    books = http_json("%s/%s/books.json" % (HELLOAO, tr), cache / ("%s_books.json" % tr))["books"]
    nchap = {b["id"]: b["numberOfChapters"] for b in books}
    jobs = [(t, hid, c) for t, hid in HELLO_IDS.items() for c in range(1, nchap.get(hid, 0) + 1)]
    result, failed = {}, 0

    def one(job):
        t, hid, c = job
        d = http_json("%s/%s/%s/%d.json" % (HELLOAO, tr, hid, c), cache / tr / ("%s_%d.json" % (hid, c)))
        verses = {}
        for it in d["chapter"]["content"]:
            if it.get("type") == "verse":
                txt = it["text"] if isinstance(it.get("text"), str) else plain(it.get("content"))
                verses[int(it["number"])] = clean(txt)
        return t, c, verses

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for fut in concurrent.futures.as_completed([ex.submit(one, j) for j in jobs]):
            try:
                t, c, verses = fut.result()
                result.setdefault(t, {})[c] = verses
            except Exception as e:  # noqa: BLE001
                failed += 1
                if failed <= 5:
                    warn("Español (HelloAO): %s" % e)
    if failed:
        warn("Español (HelloAO): fallaron %d capítulos de %d" % (failed, len(jobs)))
    return result


# --------------------------------------------------------------------------- ensamblado
def tanaj_meta(title):
    for gdir, _, _, books in TANAJ_GROUPS:
        for i, (en, es, he) in enumerate(books):
            if key(en) == key(title):
                return gdir, i, es, he
    return None


def seder_meta(title):
    t = re.sub(r"^mishnah\s+", "", title, flags=re.I)
    for si, (sdir, _, _, tr) in enumerate(SEDARIM):
        for i, (en, es, he) in enumerate(tr):
            if key(en) == key(t):
                return sdir, si * 100 + i, es, he, en
    return None


def discover(corpus, export):
    """Devuelve [(grupo_dir, orden, es, he, en, work_dir)]."""
    j = export / "json" if (export / "json").is_dir() else export
    found = []
    if corpus == "tanaj":
        root = j / "Tanakh"
        for wd in find_works(root):
            rel = wd.relative_to(root).parts
            if len(rel) < 2 or rel[0] not in {g[0] for g in TANAJ_GROUPS}:
                continue
            m = tanaj_meta(wd.name)
            if m:
                found.append((rel[0], m[1], m[2], m[3], wd.name, wd))
            else:
                warn("Tanaj: libro no reconocido '%s' (se muestra con su nombre original)" % wd.name)
                found.append((rel[0], 999, wd.name, "", wd.name, wd))
    elif corpus in ("mishna", "talmud"):
        root = j / ("Mishnah" if corpus == "mishna" else "Talmud/Bavli")
        for wd in find_works(root):
            rel = wd.relative_to(root).parts
            if not rel or not rel[0].startswith("Seder"):
                continue
            if corpus == "mishna" and not wd.name.lower().startswith("mishnah "):
                continue
            m = seder_meta(wd.name)
            if m:
                found.append((m[0], m[1], m[2], m[3], m[4], wd))
            else:
                warn("%s: tratado no reconocido '%s'" % (corpus, wd.name))
                found.append((rel[0], 99999, wd.name, "", wd.name, wd))
    elif corpus == "zohar":
        roots = [p for p in (j / "Kabbalah").glob("*") if p.is_dir() and "zohar" in p.name.lower()] \
            if (j / "Kabbalah").is_dir() else []
        for root in sorted(roots):
            for wd in find_works(root):
                nm = ZOHAR_KEYS.get(key(wd.name), wd.name)
                found.append((root.name, len(found), nm, ZOHAR_HE.get(key(wd.name), ""), wd.name, wd))
    return found


def build_corpus(cid, export, spanish, outdata, report):
    cfg = CORPORA[cid]
    works_in = discover(cid, export)
    if not works_in:
        j = export / "json" if (export / "json").is_dir() else export
        warn("%s: no se encontró ninguna obra. Carpetas en %s: %s" % (
            cid, j, ", ".join(sorted(p.name for p in j.iterdir() if p.is_dir())[:25]) if j.is_dir() else "(no existe)"))
        return None
    groups = {}
    nunits = nsegs = 0
    names = {}
    for gdir, order, es, he, en, wd in sorted(works_in, key=lambda w: (w[0], w[1], w[4])):
        versions = choose(read_versions(wd), en)
        if not versions:
            report.append("  - %s: sin versiones de licencia libre, omitido" % en)
            continue
        for v in versions:
            names[(v["title"], v["lang"])] = v
        parts = split_parts(versions)
        for seq, ((pkey, pname), texts) in enumerate(parts):
            if pkey is not None and key(pkey) in ("", "default"):
                pkey = ""      # nodo por defecto de una obra compleja
            addr = cfg["addr"]
            suffix = []
            if pkey and key(pkey) != key(en):
                suffix.append(ZOHAR_KEYS.get(key(pkey), pkey))
            if pname:
                suffix.append(pname)
            label_es = " · ".join([es] + suffix)
            wid = slug("-".join([en] + [x for x in (pkey, pname) if x]))
            units = build_units(texts, addr)
            if not units:
                continue
            used = {vid for _, s in units for vid in s}
            vmeta = {v["vid"]: {"n": v["title"], "l": v["lic"], "s": v["src"], "g": v["lang"]}
                     for v in versions if v["vid"] in used}
            # español libre para el Tanaj
            if cid == "tanaj" and spanish and en in spanish:
                sp = spanish[en]
                vid = "es" if "es" not in vmeta else "es2"
                got = 0
                for lab, segs in units:
                    ch = sp.get(int(lab))
                    if ch:
                        top = max(ch)
                        segs[vid] = [ch.get(n, "") for n in range(1, top + 1)]
                        got += 1
                if got:
                    vmeta[vid] = {"n": SPA["title"], "l": SPA["lic"], "s": SPA["src"], "g": "es"}
            if cid == "talmud" and units and units[0][0] not in ("2a", "2b", "1a"):
                warn("Talmud: '%s' empieza en %s (se esperaba 2a)" % (en, units[0][0]))
            if cid == "talmud" and units and units[0][0] == "1a":
                warn("Talmud: '%s' empieza en 1a; revisar el desfase de numeración" % en)
            payload = {"id": wid, "c": cid, "es": label_es, "he": he, "en": en, "v": vmeta, "u": units}
            raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("\u2028", "\\u2028") \
                .replace("\u2029", "\\u2029")
            body = '__w(%s,%s);' % (json.dumps("%s/%s" % (cid, wid)), raw)
            h = hashlib.sha1(body.encode("utf-8")).hexdigest()[:10]
            rel = "data/%s/%s.%s.js" % (cid, wid, h)
            (outdata / cid).mkdir(parents=True, exist_ok=True)
            (outdata.parent / rel).write_text(body, encoding="utf-8")
            size = (outdata.parent / rel).stat().st_size
            if size > 60 * 1024 * 1024:
                warn("%s pesa %.0f MB (GitHub avisa a partir de 50 MB por archivo)" % (rel, size / 1048576))
            nunits += len(units)
            nsegs += sum(len(a) for _, s in units for a in s.values())
            groups.setdefault(gdir, []).append(dict(
                id=wid, es=label_es, he=he, en=en, n=len(units), f=rel, sz=size,
                l=sorted({m["g"] for m in vmeta.values()}, key=lambda x: "he en es fr".find(x)),
                o=(order, seq)))
    if not groups:
        return None
    # grupos con nombre
    glabel = {}
    if cid == "tanaj":
        glabel = {g[0]: (g[1], g[2]) for g in TANAJ_GROUPS}
        gorder = [g[0] for g in TANAJ_GROUPS]
    elif cid in ("mishna", "talmud"):
        glabel = {s[0]: (s[1], s[2]) for s in SEDARIM}
        gorder = [s[0] for s in SEDARIM]
    else:
        gorder = sorted(groups)
    out_groups = []
    for g in gorder + [g for g in groups if g not in gorder]:
        if g in groups:
            es_g, he_g = glabel.get(g, (g, ""))
            ws = sorted(groups[g], key=lambda w: (w["o"], w["id"]))
            for w in ws:
                w.pop("o")
            out_groups.append(dict(es=es_g, he=he_g, works=ws))
    report.append("  %s: %d obras, %d unidades, %d segmentos" % (
        cid, sum(len(g["works"]) for g in out_groups), nunits, nsegs))
    c = {k: cfg[k] for k in ("es", "he", "d", "unit", "units", "seg", "segs")}
    c.update(id=cid, groups=out_groups)
    return c, names


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--export", required=True, help="carpeta de Sefaria-Export (la que contiene json/)")
    ap.add_argument("--out", default=str(ROOT / "dist"))
    ap.add_argument("--cache", default=str(ROOT / ".cache"))
    ap.add_argument("--only", default="tanaj,mishna,talmud,zohar")
    ap.add_argument("--no-spanish", action="store_true", help="no descargar la Reina-Valera 1909 para el Tanaj")
    ap.add_argument("--strict", action="store_true", help="fallar si falta alguno de los cuatro corpus")
    a = ap.parse_args()

    export, out, cache = Path(a.export), Path(a.out), Path(a.cache)
    if not export.is_dir():
        sys.exit("No existe la carpeta de textos: %s" % export)
    if out.exists():
        shutil.rmtree(out)
    (out / "data").mkdir(parents=True)
    report = ["SEFARIM · informe de construcción · %s" % datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), ""]

    spanish = None
    wanted = [c for c in a.only.split(",") if c]
    if "tanaj" in wanted and not a.no_spanish:
        print("Descargando español libre (Reina-Valera 1909)…")
        try:
            spanish = fetch_spanish(cache / "helloao")
        except Exception as e:  # noqa: BLE001
            warn("No se pudo obtener el español libre: %s" % e)

    corpora, allnames, missing = [], {}, []
    for cid in wanted:
        print("Procesando %s…" % cid)
        res = build_corpus(cid, export, spanish, out / "data", report)
        if res is None:
            missing.append(cid)
            warn("No se encontraron textos libres para '%s'" % cid)
            continue
        corpora.append(res[0])
        for (t, lang), v in res[1].items():
            k = (t, v["lic"], v["src"], lang)
            allnames.setdefault(k, set()).add(cid)

    if a.strict and missing:
        sys.exit("Faltan corpus: %s" % ", ".join(missing))
    if not corpora:
        sys.exit("No se generó ningún texto. ¿La ruta --export es correcta?")

    src = [dict(t=k[0], l=k[1], u=k[2], g=k[3], c=sorted(v)) for k, v in sorted(allnames.items())]
    if spanish:
        src.append(dict(t=SPA["title"], l=SPA["lic"], u=SPA["src"], g="es", c=["tanaj"]))
    build_id = datetime.now(timezone.utc).strftime("%Y%m%d%H%M")
    idx = dict(build=build_id, corpora=corpora, src=src)
    idx_body = "__idx(%s);" % json.dumps(idx, ensure_ascii=False, separators=(",", ":"))
    idx_name = "data/index.%s.js" % hashlib.sha1(idx_body.encode("utf-8")).hexdigest()[:10]
    (out / idx_name).write_text(idx_body, encoding="utf-8")

    # estáticos
    for f in ("manifest.webmanifest", "icon-192.png", "icon-512.png", "icon-maskable-192.png",
              "icon-maskable-512.png", "favicon.svg"):
        if (ROOT / "src" / f).exists():
            shutil.copy(ROOT / "src" / f, out / f)
    (out / ".nojekyll").write_text("", encoding="utf-8")
    page = (ROOT / "src" / "index.html").read_text(encoding="utf-8")
    page = page.replace("__IDX__", idx_name).replace("__BUILD__", build_id)
    (out / "index.html").write_text(page, encoding="utf-8")

    data_files = sorted(str(p.relative_to(out)).replace(os.sep, "/") for p in (out / "data").rglob("*.js")
                        if p.name != Path(idx_name).name)
    shell = ["./", "./index.html", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png",
             "./icon-maskable-192.png", "./icon-maskable-512.png", "./favicon.svg",
             "./" + idx_name]
    sw = (ROOT / "src" / "sw.template.js").read_text(encoding="utf-8")
    sw = (sw.replace("__BUILD__", build_id).replace("__SHELL__", json.dumps(shell))
            .replace("__DATA__", json.dumps(["./" + f for f in data_files])))
    (out / "sw.js").write_text(sw, encoding="utf-8")

    total = sum((out / f).stat().st_size for f in data_files)
    report += ["", "Textos incluidos: %d archivos, %.1f MB sin comprimir" % (len(data_files), total / 1048576), ""]
    report.append("Versiones incluidas (todas de licencia libre):")
    for s in src:
        report.append("  - [%s] %s · %s · %s" % (s["g"], s["t"], s["l"], ", ".join(s["c"])))
    if SKIPPED:
        report += ["", "Versiones OMITIDAS por licencia no libre (NC, copyright…):"]
        for (t, l, g), works in sorted(SKIPPED.items()):
            report.append("  - [%s] %s · %s · %d obras" % (g, t, l, len(works)))
    if WARN:
        report += ["", "Avisos:"] + ["  ! " + w for w in WARN]
    (out / "build-report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))


if __name__ == "__main__":
    main()
