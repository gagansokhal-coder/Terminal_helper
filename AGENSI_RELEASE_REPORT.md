# Agensi Release Report — Terminal_helper (`ggnmem`) Agent Skill

**Repository:** `gagansokhal-coder/Terminal_helper`  
**Workspace Version:** `0.4.0-alpha` (`Cargo.toml`)  
**Skill Name:** `terminal-helper` (Marketplace display name: `Terminal_helper`)  
**Deliverable Package:** `dist/terminal-helper-agensi.zip`  
**Report Date:** 2026-12-09

---

## 1. Existing Functionality Discovered

Inspection of the 8-crate Rust workspace (`ggnmem-ai`, `ggnmem-cli`, `ggnmem-daemon`, `ggnmem-db`, `ggnmem-knowledge`, `ggnmem-model`, `ggnmem-paths`, `ggnmem-pty`) established what is actually implemented versus planned:

- **Binaries & Crates:**
  - `ggnmem-cli` builds the CLI binary renamed to `ggnmem` (`ggnmem.exe` on Windows) in release bundles.
  - `ggnmem-daemon` builds the background daemon binary `ggnmem-daemon` (`ggnmem-daemon.exe` on Windows).
  - `ggnmem-pty` and `ggnmem-model` are minimal boundary crates; the interactive TUI (`ggnmem ui`) is implemented in `ggnmem-cli/src/tui.rs` using `ratatui` + `crossterm`.
- **Database & Indexing (`ggnmem-db`, `ggnmem-ai`):**
  - Core SQLite DB (`ggnmem.db`) configured with WAL mode, `synchronous=NORMAL`, `commands` + `sessions` + `command_metadata` + `command_queue` tables, content-hash deduplication, and `commands_fts` (FTS5 trigram tokenizer) plus prefix/fuzzy token matching.
  - Separate vector DB (`vectors.db`) via `VectorStore` with optional `sqlite-vec` extension loading and `vector_meta` fallback storage.
  - Local embeddings via ONNX Runtime (`ort` crate with `onnx` feature enabled in both `ggnmem-cli` and `ggnmem-daemon`) supporting `all-MiniLM-L6-v2` and `bge-small-en-v1.5`, with `NgramEmbeddingProvider` fallback when ONNX model files are not downloaded.
  - Pre-ingestion filter (`ggnmem-db/src/filter.rs`) drops empty/1-char inputs, `ggnmem*` internal commands, shell control/navigation/env noise (`cd`, `exit`, `clear`, `export`, etc.), and inline credential patterns (`password=`, `passwd=`, `secret=`, `token=`, `api_key=`, `apikey=`).
- **IPC & Daemon (`ggnmem-daemon`):**
  - Bincode length-prefixed framing (`PROTOCOL_VERSION = 2`, `MAX_FRAME_BYTES = 1 MiB`).
  - Linux/WSL uses Unix Domain Sockets under `$XDG_RUNTIME_DIR/ggnmem/daemon.sock` (fails with `MissingRuntimeDir` if `$XDG_RUNTIME_DIR` is unset).
  - Windows uses Named Pipes (`\\.\pipe\ggnmem_ipc`, overridable via `GGNMEM_NAMED_PIPE`).
  - Single-instance exclusive `fs2` advisory file lock on `daemon.pid`.
- **Non-Interactive Search & Knowledge Base:**
  - `ggnmem search <query> [--limit N] [--cwd] [--recent] [--mode fts|semantic|hybrid] [--json] [--debug]` is already implemented and non-interactive via daemon IPC (Hybrid RRF with `k=60`, `FTS_WEIGHT=0.6`, `SEMANTIC_WEIGHT=0.4`).
  - `ggnmem semantic <query> [--limit N] [--json]` is already implemented CLI-direct (no daemon needed; requires `ai_enabled = true`).
  - Built-in offline knowledge base (`ggnmem ask`, `ggnmem explain`, `ggnmem learn`, `ggnmem knowledge`) packs 6 JSON topics (`docker`, `git`, `linux`, `cargo`, `go`, `kubernetes`) plus optional custom user packs.

