# Glacier-Website | Glacier Productions

- https://glacierclient.xyz
- https://glacier-client-be.github.io/Glacier-Website/

Static site for GitHub Pages. No framework and no bundler.

## How it is built

| Path | What it is |
| --- | --- |
| `tools/build.py` | Generates every page (`index.html`, `features/`, `downloads/` ...), `sitemap.xml`, `robots.txt` and `assets/data/search-index.json`. |
| `tools/en.json` | English strings. The keys match `js/modules/i18n.js`, so the 21 translations keep working. |
| `tools/content/` | Legal text, page titles and descriptions, structured data. |
| `css/site.css` | The Glacier design system: tokens, components and page layout (dark and light themes). |
| `assets/fonts/` | Plus Jakarta Sans and Roboto, served from this site. |
| `js/site.js`, `js/lib/` | Native ES modules: shell, downloads and gates, mods, search, 3D bear. |
| `js/modules/i18n*.js` | Translation tables, loaded only when a non-English language is used. |
| `assets/data/*.json` | Downloads, launcher releases, mods and FAQ. The workflows keep these fresh. |
| `config/` | The config editor, deployed to config.glacierclient.xyz. It uses `css/styles.css`, `config/editor.css` and, on top, `config/revamp.css`. |

After editing copy, data or templates run:

```bash
python tools/build.py
```

CI (`stamp-version.yml`) stamps every page with a cache-busting token on each push to `main`.

## Monetization

Downloads go through LootLabs and Linkvertise (see `js/lib/util.js`, `js/lib/data.js`). Do not remove the gates.

A gate is always a `<button data-go>`. `openGates()` in `js/lib/data.js` opens it only on a deliberate press, never while the page is scrolling.

Ads are Google AdSense units (`adw()` in `tools/build.py`). Visitors in the EEA, UK and Switzerland need the consent message from AdSense > Privacy & messaging, otherwise most ads there stay empty. The footer link "Ad and cookie choices" reopens it. The privacy policy (`tools/content/privacy.html`) describes this, so keep the two in step.
