#!/usr/bin/env python3
"""Append localized home, blog index, and translated article URLs to sitemap."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SITEMAP = ROOT / "sitemap.xml"
SITE = "https://www.sporadic.app"


def main():
    source = SITEMAP.read_text()
    source = re.sub(r'\n  <!-- localized generated URLs:begin -->.*?<!-- localized generated URLs:end -->\n', '\n', source, flags=re.S)
    entries = []
    for locale in ("es", "fr", "ru", "ar"):
        entries.append(f'  <url><loc>{SITE}/{locale}/</loc><priority>0.8</priority></url>')
        blog_index = ROOT / locale / "blog" / "index.html"
        if blog_index.exists():
            entries.append(f'  <url><loc>{SITE}/{locale}/blog/</loc><priority>0.6</priority></url>')
        for post in sorted((ROOT / locale / "blog").glob("*/index.html")) if (ROOT / locale / "blog").exists() else []:
            slug = post.parent.name
            entries.append(f'  <url><loc>{SITE}/{locale}/blog/{slug}/</loc><priority>0.7</priority></url>')
    block = '\n  <!-- localized generated URLs:begin -->\n' + '\n'.join(entries) + '\n  <!-- localized generated URLs:end -->\n'
    SITEMAP.write_text(source.replace('</urlset>', block + '</urlset>'))

if __name__ == "__main__":
    main()
