#!/usr/bin/env python3
"""
Static quality checks for a wireframe project built with this skill.

Usage:
    python scripts/validate-project.py PROJECT_ROOT [--json] [--strict] [--max-per-rule N]

Read-only: never modifies files. Skips node_modules, build output, VCS and coverage folders.
Exit code: 0 = no errors (and no warnings with --strict), 1 = failed, 2 = bad invocation.

Rules (id - level - what):
  emoji-icon         ERROR  emoji / pictograph / dingbat characters in UI source (.tsx .jsx .vue .html .svelte)
  raw-color          ERROR  hex / rgb() / hsl() colour literals outside design-system, theme, token folders
  placeholder-data   ERROR  John Doe, Lorem ipsum, Test User, ABC Company, Sample Data, Demo Record, test@test.com ...
  scattered-altz     ERROR  Alt+Z / KeyZ key handling outside the central shortcut / autofill modules
  otp-literal        ERROR  demo OTP 123456 outside demo configuration
  text-arrow-icon    WARN   arrow / check glyphs (→ ✓ ★ ...) used as UI icons in JSX text
  tailwind-palette   WARN   raw Tailwind palette classes (bg-blue-600) instead of token classes (bg-primary)
  multiple-toasts    WARN   more than one toast library or toast host implementation
  multiple-pagination WARN  more than one Pagination component implementation
  missing-config     WARN   expected central config file not found (routes, permissions, toast, shortcuts, demo, tokens)
  console-log        WARN   console.log left in application source
  dead-control       WARN   href="#" or empty onClick handlers
  dotnet-backend     ERROR  .NET/C#/ASP.NET project files or idioms anywhere in the project — this skill ships frontend only, never a backend
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

SKIP_DIRS = {"node_modules", ".next", "dist", "build", "out", "coverage", ".git", ".turbo", ".vercel", "playwright-report", "test-results", ".cache", "storybook-static"}
UI_EXT = {".tsx", ".jsx", ".vue", ".html", ".svelte"}
CODE_EXT = UI_EXT | {".ts", ".js", ".mjs", ".cjs"}
STYLE_EXT = {".css", ".scss", ".sass", ".less"}
ALLOWED_COLOR_DIRS = re.compile(r"(^|/)(design-system|themes?|tokens?|theme-config|styles/tokens)(/|$)", re.I)
ALLOWED_COLOR_FILES = re.compile(r"(^|/)(tailwind\.config\.[cm]?[jt]s|tokens?\.[jt]s|colors?\.[jt]s|theme\.[jt]s|manifest\.json)$", re.I)
TEST_PATH = re.compile(r"(^|/)(__tests__|tests?|e2e|cypress|__mocks__|fixtures)(/|$)|\.(test|spec|stories)\.[jt]sx?$", re.I)
MAX_FILE_BYTES = 1_000_000  # skip generated/minified files larger than this

EMOJI = re.compile("[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F900-\U0001F9FF\U00002B50\U00002B55\U0000FE0F]")
TEXT_ICON = re.compile(r">\s*[←→↑↓↗⇒✓✔✗✘★☆•›»]\s*<|[\"']\s*[←→✓✔✗✘★☆]\s*[\"']")
HEX = re.compile(r"(?<![\w&/#])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3})\b")
FUNC_COLOR = re.compile(r"\b(?:rgba?|hsla?)\(\s*\d")
TW_PALETTE = re.compile(r"\b(?:bg|text|border|ring|fill|stroke|from|via|to|outline|divide|placeholder|accent|caret|decoration)-(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\d{2,3}\b")
PLACEHOLDER = re.compile(r"\b(john doe|jane doe|lorem ipsum|test user|abc company|abc corp|xyz ltd|xyz company|sample data|demo record|dummy data)\b|test@test\.com|foo@bar\.com|example@example\.com", re.I)
ALTZ = re.compile(r"""['"]KeyZ['"]|\.key\s*===?\s*['"][zZΩ]['"]|altKey\s*&&[^\n]{0,60}['"][zZ]['"]""")
ALTZ_ALLOWED = re.compile(r"(^|/)(shortcuts?|autofill|keyboard)[^/]*(/|$)|shortcut", re.I)
OTP = re.compile(r"""['"`]123456['"`]""")
OTP_ALLOWED = re.compile(r"demo", re.I)
CONSOLE_LOG = re.compile(r"\bconsole\.log\(")
DEAD = re.compile(r"""href=["']#["']|onClick=\{\s*\(\)\s*=>\s*\{\s*\}\s*\}|onClick=\{\s*\(\)\s*=>\s*null\s*\}""")
TOAST_LIBS = {"sonner": r"from ['\"]sonner['\"]", "react-hot-toast": r"from ['\"]react-hot-toast['\"]", "react-toastify": r"from ['\"]react-toastify['\"]", "notistack": r"from ['\"]notistack['\"]", "@radix-ui/react-toast": r"from ['\"]@radix-ui/react-toast['\"]"}
TOAST_HOST_DEF = re.compile(r"(?:function|const)\s+(?:Toaster|ToastProvider|ToastContainer|ToastHost)\b")
PAGINATION_DEF = re.compile(r"(?:export\s+(?:default\s+)?)?(?:function|const)\s+(\w*Pagination\w*)\s*[=(:<]")