---

## 2. Actual CLI Commands Verified

All commands documented in `skills/terminal-helper/SKILL.md` and `skills/terminal-helper/references/commands.md` were cross-checked directly against `ggnmem-cli/src/main.rs` and its submodules (`config.rs`, `export.rs`, `hooks.rs`, `import.rs`, `profile.rs`, `service.rs`, `setup.rs`, `update.rs`, `upgrade.rs`):

- **Diagnostics & Status:** `version [--verbose|-v]`, `doctor`, `ping`, `status` (alias `health`), `count`, `stats`, `db stats`
- **Search & Retrieval:** `search <query> [--limit N] [--cwd] [--recent] [--mode fts|semantic|hybrid] [--json] [--debug]`, `semantic <query> [--limit N] [--json]`, `recent`, `export [--format json|csv] [--limit N]`, `ui` (interactive only; excluded from agent automation)
- **Offline Knowledge Base:** `ask <query>`, `explain <cmd>`, `learn [topic]`, `knowledge <list|validate>`
- **Daemon Lifecycle:** `start`, `stop`, `restart`, `logs [--lines N]`, `autostart <enable|disable|status>`
- **History & Maintenance:** `import <auto|bash|zsh|fish> [--dry-run] [--preview] [--file PATH]`, `cleanup <--internal|--duplicates|--failed|--older-than DAYS>`, `optimize`
- **AI & Models:** `ai <status|enable [--no-install]|disable|models|install [M]|remove M|use M|benchmark|setup|doctor|verify-model [M]|reindex>`
- **Setup, Config & Updates:** `init <bash|zsh>`, `ingest ...`, `install`, `uninstall [--full]`, `config <show|set K V>`, `profile <list|apply N>`, `update check`, `self-update [--dry-run|--download-only|--verify|--extract-test]`, `upgrade --bundle PATH`

---

## 3. Changes Made

- **Rust Application (`ggnmem-*`):** **No code changes were made or needed.** Non-interactive keyword, hybrid, and semantic search (`ggnmem search --json` and `ggnmem semantic --json`) plus offline explanation (`ggnmem explain`, `ggnmem ask`) are already implemented in `ggnmem-cli`. Additionally, `cargo`/`rustc` is not installed on the local build machine, so avoiding unnecessary Rust edits preserves CI stability.
- **Skill & Automation Package Created:** Implemented the complete Agensi-compatible Agent Skill, reference docs, read-only environment verification scripts, validation/packaging script, and ZIP deliverable.

---

## 4. Files Created

| File | Purpose |
|------|---------|
| `skills/terminal-helper/SKILL.md` | Core Agensi Agent Skill definition with YAML frontmatter and operational workflows |
| `skills/terminal-helper/references/installation.md` | Platform-accurate installation guide (Linux, WSL, Windows x86_64, source build, limitations) |
| `skills/terminal-helper/references/commands.md` | Verified CLI subcommand, flag, JSON schema, and daemon-dependency reference |
| `skills/terminal-helper/references/troubleshooting.md` | Diagnostics for missing binary, IPC/`XDG_RUNTIME_DIR`, protocol mismatch, and empty/AI issues |
| `skills/terminal-helper/references/privacy.md` | Local-first privacy architecture summary and mandatory agent safety rules |
| `skills/terminal-helper/scripts/check-install.sh` | Read-only Bash check for Linux/WSL (OS, binaries, `XDG_RUNTIME_DIR`, version, daemon, AI status) |
| `skills/terminal-helper/scripts/check-install.ps1` | Read-only PowerShell 5.1+/7 check for Windows (binaries, PATH, config/DB paths, Named Pipe daemon, AI status) |
| `scripts/validate_agensi_skill.py` | Automated validator (YAML frontmatter, links, CLI parity, binary/network scan) and ZIP packager |
| `dist/terminal-helper-agensi.zip` | Marketplace-ready Agensi ZIP archive with `SKILL.md` at root (gitignored via `*.zip`) |
| `AGENSI_RELEASE_REPORT.md` | This release report and Agensi marketplace presentation |

