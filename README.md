# jetsons.info – Jetsons Lambretta Club

Statische Website des Jetsons Lambretta Club (seit 1990). Live auf
**https://jetsons.info** (Cloudflare Pages, Projekt `jetsons`).

Gebaut mit [Astro](https://astro.build). Das komplette Club-Archiv
(2006–2015 WordPress-Rescue, GADS-Thread 2001–2025, scooterist.com anno 1999)
liegt fertig generiert im Repo – **es gibt keine externen Abhängigkeiten**,
kein CMS, keine Datenbank.

## Entwickeln & Deployen

```bash
npm install          # einmalig
npm run dev          # lokale Vorschau auf http://localhost:4321
npm run build        # baut nach dist/
npx wrangler pages deploy dist --project-name jetsons --branch main --commit-dirty=true
```

Für den Deploy muss `wrangler` einmalig als arne@jetsons.info eingeloggt sein
(`npx wrangler login`).

## Inhalte pflegen

- **Videos**: `src/data/videos.json` – Block mit `yt` (YouTube-ID) oder `vimeo`
  (Vimeo-ID), `title`, `date`, `len` (Sekunden) anfügen, dann bauen + deployen.
  Die Startseite zeigt automatisch die neuesten 5 Videos über 3 Minuten.
- **Seiten/Texte**: `src/data/content.json` (generiert, aber direkt editierbar)
  bzw. die Astro-Seiten unter `src/pages/`.
- **Neue Galerie**: Bilder nach `public/wp-content/gallery/<name>/` legen
  (plus `thumbs/thumbs_<datei>` in 480px, z.B. per
  `sips -Z 480 bild.jpg --out thumbs/thumbs_bild.jpg`) und einen Eintrag in
  `content.json` unter `galleries` ergänzen.
- **Logo**: Master ist `Jetsons_LC_opt.psd` (nicht im Repo);
  `public/logo.png` (Header/Startseite) und `public/logo-crest-mark.png`
  (Wasserzeichen im Lightbox-Zoom) sind daraus exportiert.
- **Lightbox** (`public/lightbox.js`): Beim Ändern die Versionsnummer im
  `<script src="/lightbox.js?v=N">` in `src/layouts/Base.astro` hochzählen,
  sonst bleibt bei Besuchern die alte Version im Cache.

## Struktur

- `src/layouts/Base.astro` – Rahmen, Navigation, komplettes CSS
- `src/pages/` – Startseite, Galerie, Videos, Kontakt, `[...slug].astro`
  (alle Archivseiten aus `content.json`)
- `public/gsf/` – GADS-Archiv „Gruß an den Süden“ (statisch generierte
  Monatsseiten; eigener HTML-Rahmen, Navigation dort per `tools/gsf_build.py`
  synchron halten!)
- `public/scooterist/` – scooterist.com-Archiv (anno 1999, konserviert)
- `public/wp-content/` – alle Bilder/Galerien aus dem alten WordPress
- `tools/` – die Python-Skripte, mit denen das Archiv einmalig aus dem alten
  WordPress/GSF/scooterist.com gerettet wurde. Sie brauchen die (separat
  archivierten) Rohdaten und müssen für den normalen Betrieb **nie** wieder
  laufen; sie liegen hier nur als Dokumentation.
