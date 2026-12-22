const catalog = require("..");

const README = `# cad

## Projects

| Project | Tags | What |
|---------|------|------|
| [coin_tray](projects/coin_tray/) | coins, Desk | desk tray, see \`cadlib.coins\` |
| [rfid-dispenser](projects/rfid-dispenser) |  | card dispenser |

## Docker
`;

describe("catalog", () => {
	test("reads name, tags and description from the Projects table", () => {
		const projects = catalog.parse(README);

		expect(projects.map((project) => {
			return project.name;
		})).toEqual(["coin_tray", "rfid-dispenser"]);
		expect(projects[0].tags).toEqual(["coins", "desk"]);
		expect(projects[0].description).toBe("desk tray, see `cadlib.coins`");
		expect(projects[0].descriptionHtml).toBe("desk tray, see <code>cadlib.coins</code>");
		expect(projects[1].tags).toEqual([]);
	});

	test("fails without a Tags column", () => {
		expect(() => {
			return catalog.parse("## Projects\n\n| Project | What |\n|---|---|\n| [a](projects/a/) | x |\n");
		}).toThrow(/columns/);
	});

	test("fails on a row that does not link to projects/<name>/", () => {
		expect(() => {
			return catalog.parse("## Projects\n\n| Project | Tags | What |\n|---|---|---|\n| a | | x |\n");
		}).toThrow(/not a link/);
	});

	test("fails without the section", () => {
		expect(() => {
			return catalog.parse("# cad\n");
		}).toThrow(/Projects/);
	});
});
