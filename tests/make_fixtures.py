# -*- coding: utf-8 -*-
"""Genera una mini copia de Sefaria-Export con el MISMO formato de carpetas que el real,
para probar el constructor y la app sin internet. Los textos en inglés son marcadores de prueba."""
import json, sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "fixtures") / "json"


def put(path, version, lang, lic, text, title, prio=None, src="https://example.org/fixture"):
    f = root / path / lang / (version + ".json")
    f.parent.mkdir(parents=True, exist_ok=True)
    d = dict(title=title, language=lang[:2].lower(), versionTitle=version, versionSource=src, license=lic, text=text)
    if prio is not None:
        d["priority"] = prio
    f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")


# ---- Tanaj
put("Tanakh/Torah/Genesis", "Miqra according to the Masorah", "Hebrew", "Public Domain", [
    ["בְּרֵאשִׁית בָּרָא אֱלֹהִים אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ׃",
     "וְהָאָרֶץ הָיְתָה תֹהוּ וָבֹהוּ וְחֹשֶׁךְ עַל־פְּנֵי תְהוֹם וְרוּחַ אֱלֹהִים מְרַחֶפֶת עַל־פְּנֵי הַמָּיִם׃",
     "וַיֹּאמֶר אֱלֹהִים יְהִי אוֹר וַיְהִי־אוֹר׃"],
    ["וַיְכֻלּוּ הַשָּׁמַיִם וְהָאָרֶץ וְכָל־צְבָאָם׃"]], "Genesis")
put("Tanakh/Torah/Genesis", "The Holy Scriptures - A New Translation (JPS 1917)", "English", "Public Domain", [
    ["In the beginning God created the heaven and the earth.",
     "Now the earth was unformed and void, and darkness was upon the face of the deep; and the spirit of God hovered over the face of the waters.",
     "And God said: 'Let there be light.' And there was light."],
    ["And the heaven and the earth were finished, and all the host of them.<sup class=\"footnote-marker\">a</sup><i class=\"footnote\">nota que debe desaparecer</i> <b>Fish &amp; fowl</b><br>línea"]],
    "Genesis", prio=5)
put("Tanakh/Torah/Genesis", "The Koren Jerusalem Bible", "English", "CC-BY-NC", [["NC-TEXT-MUST-NOT-APPEAR"]], "Genesis", prio=9)
put("Tanakh/Torah/Genesis", "Texto con copyright", "English", "Copyright: Someone", [["COPYRIGHT-TEXT-MUST-NOT-APPEAR"]], "Genesis")
put("Tanakh/Writings/Psalms", "Miqra according to the Masorah", "Hebrew", "Public Domain", [
    ["אַשְׁרֵי־הָאִישׁ אֲשֶׁר לֹא הָלַךְ בַּעֲצַת רְשָׁעִים"], ["לָמָּה רָגְשׁוּ גוֹיִם וּלְאֻמִּים יֶהְגּוּ־רִיק׃"]], "Psalms")
put("Tanakh/Writings/Psalms", "JPS 1917", "English", "Public Domain", [
    ["Happy is the man that hath not walked in the counsel of the wicked."],
    ["Why are the nations in an uproar, and why do the peoples mutter in vain?"]], "Psalms")
# Un libro de otra categoría que NO debe entrar
put("Tanakh/Targum/Targum Jonathan", "x", "Hebrew", "Public Domain", [["no"]], "Targum Jonathan")

# ---- Mishná
put("Mishnah/Seder Zeraim/Mishnah Berakhot", "Mishnah, Vilna", "Hebrew", "Public Domain", [
    ["מֵאֵימָתַי קוֹרִין אֶת שְׁמַע בָּעַרְבִית", "מִשָּׁעָה שֶׁהַכֹּהֲנִים נִכְנָסִים לֶאֱכֹל בִּתְרוּמָתָן"],
    ["בַּשַּׁחַר מֵאֵימָתַי"]], "Mishnah Berakhot")
put("Mishnah/Seder Zeraim/Mishnah Berakhot", "Fixture Translation (CC-BY-SA)", "English", "CC-BY-SA", [
    ["From when may one recite the Shema in the evening?", "From the time the priests enter to eat their terumah."], []],
    "Mishnah Berakhot")
put("Mishnah/Seder Nezikin/Mishnah Avot", "Mishnah, Vilna", "Hebrew", "Public Domain", [
    ["משֶׁה קִבֵּל תּוֹרָה מִסִּינַי וּמְסָרָהּ לִיהוֹשֻׁעַ"]], "Mishnah Avot")
put("Mishnah/Seder Nezikin/Mishnah Avot", "Mishnah Yomit (CC-BY-NC)", "English", "CC-BY-NC", [["NC-TEXT-MUST-NOT-APPEAR"]], "Mishnah Avot")

# ---- Talmud Bavli (índice 0 = 1a, 1 = 1b, 2 = 2a …)
put("Talmud/Bavli/Seder Zeraim/Berakhot", "Wikisource Talmud Bavli", "Hebrew", "CC-BY-SA", [
    [], [], ["מאימתי קורין את שמע בערבית", "משעה שהכהנים נכנסין לאכול בתרומתן"],
    ["תנא דבי רבי ישמעאל", "אמר רב יהודה"]], "Berakhot")
put("Talmud/Bavli/Seder Zeraim/Berakhot", "Fixture Translation (PD)", "English", "Public Domain", [
    [], [], ["From what time may one recite the Shema in the evening?", "From when the priests enter to eat terumah."], []],
    "Berakhot")
put("Talmud/Bavli/Seder Zeraim/Berakhot", "William Davidson Edition (CC-BY-NC)", "English", "CC-BY-NC", [[], [], ["NC-TEXT-MUST-NOT-APPEAR"]], "Berakhot")

# ---- Zohar (obra compleja: dict con nodo por defecto "" de 3 niveles volumen/folio/párrafo)
put("Kabbalah/Zohar/Zohar", "Zohar, Vilna (fixture)", "Hebrew", "Public Domain", {
    "Foreword": ["הקדמה ראשונה", "הקדמה שנייה"],
    "": [
        [["פסקה 1 של 1א"], ["פסקה 1 של 1ב"], ["פסקה 1 של 2א", "פסקה 2 של 2א"]],
        [["כרך שני פסקה"]]]}, "Zohar")
put("Kabbalah/Zohar/Zohar", "Fixture Translation (CC0)", "English", "CC0", {
    "Foreword": ["First foreword", "Second foreword"],
    "": [[["Paragraph 1 of 1a"], [], ["Paragraph 1 of 2a"]]]}, "Zohar")
print("fixtures en", root)
