/**
 * Project page: 3D viewer plus the list of printable pieces with downloads.
 * The viewed piece lives in the URL (?piece=tray_2), so a link opens it.
 */
import "../style.css";
import { state, el, list, mount, effect, when } from "@nemanjan00/qrp";
import { query } from "@nemanjan00/qrp/browser";
import { Button } from "../components/ui/button.js";
import { Badge } from "../components/ui/badge.js";
import { Toggle } from "../components/ui/toggle.js";
import { Card } from "../components/ui/card.js";
import { createViewer } from "../viewer/index.js";

const data = JSON.parse(document.getElementById("page-data").textContent);
const root = document.getElementById("model");

const formatBytes = (size) => {
	if(size < 1024 * 1024) {
		return Math.max(1, Math.round(size / 1024)) + " KB";
	}

	return (size / 1024 / 1024).toFixed(1) + " MB";
};

const stlOf = (piece) => {
	return piece.files.find((file) => {
		return file.format === "stl";
	});
};

const viewable = data.pieces.filter(stlOf);

const downloads = (piece) => {
	return el("div", { class: "flex flex-wrap gap-1.5" }, ...piece.files.map((file) => {
		return Button({
			as: "a",
			href: file.url,
			download: file.file,
			variant: "outline",
			size: "xs",
			title: `Download ${file.file}`
		}, file.format.toUpperCase(), el("span", { class: "text-muted-foreground" }, formatBytes(file.size)));
	}));
};

const pieceRow = (url, piece) => {
	const selected = () => {
		return url.piece === piece.label;
	};

	return el("li", {
		class: () => {
			return "flex flex-col gap-2 rounded-lg border p-3 transition-colors " + (selected() ? "border-primary bg-accent/50" : "");
		}
	},
	el("div", { class: "flex items-center justify-between gap-2" },
		el("span", { class: "flex min-w-0 items-center gap-2 font-medium" },
			el("span", { class: "truncate" }, piece.label),
			piece.main ? Badge({ variant: "secondary" }, "main") : null),
		stlOf(piece) ? Toggle({
			variant: "outline",
			size: "sm",
			pressed: selected,
			onPressedChange: () => {
				url.piece = piece.label;
			}
		}, () => {
			return selected() ? "Viewing" : "View";
		}) : null),
	downloads(piece));
};

const modelSection = () => {
	const url = query();
	const view = state({ status: "", size: "" });
	const canvas = el("div", { class: "absolute inset-0" });
	const viewer = createViewer(canvas);
	const known = viewable.some((piece) => {
		return piece.label === url.piece;
	});

	if(!known && viewable.length > 0) {
		url.piece = viewable[0].label;
	}

	effect(() => {
		const piece = viewable.find((candidate) => {
			return candidate.label === url.piece;
		});

		if(!piece) {
			return;
		}

		view.status = "Loading…";
		viewer.show(stlOf(piece).url, (fraction) => {
			view.status = `Loading… ${Math.round(fraction * 100)}%`;
		}).then((size) => {
			if(size) {
				view.status = "";
				view.size = `${size.x.toFixed(1)} × ${size.y.toFixed(1)} × ${size.z.toFixed(1)} mm`;
			}
		}).catch((error) => {
			view.status = `Could not load the model: ${error.message}`;
		});
	});

	return Card({ class: "grid gap-0 overflow-hidden p-0 md:grid-cols-[minmax(0,1fr)_20rem]" },
		el("div", { class: "relative aspect-[4/3] bg-muted/40 md:aspect-auto md:min-h-[28rem]" },
			canvas,
			el("div", { class: "pointer-events-none absolute inset-x-3 bottom-3 flex items-end justify-between gap-2 text-xs text-muted-foreground" },
				el("span", {}, () => {
					return view.status || view.size;
				}),
				el("span", { class: "hidden sm:inline" }, "drag to orbit · scroll to zoom · right-drag to pan"))),
		el("div", { class: "flex max-h-[32rem] flex-col gap-3 overflow-y-auto border-t p-4 md:border-t-0 md:border-l" },
			el("h2", { class: "text-sm font-semibold" }, `${data.pieces.length} ${data.pieces.length === 1 ? "piece" : "pieces"}`),
			el("ul", { class: "flex flex-col gap-2" }, list(() => {
				return data.pieces;
			}, (piece) => {
				return piece.stem;
			}, (piece) => {
				return pieceRow(url, piece);
			}))));
};

mount(root, () => {
	return when(() => {
		return data.pieces.length > 0;
	}, modelSection, () => {
		return el("p", { class: "text-muted-foreground" }, "No exports for this project yet.");
	});
});
