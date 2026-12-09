#!/usr/bin/env node
import { execFileSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, extname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseDocument } from "yaml";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const SKILLS_DIR = join(ROOT, "skills");

const ALLOWED_FRONTMATTER_KEYS = new Set([
  "name",
  "description",
  "license",
  "compatibility",
  "metadata",
  "allowed-tools",
  "disable-model-invocation",
  "user-invocable",
  "argument-hint",
]);

const NAME_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;

const LEAK_RULES = [
  { label: "personal Linux home path", re: /\/home\/[a-zA-Z0-9._-]+\// },
  { label: "personal macOS home path", re: /\/Users\/[a-zA-Z0-9._-]+\// },
  { label: "GitHub classic PAT", re: /ghp_[A-Za-z0-9]{10,}/ },
  { label: "GitHub fine-grained PAT", re: /github_pat_[A-Za-z0-9_]{20,}/ },
  { label: "private key material", re: /BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY/ },
];

const errors = [];
const warnings = [];

function fail(msg) {
  errors.push(msg);
}

function warn(msg) {
  warnings.push(msg);
}

function walkFiles(dir) {
  const out = [];
  if (!existsSync(dir)) return out;
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) {
      out.push(...walkFiles(full));
    } else {
      out.push(full);
    }
  }
  return out;
}

function stripFencedAndInlineCode(markdown) {
  const lines = markdown.split(/\r?\n/);
  const kept = [];
  let inFence = false;
  for (const line of lines) {
    if (/^\s*(```|~~~)/.test(line)) {
      inFence = !inFence;
      continue;
    }
    if (!inFence) {
      kept.push(line.replace(/`[^`]*`/g, ""));
    }
  }
  return kept.join("\n");
}

function checkRelativeLinks(skillDir, skillMdPath, body) {
  const cleaned = stripFencedAndInlineCode(body);
  const linkRe = /!?\[[^\]]*\]\(([^)]+)\)/g;
  for (const match of cleaned.matchAll(linkRe)) {
    const rawTarget = match[1].trim().split(/\s+/)[0];
    if (
      !rawTarget ||
      rawTarget.startsWith("#") ||
      /^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(rawTarget)
    ) {
      continue;
    }
    const cleanPath = rawTarget.split("#")[0].split("?")[0];
    if (!cleanPath) continue;
    const resolved = resolve(skillDir, cleanPath);
    if (!existsSync(resolved)) {
      fail(`${relative(ROOT, skillMdPath)}: broken relative link "${rawTarget}"`);
    }
  }
}

function validateSkill(dirName) {
  const skillDir = join(SKILLS_DIR, dirName);
  const skillMdPath = join(skillDir, "SKILL.md");
  const relSkillMd = relative(ROOT, skillMdPath);

  if (!existsSync(skillMdPath)) {
    fail(`${relative(ROOT, skillDir)}: missing SKILL.md`);
    return;
  }

  const content = readFileSync(skillMdPath, "utf8");
  const fmMatch = content.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$/);
  if (!fmMatch) {
    fail(`${relSkillMd}: missing YAML frontmatter`);
    return;
  }

  const doc = parseDocument(fmMatch[1], { strict: true, uniqueKeys: true });
  if (doc.errors.length > 0) {
    fail(`${relSkillMd}: YAML parse error: ${doc.errors[0].message.split("\n")[0]}`);
    return;
  }

  const data = doc.toJS();
  if (!data || typeof data !== "object" || Array.isArray(data)) {
    fail(`${relSkillMd}: frontmatter must be a YAML mapping`);
    return;
  }

  for (const item of doc.contents?.items ?? []) {
    const keyName = item?.key?.value ?? String(item?.key ?? "");
    if (item?.value?.comment) {
      fail(`${relSkillMd}: unquoted "#" comment on "${keyName}" truncates value; quote the string`);
    }
  }

  for (const key of Object.keys(data)) {
    if (!ALLOWED_FRONTMATTER_KEYS.has(key)) {
      fail(`${relSkillMd}: unknown frontmatter key "${key}"`);
    }
  }

  if (typeof data.name !== "string" || data.name.trim() === "") {
    fail(`${relSkillMd}: missing required "name"`);
  } else {
    if (data.name.length > 64) {
      fail(`${relSkillMd}: "name" exceeds 64 chars (${data.name.length})`);
    }
    if (!NAME_RE.test(data.name)) {
      fail(`${relSkillMd}: "name" must match lowercase alphanumeric/hyphens (${data.name})`);
    }
    if (data.name !== dirName) {
      fail(`${relSkillMd}: "name" ("${data.name}") does not match directory ("${dirName}")`);
    }
  }

  if (typeof data.description !== "string" || data.description.trim() === "") {
    fail(`${relSkillMd}: missing required "description"`);
  } else {
    if (data.description.length > 1024) {
      fail(`${relSkillMd}: "description" exceeds 1024 chars (${data.description.length})`);
    } else if (data.description.length > 300) {
      warn(`${relSkillMd}: "description" is ${data.description.length} chars (target <= 300)`);
    }
  }

  if (data.compatibility !== undefined) {
    if (typeof data.compatibility !== "string" || data.compatibility.trim() === "") {
      fail(`${relSkillMd}: "compatibility" must be a non-empty string when present`);
    } else if (data.compatibility.length > 500) {
      fail(`${relSkillMd}: "compatibility" exceeds 500 chars (${data.compatibility.length})`);
    }
  }

  checkRelativeLinks(skillDir, skillMdPath, fmMatch[2]);
}

