/**
 * HTML for the gallery index and the project pages. Pages are static: the
 * README is rendered here, and the interactive parts (search, filters, 3D
 * viewer, downloads) mount from the Vite bundles named in the manifest, with
 * their data embedded as JSON.
 */
const config = require("../config");
const html = require("../utils/html");

const ENTRIES = {
	gallery: "src/gallery/index.js",
	project: "src/project/index.js"
};

// Follows the visitor's light/dark setting (the shadcn theme switches on html.dark).
const THEME_SCRIPT = "(() => { const m = matchMedia(\"(prefers-color-scheme: dark)\"); const s = () => document.documentElement.classList.toggle(\"dark\", m.matches); s(); m.addEventListener(\"change\", s); })();";

const assetTags = (manifest, entry) => {
	const chunk = manifest[ENTRIES[entry]];

	if(!chunk) {
		throw new Error(`Vite manifest has no entry ${ENTRIES[entry]}; run vite build first`);
	}

	// Shared code (and its CSS) lands in chunks the entry imports.
	const chunks = (key, seen) => {
		if(seen.includes(key)) {
			return seen;
		}

		return (manifest[key].imports || []).reduce((acc, imported) => {
			return chunks(imported, acc);
		}, seen.concat([key]));
	};
	const all = chunks(ENTRIES[entry], []).map((key) => {
		return manifest[key];
	});
	const css = all.reduce((acc, item) => {
		return acc.concat(item.css || []);
	}, []).map((file) => {
		return `<link rel="stylesheet" href="/${file}">`;
	});
	const preload = all.slice(1).map((item) => {
		return `<link rel="modulepreload" href="/${item.file}">`;
	});

	return css.concat(preload, [`<script type="module" src="/${chunk.file}"></script>`]).join("\n");
};

/**
 * @param {object} options
 * @param {string} options.title
 * @param {string} options.description
 * @param {string} options.path page path, e.g. "/" or "/coin_tray/"
 * @param {string} options.entry key of ENTRIES
 * @param {object} options.manifest Vite manifest
 * @param {object} options.data embedded as #page-data
 * @param {string} options.body
 */
const layout = (options) => {
	const commit = config.commit();
	let built = "";

	if(commit) {
		built = ` · built from <a class="underline underline-offset-4" href="${config.GITHUB_URL}/commit/${commit}">${commit.slice(0, 7)}</a>`;
	}

	return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${html.escape(options.title)}</title>
<meta name="description" content="${html.escape(options.description)}">
<link rel="canonical" href="${config.SITE_URL}${options.path}">
<meta property="og:title" content="${html.escape(options.title)}">
<meta property="og:description" content="${html.escape(options.description)}">
<script>${THEME_SCRIPT}</script>
${assetTags(options.manifest, options.entry)}
</head>
<body class="min-h-screen bg-background text-foreground antialiased">
<header class="border-b">
	<div class="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4">
		<a href="/" class="text-lg font-semibold tracking-tight">${html.escape(config.SITE_TITLE)}</a>
		<a href="${config.GITHUB_URL}" class="text-sm text-muted-foreground hover:text-foreground">Source on GitHub</a>
	</div>
</header>
${options.body}
<script type="application/json" id="page-data">${html.json(options.data)}</script>
<footer class="border-t">
	<div class="mx-auto max-w-6xl px-4 py-6 text-sm text-muted-foreground">
		Public domain (<a class="underline underline-offset-4" href="${config.GITHUB_URL}/blob/${config.GITHUB_BRANCH}/LICENSE">CC0</a>)${built}
	</div>
</footer>
</body>
</html>
`;
};

const tagBadges = (tags) => {
	return tags.map((tag) => {
		return `<a href="/?tag=${encodeURIComponent(tag)}" class="inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium hover:bg-accent">${html.escape(tag)}</a>`;
	}).join(" ");
};

const pages = {
	/**
	 * @param {object} manifest Vite manifest
	 * @param {Array<object>} projects gallery entries (name, title, descriptionHtml, tags, thumbnail, pieces)
	 */
	index: (manifest, projects) => {
		const fallback = projects.map((project) => {
			return `<li><a class="underline underline-offset-4" href="${project.name}/">${html.escape(project.title)}</a>: ${project.descriptionHtml}</li>`;
		}).join("\n");

		return layout({
			title: config.SITE_TITLE,
			description: config.SITE_DESCRIPTION,
			path: "/",
			entry: "gallery",
			manifest: manifest,
			data: { projects: projects },
			body: `<main class="mx-auto max-w-6xl px-4 py-8">
	<p class="mb-6 max-w-3xl text-muted-foreground">${html.escape(config.SITE_DESCRIPTION)}</p>
	<div id="gallery"><noscript><ul class="list-disc pl-6">${fallback}</ul></noscript></div>
</main>`
		});
	},

	/**
	 * @param {object} manifest Vite manifest
	 * @param {object} project catalog entry plus title, html, pieces
	 */
	project: (manifest, project) => {
		return layout({
			title: `${project.title} · ${config.SITE_TITLE}`,
			description: project.description,
			path: `/${project.name}/`,
			entry: "project",
			manifest: manifest,
			data: { name: project.name, pieces: project.pieces },
			body: `<main class="mx-auto max-w-6xl px-4 py-8">
	<a href="/" class="text-sm text-muted-foreground hover:text-foreground">&larr; All models</a>
	<h1 class="mt-3 text-3xl font-semibold tracking-tight">${html.escape(project.title)}</h1>
	<p class="mt-2 max-w-3xl text-muted-foreground">${project.descriptionHtml}</p>
	<div class="mt-3 flex flex-wrap gap-2">${tagBadges(project.tags)}</div>
	<section id="model" class="mt-8" aria-label="3D model and downloads"></section>
	<article class="readme mt-10 max-w-3xl">${project.html}</article>
	<p class="mt-10 text-sm"><a class="underline underline-offset-4" href="${config.GITHUB_URL}/tree/${config.GITHUB_BRANCH}/projects/${project.name}">Source: projects/${project.name}</a></p>
</main>`
		});
	}
};

module.exports = pages;
