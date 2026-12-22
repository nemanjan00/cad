# Gallery website

Static site for <https://cad.nemanja.top>: one page per project in the root
README's "Projects" table, plus an index with search and tag filters.

- **Index**: a card per project (first local image of its README, title,
  description and tags from the table). Search and tags live in the URL
  (`/?q=tray&tag=coins`), so a filtered view can be linked.
- **Project page**: the README rendered (renders and photos included),
  a three.js viewer of each piece's STL, and STL/STEP/3MF downloads.
  The viewed piece is in the URL (`/coin_sorter/?piece=tray_5`).

## How it is built

```
build/<name>/*.stl|step|3mf  ─┐
projects/<name>/README.md    ─┼─ bin/build.js (Node) ──> dist/<name>/index.html
README.md "Projects" table   ─┘                           dist/<name>/models/*
src/ (qrp, qrp-shadcdn, three.js) ── vite build ──────> dist/assets/*
```

1. `vite build` bundles `src/gallery` and `src/project` (Tailwind v4,
   qrp-shadcdn's theme) into `dist/assets/` and writes a manifest.
2. `bin/build.js` reads the README table, renders each project README
   (relative links: other published projects stay on the site, repo files
   go to GitHub), groups `build/<name>/` exports into pieces, copies images
   and models, and writes the pages that load the bundles.

CI (`.github/workflows/site.yml`) first runs every project in the Docker
image to fill `build/`, then `yarn lint && yarn test && yarn build`, and
force-pushes `dist/` as the only commit of the `site` branch. Render serves
that branch as a static site: no build command, publish directory `.`.

## Local preview

Needs `build/` filled (run the projects first) and Node with yarn.

```sh
cd site
yarn install
yarn build                         # dist/
python -m http.server -d dist 8080 # http://localhost:8080
yarn build-watch                   # rebuild on changes to site/, projects/, README.md
```

## Layout

```
bin/build.js         entrypoint: writes the pages into dist/
generator/           Node (CommonJS) modules, one folder each
  catalog/           the README "Projects" table -> name, tags, description
  readme/            project README -> title, HTML, thumbnail; link rewriting
  pieces/            build/<name>/ exports grouped into pieces
  pages/             HTML of the index and project pages
  site/              puts it all together into dist/
  config/            paths, URLs, which file types are published
src/                 browser code (ES modules, bundled by Vite)
  gallery/           index: search, tag filters, cards
  project/           project page: viewer + pieces + downloads
  viewer/            three.js STL viewer (Z-up, mm grid)
  components/ui/     qrp-shadcdn components, installed by the shadcn CLI
  lib/qrp-shadcdn/   their helpers, installed by the shadcn CLI
```

Add a component with the shadcn CLI (registry configured in
`components.json`):

```sh
npx shadcn@latest add @qrp/<name>
```

## Conventions

The owner's `/implement-js` style applies (tabs, double quotes,
`require("x").name`, `.then()` chains, a folder with `index.js` per
module, jest tests in `__tests__/`). Where this project differs, and why:

- `src/` is the browser app, not Node code: the shadcn CLI always installs
  into `src/` when it exists. Node modules are in `generator/`.
- Browser code is ES modules (`import`): qrp, qrp-shadcdn and three.js
  are ESM and Vite bundles them.
- No `forever`, Procfile or herokuish: the generator runs once in CI and
  exits; there is no server.
- No husky pre-commit hook: husky sets `core.hooksPath` in the repo's git
  config. CI runs lint and tests instead.
- `marked` is pinned to 15, the last major with a CommonJS build (16+ is
  ESM only, which jest can't `require`).
- The shadcn-installed files are excluded from lint (`.eslintignore`).