---

## 5. Tests Executed and Results

| Check | Status | Details |
|-------|--------|---------|
| 1. `SKILL.md` YAML frontmatter validation | **Passed** | Verified via `python scripts/validate_agensi_skill.py` (`name: terminal-helper`, valid non-empty `description`). |
| 2. Skill name & description check | **Passed** | Confirmed `terminal-helper` and descriptive trigger text parsed cleanly. |
| 3. Referenced files existence | **Passed** | All links in `SKILL.md` and `references/*.md` and referenced scripts verified on disk. |
| 4. Documented CLI command parity | **Passed** | Cross-checked every `ggnmem ...` command in `SKILL.md` and `references/*.md` against `ggnmem-cli/src/main.rs` routers. |
| 5. Script syntax checks | **Passed** | `bash -n` exited `0`; PowerShell AST `[System.Management.Automation.Language.Parser]::ParseFile` reported 0 syntax errors. |
| 6. Missing-installation behavior | **Passed** | Executed `check-install.ps1` in Windows PowerShell 5.1 (`exit 1`) and PowerShell 7 (`pwsh`, `exit 1`), and `check-install.sh` in WSL Ubuntu (`exit 1`) and Git Bash (`exit 1`, unsupported MINGW notice). |
| 7. Daemon-unavailable behavior (script layer) | **Passed** | Tested `check-install.sh` (WSL Ubuntu) and `check-install.ps1` (`pwsh`) with temporary mock `ggnmem` returning IPC error -> both exited `2` with daemon-free fallback guidance. |
| 7b. Daemon-running check (script layer) | **Passed** | Tested `check-install.sh` (WSL Ubuntu) and `check-install.ps1` (`pwsh`) with temporary mock `ggnmem` returning `state: Running` -> both exited `0`. |
| 8. Live `ggnmem` search (`search --json`, `semantic --json`) | **Not tested (Blocked)** | **Blocked by environment:** Neither `cargo`/`rustc` nor prebuilt `ggnmem`/`ggnmem-daemon` binaries are installed on the Windows host or WSL Ubuntu (`which cargo ggnmem` returned none). Verified behavior by inspecting `ggnmem-cli/src/main.rs` and `ggnmem-daemon/src/storage.rs`. |
| 9. Live empty search results | **Not tested (Blocked)** | **Blocked by environment** (no compiled binary available locally). Code inspection of `ggnmem-cli/src/main.rs` lines 1050-1072 and 2326-2330 identified the plain-text empty-result behavior when `--json` is passed, which is explicitly documented in `SKILL.md` and `references/commands.md`. |
| 10. No network transmission in skill | **Passed** | Automated scan of `scripts/*` confirmed zero `curl`, `wget`, `irm`, `iex`, `Invoke-WebRequest`, or `Invoke-RestMethod` calls. |
| 11. No executable binaries bundled | **Passed** | Automated scan confirmed no `.exe`, `.dll`, `.so`, `.dylib`, `.onnx`, `.db`, PE (`MZ`), or ELF headers in `skills/terminal-helper/` or the ZIP. |
| 12. Windows / Linux script compatibility | **Passed** | Verified `check-install.ps1` on Windows PowerShell 5.1 & PowerShell 7, and `check-install.sh` on WSL Ubuntu Linux & Git Bash. |
| 13. ZIP structure verification | **Passed** | Inspected `dist/terminal-helper-agensi.zip`: `SKILL.md`, `references/*`, and `scripts/*` are directly at ZIP root (`scripts/check-install.sh` has `0o755`). |
| 14. ZIP size < 50 MB | **Passed** | `dist/terminal-helper-agensi.zip` is **17.36 KB** (`17,778` bytes). |

---

## 6. Security and Privacy Assessment

