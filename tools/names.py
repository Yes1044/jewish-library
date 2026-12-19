# -*- coding: utf-8 -*-
"""Nombres en español y hebreo, y orden canónico, de los libros.
Las claves son los títulos de Sefaria (en inglés); lo que no esté aquí se
muestra con su título original, así que nada se pierde si Sefaria usa otra grafía."""
import re


def key(s):
    """Clave de comparación: minúsculas y solo letras/números."""
    return re.sub(r"[^a-z0-9]", "", s.lower())


def slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s or "x"


# (título Sefaria, español, hebreo)
TANAJ_GROUPS = [
    ("Torah", "Torá", "תורה", [
        ("Genesis", "Génesis", "בראשית"), ("Exodus", "Éxodo", "שמות"),
        ("Leviticus", "Levítico", "ויקרא"), ("Numbers", "Números", "במדבר"),
        ("Deuteronomy", "Deuteronomio", "דברים")]),
    ("Prophets", "Nevi’im · Profetas", "נביאים", [
        ("Joshua", "Josué", "יהושע"), ("Judges", "Jueces", "שופטים"),
        ("I Samuel", "1 Samuel", "שמואל א"), ("II Samuel", "2 Samuel", "שמואל ב"),
        ("I Kings", "1 Reyes", "מלכים א"), ("II Kings", "2 Reyes", "מלכים ב"),
        ("Isaiah", "Isaías", "ישעיהו"), ("Jeremiah", "Jeremías", "ירמיהו"),
        ("Ezekiel", "Ezequiel", "יחזקאל"), ("Hosea", "Oseas", "הושע"),
        ("Joel", "Joel", "יואל"), ("Amos", "Amós", "עמוס"),
        ("Obadiah", "Abdías", "עובדיה"), ("Jonah", "Jonás", "יונה"),
        ("Micah", "Miqueas", "מיכה"), ("Nahum", "Nahúm", "נחום"),
        ("Habakkuk", "Habacuc", "חבקוק"), ("Zephaniah", "Sofonías", "צפניה"),
        ("Haggai", "Ageo", "חגי"), ("Zechariah", "Zacarías", "זכריה"),
        ("Malachi", "Malaquías", "מלאכי")]),
    ("Writings", "Ketuvim · Escritos", "כתובים", [
        ("Psalms", "Salmos", "תהילים"), ("Proverbs", "Proverbios", "משלי"),
        ("Job", "Job", "איוב"), ("Song of Songs", "Cantar de los Cantares", "שיר השירים"),
        ("Ruth", "Rut", "רות"), ("Lamentations", "Lamentaciones", "איכה"),
        ("Ecclesiastes", "Eclesiastés (Qohélet)", "קהלת"), ("Esther", "Ester", "אסתר"),
        ("Daniel", "Daniel", "דניאל"), ("Ezra", "Esdras", "עזרא"),
        ("Nehemiah", "Nehemías", "נחמיה"), ("I Chronicles", "1 Crónicas", "דברי הימים א"),
        ("II Chronicles", "2 Crónicas", "דברי הימים ב")]),
]