# .NET/C#/ASP.NET backend detection — this skill must never ship, require, or assume one.
BACKEND_EXT = {".cs", ".csproj", ".sln", ".cshtml", ".razor", ".fsproj", ".vbproj"}
BACKEND_FILENAME = re.compile(r"^(appsettings(\..+)?\.json|Program\.cs|Startup\.cs|launchSettings\.json|.+\.csproj|.+\.sln)$", re.I)
BACKEND_CONTENT = re.compile(
    r"Microsoft\.AspNetCore|\[ApiController\]|\bIActionResult\b|WebApplication\.CreateBuilder|"
    r"services\.AddControllers\(|app\.UseEndpoints\(|Microsoft\.EntityFrameworkCore|"
    r"mcr\.microsoft\.com/dotnet|dotnet\s+(run|restore|publish|build)\b|\bnet8\.0\b",
    re.I,
)

EXPECTED_CONFIG = {
    "routes": re.compile(r"route", re.I),
    "permissions": re.compile(r"permission", re.I),
    "toast": re.compile(r"toast", re.I),
    "shortcuts": re.compile(r"shortcut", re.I),
    "demo": re.compile(r"demo", re.I),
    "design tokens": re.compile(r"token|colors?\.|theme", re.I),
}

LEVEL = {
    "emoji-icon": "ERROR", "raw-color": "ERROR", "placeholder-data": "ERROR", "scattered-altz": "ERROR", "otp-literal": "ERROR",
    "dotnet-backend": "ERROR",
    "text-arrow-icon": "WARN", "tailwind-palette": "WARN", "multiple-toasts": "WARN", "multiple-pagination": "WARN",
    "missing-config": "WARN", "console-log": "WARN", "dead-control": "WARN",
}

BACKEND_SCAN_EXT = {".json", ".yml", ".yaml", ".toml", ".ps1", ".sh"}


def scan_backend(root: Path) -> list[str]:
    """Full-tree, extension-independent scan for .NET/C#/ASP.NET project files or idioms.

    Runs separately from scan()'s CODE_EXT/STYLE_EXT-filtered walk because backend project
    files (.csproj, .sln, appsettings.json, Dockerfile) use extensions that walk skips.
    """
    hits: list[str] = []
    for p in root.rglob("*"):
        if any(part in SKIP_DIRS for part in p.relative_to(root).parts):
            continue
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if p.suffix.lower() in BACKEND_EXT or BACKEND_FILENAME.match(p.name):
            hits.append(f"{rel}: backend project file")
            continue
        if p.name == "Dockerfile" or p.suffix.lower() in CODE_EXT | STYLE_EXT | BACKEND_SCAN_EXT:
            if p.stat().st_size > MAX_FILE_BYTES:
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            for no, raw in enumerate(text.splitlines(), 1):
                line = strip_comment(raw)
                if line and BACKEND_CONTENT.search(line):
                    hits.append(f"{rel}:{no}: {line.strip()[:100]}")
    return hits


def iter_files(root: Path):
    for p in root.rglob("*"):
        if any(part in SKIP_DIRS for part in p.relative_to(root).parts):
            continue
        if p.is_file() and p.suffix.lower() in CODE_EXT | STYLE_EXT and p.stat().st_size <= MAX_FILE_BYTES:
            yield p


def strip_comment(line: str) -> str:
    s = line.strip()
    if s.startswith(("//", "/*", "*", "{/*")):
        return ""
    return line


