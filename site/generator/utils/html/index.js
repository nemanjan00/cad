const ESCAPES = {
	"&": "&amp;",
	"<": "&lt;",
	">": "&gt;",
	"\"": "&quot;",
	"'": "&#39;"
};

const escape = (text) => {
	return String(text).replace(/[&<>"']/g, (character) => {
		return ESCAPES[character];
	});
};

// JSON that is safe inside <script type="application/json">: no "</script>" can close it early.
const json = (value) => {
	return JSON.stringify(value).replace(/</g, "\\u003c");
};

const bytes = (size) => {
	if(size < 1024 * 1024) {
		return Math.max(1, Math.round(size / 1024)) + " KB";
	}

	return (size / 1024 / 1024).toFixed(1) + " MB";
};

module.exports = {
	escape,
	json,
	bytes
};
