#!/usr/bin/env python3
"""Render translated draft fragments with the shared blog article builder.

Translation sources live in blog-content/<locale>/<slug>.html. Each has a JSON
meta block and an HTML body, matching blog-drafts' source format. English
metadata supplies publication dates and citations so translations stay aligned.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT.parent
DRAFTS = PARENT / "blog-drafts"
BUILDER = DRAFTS / "build_post.py"


def parse_source(path: Path):
    raw = path.read_text()
    meta_match = re.search(r"<!--meta(.*?)-->", raw, re.S)
    if not meta_match:
        raise ValueError(f"Missing metadata block in {path}")
    meta = json.loads(meta_match.group(1))
    return meta, raw.split("-->", 1)[1].strip()


def main():
    selected = sorted(set(sys.argv[1:] or [p.stem for locale in ("es", "fr", "ru", "ar")
                                               for p in (ROOT / "blog-content" / locale).glob("*.html")]))
    rendered = set()
    for locale in ("es", "fr", "ru", "ar"):
        for slug in selected:
            translation = ROOT / "blog-content" / locale / f"{slug}.html"
            if not translation.exists():
                continue
            translated_meta, body = parse_source(translation)
            if locale in ("es", "fr", "ru"):
                body = body.replace("../../../images/app-store-badge.svg", f"../../../images/app-store-badge-{locale}.svg")
            # Sibling posts live one level up. "../../<slug>/" resolves to /<locale>/<slug>/, a 404.
            body = re.sub(r'href="\.\./\.\./([a-z0-9-]+)/"',
                          lambda m: f'href="../{m[1]}/"' if (DRAFTS / f"{m[1]}.html").exists() else m[0], body)
            source_path = DRAFTS / f"{slug}.html"
            source_meta, _ = parse_source(source_path)
            meta = {**source_meta, **translated_meta, "locale": locale, "draft": False}
            meta.setdefault("published_label", {"es":"Publicado", "fr":"Publié", "ru":"Опубликовано", "ar":"نُشر"}[locale])
            meta.setdefault("author_role", {"es":"Propietario e ingeniero de software", "fr":"Propriétaire et ingénieur logiciel", "ru":"Владелец и разработчик", "ar":"المالك ومهندس البرمجيات"}[locale])
            meta.setdefault("language_label", {"es":"Elige idioma", "fr":"Choisir la langue", "ru":"Выбрать язык", "ar":"اختر اللغة"}[locale])
            content = "<!--meta\n" + json.dumps(meta, ensure_ascii=False, indent=2) + "\n-->\n" + body + "\n"
            generated_source = DRAFTS / "locales" / locale / f"{slug}.html"
            generated_source.parent.mkdir(parents=True, exist_ok=True)
            generated_source.write_text(content)
            subprocess.run([sys.executable, str(BUILDER), str(generated_source)], check=True)
            rendered.add(slug)
    # Rebuild the English counterparts so their hreflang clusters include each
    # translation that is now available.
    for slug in sorted(rendered):
        subprocess.run([sys.executable, str(BUILDER), str(DRAFTS / f"{slug}.html")], check=True)


if __name__ == "__main__":
    main()
