/**
 * The gallery's list of projects: the "## Projects" table in the root README.
 * A project is published when it has a row there:
 *
 *   | Project | Tags | What |
 *   |---------|------|------|
 *   | [coin_tray](projects/coin_tray/) | coins, desk | desk tray for RSD coins |
 */
const fs = require("fs");
const marked = require("marked").marked;
const config = require("../config");

const SECTION = "Projects";
const COLUMNS = ["project", "tags", "what"];

const findTable = (tokens) => {
	const start = tokens.findIndex((token) => {
		return token.type === "heading" && token.depth === 2 && token.text.trim() === SECTION;
	});

	if(start === -1) {
		throw new Error(`README has no "## ${SECTION}" section`);
	}

	const table = tokens.slice(start + 1).find((token) => {
		return token.type === "table" || token.type === "heading";
	});

	if(!table || table.type !== "table") {
		throw new Error(`"## ${SECTION}" has no table`);
	}

	const header = table.header.map((cell) => {
		return cell.text.trim().toLowerCase();
	});

	if(header.join("|") !== COLUMNS.join("|")) {
		throw new Error(`"## ${SECTION}" table columns are "${header.join(", ")}", expected "${COLUMNS.join(", ")}"`);
	}

	return table;
};

const parseRow = (row) => {
	const link = row[0].tokens.find((token) => {
		return token.type === "link";
	});

	if(!link) {
		throw new Error(`project cell "${row[0].text}" is not a link to projects/<name>/`);
	}

	const match = link.href.match(/^projects\/([^/]+)\/?$/);

	if(!match) {
		throw new Error(`project link "${link.href}" is not projects/<name>/`);
	}

	const tags = row[1].text.split(",").map((tag) => {
		return tag.trim().toLowerCase();
	}).filter((tag) => {
		return tag !== "";
	});

	return {
		name: match[1],
		tags: tags,
		description: row[2].text.trim(),
		descriptionHtml: marked.parseInline(row[2].text.trim())
	};
};

const catalog = {
	parse: (markdown) => {
		return findTable(marked.lexer(markdown)).rows.map(parseRow);
	},

	getProjects: () => {
		return fs.promises.readFile(config.README, "utf8").then((markdown) => {
			return catalog.parse(markdown);
		});
	},

	getProjectsMap: () => {
		return catalog.getProjects().then((projects) => {
			const map = {};

			projects.forEach((project) => {
				map[project.name] = project;
			});

			return map;
		});
	}
};

module.exports = catalog;
