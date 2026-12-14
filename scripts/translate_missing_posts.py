#!/usr/bin/env python3
"""Create locale source fragments for every untranslated public blog post.

Uses Google's public HTML translation endpoint on public article text, in small
batches. The original HTML tags/links remain in place; only text nodes and
article metadata are translated. Existing hand-written locale drafts are kept.
"""
import html
import json
import re
import subprocess
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DRAFTS = ROOT.parent / "blog-drafts"
ENDPOINT = "https://translate.google.com/translate_a/single"
LOCALES = {
    "es": {"lang":"es-MX","store":"mx","blog":"Blog","sources":"Fuentes","published":"Publicado","role":"Propietario e ingeniero de software","privacy":"Política de privacidad","movement":"Movimiento en el trabajo","contact":"Contáctanos","language":"Elige idioma","badge":"Descargar en el App Store"},
    "fr": {"lang":"fr-FR","store":"fr","blog":"Blog","sources":"Sources","published":"Publié","role":"Propriétaire et ingénieur logiciel","privacy":"Politique de confidentialité","movement":"Bouger au travail","contact":"Nous contacter","language":"Choisir la langue","badge":"Télécharger sur l’App Store"},
    "ru": {"lang":"ru","store":"ru","blog":"Блог","sources":"Источники","published":"Опубликовано","role":"Владелец и разработчик","privacy":"Политика конфиденциальности","movement":"Движение на работе","contact":"Связаться с нами","language":"Выбрать язык","badge":"Загрузить в App Store"},
    "ar": {"lang":"ar-SA","store":"sa","blog":"المدونة","sources":"المصادر","published":"نُشر","role":"المالك ومهندس البرمجيات","privacy":"سياسة الخصوصية","movement":"الحركة في العمل","contact":"تواصل معنا","language":"اختر اللغة","badge":"نزّل من App Store"},
}