function validateManifests(skillDirs) {
  const pkgPath = join(ROOT, "package.json");
  const pluginPath = join(ROOT, ".claude-plugin/plugin.json");
  const marketPath = join(ROOT, ".claude-plugin/marketplace.json");

  let pkg;
  let plugin;
  let market;
  try {
    pkg = JSON.parse(readFileSync(pkgPath, "utf8"));
  } catch (err) {
    fail(`package.json: invalid JSON (${err.message})`);
    return;
  }
  try {
    plugin = JSON.parse(readFileSync(pluginPath, "utf8"));
  } catch (err) {
    fail(`.claude-plugin/plugin.json: invalid JSON (${err.message})`);
    return;
  }
  try {
    market = JSON.parse(readFileSync(marketPath, "utf8"));
  } catch (err) {
    fail(`.claude-plugin/marketplace.json: invalid JSON (${err.message})`);
    return;
  }

  if (plugin.version !== pkg.version) {
    fail(`.claude-plugin/plugin.json version ("${plugin.version}") != package.json ("${pkg.version}")`);
  }
  if (!Array.isArray(market.plugins) || market.plugins.length === 0) {
    fail(`.claude-plugin/marketplace.json: missing non-empty "plugins" array`);
  } else if (market.plugins[0].name !== plugin.name) {
    fail(`.claude-plugin/marketplace.json plugins[0].name ("${market.plugins[0].name}") != plugin.json name ("${plugin.name}")`);
  }

  if (!Array.isArray(plugin.skills)) {
    fail(`.claude-plugin/plugin.json: missing "skills" array`);
    return;
  }

  const expected = new Set(skillDirs.map((d) => `./skills/${d}`));
  const declared = new Set(plugin.skills);
  for (const exp of expected) {
    if (!declared.has(exp)) {
      fail(`.claude-plugin/plugin.json: missing skill entry "${exp}"`);
    }
  }
  for (const dec of declared) {
    if (!expected.has(dec)) {
      fail(`.claude-plugin/plugin.json: extra/unknown skill entry "${dec}"`);
    }
  }
}

function validateReadme(skillDirs) {
  const readmePath = join(ROOT, "README.md");
  if (!existsSync(readmePath)) {
    fail("README.md: missing");
    return;
  }
  const readme = readFileSync(readmePath, "utf8");
  for (const dir of skillDirs) {
    if (!readme.includes(dir)) {
      fail(`README.md: missing skill reference "${dir}"`);
    }
  }
}

function scanLeaksAndSyntax() {
  const scanRoots = [join(ROOT, "skills"), join(ROOT, "scripts")];
  const validatorSelf = resolve(ROOT, "scripts/validate.mjs");
  const scriptChecks = { sh: 0, py: 0, js: 0 };

  for (const rootDir of scanRoots) {
    for (const file of walkFiles(rootDir)) {
      const rel = relative(ROOT, file);
      if (rel.includes("__pycache__") || extname(file) === ".pyc") {
        fail(`${rel}: compiled Python bytecode must not be stored in repository`);
        continue;
      }
      if (resolve(file) === validatorSelf) continue;

      const stat = statSync(file);
      if (stat.size > 1024 * 1024) continue;
      const content = readFileSync(file, "utf8");

      for (const rule of LEAK_RULES) {
        if (rule.re.test(content)) {
          fail(`${rel}: leaked ${rule.label}`);
        }
      }

      const ext = extname(file);
      try {
        if (ext === ".sh") {
          execFileSync("bash", ["-n", file], { stdio: "pipe" });
          scriptChecks.sh++;
        } else if (ext === ".py") {
          execFileSync(
            "python3",
            ["-B", "-c", "import ast, sys; ast.parse(open(sys.argv[1], encoding='utf-8').read(), sys.argv[1])", file],
            { stdio: "pipe" },
          );
          scriptChecks.py++;
        } else if (ext === ".mjs" || ext === ".js") {
          execFileSync(process.execPath, ["--check", file], { stdio: "pipe" });
          scriptChecks.js++;
        }
      } catch (err) {
        const stderr = err.stderr ? err.stderr.toString().trim() : err.message;
        fail(`${rel}: syntax check failed: ${stderr.split("\n")[0]}`);
      }
    }
  }

  return scriptChecks;
}

if (!existsSync(SKILLS_DIR)) {
  fail("skills/ directory is missing");
} else {
  const skillDirs = readdirSync(SKILLS_DIR, { withFileTypes: true })
    .filter((d) => d.isDirectory())
    .map((d) => d.name)
    .sort();

  for (const dir of skillDirs) {
    validateSkill(dir);
  }
  validateManifests(skillDirs);
  validateReadme(skillDirs);
  const scriptChecks = scanLeaksAndSyntax();

  for (const w of warnings) {
    console.warn(`WARN: ${w}`);
  }
  if (errors.length > 0) {
    for (const e of errors) {
      console.error(`FAIL: ${e}`);
    }
    console.error(`\n${errors.length} validation error(s).`);
    process.exit(1);
  }

  console.log(
    `OK: ${skillDirs.length} skills valid, manifests synced, 0 leaks (${scriptChecks.sh} sh, ${scriptChecks.py} py, ${scriptChecks.js} js syntax-checked).`,
  );
}
