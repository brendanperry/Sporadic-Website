# Sporadic-Website
sporadic.app

The landing page for Sporadic - an iOS app that helps motivate you with random challenges.

Marketing content only. Group invite links (`https://sporadic.app/?group=<id>`) are served by the
Sporadic-Share-Worker Cloudflare Worker, which renders the join page and its per-group link preview;
everything else passes straight through to this GitHub Pages site.

## Localization and page builds

The landing-page layout lives in `templates/home.html`. Its shared structure is
rendered into English and the four supported locales using the text maps in
`locales/*.json`. Update the template once when changing layout; add or edit
translations in the locale files.

Translated blog content is stored separately from the article shell in
`blog-content/<locale>/<slug>.html`. Each file contains translated metadata and
the article body. The build inherits publication dates and source citations from
the English source in `../blog-drafts/<slug>.html`, then renders it through the
same article builder used for English posts. Locale blog indexes list only
articles that have been translated, and canonical URLs, `hreflang`, structured
data, and the sitemap are generated from the available translations.

Build all landing pages, available blog translations, locale blog indexes, and
the sitemap from the parent repository with:

```sh
cd Sporadic-Website
python3 scripts/build_all.py
```

When adding a translated post, create a content file for each locale under
`blog-content/<locale>/`, then run the build command. Use the English post's
slug so each language version is connected by `hreflang`.
