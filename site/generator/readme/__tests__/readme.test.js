const readme = require("..");
const rewriteLink = require("..").rewriteLink;

const context = {
	name: "mint_tin",
	published: ["mint_tin", "slot_plates"],
	kind: (repoPath) => {
		if(repoPath === "docs") {
			return "dir";
		}

		return "file";
	}
};

describe("rewriteLink", () => {
	test("keeps absolute URLs and anchors", () => {
		expect(rewriteLink("https://example.com/x", context)).toBe("https://example.com/x");
		expect(rewriteLink("#status", context)).toBe("#status");
	});

	test("points a published project at its gallery page", () => {
		expect(rewriteLink("../slot_plates/", context)).toBe("../slot_plates/");
		expect(rewriteLink("../slot_plates", context)).toBe("../slot_plates/");
		expect(rewriteLink("../slot_plates/#parameters", context)).toBe("../slot_plates/#parameters");
	});

	test("keeps images copied next to the page", () => {
		expect(rewriteLink("render.svg", context)).toBe("render.svg");
		expect(rewriteLink("./photo_open.jpg", context)).toBe("./photo_open.jpg");
	});

	test("sends anything else to GitHub", () => {
		expect(rewriteLink("../../cadlib/tins.py", context)).toBe("https://github.com/nemanjan00/cad/blob/main/cadlib/tins.py");
		expect(rewriteLink("mint_tin.py", context)).toBe("https://github.com/nemanjan00/cad/blob/main/projects/mint_tin/mint_tin.py");
		expect(rewriteLink("../../docs/", context)).toBe("https://github.com/nemanjan00/cad/tree/main/docs");
		expect(rewriteLink("../unpublished/", context)).toBe("https://github.com/nemanjan00/cad/blob/main/projects/unpublished");
	});
});

describe("readme.render", () => {
	const markdown = [
		"# Mint tin",
		"",
		"<img src=\"render_closed.svg\" width=\"45%\" alt=\"closed\">",
		"",
		"See [`cadlib/tins.py`](../../cadlib/tins.py) and [slot plates](../slot_plates/).",
		""
	].join("\n");

	test("takes the title from the first heading and drops it from the body", () => {
		const page = readme.render(markdown, context);

		expect(page.title).toBe("Mint tin");
		expect(page.html).not.toMatch(/<h1/);
	});

	test("uses the first local image as the thumbnail", () => {
		expect(readme.render(markdown, context).thumbnail).toBe("render_closed.svg");
		expect(readme.render("# x\n\n![a](https://example.com/a.png)\n", context).thumbnail).toBe(null);
	});

	test("rewrites links in the HTML", () => {
		const html = readme.render(markdown, context).html;

		expect(html).toContain("href=\"https://github.com/nemanjan00/cad/blob/main/cadlib/tins.py\"");
		expect(html).toContain("href=\"../slot_plates/\"");
	});
});
