#!/usr/bin/env python3
"""Validate and package the Terminal_helper Agensi Agent Skill."""

from __future__ import annotations

import os
import re
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "terminal-helper"
CLI_MAIN_RS = REPO_ROOT / "ggnmem-cli" / "src" / "main.rs"
DIST_ZIP = REPO_ROOT / "dist" / "terminal-helper-agensi.zip"
MAX_ZIP_BYTES = 50 * 1024 * 1024

EXPECTED_FILES = {
    "SKILL.md",
    "references/installation.md",
    "references/commands.md",
    "references/troubleshooting.md",
    "references/privacy.md",
    "scripts/check-install.sh",
    "scripts/check-install.ps1",
}


def parse_yaml_frontmatter(text: str) -> dict[str, str]:
    """Parse simple YAML frontmatter block from SKILL.md without PyYAML dependency."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md must start with '---' YAML frontmatter delimiter")
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        raise ValueError("SKILL.md YAML frontmatter closing '---' delimiter not found")

    fm_lines = lines[1:end_idx]
    data: dict[str, str] = {}
    current_key: str | None = None
    multiline_buf: list[str] = []

    def flush_multiline() -> None:
        nonlocal current_key, multiline_buf
        if current_key is not None:
            data[current_key] = " ".join(part.strip() for part in multiline_buf if part.strip())
            current_key = None
            multiline_buf = []

    for line in fm_lines:
        if re.match(r"^[a-zA-Z0-9_-]+\s*:", line) and not line.startswith(" "):
            flush_multiline()
            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip()
            if val in (">-", ">", "|-", "|"):
                current_key = key
                multiline_buf = []
            else:
                if (val.startswith('"') and val.endswith('"')) or (
                    val.startswith("'") and val.endswith("'")
                ):
                    val = val[1:-1]
                data[key] = val
        elif current_key is not None and (line.startswith("  ") or line.strip() == ""):
            multiline_buf.append(line)
        else:
            raise ValueError(f"Unsupported or invalid YAML frontmatter line: {line!r}")

    flush_multiline()
    return data


def extract_cli_top_subcommands(main_rs: str) -> set[str]:
    """Extract top-level subcommands matched in ggnmem-cli/src/main.rs."""
    match_block = re.search(
        r"match args\.get\(1\)\.map\(String::as_str\)\s*\{(?P<body>.*?)None =>",
        main_rs,
        re.DOTALL,
    )
    if not match_block:
        raise RuntimeError("Could not locate top-level command router in ggnmem-cli/src/main.rs")
    body = match_block.group("body")
    return set(re.findall(r'"([a-zA-Z0-9_-]+)"', body))


def extract_router_subcommands(main_rs: str, fn_name: str) -> set[str]:
    match_fn = re.search(
        rf"fn {fn_name}\(args: &\[String\]\).*?match args\.get\(2\)\.map\(String::as_str\)\s*\{{(?P<body>.*?)\n\}}",
        main_rs,
        re.DOTALL,
    )
    if not match_fn:
        return set()
    return set(re.findall(r'Some\("([a-zA-Z0-9_-]+)"\)', match_fn.group("body")))


def validate_skill() -> list[str]:
    errors: list[str] = []

    # 1. Required files exist
    for rel in sorted(EXPECTED_FILES):
        p = SKILL_DIR / rel
        if not p.is_file():
            errors.append(f"Missing expected skill file: {p}")

    if errors:
        return errors

    # 2. Validate YAML frontmatter
    skill_md_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    try:
        fm = parse_yaml_frontmatter(skill_md_text)
    except ValueError as exc:
        errors.append(f"YAML frontmatter error: {exc}")
        fm = {}

    if not fm.get("name"):
        errors.append("YAML frontmatter missing non-empty 'name'")
    elif fm["name"] != "terminal-helper":
        errors.append(f"Unexpected skill name {fm['name']!r}; expected 'terminal-helper'")

    if not fm.get("description") or len(fm["description"]) < 30:
        errors.append("YAML frontmatter missing descriptive 'description'")

    # 3. Validate markdown file links in SKILL.md and references/*.md
    md_files = [SKILL_DIR / "SKILL.md", *sorted((SKILL_DIR / "references").glob("*.md"))]
    link_re = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    for md_file in md_files:
        text = md_file.read_text(encoding="utf-8")
        for target in link_re.findall(text):
            if target.startswith(("http://", "https://", "#")):
                continue
            target_path = target.split("#", 1)[0]
            resolved = (md_file.parent / target_path).resolve()
            if not resolved.exists():
                errors.append(f"Broken link in {md_file.relative_to(SKILL_DIR)}: {target}")

    # Also check scripts/ references mentioned in SKILL.md
    for script_ref in re.findall(r"scripts/[a-zA-Z0-9._-]+", skill_md_text):
        if not (SKILL_DIR / script_ref).is_file():
            errors.append(f"Referenced script missing: {script_ref}")

    # 4. Verify documented CLI commands exist in ggnmem-cli/src/main.rs
    main_rs = CLI_MAIN_RS.read_text(encoding="utf-8")
    top_cmds = extract_cli_top_subcommands(main_rs)
    sub_routers = {
        "ai": extract_router_subcommands(main_rs, "cmd_ai"),
        "config": extract_router_subcommands(main_rs, "cmd_config"),
        "profile": extract_router_subcommands(main_rs, "cmd_profile"),
        "autostart": extract_router_subcommands(main_rs, "cmd_autostart"),
        "db": extract_router_subcommands(main_rs, "db"),
        "knowledge": extract_router_subcommands(main_rs, "cmd_knowledge"),
    }
    sub_routers["import"] = {"auto", "bash", "zsh", "fish"}

    for md_file in md_files:
        text = md_file.read_text(encoding="utf-8")
        for cmd_match in re.finditer(r"\bggnmem[ \t]+([a-z][a-z0-9_-]*)(?:[ \t]+([a-z][a-z0-9_-]*))?", text):
            sub1, sub2 = cmd_match.group(1), cmd_match.group(2)
            # Skip prose uses like "ggnmem binary" or "ggnmem daemon" inside error strings
            if sub1 in {"binary", "daemon"} and md_file.name == "troubleshooting.md":
                continue
            if sub1 not in top_cmds:
                errors.append(
                    f"Undocumented/non-existent CLI command 'ggnmem {sub1}' in {md_file.name}"
                )
            elif sub1 in sub_routers and sub2 and sub2 not in sub_routers[sub1]:
                # Ignore placeholder words like 'topic' or 'model' or flags
                if sub2 not in {"topic", "model", "key", "value", "query", "cmd", "shell", "path"}:
                    errors.append(
                        f"Unknown subcommand 'ggnmem {sub1} {sub2}' in {md_file.name}"
                    )

    # 5. Check no binaries / no suspicious network or destructive commands in skill scripts
    forbidden_exts = {".exe", ".dll", ".so", ".dylib", ".bin", ".pdb", ".onnx", ".db"}
    forbidden_script_patterns = [
        r"\bcurl\b",
        r"\bwget\b",
        r"\bInvoke-WebRequest\b",
        r"\bInvoke-RestMethod\b",
        r"\birm\b",
        r"\biex\b",
        r"\brm\s+-rf\b",
        r"\bRemove-Item\b",
        r"bash_history",
        r"zsh_history",
    ]
    for path in SKILL_DIR.rglob("*"):
        if path.is_dir():
            continue
        if path.suffix.lower() in forbidden_exts:
            errors.append(f"Forbidden binary/db extension in skill package: {path}")
        raw = path.read_bytes()
        if raw.startswith((b"MZ", b"\x7fELF", b"\xfe\xed\xfa", b"\xcf\xfa\xed\xfe")):
            errors.append(f"Binary executable header detected in skill package: {path}")

    for script in sorted((SKILL_DIR / "scripts").glob("*")):
        stext = script.read_text(encoding="utf-8")
        for pat in forbidden_script_patterns:
            if re.search(pat, stext, re.IGNORECASE):
                errors.append(f"Forbidden pattern {pat!r} found in {script.name}")

    return errors


def build_and_verify_zip() -> list[str]:
    errors: list[str] = []
    DIST_ZIP.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(DIST_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(SKILL_DIR.rglob("*")):
            if file_path.is_dir():
                continue
            rel = file_path.relative_to(SKILL_DIR).as_posix()
            info = zipfile.ZipInfo(rel)
            info.date_time = (2026, 12, 9, 18, 0, 0)
            info.compress_type = zipfile.ZIP_DEFLATED
            mode = 0o755 if rel.endswith(".sh") else 0o644
            info.external_attr = (0o100000 | mode) << 16
            zf.writestr(info, file_path.read_bytes())

    zip_size = DIST_ZIP.stat().st_size
    if zip_size == 0 or zip_size >= MAX_ZIP_BYTES:
        errors.append(f"ZIP size out of bounds: {zip_size} bytes")

    with zipfile.ZipFile(DIST_ZIP, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            errors.append(f"Corrupt ZIP entry: {bad}")
        names = set(zf.namelist())
        if "SKILL.md" not in names:
            errors.append("SKILL.md is NOT at the root of the ZIP archive")
        if names != EXPECTED_FILES:
            errors.append(f"ZIP entries mismatch. Got {sorted(names)}, expected {sorted(EXPECTED_FILES)}")

    return errors


def main() -> int:
    errs = validate_skill()
    if errs:
        for e in errs:
            print(f"[FAIL] {e}", file=sys.stderr)
        return 1
    print("[PASS] Skill structure, YAML frontmatter, links, CLI parity, and security checks passed.")

    zip_errs = build_and_verify_zip()
    if zip_errs:
        for e in zip_errs:
            print(f"[FAIL] {e}", file=sys.stderr)
        return 1

    size_kb = DIST_ZIP.stat().st_size / 1024.0
    print(f"[PASS] Built and verified {DIST_ZIP} ({size_kb:.2f} KB, SKILL.md at root).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