- **Local-First Enforcement:** The skill operates purely as a CLI wrapper over local `ggnmem` binaries. No cloud API, external endpoint, or telemetry exists in the skill or scripts.
- **Read-Only Verification Scripts:** `check-install.sh` and `check-install.ps1` perform read-only checks only; they never download binaries, install software, alter `PATH`, edit shell RC files, or read raw `.bash_history`/`.zsh_history` files.
- **Untrusted Data & No Auto-Execution:** `SKILL.md` and `references/privacy.md` explicitly classify retrieved commands as untrusted historical data and forbid agents from executing retrieved commands without explicit user confirmation.
- **Secret Protection:** Documented `ggnmem-db/src/filter.rs` pre-ingestion filtering (`password=`, `passwd=`, `secret=`, `token=`, `api_key=`, `apikey=`) and added defense-in-depth redaction guidance for agents.

---

## 7. Supported Operating Systems & Known Limitations

### Supported Operating Systems
- **Linux (`x86_64`, `aarch64`)**: Full CLI, daemon (Unix Domain Socket), `bash`/`zsh` hooks, history import, and local AI semantic search.
- **WSL (`x86_64`, `aarch64`)**: Supported as Linux; requires `$XDG_RUNTIME_DIR` to be set.
- **Windows (`x86_64`)**: Supported for CLI, daemon (Named Pipe `\\.\pipe\ggnmem_ipc`), Task Scheduler autostart, search, and offline knowledge base.
- **macOS**: **Not officially supported** by release artifacts or `install.sh` (which exits on non-Linux `uname -s`).

### Known Limitations
1. **Windows Live Shell Hooks Missing:** `ggnmem init` only supports `bash` and `zsh`. Native PowerShell (`PSReadLine`) and `cmd.exe` live command capture hooks are not implemented yet.
2. **Empty `--json` Output Quirk:** When 0 matches exist, `ggnmem search ... --json` and `ggnmem semantic ... --json` print plain text (`no matching commands found...`) instead of `[]`. The skill explicitly instructs agents to handle non-`[` output safely.
3. **Embeddings Require Reindex:** Daemon live ingestion writes to `ggnmem.db` without computing vector embeddings inline; users must run `ggnmem ai reindex` (or `ai setup`/`ai install`) to update `vectors.db`.
4. **Daemon Model Config Hardcode:** `ggnmem-daemon/src/storage.rs` (`default_ai_config()`) uses `AiConfig::default()` (`all-MiniLM-L6-v2`) instead of reading `model_name` from `config.toml`, whereas `ggnmem semantic` reads `config.toml`.
5. **External Dependency:** Users must install `ggnmem` / `ggnmem-daemon` separately on their machine before the skill can search history.

---

## 8. Agensi Compliance Checklist

- [x] **ZIP archive:** `dist/terminal-helper-agensi.zip` created and integrity-tested (`testzip()` passed).
- [x] **`SKILL.md` at ZIP root:** Confirmed directly at archive root (no nested outer folder).
- [x] **Valid YAML frontmatter:** Starts/ends with `---`.
- [x] **Required frontmatter fields:** Includes `name` (`terminal-helper`) and `description`.
- [x] **Supporting docs & scripts:** Includes `references/` (4 guides) and `scripts/` (`check-install.sh`, `check-install.ps1`).
- [x] **ZIP size <= 50 MB:** 17.36 KB (0.03% of limit).
- [x] **No bundled Rust executables or binaries:** Verified zero executables/binaries inside ZIP.
- [x] **Separate installation instructions:** `SKILL.md` and `references/installation.md` clearly instruct users to install `ggnmem` independently.
- [x] **Scripts runnable on buyer's machine:** Standard Bash and PowerShell 5.1+/7 scripts with no hardcoded user paths.
- [x] **Local-first & privacy preserved:** Zero network calls in skill scripts; strict no-upload and no-auto-execute rules.

---

## 9. Agensi Marketplace Presentation

