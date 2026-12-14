#!/usr/bin/env python3
"""Build locale blog indexes from one layout and the available translations."""
import html
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://www.sporadic.app"
LABELS = {
    "es": {"lang":"es-MX","store":"mx","title":"Blog","description":"Artículos sobre pausas de ejercicio, recordatorios para moverte y cómo incorporar más movimiento al día.","date":"Publicado","badge":"Descargar en el App Store","contact":"Contáctanos","privacy":"Política de privacidad","home":"Inicio","language":"Elige idioma"},
    "fr": {"lang":"fr-FR","store":"fr","title":"Blog","description":"Des articles sur les pauses actives, les rappels pour bouger et les façons d’intégrer plus de mouvement à la journée.","date":"Publié","badge":"Télécharger sur l’App Store","contact":"Nous contacter","privacy":"Politique de confidentialité","home":"Accueil","language":"Choisir la langue"},
    "ru": {"lang":"ru","store":"ru","title":"Блог","description":"Статьи о коротких упражнениях, напоминаниях о движении и о том, как больше двигаться в течение дня.","date":"Опубликовано","badge":"Загрузить в App Store","contact":"Связаться с нами","privacy":"Политика конфиденциальности","home":"Главная","language":"Выбрать язык"},
    "ar": {"lang":"ar-SA","store":"sa","title":"المدونة","description":"مقالات عن فترات التمرين القصيرة وتذكيرات الحركة وإضافة مزيد من النشاط إلى يومك.","date":"نُشر","badge":"نزّل من App Store","contact":"تواصل معنا","privacy":"سياسة الخصوصية","home":"الرئيسية","language":"اختر اللغة"},
}

def read_content(path):
    raw = path.read_text()
    match = re.search(r"<!--meta(.*?)-->", raw, re.S)
    return json.loads(match.group(1))

def main():
    template = (ROOT / "templates/blog-index.html").read_text()
    for locale, labels in LABELS.items():
        posts = []
        for path in sorted((ROOT / "blog-content" / locale).glob("*.html")):
            meta = read_content(path)
            posts.append(meta)
        posts.sort(key=lambda item: item.get("published", ""), reverse=True)
        canonical = f"{SITE}/{locale}/blog/"
        variants = [("en", f"{SITE}/blog/")] + [
            ("es-MX" if code == "es" else "fr-FR" if code == "fr" else "ar-SA" if code == "ar" else code,
             f"{SITE}/{code}/blog/") for code in LABELS
        ]
        alternates = "\n".join(f'  <link rel="alternate" hreflang="{lang}" href="{href}">' for lang, href in variants)
        alternates += f'\n  <link rel="alternate" hreflang="x-default" href="{SITE}/blog/">'
        cards = []
        schema = []
        for post in posts:
            slug = html.escape(post["slug"], quote=True)
            title = html.escape(post["title"])
            desc = html.escape(post["description"])
            published = post["published"]
            try:
                dt = date.fromisoformat(published)
                month_names = {
                    "es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
                    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
                    "ru": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
                    "ar": ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"],
                }
                date_text = f"{dt.day} {month_names[locale][dt.month - 1]} {dt.year}"
            except ValueError:
                date_text = published
            cards.append(f'        <li><a href="{slug}/">\n          <h2>{title}</h2>\n          <p>{desc}</p>\n          <time datetime="{published}">{labels["date"]} {date_text}</time>\n        </a></li>')
            schema.append({"@type":"BlogPosting","headline":post["title"],"description":post["description"],"url":f"{SITE}/{locale}/blog/{slug}/","datePublished":published})
        graph = {"@context":"https://schema.org","@type":"Blog","name":labels["title"],"description":labels["description"],"url":canonical,"blogPost":schema}
        page = template
        values = {"LANG":labels["lang"],"DIR":' dir="rtl"' if locale=="ar" else "","TITLE":labels["title"],"DESCRIPTION":labels["description"],"CANONICAL":canonical,"ALTERNATES":alternates,"JSONLD":json.dumps(graph,ensure_ascii=False),"HEADING":labels["title"],"POSTS":"\n".join(cards),"STORE":labels["store"],"BADGE":labels["badge"],"BADGE_SRC":f"../../images/app-store-badge-{locale}.svg" if locale in ("es", "fr", "ru") else "../../images/app-store-badge.svg","CONTACT":labels["contact"],"PRIVACY":labels["privacy"],"LOCALE":locale,"HOME":labels["home"],"LANGUAGE_LABEL":labels["language"]}
        for key, value in values.items():
            page = page.replace("{{"+key+"}}", value)
        out = ROOT / locale / "blog" / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page)

    # Keep the canonical English index connected to every localized index.
    english = ROOT / "blog" / "index.html"
    source = english.read_text()
    source = re.sub(r"\n?\s*<!-- localized hreflang:begin -->.*?<!-- localized hreflang:end -->", "", source, flags=re.S)
    source = re.sub(r"\n?\s*<link rel=\"alternate\" hreflang=\"[^\"]+\" href=\"https://www\.sporadic\.app/(?:es|fr|ru|ar)/blog/\">", "", source)
    source = re.sub(r"\n?\s*<link rel=\"alternate\" hreflang=\"x-default\" href=\"https://www\.sporadic\.app/blog/\">", "", source)
    tags = "\n".join(f'  <link rel="alternate" hreflang="{("es-MX" if code == "es" else "fr-FR" if code == "fr" else "ar-SA" if code == "ar" else code)}" href="{SITE}/{code}/blog/">' for code in LABELS)
    tags = '<!-- localized hreflang:begin -->\n' + tags + f'\n  <link rel="alternate" hreflang="x-default" href="{SITE}/blog/">\n  <!-- localized hreflang:end -->'
    source = re.sub(r'(  <link rel="canonical" href="https://www\.sporadic\.app/blog/">)', lambda m: m.group(1) + '\n' + tags, source, count=1)
    english.write_text(source)

if __name__ == "__main__":
    main()
