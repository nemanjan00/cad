const path = require("path");
const execSync = require("child_process").execSync;

const SITE_ROOT = path.resolve(__dirname, "..", "..");
const REPO_ROOT = path.resolve(SITE_ROOT, "..");

const GITHUB_URL = "https://github.com/nemanjan00/cad";
const GITHUB_BRANCH = "main";
const SITE_URL = "https://cad.nemanja.top";
const SITE_TITLE = "CAD models";
const SITE_DESCRIPTION = "Parametric build123d models: 3D-printed holders, organisers and cases, with STL, STEP and 3MF downloads.";

// Files from projects/<name>/ that are published next to the page.
const ASSET_EXTENSIONS = [".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf"];
// Exports from build/<name>/ that become downloads; the first one is what the viewer shows.
const MODEL_EXTENSIONS = [".stl", ".step", ".3mf"];

const commit = () => {
	if(process.env.GITHUB_SHA) {
		return process.env.GITHUB_SHA;
	}

	try {
		return execSync("git rev-parse HEAD", { cwd: REPO_ROOT }).toString().trim();
	} catch(_error) {
		return null;
	}
};

module.exports = {
	SITE_ROOT,
	REPO_ROOT,
	README: path.join(REPO_ROOT, "README.md"),
	PROJECTS_DIR: path.join(REPO_ROOT, "projects"),
	BUILD_DIR: path.join(REPO_ROOT, "build"),
	OUT_DIR: path.join(SITE_ROOT, "dist"),
	MANIFEST: path.join(SITE_ROOT, "dist", ".vite", "manifest.json"),
	GITHUB_URL,
	GITHUB_BRANCH,
	SITE_URL,
	SITE_TITLE,
	SITE_DESCRIPTION,
	ASSET_EXTENSIONS,
	MODEL_EXTENSIONS,
	commit
};
