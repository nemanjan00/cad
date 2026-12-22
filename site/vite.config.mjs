import { defineConfig } from "vite";
import tailwindcss from "@tailwindcss/vite";

// Builds the two page bundles; the Node generator (bin/build.js) then writes
// the HTML pages that load them, looked up in the manifest.
export default defineConfig({
	plugins: [tailwindcss()],
	build: {
		outDir: "dist",
		emptyOutDir: true,
		manifest: true,
		// three.js is most of the project bundle (~145 KB gzip).
		chunkSizeWarningLimit: 800,
		rollupOptions: {
			input: {
				gallery: "src/gallery/index.js",
				project: "src/project/index.js"
			}
		}
	}
});