- **Skill Name:** `Terminal_helper`
- **Short Description:** Search, recall, and explain your local terminal command history by keyword or semantic meaning using `ggnmem`—100% offline and private.
- **Detailed Description:**  
  Integrate your AI coding agent with **Terminal_helper (`ggnmem`)**, the local-first Semantic Terminal Memory Engine written in Rust. Instead of digging through flat shell history files or risking cloud history uploads, this skill lets your AI agent query your local `ggnmem` SQLite + FTS5 + ONNX vector index using natural language, project-directory (`--cwd`) boosting, or exact keyword matching—and explain commands offline using built-in knowledge packs. Designed with strict security guardrails: retrieved history is treated as untrusted data and is never executed without your explicit approval.
- **Key Features:**
  - Hybrid search (`ggnmem search --mode hybrid --json`) combining SQLite FTS5 keyword/fuzzy matching with local ONNX embeddings (`all-MiniLM-L6-v2` / `bge-small-en-v1.5`) via Reciprocal Rank Fusion.
  - Project-aware recall (`--cwd`) and recency sorting (`--recent`).
  - Daemon-free fallback for direct semantic search (`ggnmem semantic --json`) and offline command explanations (`ggnmem explain`, `ggnmem ask`).
  - Safe, read-only cross-platform environment checks (`check-install.sh` for Linux/WSL, `check-install.ps1` for Windows).
  - Strict privacy & safety rules (no telemetry, no history upload, no silent installs, no auto-execution).
- **Supported AI Agents:** Claude Code, OpenAI Codex, Cursor, Antigravity, and other `SKILL.md`-compatible coding agents with local shell access.
- **Installation Requirements:** Requires the user to independently install `Terminal_helper` (`ggnmem` + `ggnmem-daemon`) on Linux (`x86_64`/`aarch64`), WSL, or Windows (`x86_64`).
- **Example User Requests:**
  - *"Find the command I previously used to build a Docker image."*
  - *"Search my terminal history for commands related to Git rebase."*
  - *"Find the command that started my local development server in this directory."*
  - *"Explain what `docker compose up -d --build` does."*
  - *"Check why `ggnmem` isn't returning semantic search results."*
- **Privacy Guarantees:** 100% local SQLite storage and local CPU ONNX inference; local-only IPC (Unix sockets / Windows Named Pipes); zero cloud APIs or telemetry; pre-ingestion filtering of common inline credential patterns (`password=`, `token=`, `api_key=`, etc.); never auto-executes retrieved commands.
- **Platform Compatibility:** Linux (`x86_64`, `aarch64`), WSL (`x86_64`, `aarch64`), Windows (`x86_64`). macOS is not officially supported.
- **Limitations:** Requires separate installation of `ggnmem`; Windows currently lacks live `bash`/`zsh`-style shell capture hooks (`ggnmem init` is Unix-only); semantic search requires enabling AI (`ggnmem ai setup` / `ggnmem ai reindex`).
- **Suggested Initial Price:** **$0 (Free)** as an official open-source companion integration for `Terminal_helper` to drive adoption (or **$5** if offered as a curated, convenience-packaged marketplace listing).

---

## 10. Instructions for Uploading to Agensi

1. **Pre-upload check (recommended on a machine with `ggnmem` installed):**
   - Run `ggnmem search "git" --json` and `ggnmem semantic "containers" --json` against a real local database to verify end-to-end live search in your environment.
2. **Re-run validation & packaging (if you edit any skill files):**
   ```bash
   python scripts/validate_agensi_skill.py
   ```
3. **Upload the ZIP:**
   - Sign in to your **Agensi.io** creator dashboard.
   - Select **Publish New Skill** (or **New Version**).
   - Upload `dist/terminal-helper-agensi.zip` (verify `SKILL.md` is at the root; size is 17.36 KB).
   - Paste the **Marketplace Presentation** fields from Section 9 above (Skill Name, Short/Detailed Description, Supported Agents, Compatibility, and Price).
   - Review the listing preview and submit for marketplace review.
