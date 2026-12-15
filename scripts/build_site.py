#!/usr/bin/env python3
"""Build the home pages from one shared layout and locale data."""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "templates" / "home.html"
LOCALES = ROOT / "locales"
SITE = "https://www.sporadic.app"


def replace_text(source: str, old: str, new: str) -> str:
    """Replace a visible phrase while allowing the template's line wrapping."""
    parts = [re.escape(part) for part in re.split(r"\s+", old.strip()) if part]
    pattern = r"\s+".join(parts)
    result, count = re.subn(pattern, lambda _: new, source)
    if count < 1:
        raise ValueError(f"Template phrase not found: {old!r}")
    return result


def localized_gallery(locale: str, gallery: dict) -> str:
    """The homepage gallery, built from a locale's translated App Store screenshots."""
    title = html.escape(gallery["title"], quote=True)
    images = "\n".join(
        f'        <img src="images/gallery/{locale}/{index:02d}.jpg" width="560" height="1218" '
        f'loading="{"eager" if index == 1 else "lazy"}" alt="{html.escape(alt, quote=True)}">'
        for index, alt in enumerate(gallery["alts"], start=1)
    )
    return (
        '    <section class="gallery">\n'
        '      <div class="wrap">\n'
        f'        <h2>{title}</h2>\n'
        f'        <p class="section__lede">{html.escape(gallery["lede"])}</p>\n'
        '      </div>\n'
        f'      <div class="gallery__rail" role="region" aria-label="{title}" tabindex="0">\n'
        f'{images}\n'
        '      </div>\n'
        '    </section>\n'
    )


def build(locale: str) -> None:
    data = json.loads((LOCALES / f"{locale}.json").read_text())
    page = BASE.read_text()
    lang = data['htmlLang']
    page = page.replace('<html lang="en">', f'<html lang="{lang}"' + (' dir="rtl">' if data.get('rtl') else '>'))

    # Translate only content strings. All layout and semantic markup comes from the shared template.
    for english, translated in data["text"].items():
        page = replace_text(page, english, translated)

    page = re.sub(r'<title>.*?</title>', f'<title>{html.escape(data["title"])}</title>', page, count=1, flags=re.S)
    page = re.sub(r'<meta content="[^"]+" name="description">',
                  f'<meta content="{html.escape(data["description"], quote=True)}" name="description">', page, count=1)
    locale_url = f'{SITE}/{locale}/' if locale != 'en' else f'{SITE}/'
    page = page.replace('href="https://www.sporadic.app/">\n  <link rel="alternate"',
                        f'href="{locale_url}">\n  <link rel="alternate"', 1)
    page = page.replace('content="https://www.sporadic.app/" property="og:url"',
                        f'content="{locale_url}" property="og:url"')
    page = page.replace('content="Sporadic: Fitness Challenges" property="og:title"',
                        f'content="{html.escape(data["shareTitle"], quote=True)}" property="og:title"')
    page = page.replace('content="Sporadic: Fitness Challenges" name="twitter:title"',
                        f'content="{html.escape(data["shareTitle"], quote=True)}" name="twitter:title"')
    page = re.sub(r'<meta content="[^"]+" property="og:description">',
                  f'<meta content="{html.escape(data["description"], quote=True)}" property="og:description">', page, count=1)
    page = re.sub(r'<meta content="[^"]+" name="twitter:description">',
                  f'<meta content="{html.escape(data["description"], quote=True)}" name="twitter:description">', page, count=1)

    if locale != 'en':
        # Swap the English gallery for this locale's translated screenshots.
        page = re.sub(r'\n\s*<section class="gallery">.*?</section>\n', '\n' + localized_gallery(locale, data["gallery"]), page, count=1, flags=re.S)
        page = page.replace('href="css/', 'href="../css/').replace('href="images/', 'href="../images/')
        page = page.replace('src="images/', 'src="../images/').replace('src="js/', 'src="../js/')
        badge = f"../images/app-store-badge-{locale}.svg" if locale in ("es", "fr", "ru") else "../images/app-store-badge.svg"
        page = page.replace('src="../images/app-store-badge.svg"', f'src="{badge}"')
        page = page.replace('href="privacy-policy.html"', 'href="../privacy-policy.html"')
        page = page.replace('href="blog/"', 'href="blog/"').replace('href="movement-at-work/"', 'href="../movement-at-work/"')
    page = page.replace('https://apps.apple.com/us/app/sporadic/id1574130060',
                        f'https://apps.apple.com/{data["store"]}/app/sporadic/id1574130060')
    output = (ROOT / locale / "index.html") if locale != 'en' else (ROOT / "index.html")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page)


if __name__ == "__main__":
    for code in ("en", "es", "fr", "ru", "ar"):
        build(code)
