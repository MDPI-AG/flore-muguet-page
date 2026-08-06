[![Netlify Status](https://api.netlify.com/api/v1/badges/8f5f2ad6-52c3-4376-937f-84e36d69bedc/deploy-status)](https://app.netlify.com/projects/floremuguet/deploys)

# Flore Muguet — Personal Website

Static HTML/CSS site for [floremuguet.com](https://www.floremuguet.com/), deployed on [Netlify](https://floremuguet.netlify.app) and migrated from WordPress.

## Overview

A bilingual biography site for Flore Muguet, doctor in social anthropology affiliated with the GSRL laboratory in Paris. The site presents academic profile links, a portrait, biography text, downloadable CVs, and a French HTML edition of the doctoral thesis.

## Project structure

```
.
├── index.html              # English biography (synced from content)
├── fr/
│   ├── index.html          # French biography (synced from content)
│   └── these/              # HTML thesis edition (landing + chapters)
├── content/
│   └── pages/              # Editable biography content (Netlify Visual Editor)
├── css/
│   └── styles.css          # Site styles
├── assets/
│   ├── portrait.jpg
│   ├── portrait.webp
│   ├── favicon.svg
│   ├── cv-*-flore-muguet-2026.pdf
│   ├── BURNING.MAN-DPW_These...pdf
│   └── these/              # Extracted thesis figures
├── scripts/
│   ├── generate_thesis_html.py
│   ├── sync-content.mjs    # Syncs JSON content → HTML
│   ├── dev.mjs             # Local/Visual Editor preview server
│   └── requirements.txt
├── stackbit.config.ts      # Netlify Visual Editor config
├── package.json
├── robots.txt
├── sitemap.xml
├── netlify.toml
└── README.md
```

## Thesis HTML edition

The French thesis is published under `/fr/these/` as chaptered HTML generated from the HAL PDF:

```bash
pip install -r scripts/requirements.txt
python3 scripts/generate_thesis_html.py
```

## Netlify Visual Editor

Biography and thesis pages are editable in [Netlify Visual Editor](https://docs.netlify.com/manage/visual-editor/) via Git CMS.

Visual Editor cannot write raw `.html` files — editable copy lives in JSON and is synced into the HTML:

| Editor content | Published page |
|----------------|----------------|
| `content/pages/index.json` | `/` (English biography) |
| `content/pages/fr.json` | `/fr/` (French biography) |
| `content/pages/these.json` | `/fr/these/` (thesis landing) |
| `content/pages/these-*.json` | `/fr/these/<section>/` (chapters, annexes, etc.) |

```bash
npm install
npm run build     # sync JSON → HTML
npm run extract   # (re)build JSON + annotations from HTML (after PDF regenerate)
npm run dev       # watch + serve (used by Visual Editor)
```

Local Visual Editor preview (after installing the CLI globally):

```bash
npm install -g @stackbit/cli
npm run dev          # terminal 1
stackbit dev         # terminal 2 → http://localhost:8090/_stackbit
```

After regenerating thesis HTML from the PDF (`python3 scripts/generate_thesis_html.py`), run `npm run extract` then `npm run build` so Visual Editor content stays aligned with the new HTML.
## Deployment

This site is deployed on Netlify at [https://floremuguet.netlify.app](https://floremuguet.netlify.app).

The production domain [https://www.floremuguet.com](https://www.floremuguet.com) is configured as a custom domain (CNAME) pointing to the Netlify site. Netlify handles HTTPS for both the `*.netlify.app` subdomain and the custom domain.

⚠️ Changes to this GitHub repository are automatically deployed to Netlify (typically within 2-3 minutes). The build runs `npm run build` to sync Visual Editor content into HTML before publish.

## SEO

- Semantic HTML5 with proper heading hierarchy
- Meta description, canonical URL, Open Graph, and Twitter Card tags
- JSON-LD structured data (`Person` + `WebPage` / `Thesis` / `Chapter` schema)
- `robots.txt` and `sitemap.xml`
- Optimized images with WebP via `<picture>` element

## What was removed from WordPress

- Search functionality
- Comments section
- WordPress theme/plugin dependencies
- Analytics scripts (Matomo was on the old site — re-add separately if needed)

## Updating content

**Biography & thesis (preferred):** edit via Netlify Visual Editor, or change files under `content/pages/` and run `npm run build`.

**Biography (manual):** you can still edit `index.html` / `fr/index.html` directly, but keep the matching JSON in sync if Visual Editor is in use.

Replace files in `assets/` for new portrait or CV versions, then update the `lastmod` date in `sitemap.xml` if needed. Regenerate the thesis HTML with the script above after replacing the PDF, then run `npm run extract && npm run build`.

## Local preview

```bash
npm install
npm run dev
```

Or serve the project root with any static file server after syncing:

```bash
npm run build
python3 -m http.server 8000
```

Then open [http://localhost:8000](http://localhost:8000).

## License

Content © Flore Muguet. Thesis published under CC BY-NC-ND 4.0 (HAL deposit).