def scan(root: Path) -> dict[str, list[str]]:
    findings: dict[str, list[str]] = defaultdict(list)
    toast_libs: dict[str, list[str]] = defaultdict(list)
    toast_hosts: list[str] = []
    pagination_defs: list[str] = []
    files_seen: list[str] = []

    for f in iter_files(root):
        rel = f.relative_to(root).as_posix()
        files_seen.append(rel)
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        ext = f.suffix.lower()
        is_test = bool(TEST_PATH.search(rel))
        color_allowed = bool(ALLOWED_COLOR_DIRS.search(rel) or ALLOWED_COLOR_FILES.search(rel))

        for lib, pat in TOAST_LIBS.items():
            if re.search(pat, text):
                toast_libs[lib].append(rel)
        if TOAST_HOST_DEF.search(text) and not is_test:
            toast_hosts.append(rel)
        if ext in UI_EXT and not is_test:
            names = {m.group(1) for m in PAGINATION_DEF.finditer(text) if m.group(1)[0].isupper() and "Props" not in m.group(1)}
            if names:
                pagination_defs.append(f"{rel} ({', '.join(sorted(names))})")

        for no, raw in enumerate(text.splitlines(), 1):
            line = strip_comment(raw)
            if not line:
                continue
            loc = f"{rel}:{no}"
            if ext in UI_EXT and not is_test:
                if EMOJI.search(line):
                    findings["emoji-icon"].append(f"{loc}: {line.strip()[:100]}")
                if TEXT_ICON.search(line):
                    findings["text-arrow-icon"].append(f"{loc}: {line.strip()[:100]}")
            if not color_allowed and not is_test and ext in CODE_EXT | STYLE_EXT:
                hexes = [m for m in HEX.finditer(line) if "href" not in line[max(0, m.start() - 8): m.start()]]
                if hexes or (FUNC_COLOR.search(line) and "var(" not in line):
                    findings["raw-color"].append(f"{loc}: {line.strip()[:100]}")
            if ext in UI_EXT | {".ts", ".js"} and not is_test and TW_PALETTE.search(line):
                findings["tailwind-palette"].append(f"{loc}: {TW_PALETTE.search(line).group(0)}")
            if ext in CODE_EXT and not is_test and PLACEHOLDER.search(line):
                findings["placeholder-data"].append(f"{loc}: {PLACEHOLDER.search(line).group(0)}")
            if ext in CODE_EXT and not is_test and ALTZ.search(line) and not ALTZ_ALLOWED.search(rel):
                findings["scattered-altz"].append(f"{loc}: {line.strip()[:100]}")
            if ext in CODE_EXT and not is_test and OTP.search(line) and not OTP_ALLOWED.search(rel):
                findings["otp-literal"].append(f"{loc}: {line.strip()[:100]}")
            if ext in CODE_EXT and not is_test and CONSOLE_LOG.search(line) and not rel.startswith("scripts/"):
                findings["console-log"].append(loc)
            if ext in UI_EXT and not is_test and DEAD.search(line):
                findings["dead-control"].append(f"{loc}: {DEAD.search(line).group(0)}")

    if len(toast_libs) > 1:
        findings["multiple-toasts"].append("libraries: " + "; ".join(f"{k} in {len(v)} file(s)" for k, v in toast_libs.items()))
    if len(toast_hosts) > 1:
        findings["multiple-toasts"].append("toast host defined in: " + ", ".join(toast_hosts))
    if len(pagination_defs) > 1:
        findings["multiple-pagination"].append("defined in: " + "; ".join(pagination_defs))

    backend_hits = scan_backend(root)
    if backend_hits:
        findings["dotnet-backend"].extend(backend_hits)

    if any(p.startswith(("src/", "app/")) for p in files_seen):
        config_files = [p for p in files_seen if re.search(r"(^|/)(config|design-system|theme|styles)/", p) or re.search(r"\.config\.[jt]s$", p)]
        for label, pat in EXPECTED_CONFIG.items():
            if not any(pat.search(Path(p).name) or pat.search(p) for p in config_files):
                findings["missing-config"].append(f"no central {label} file found under config/ or design-system/")
    return findings


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    flags = {a.split("=")[0]: (a.split("=")[1] if "=" in a else True) for a in argv if a.startswith("--")}
    max_per_rule = int(flags.get("--max-per-rule", 15)) if flags.get("--max-per-rule") is not True else 15
    if len(args) != 1:
        print(__doc__)
        return 2
    root = Path(args[0]).resolve()
    if not root.is_dir():
        print(f"Not a directory: {root}", file=sys.stderr)
        return 2

    findings = scan(root)
    errors = {k: v for k, v in findings.items() if LEVEL[k] == "ERROR" and v}
    warnings = {k: v for k, v in findings.items() if LEVEL[k] == "WARN" and v}

    if "--json" in flags:
        print(json.dumps({"root": str(root), "errors": errors, "warnings": warnings}, indent=2, ensure_ascii=False))
    else:
        print(f"Project: {root}\n")
        for title, group in (("ERRORS", errors), ("WARNINGS", warnings)):
            for rule, items in group.items():
                print(f"[{LEVEL[rule]}] {rule} ({len(items)})")
                for item in items[:max_per_rule]:
                    print(f"    {item}")
                if len(items) > max_per_rule:
                    print(f"    ... {len(items) - max_per_rule} more")
        passed = [r for r in LEVEL if r not in findings or not findings[r]]
        print(f"\nPassed rules: {', '.join(passed) if passed else 'none'}")
        print(f"Summary: {sum(map(len, errors.values()))} error(s) in {len(errors)} rule(s), {sum(map(len, warnings.values()))} warning(s) in {len(warnings)} rule(s)")

    if errors or ("--strict" in flags and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
