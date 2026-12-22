/**
 * A project's exports in build/<name>/, grouped into printable pieces:
 *
 *   coin_sorter.stl, coin_sorter.step         -> piece "coin_sorter" (the main part)
 *   coin_sorter_tray_2.stl, ..._tray_2.step   -> piece "tray_2"
 */
const fs = require("fs");
const path = require("path");
const config = require("../config");

const label = (name, stem) => {
	if(stem === name) {
		return name;
	}

	if(stem.startsWith(name + "_")) {
		return stem.slice(name.length + 1);
	}

	return stem;
};

const order = (name) => {
	return (a, b) => {
		if(a.stem === name) {
			return -1;
		}

		if(b.stem === name) {
			return 1;
		}

		return a.stem.localeCompare(b.stem, "en", { numeric: true });
	};
};

const pieces = {
	/**
	 * @param {string} name project name
	 * @param {string} [directory] defaults to build/<name>
	 * @returns {Promise<Array<{stem: string, label: string, main: boolean, files: Array<{file: string, format: string, size: number}>}>>}
	 */
	getPieces: (name, directory) => {
		const dir = directory || path.join(config.BUILD_DIR, name);

		return fs.promises.readdir(dir, { withFileTypes: true })
			.catch((error) => {
				if(error.code === "ENOENT") {
					return [];
				}

				throw error;
			})
			.then((entries) => {
				const models = entries.filter((entry) => {
					return entry.isFile() && config.MODEL_EXTENSIONS.includes(path.extname(entry.name).toLowerCase());
				});

				return Promise.all(models.map((entry) => {
					return fs.promises.stat(path.join(dir, entry.name)).then((stat) => {
						return { file: entry.name, size: stat.size };
					});
				}));
			})
			.then((files) => {
				const grouped = files.reduce((acc, file) => {
					const extension = path.extname(file.file);
					const stem = path.basename(file.file, extension);
					const piece = acc[stem] || { stem: stem, label: label(name, stem), main: stem === name, files: [] };

					piece.files.push({ file: file.file, format: extension.slice(1).toLowerCase(), size: file.size });
					acc[stem] = piece;

					return acc;
				}, {});

				return Object.values(grouped).map((piece) => {
					const files = piece.files.slice().sort((a, b) => {
						return config.MODEL_EXTENSIONS.indexOf("." + a.format) - config.MODEL_EXTENSIONS.indexOf("." + b.format);
					});

					return Object.assign({}, piece, { files: files });
				}).sort(order(name));
			});
	}
};

module.exports = pieces;