# Órdenes de la Mishná/Talmud: (dir Sefaria, español, hebreo, [tratados])
_T = lambda en, es, he: (en, es, he)
SEDARIM = [
    ("Seder Zeraim", "Zeraim · Semillas", "זרעים", [
        _T("Berakhot", "Berajot", "ברכות"), _T("Peah", "Peá", "פאה"), _T("Demai", "Demai", "דמאי"),
        _T("Kilayim", "Kilayim", "כלאים"), _T("Sheviit", "Sheviit", "שביעית"),
        _T("Terumot", "Terumot", "תרומות"), _T("Maasrot", "Maaserot", "מעשרות"),
        _T("Maaser Sheni", "Maaser Sheni", "מעשר שני"), _T("Challah", "Jalá", "חלה"),
        _T("Orlah", "Orlá", "ערלה"), _T("Bikkurim", "Bikurim", "ביכורים")]),
    ("Seder Moed", "Moed · Festividades", "מועד", [
        _T("Shabbat", "Shabat", "שבת"), _T("Eruvin", "Eruvín", "עירובין"),
        _T("Pesachim", "Pesajim", "פסחים"), _T("Shekalim", "Shekalim", "שקלים"),
        _T("Yoma", "Yomá", "יומא"), _T("Sukkah", "Sucá", "סוכה"), _T("Beitzah", "Betzá", "ביצה"),
        _T("Rosh Hashanah", "Rosh Hashaná", "ראש השנה"), _T("Taanit", "Taanit", "תענית"),
        _T("Megillah", "Megilá", "מגילה"), _T("Moed Katan", "Moed Katán", "מועד קטן"),
        _T("Chagigah", "Jagigá", "חגיגה")]),
    ("Seder Nashim", "Nashim · Mujeres", "נשים", [
        _T("Yevamot", "Yebamot", "יבמות"), _T("Ketubot", "Ketubot", "כתובות"),
        _T("Nedarim", "Nedarim", "נדרים"), _T("Nazir", "Nazir", "נזיר"), _T("Sotah", "Sotá", "סוטה"),
        _T("Gittin", "Guitín", "גיטין"), _T("Kiddushin", "Kidushín", "קידושין")]),
    ("Seder Nezikin", "Nezikín · Daños", "נזיקין", [
        _T("Bava Kamma", "Bavá Kamá", "בבא קמא"), _T("Bava Metzia", "Bavá Metziá", "בבא מציעא"),
        _T("Bava Batra", "Bavá Batrá", "בבא בתרא"), _T("Sanhedrin", "Sanedrín", "סנהדרין"),
        _T("Makkot", "Makot", "מכות"), _T("Shevuot", "Shevuot", "שבועות"),
        _T("Eduyot", "Eduyot", "עדויות"), _T("Avodah Zarah", "Avodá Zará", "עבודה זרה"),
        _T("Avot", "Avot (Pirké Avot)", "אבות"), _T("Horayot", "Horayot", "הוריות")]),
    ("Seder Kodashim", "Kodashim · Cosas sagradas", "קדשים", [
        _T("Zevachim", "Zevajim", "זבחים"), _T("Menachot", "Menajot", "מנחות"),
        _T("Chullin", "Julín", "חולין"), _T("Bekhorot", "Bejorot", "בכורות"),
        _T("Arakhin", "Arajín", "ערכין"), _T("Temurah", "Temurá", "תמורה"),
        _T("Keritot", "Keritot", "כריתות"), _T("Meilah", "Meilá", "מעילה"),
        _T("Tamid", "Tamid", "תמיד"), _T("Middot", "Midot", "מידות"), _T("Kinnim", "Kinim", "קינים")]),
    ("Seder Tahorot", "Tohorot · Purezas", "טהרות", [
        _T("Kelim", "Kelim", "כלים"), _T("Oholot", "Ohalot", "אהלות"), _T("Negaim", "Negaim", "נגעים"),
        _T("Parah", "Pará", "פרה"), _T("Tahorot", "Tohorot", "טהרות"), _T("Mikvaot", "Mikvaot", "מקואות"),
        _T("Niddah", "Nidá", "נדה"), _T("Makhshirin", "Majshirín", "מכשירין"), _T("Zavim", "Zabim", "זבים"),
        _T("Tevul Yom", "Tebul Yom", "טבול יום"), _T("Yadayim", "Yadayim", "ידיים"),
        _T("Oktzin", "Uktzín", "עוקצין")]),
]

ZOHAR_KEYS = {
    "foreword": "Prólogo",
    "hakdamatseferhazohar": "Introducción (Hakdamat Sefer ha-Zohar)",
    "zohar": "Zohar",
    "zoharchadash": "Zohar Jadash",
    "tikkuneizohar": "Tikunei ha-Zohar",
    "tikkunezohar": "Tikunei ha-Zohar",
}

ZOHAR_HE = {"zohar": "זוהר", "zoharchadash": "זוהר חדש", "tikkuneizohar": "תיקוני זוהר", "tikkunezohar": "תיקוני זוהר"}

CORPORA = {
    "tanaj": dict(
        es="Tanaj", he="תנ״ך",
        d="La Biblia hebrea: Torá, Nevi’im (Profetas) y Ketuvim (Escritos). Treinta y nueve libros en la numeración "
          "habitual (veinticuatro en el conteo tradicional, que agrupa Samuel, Reyes, Crónicas y los Doce Profetas).",
        unit="Capítulo", units="Capítulos", seg="versículo", segs="versículos", addr="int"),
    "mishna": dict(
        es="Mishná", he="משנה",
        d="La primera gran compilación escrita de la ley oral judía, redactada hacia el año 200 e. c. y ordenada "
          "en seis órdenes (sedarim) y sesenta y tres tratados.",
        unit="Capítulo", units="Capítulos", seg="mishná", segs="mishnayot", addr="int"),
    "talmud": dict(
        es="Talmud de Babilonia", he="תלמוד בבלי",
        d="El Talmud Bavlí: la Mishná con la discusión de la Guemará, en treinta y siete tratados. Se cita por folio "
          "(daf) y cara (a/b), como en la edición de Vilna.",
        unit="Folio", units="Folios", seg="línea", segs="líneas", addr="talmud"),
    "zohar": dict(
        es="Zohar", he="זוהר",
        d="La obra central de la Cábala: comentario místico a la Torá, en arameo. La tradición la atribuye a Rabí "
          "Shimón bar Yojai; la crítica moderna, a Moisés de León (siglo XIII).",
        unit="Folio", units="Folios", seg="párrafo", segs="párrafos", addr="talmud"),
}
