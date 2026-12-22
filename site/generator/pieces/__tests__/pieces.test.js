const fs = require("fs");
const os = require("os");
const path = require("path");
const pieces = require("..");

const FILES = [
	"coin_sorter.step",
	"coin_sorter.stl",
	"coin_sorter_tray_10.stl",
	"coin_sorter_tray_10.step",
	"coin_sorter_tray_2.stl",
	"coin_sorter.3mf",
	"notes.txt"
];

describe("pieces", () => {
	let dir = null;

	beforeAll(() => {
		dir = fs.mkdtempSync(path.join(os.tmpdir(), "pieces-"));
		FILES.forEach((file) => {
			fs.writeFileSync(path.join(dir, file), "x");
		});
		fs.mkdirSync(path.join(dir, "names"));
	});

	afterAll(() => {
		fs.rmSync(dir, { recursive: true, force: true });
	});

	test("groups exports by piece, main part first, numbers in order", () => {
		return pieces.getPieces("coin_sorter", dir).then((result) => {
			expect(result.map((piece) => {
				return piece.label;
			})).toEqual(["coin_sorter", "tray_2", "tray_10"]);
			expect(result[0].main).toBe(true);
			expect(result[0].files.map((file) => {
				return file.format;
			})).toEqual(["stl", "step", "3mf"]);
		});
	});

	test("a project that was never built has no pieces", () => {
		return pieces.getPieces("coin_sorter", path.join(dir, "missing")).then((result) => {
			expect(result).toEqual([]);
		});
	});
});
