/**
 * A project README as a page body: the first "# Title" becomes the page title,
 * the rest becomes HTML. Relative links are rewritten for the site:
 *
 *   ../coin_tray/            -> ../coin_tray/ (its gallery page) when published
 *   render.svg               -> unchanged (assets are copied next to the page)
 *   ../../cadlib/tins.py     -> the file on GitHub
 */
const path = require("path");
const Marked = require("marked").Marked;
const config = require("../config");

const ABSOLUTE = /^([a-z][a-z0-9+.-]*:|\/\/|#|\/)/i;
const IMAGES = /<img\s[^>]*src="([^"]+)"|!\[[^\]]*\]\(([^)\s]+)/g;

const isLocalAsset = (href) => {
	const extension = path.extname(href.split(/[?#]/)[0]).toLowerCase();

	return !ABSOLUTE.test(href) && !href.startsWith("..") && config.ASSET_EXTENSIONS.includes(extension);
};

/**
 * @param {string} href link as written in projects/<name>/README.md
 * @param {object} context
 * @param {string} context.name the project the README belongs to
 * @param {string[]} context.published projects that have a gallery page
 * @param {Function} context.kind (repoPath) => "file" | "dir" | null
 * @returns {string}
 */
const rewriteLink = (href, context) => {
	if(ABSOLUTE.test(href)) {
		return href;
	}

	const split = href.match(/^([^?#]*)(.*)$/);
	const repoPath = path.posix.normalize(path.posix.join("projects", context.name, split[1]));
	const page = repoPath.match(/^projects\/([^/]+)\/?$/);

	if(page && context.published.includes(page[1])) {
		if(page[1] === context.name) {
			return "./" + split[2];
		}

		return "../" + page[1] + "/" + split[2];
	}

	if(repoPath.startsWith("projects/" + context.name + "/") && isLocalAsset(split[1])) {
		return href;
	}

	if(repoPath.startsWith("..")) {
		return href;
	}

	const clean = repoPath.replace(/\/$/, "");
	const mode = context.kind(clean) === "dir" ? "tree" : "blob";

	return `${config.GITHUB_URL}/${mode}/${config.GITHUB_BRANCH}/${clean}${split[2]}`;
};

const thumbnail = (markdown) => {
	const found = Array.from(markdown.matchAll(IMAGES)).map((match) => {
		return match[1] || match[2];
	}).find(isLocalAsset);

	return found || null;
};

const readme = {
	/**
	 * @param {string} markdown README.md contents
	 * @param {object} context see rewriteLink()
	 * @returns {{title: string, html: string, thumbnail: string|null}}
	 */
	render: (markdown, context) => {
		const marked = new Marked();
		const tokens = marked.lexer(markdown);

		// walkTokens only runs by itself inside parse(); lexer + parser need it called.
		marked.walkTokens(tokens, (token) => {
			if(token.type === "link") {
				token.href = rewriteLink(token.href, context);
			}
		});

		const titleIndex = tokens.findIndex((token) => {
			return token.type === "heading" && token.depth === 1;
		});
		const title = titleIndex === -1 ? context.name : tokens[titleIndex].text;
		const body = tokens.filter((_token, index) => {
			return index !== titleIndex;
		});

		body.links = tokens.links;

		return {
			title: title,
			html: marked.parser(body),
			thumbnail: thumbnail(markdown)
		};
	}
};

module.exports = readme;
module.exports.rewriteLink = rewriteLink;