class FragmentParser(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.parts = []
        self.feed(source)
    def handle_starttag(self, tag, attrs): self.parts.append(("raw", self.get_starttag_text()))
    def handle_startendtag(self, tag, attrs): self.parts.append(("raw", self.get_starttag_text()))
    def handle_endtag(self, tag): self.parts.append(("raw", f"</{tag}>"))
    def handle_data(self, data): self.parts.append(("text", data))
    def handle_entityref(self, name): self.parts.append(("raw", f"&{name};"))
    def handle_charref(self, name): self.parts.append(("raw", f"&#{name};"))
    def handle_comment(self, data): self.parts.append(("raw", f"<!--{data}-->"))
    def handle_decl(self, decl): self.parts.append(("raw", f"<!{decl}>"))


def translate_batch(texts, target):
    # Google sometimes normalizes punctuation inside its returned source
    # segments (for example straight quotes to curly quotes), making the
    # batched response impossible to map back to the original HTML nodes.
    # Retrying each text node separately is slower, but keeps every translated
    # string attached to the correct node and avoids silently dropping text.
    if len(texts) > 1:
        try:
            return translate_batch_fast(texts, target)
        except Exception:
            return [translate_batch([text], target)[0] for text in texts]
    return translate_batch_fast(texts, target)


def translate_batch_fast(texts, target):
    query = "".join(f"<p>{html.escape(text, quote=False)}</p>" for text in texts)
    last_error = None
    for attempt in range(4):
        try:
            host = ENDPOINT if attempt % 2 == 0 else "https://translate.googleapis.com/translate_a/single"
            command = ["curl", "--get", "--fail", "--silent", "--show-error", "--max-time", "30"]
            for key, value in (("client", "gtx"), ("sl", "en"), ("tl", target), ("dt", "t"), ("format", "html"), ("q", query)):
                command.extend(["--data-urlencode", f"{key}={value}"])
            command.append(host)
            completed = subprocess.run(command, check=True, capture_output=True, text=True)
            data = json.loads(completed.stdout)
            segments = data[0] or []
            if len(texts) == 1:
                return ["".join(str(segment[0]) for segment in segments if segment and segment[0])]
            if len(segments) == len(texts):
                return [str(segment[0]) for segment in segments]
            grouped = [[] for _ in texts]
            last_positions = [-1 for _ in texts]
            for segment in segments:
                translated = str(segment[0]) if segment and segment[0] is not None else ""
                original = str(segment[1]) if len(segment) > 1 and segment[1] is not None else ""
                candidates = [i for i, text in enumerate(texts) if original and original in text]
                if not candidates:
                    raise ValueError(f"could not map translated segment: {original!r}")
                index = next((i for i in candidates if texts[i].find(original, last_positions[i] + 1) >= 0), candidates[0])
                position = texts[index].find(original, last_positions[index] + 1)
                if position < 0: position = texts[index].find(original)
                grouped[index].append((position, position + len(original), translated))
                last_positions[index] = position + len(original) - 1
            results = []
            for text, parts in zip(texts, grouped):
                parts.sort(key=lambda item: item[0])
                output, previous_end = "", 0
                for start, end, translated in parts:
                    gap = text[previous_end:start]
                    if output and gap.isspace(): output += " "
                    output += translated
                    previous_end = end
                results.append(output)
            if any(not result for result in results):
                raise ValueError("translation response did not cover every input text")
            return results
        except Exception as error:
            last_error = error
            time.sleep(min(120.0, 15.0 * (2 ** attempt)))
    raise RuntimeError(f"translation request failed for {target}: {last_error}")


def translate_fragment(source, target):
    parser = FragmentParser(source)
    indices = [i for i, (kind, value) in enumerate(parser.parts) if kind == "text" and value.strip()]
    batches, current, size = [], [], 0
    for index in indices:
        length = len(parser.parts[index][1])
        if current and size + length > 2800:
            batches.append(current); current=[]; size=0
        current.append(index); size += length
    if current: batches.append(current)
    for batch in batches:
        translated = translate_batch([parser.parts[index][1] for index in batch], target)
        for index, value in zip(batch, translated):
            parser.parts[index] = ("text", value)
        time.sleep(0.5)
    return "".join(html.escape(value, quote=False) if kind == "text" else value for kind, value in parser.parts)


def read_source(path):
    raw = path.read_text()
    match = re.search(r"<!--meta(.*?)-->", raw, re.S)
    return json.loads(match.group(1)), raw.split("-->", 1)[1].strip()


def main():
    sources = sorted(DRAFTS.glob("*.html"))
    requested = set(sys.argv[1:])
    sources = [p for p in sources if (ROOT / "blog" / p.stem / "index.html").exists() and (not requested or p.stem in requested)]
    for source in sources:
        source_meta, body = read_source(source)
        slug = source_meta["slug"]
        for locale, labels in LOCALES.items():
            target_file = ROOT / "blog-content" / locale / f"{slug}.html"
            if target_file.exists():
                continue
            meta = dict(source_meta)
            plain_keys = [key for key in ("title", "seo_title", "description", "eyebrow") if meta.get(key)]
            if plain_keys:
                translated_fields = translate_batch([meta[key] for key in plain_keys], locale)
                for key, value in zip(plain_keys, translated_fields):
                    meta[key] = value
            if meta.get("answer"):
                meta["answer"] = translate_fragment(meta["answer"], locale)
            meta.update({"locale":locale,"html_lang":labels["lang"],"store":labels["store"],"draft":False,
                         "blog_label":labels["blog"],"sources_label":labels["sources"],"published_label":labels["published"],
                         "author_role":labels["role"],"privacy_label":labels["privacy"],"movement_label":labels["movement"],
                         "contact_label":labels["contact"],"language_label":labels["language"],"store_badge":labels["badge"]})
            if locale == "ar": meta["rtl"] = True
            translated_body = translate_fragment(body, locale)
            translated_body = translated_body.replace('src="../../images/', 'src="../../../images/')
            translated_body = translated_body.replace('href="../', 'href="../../')
            translated_body = translated_body.replace('href="../../movement-at-work/', 'href="../../../movement-at-work/')
            badge_alt = {"es":"Descargar en el App Store", "fr":"Télécharger sur l’App Store", "ru":"Загрузить в App Store", "ar":"نزّل من App Store"}[locale]
            translated_body = re.sub(r'alt="(?:Download Sporadic on the App Store|Download on the App Store)"', f'alt="{badge_alt}"', translated_body)
            if locale in ("es", "fr", "ru"):
                translated_body = translated_body.replace("../../../images/app-store-badge.svg", f"../../../images/app-store-badge-{locale}.svg")
            target_file.parent.mkdir(parents=True, exist_ok=True)
            target_file.write_text("<!--meta\n" + json.dumps(meta, ensure_ascii=False, indent=2) + "\n-->\n" + translated_body + "\n")
            print(f"Translated {slug} -> {locale}", flush=True)

if __name__ == "__main__":
    main()
