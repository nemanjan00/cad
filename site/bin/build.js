// Writes the gallery pages into dist/; run after `vite build` (`yarn build` does both).
const site = require("../generator/site");

site.build()
	.then((projects) => {
		console.log(`site: ${projects.length} projects written to dist/`);
	})
	.catch((error) => {
		console.error(error);
		process.exit(1);
	});
