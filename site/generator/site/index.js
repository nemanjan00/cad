/**
 * Writes the gallery into dist/ (after `vite build` has put the bundles there):
 *
 *   dist/index.html               gallery
 *   dist/<name>/index.html        project page
 *   dist/<name>/*.svg|jpg...      README images, copied from projects/<name>/
 *   dist/<name>/models/*          STL/STEP/3MF, copied from build/<name>/
 */
const fs = require("fs");
const path = require("path");
const config = require("../config");
const catalog = require("../catalog");
const readme = require("../readme");
const pieces = require("../pieces");
const pages = require("../pages");

const MODELS_DIR = "models";

const kind = (repoPath) => {
	try {
		const stat = fs.statSync(path.join(config.REPO_ROOT, repoPath));

		if(stat.isDirectory()) {
			return "dir";
		}

		return "file";
	} catch(_error) {
		return null;
	}
};

const readManifest = () => {
	return fs.promises.readFile(config.MANIFEST, "utf8").then(JSON.parse);
};

const collect = (entry, published) => {
	const source = path.join(config.PROJECTS_DIR, entry.name);

	return Promise.all([
		fs.promises.readFile(path.join(source, "README.md"), "utf8"),
		pieces.getPieces(entry.name),
		fs.promises.readdir(source)
	]).then((results) => {
		const page = readme.render(results[0], { name: entry.name, published: published, kind: kind });
		const assets = results[2].filter((file) => {
			return config.ASSET_EXTENSIONS.includes(path.extname(file).toLowerCase());
		});
		const withUrls = results[1].map((piece) => {
			return Object.assign({}, piece, {
				files: piece.files.map((file) => {
					return Object.assign({}, file, { url: `${MODELS_DIR}/${file.file}` });
				})
			});
		});

		if(withUrls.length === 0) {
			console.warn(`${entry.name}: no exports in build/${entry.name}/, the page has no model`);
		}

		return Object.assign({}, entry, {
			title: page.title,
			html: page.html,
			thumbnail: page.thumbnail,
			assets: assets,
			pieces: withUrls
		});
	});
};

const copyAll = (files, from, to) => {
	return fs.promises.mkdir(to, { recursive: true }).then(() => {
		return Promise.all(files.map((file) => {
			return fs.promises.copyFile(path.join(from, file), path.join(to, file));
		}));
	});
};

const writeProject = (manifest, project) => {
	const out = path.join(config.OUT_DIR, project.name);
	const models = project.pieces.reduce((acc, piece) => {
		return acc.concat(piece.files.map((file) => {
			return file.file;
		}));
	}, []);

	return copyAll(project.assets, path.join(config.PROJECTS_DIR, project.name), out)
		.then(() => {
			return copyAll(models, path.join(config.BUILD_DIR, project.name), path.join(out, MODELS_DIR));
		})
		.then(() => {
			return fs.promises.writeFile(path.join(out, "index.html"), pages.project(manifest, project));
		});
};

const galleryEntry = (project) => {
	let thumbnail = null;

	if(project.thumbnail) {
		thumbnail = `${project.name}/${project.thumbnail}`;
	}

	return {
		name: project.name,
		title: project.title,
		description: project.description,
		descriptionHtml: project.descriptionHtml,
		tags: project.tags,
		thumbnail: thumbnail,
		pieces: project.pieces.length
	};
};

const site = {
	build: () => {
		return Promise.all([readManifest(), catalog.getProjects()]).then((results) => {
			const manifest = results[0];
			const entries = results[1];
			const published = entries.map((entry) => {
				return entry.name;
			});

			return Promise.all(entries.map((entry) => {
				return collect(entry, published);
			})).then((projects) => {
				return Promise.all(projects.map((project) => {
					return writeProject(manifest, project);
				})).then(() => {
					return fs.promises.writeFile(path.join(config.OUT_DIR, "index.html"), pages.index(manifest, projects.map(galleryEntry)));
				}).then(() => {
					return projects;
				});
			});
		});
	}
};

module.exports = site;
