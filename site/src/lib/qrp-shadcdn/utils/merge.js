/**
 * utils/merge.js — a small Tailwind class-conflict resolver.
 *
 * shadcn lets the caller's `class` override a component default (`h-8` beats
 * the Input's `h-9`) through tailwind-merge. Without merging, both classes stay
 * and the winner is whichever the stylesheet happens to emit later. This covers
 * the utilities components and their callers actually fight over — sizing,
 * spacing, colors, typography, borders, radius, layout — in ~1 KB. For full
 * fidelity, `setClassMerge(twMerge)` swaps in tailwind-merge itself.
 *
 * Rules: a class removes earlier classes of the same group under the same
 * variants (`hover:`, `md:`, `data-[state=open]:` …), so `hover:bg-x` never
 * fights `bg-y`; and a shorthand removes earlier longhands it covers (`p-2`
 * after `px-4` drops it — `px-4` after `p-2` refines it, both stay). Classes it
 * doesn't recognize are always kept. Arbitrary properties (`[--x:…]`) group
 * by property name.
 */

const SIZES = "xs|sm|base|lg|xl|[2-9]xl";
const BORDER_SIDES = ["x", "y", "t", "r", "b", "l", "s", "e"];
// An arbitrary border width: `[3px]`, `[length:…]`.
const BORDER_LENGTH = "\\[(length:|(\\d|\\.)[\\d.]*(px|r?em)\\])";
// A gradient stop position (`to-70%`, `to-[30%]`, `to-[calc(…)]`); any other
// `from-` / `via-` / `to-` value is a stop color.
const GRADIENT_POSITION = /^\d+(\.\d+)?%$|^\[(percentage:|length:|(\d|\.)[\d.]*(px|r?em|%|vw|vh|ch)\]|(calc|clamp|min|max)\()/;
// An arbitrary property, `[--frame-radius:…]` or `[mask-type:…]`: its group is
// the property name.
const ARBITRARY_PROPERTY = /^\[(--[\w-]+|[a-z-]+):.+\]$/;

// Ordered: the first matching rule names the group. Patterns (a RegExp or a
// predicate) are matched against the utility with variants, `!` and a leading
// `-` stripped. Arbitrary properties are grouped before these, by name.
const RULES = [
	// line-clamp-* sets display (-webkit-box) and overflow, so it covers both.
	["line-clamp", /^line-clamp-/],
	["display", /^(block|inline-block|inline|flex|inline-flex|grid|inline-grid|contents|flow-root|list-item|hidden|table|table-row|table-cell)$/],
	["position", /^(static|fixed|absolute|relative|sticky)$/],
	["visibility", /^(visible|invisible|collapse)$/],
	["size", /^size-/],
	["w", /^w-/],
	["h", /^h-/],
	["min-w", /^min-w-/],
	["max-w", /^max-w-/],
	["min-h", /^min-h-/],
	["max-h", /^max-h-/],
	["basis", /^basis-/],
	["flex", /^flex-(1|auto|initial|none|\[.+\])$/],
	["flex-direction", /^flex-(row|row-reverse|col|col-reverse)$/],
	["flex-wrap", /^flex-(wrap|wrap-reverse|nowrap)$/],
	["grow", /^grow(-|$)/],
	["shrink", /^shrink(-|$)/],
	["justify", /^justify-(start|end|center|between|around|evenly|stretch|normal)$/],
	["items", /^items-/],
	["self", /^self-/],
	["content", /^content-(start|end|center|between|around|evenly|stretch|normal)$/],
	["place-items", /^place-items-/],
	["grid-cols", /^grid-cols-/],
	["grid-rows", /^grid-rows-/],
	// tailwind-merge's col-start-end / col-start / col-end: `col-span-2` sets
	// grid-column (covering start and end), `col-start-*` only its start, so a
	// later start or end leaves an earlier span alone (CardAction's
	// `col-start-2 row-span-2 row-start-1` keeps all three).
	["col", /^col-(span-|auto$|\[)/],
	["col-start", /^col-start-/],
	["col-end", /^col-end-/],
	["row", /^row-(span-|auto$|\[)/],
	["row-start", /^row-start-/],
	["row-end", /^row-end-/],
	["gap-x", /^gap-x-/],
	["gap-y", /^gap-y-/],
	["gap", /^gap-/],
	["p", /^p-/], ["px", /^px-/], ["py", /^py-/], ["ps", /^ps-/], ["pe", /^pe-/],
	["pt", /^pt-/], ["pr", /^pr-/], ["pb", /^pb-/], ["pl", /^pl-/],
	["m", /^m-/], ["mx", /^mx-/], ["my", /^my-/], ["ms", /^ms-/], ["me", /^me-/],
	["mt", /^mt-/], ["mr", /^mr-/], ["mb", /^mb-/], ["ml", /^ml-/],
	["inset-x", /^inset-x-/], ["inset-y", /^inset-y-/],
	// inset-shadow-* / inset-ring-* are Tailwind v4 shadow utilities, not insets.
	["inset", /^inset-(?!shadow|ring)/],
	["top", /^top-/], ["right", /^right-/], ["bottom", /^bottom-/], ["left", /^left-/],
	["z", /^z-/],
	["order", /^order-/],
	["overflow-x", /^overflow-x-/],
	["overflow-y", /^overflow-y-/],
	["overflow", /^overflow-/],
	["font-size", new RegExp(`^text-(${SIZES})(/.+)?$`)],
	["font-size", /^text-\[(length:|(\d|\.)[\d.]*(px|r?em|%|vw|vh|ch|ex|lh)\]|calc\(|clamp\()/],
	["text-align", /^text-(left|center|right|justify|start|end)$/],
	["text-wrap", /^text-(wrap|nowrap|balance|pretty)$/],
	["text-overflow", /^text-(ellipsis|clip)$/],
	["text-color", /^text-/],
	["font-weight", /^font-(thin|extralight|light|normal|medium|semibold|bold|extrabold|black)$/],
	["font-weight", /^font-\[(number:|\d+\])/],
	["font-family", /^font-/],
	["leading", /^leading-/],
	["tracking", /^tracking-/],
	["whitespace", /^whitespace-/],
	["underline", /^(underline|no-underline|line-through|overline)$/],
	...["from", "via", "to"].flatMap((stop) => [
		[`gradient-${stop}-pos`, (utility) => utility.startsWith(`${stop}-`) && GRADIENT_POSITION.test(utility.slice(stop.length + 1))],
		[`gradient-${stop}`, new RegExp(`^${stop}-`)]
	]),
	["bg-color", /^bg-(?!(clip|origin|repeat|no-repeat|size|cover|contain|auto|fixed|local|scroll|center|top|bottom|left|right|gradient|linear|radial|conic|none|blend)(-|$))/],
	// Side widths (`border-s-0`, `border-x-[3px]`) and side colors are their own
	// groups: `border-input` must not drop a caller's `border-s-0`.
	...BORDER_SIDES.flatMap((side) => [
		[`border-w-${side}`, new RegExp(`^border-${side}(-\\d+)?$`)],
		[`border-w-${side}`, new RegExp(`^border-${side}-${BORDER_LENGTH}`)]
	]),
	["border-w", /^border(-\d+)?$/],
	["border-w", /^border-\[(length:|(\d|\.)[\d.]*(px|r?em)\])/],
	["border-style", /^border-(solid|dashed|dotted|double|hidden|none)$/],
	...BORDER_SIDES.map((side) => [`border-color-${side}`, new RegExp(`^border-${side}-`)]),
	["border-color", /^border-/],
	["rounded-tl", /^rounded-tl(-|$)/], ["rounded-tr", /^rounded-tr(-|$)/],
	["rounded-bl", /^rounded-bl(-|$)/], ["rounded-br", /^rounded-br(-|$)/],
	["rounded-ss", /^rounded-ss(-|$)/], ["rounded-se", /^rounded-se(-|$)/],
	["rounded-es", /^rounded-es(-|$)/], ["rounded-ee", /^rounded-ee(-|$)/],
	["rounded-t", /^rounded-t(-|$)/], ["rounded-r", /^rounded-r(-|$)/],
	["rounded-b", /^rounded-b(-|$)/], ["rounded-l", /^rounded-l(-|$)/],
	["rounded-s", /^rounded-s(-|$)/], ["rounded-e", /^rounded-e(-|$)/],
	["rounded", /^rounded(-|$)/],
	["shadow", /^shadow(-(2xs|xs|sm|md|lg|xl|2xl|none|inner))?$/],
	["shadow", /^shadow-\[(shadow:|\d|inset|var\(--shadow)/],
	["shadow-color", /^shadow-/],
	["opacity", /^opacity-/],
	["cursor", /^cursor-/],
	["pointer-events", /^pointer-events-/],
	["select", /^select-/],
	["outline", /^outline(-none|-hidden)?$/],
	["aspect", /^aspect-/],
	["object", /^object-(contain|cover|fill|none|scale-down)$/]
];

// A later shorthand removes these earlier longhands.
const COVERS = {
	size: ["w", "h"],
	col: ["col-start", "col-end"],
	row: ["row-start", "row-end"],
	// A font size sets line-height too (Tailwind v4's --text-*--line-height):
	// tailwind-merge drops an earlier leading-* for a later text-<size>.
	"font-size": ["leading"],
	p: ["px", "py", "ps", "pe", "pt", "pr", "pb", "pl"],
	px: ["ps", "pe", "pr", "pl"],
	py: ["pt", "pb"],
	m: ["mx", "my", "ms", "me", "mt", "mr", "mb", "ml"],
	mx: ["ms", "me", "mr", "ml"],
	my: ["mt", "mb"],
	gap: ["gap-x", "gap-y"],
	inset: ["inset-x", "inset-y", "top", "right", "bottom", "left"],
	"inset-x": ["right", "left"],
	"inset-y": ["top", "bottom"],
	overflow: ["overflow-x", "overflow-y"],
	"line-clamp": ["display", "overflow"],
	"border-w": BORDER_SIDES.map((side) => `border-w-${side}`),
	"border-w-x": ["border-w-r", "border-w-l", "border-w-s", "border-w-e"],
	"border-w-y": ["border-w-t", "border-w-b"],
	"border-color": BORDER_SIDES.map((side) => `border-color-${side}`),
	"border-color-x": ["border-color-r", "border-color-l", "border-color-s", "border-color-e"],
	"border-color-y": ["border-color-t", "border-color-b"],
	rounded: ["rounded-t", "rounded-r", "rounded-b", "rounded-l", "rounded-s", "rounded-e",
		"rounded-tl", "rounded-tr", "rounded-bl", "rounded-br", "rounded-ss", "rounded-se", "rounded-es", "rounded-ee"],
	"rounded-t": ["rounded-tl", "rounded-tr"],
	"rounded-r": ["rounded-tr", "rounded-br"],
	"rounded-b": ["rounded-bl", "rounded-br"],
	"rounded-l": ["rounded-tl", "rounded-bl"],
	"rounded-s": ["rounded-ss", "rounded-es"],
	"rounded-e": ["rounded-se", "rounded-ee"]
};

/**
 * Split a class into its variant prefix and its utility. The utility starts
 * after the last top-level ":" (colons inside [...] belong to arbitrary values).
 */
const splitVariants = (cls) => {
	let depth = 0;
	let cut = -1;

	[...cls].forEach((char, index) => {
		if(char === "[") {
			depth += 1;
		} else if(char === "]") {
			depth -= 1;
		} else if(char === ":" && depth === 0) {
			cut = index;
		}
	});

	return { variants: cls.slice(0, cut + 1), utility: cls.slice(cut + 1) };
};

const groupOf = (utility) => {
	const bare = utility.replace(/^!|!$/g, "").replace(/^-/, "");
	const property = ARBITRARY_PROPERTY.exec(bare);

	if(property) {
		return `[${property[1]}]`;
	}

	const rule = RULES.find(([, pattern]) => (typeof pattern === "function" ? pattern(bare) : pattern.test(bare)));

	return rule ? rule[0] : null;
};

/**
 * The variant part of the conflict key: order-insensitive (`hover:md:` equals
 * `md:hover:`), except that arbitrary variants (`[&>svg]:`) keep their place —
 * the same rule tailwind-merge uses. `!` (important) is part of the key, so an
 * important class and a plain one don't override each other.
 */
const variantKey = (variants, utility) => {
	const parts = variants.split(/:(?![^[]*\])/).filter(Boolean);
	const runs = parts.reduce((acc, part) => {
		if(part.startsWith("[")) {
			acc.push([part], []);
		} else {
			acc[acc.length - 1].push(part);
		}

		return acc;
	}, [[]]);
	const important = /^!|!$/.test(utility) ? "!" : "";

	return runs.map((run) => (run[0] && run[0].startsWith("[") ? run : run.slice().sort())).flat().join(":") + important;
};

/**
 * Resolve conflicts in a space-separated class string: the last class of a
 * group wins (per variant prefix), shorthands remove the longhands they cover.
 *
 * @param {string} classes
 * @returns {string}
 */
export const mergeClasses = (classes) => {
	const tokens = classes.split(" ").filter(Boolean);
	const keys = tokens.map((cls) => {
		const { variants, utility } = splitVariants(cls);
		const group = groupOf(utility);

		return group ? { variants: variantKey(variants, utility), group } : null;
	});

	const kept = tokens.filter((cls, index) => {
		const key = keys[index];

		if(!key) {
			return true;
		}

		// Dropped when a LATER class under the same variants owns this group,
		// directly or through a shorthand that covers it.
		return !keys.slice(index + 1).some((later) => later && later.variants === key.variants &&
			(later.group === key.group || (COVERS[later.group] || []).includes(key.group)));
	});

	// Exact duplicates collapse to their last occurrence.
	return kept.filter((cls, index) => kept.lastIndexOf(cls) === index).join(" ");
};
