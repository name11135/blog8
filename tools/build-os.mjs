// Build the Knowledge OS MkDocs site into dist/os and compact its search index.
// Used by `pnpm build:os` (and `pnpm build:cloud` for Cloudflare Pages).
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const root = process.cwd();
const osSrc = path.join(root, "os-src");

function run(cmd, args, opts = {}) {
	const result = spawnSync(cmd, args, { stdio: "inherit", ...opts });
	if (result.status !== 0) {
		process.exit(result.status ?? 1);
	}
}

function findPython() {
	const candidates =
		process.platform === "win32" ? ["python", "py"] : ["python3", "python"];
	for (const cmd of candidates) {
		const probe = spawnSync(cmd, ["--version"], { stdio: "ignore" });
		if (probe.status === 0) return cmd;
	}
	console.error(
		"[os] Python 3 not found. Install Python 3.12+ or set it on PATH.",
	);
	process.exit(1);
}

const python = findPython();

if (process.env.SKIP_PIP_INSTALL !== "1") {
	run(python, [
		"-m",
		"pip",
		"install",
		"--disable-pip-version-check",
		"--quiet",
		"-r",
		path.join(osSrc, "requirements.txt"),
	]);
}

run(python, ["-m", "mkdocs", "build", "--clean", "-f", path.join(osSrc, "mkdocs.yml")], {
	cwd: osSrc,
});

const searchIndex = path.join(root, "dist", "os", "search", "search_index.json");
if (fs.existsSync(searchIndex)) {
	run(python, [path.join(root, "tools", "compact-os-search.py"), searchIndex, "3000"]);
}

console.log("[os] Knowledge OS built into dist/os");
