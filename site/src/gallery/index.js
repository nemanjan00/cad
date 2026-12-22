/**
 * Gallery index: search box and tag filters, both kept in the URL
 * (?q=skadis&tag=coins&tag=desk) so a filtered view can be linked.
 * Every selected tag must match; every search word must appear somewhere
 * in the title, name, description or tags.
 */
import "../style.css";
import { el, list, mount, when } from "@nemanjan00/qrp";
import { query } from "@nemanjan00/qrp/browser";
import { Input } from "../components/ui/input.js";
import { Toggle } from "../components/ui/toggle.js";
import { Badge } from "../components/ui/badge.js";
import { Button } from "../components/ui/button.js";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "../components/ui/card.js";

const projects = JSON.parse(document.getElementById("page-data").textContent).projects;

const tagCounts = projects.reduce((counts, project) => {
	project.tags.forEach((tag) => {
		counts[tag] = (counts[tag] || 0) + 1;
	});

	return counts;
}, {});

const tags = Object.keys(tagCounts).sort((a, b) => {
	return tagCounts[b] - tagCounts[a] || a.localeCompare(b);
});

const searchText = (project) => {
	return [project.title, project.name, project.description].concat(project.tags).join(" ").toLowerCase();
};

const matches = (filters) => {
	const words = (filters.q || "").toLowerCase().split(/\s+/).filter(Boolean);

	return (project) => {
		const text = searchText(project);

		return filters.tag.every((tag) => {
			return project.tags.includes(tag);
		}) && words.every((word) => {
			return text.includes(word);
		});
	};
};

const toggleTag = (filters, tag, on) => {
	if(on) {
		filters.tag = filters.tag.concat([tag]);
	} else {
		filters.tag = filters.tag.filter((selected) => {
			return selected !== tag;
		});
	}
};

const projectCard = (project) => {
	let thumbnail = el("div", { class: "text-sm text-muted-foreground" }, "no render");

	if(project.thumbnail) {
		thumbnail = el("img", { src: project.thumbnail, alt: "", loading: "lazy", class: "absolute inset-0 size-full object-contain p-4" });
	}

	return el("a", { href: `${project.name}/`, class: "group block rounded-xl focus-visible:ring-[3px] focus-visible:ring-ring/50 focus-visible:outline-none" },
		Card({ class: "h-full gap-4 overflow-hidden pt-0 transition-shadow group-hover:shadow-md" },
			el("div", { class: "relative flex aspect-[4/3] items-center justify-center border-b bg-white" }, thumbnail),
			CardHeader({},
				CardTitle({ class: "group-hover:underline underline-offset-4" }, project.title),
				CardDescription({ innerHTML: project.descriptionHtml })),
			CardContent({ class: "mt-auto flex flex-wrap items-center gap-1.5" },
				...project.tags.map((tag) => {
					return Badge({ variant: "outline" }, tag);
				}),
				el("span", { class: "ml-auto text-xs text-muted-foreground" }, `${project.pieces} ${project.pieces === 1 ? "piece" : "pieces"}`))));
};

mount(document.getElementById("gallery"), () => {
	const filters = query({ arrays: ["tag"] });

	if(filters.q === undefined) {
		filters.q = "";
	}

	const visible = () => {
		return projects.filter(matches(filters));
	};

	return el("div", { class: "flex flex-col gap-6" },
		el("div", { class: "flex flex-col gap-3" },
			Input({ type: "search", placeholder: "Search models…", "aria-label": "Search models", class: "max-w-md", bind: [filters, "q"] }),
			el("div", { class: "flex flex-wrap items-center gap-1.5", role: "group", "aria-label": "Filter by tag" },
				...tags.map((tag) => {
					return Toggle({
						variant: "outline",
						size: "sm",
						pressed: () => {
							return filters.tag.includes(tag);
						},
						onPressedChange: (on) => {
							toggleTag(filters, tag, on);
						}
					}, tag, el("span", { class: "text-muted-foreground" }, String(tagCounts[tag])));
				}),
				when(() => {
					return filters.tag.length > 0 || filters.q !== "";
				}, () => {
					return Button({
						variant: "ghost",
						size: "sm",
						onclick: () => {
							filters.tag = [];
							filters.q = "";
						}
					}, "Clear");
				})),
			el("p", { class: "text-sm text-muted-foreground", "aria-live": "polite" }, () => {
				return `${visible().length} of ${projects.length} models`;
			})),
		el("div", { class: "grid gap-6 sm:grid-cols-2 lg:grid-cols-3" }, list(visible, (project) => {
			return project.name;
		}, projectCard)),
		when(() => {
			return visible().length === 0;
		}, () => {
			return el("p", { class: "text-muted-foreground" }, "No models match.");
		}));
});
