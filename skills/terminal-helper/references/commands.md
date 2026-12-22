# Terminal_helper (`ggnmem`) CLI Reference

Every command below is verified against `ggnmem-cli/src/main.rs` and its submodules (`v0.4.0-alpha`).

---

## Verification & Diagnostics

| Command | Daemon Required | Description |
|---------|-----------------|-------------|
| `ggnmem version [--verbose \| -v]` | No | Prints version, commit, build date, Rust version, target platform, ONNX compile flag, and AI config status. `--verbose` adds binary path, config path, DB path/size, model status, and PID check. |
| `ggnmem doctor` | Optional | Runs offline checks (binaries, config, DB, logs, shell hooks on Unix, AI/model health) and online checks if daemon is reachable (health, command count, DB stats, autostart, clipboard). |
| `ggnmem ping` | Yes | Sends IPC `Ping`; prints `pong`. |
| `ggnmem status` (alias: `health`) | Yes | Queries daemon health: `state`, `uptime_ms`, `queue`, `db_connected`, `platform`. Exits non-zero if daemon is unreachable. |

---

## Search & Retrieval Commands

### `ggnmem search <query> [options]` (Requires Daemon)
Searches captured/imported command history via daemon IPC.
- `--limit N` — Maximum results to return (default: `20`).
- `--cwd` — Boost results matching the current working directory.
- `--recent` — Sort by recency only, ignoring relevance weights.
- `--mode <MODE>` — Search strategy:
  - `hybrid` (alias `hyb`, **default**): Combines FTS5 keyword/fuzzy + local vector search using Reciprocal Rank Fusion (`k = 60`, FTS weight `0.6`, semantic weight `0.4`). Falls back to FTS5 automatically if no semantic matches exist.
  - `fts`: FTS5 trigram + prefix + fuzzy edit-distance search only.
  - `semantic` (alias `sem`): Vector similarity search only via daemon.
- `--json` — Outputs pretty-printed JSON array of `SearchResultSummary` objects:
  - `command`, `cwd`, `exit_code`, `duration_ms`, `completed_at_ms`, `run_count`, `match_kind` (`Exact` | `Prefix` | `Partial` | `Fuzzy`), `score` (`0.0`–`1.0`), `source` (`Fts` | `Semantic` | `Hybrid`).
- `--debug` — Displays FTS/SEM/HYB counts, per-result source tag, and client-side elapsed ms.

**Important behavior on empty results:** If zero results match, `ggnmem search` prints `no matching commands found for: <query>` (and may append built-in Knowledge Base suggestions) to stdout **even when `--json` is passed**, rather than printing `[]`.

### `ggnmem semantic <query> [options]` (No Daemon Required)
Runs vector similarity search directly from the CLI against `vectors.db` and `ggnmem.db`.
- Requires `ai_enabled = true` in `config.toml` and an existing `ggnmem.db`.
- `--limit N` — Maximum results (default: `10`).
- `--json` — Outputs JSON array of `{ command, cwd, exit_code, duration_ms, completed_at_ms, similarity }`.
- **Empty-result note:** Prints `no semantic results for: <query>` (and reindex hint) instead of `[]` even with `--json`.

### `ggnmem recent` (Requires Daemon)
Prints the 20 most recent captured commands (`[exit_code] duration timestamp cwd command`).

### `ggnmem export [--format json|csv] [--limit N]` (Requires Daemon)
Exports recent commands from the daemon (`--format json` default, or `--format csv`; default `--limit 100000`).

### `ggnmem ui` (Interactive — Do Not Use from Non-Interactive Agents)
Full-screen `ratatui` TUI (`Ctrl+R` replacement). Not suitable for headless agent calls.

---

## Offline Knowledge Base Commands (No Daemon Required)

Uses 6 built-in packs (`docker`, `git`, `linux`, `cargo`, `go`, `kubernetes`) plus optional user packs from `~/.config/ggnmem/knowledge/` (Linux/WSL) or `%APPDATA%\ggnmem\knowledge\` (Windows). These search curated reference entries, **not** the user's personal shell history.

| Command | Description |
|---------|-------------|
| `ggnmem ask "<query>"` | Suggests up to 5 commands with descriptions, category, confidence, and source. |
| `ggnmem explain "<cmd>"` | Explains command purpose, common flags, and examples (or suggests `ask` / fuzzy matches if unknown). |
| `ggnmem learn [topic]` | Lists topics or displays categorized beginner/intermediate/advanced commands for a topic. |
| `ggnmem knowledge list` | Lists loaded built-in and custom knowledge packs. |
| `ggnmem knowledge validate` | Validates built-in and custom knowledge packs. |

---

## Daemon Lifecycle Commands

| Command | Description |
|---------|-------------|
| `ggnmem start` | Spawns `ggnmem-daemon` in background, writes `daemon.pid`, verifies lock & startup health. |
| `ggnmem stop` | Stops the daemon (`kill` on Unix, `taskkill /PID <pid> /F` on Windows) and cleans up PID/socket files. |
| `ggnmem restart` | Stops then starts the daemon. |
| `ggnmem logs [--lines N]` | Prints last `N` lines (default `50`) of `daemon.log`. |
| `ggnmem autostart <enable\|disable\|status>` | Manages `systemd --user` / shell rc fallback (Unix) or Task Scheduler `ggnmem-daemon` task (Windows). |

---

## Database, History Import & Maintenance Commands

| Command | Daemon Required | Description |
|---------|-----------------|-------------|
| `ggnmem count` | Yes | Prints total indexed command count. |
| `ggnmem stats` | Yes | Prints usage stats, search metrics, DB size/fragmentation, retention settings, and top 5 commands. |
| `ggnmem db stats` | Yes | Prints low-level DB row counts, FTS estimate, page fragmentation, and last optimize timestamp. |
| `ggnmem optimize` | Yes | Runs SQLite optimization / VACUUM via daemon. |
| `ggnmem cleanup [--internal \| --duplicates \| --failed \| --older-than DAYS]` | Yes | Removes matching rows from the DB. **Destructive — ask user before running.** |
| `ggnmem import <auto\|bash\|zsh\|fish> [--dry-run] [--preview] [--file PATH]` | No | Imports existing Bash/Zsh/Fish history directly into `ggnmem.db` with deduplication and pre-ingestion secret filtering. |

---

## AI & Model Management Commands

| Command | Description |
|---------|-------------|
| `ggnmem ai status` | Shows `ai_enabled`, `semantic_search`, active model, provider/backend, vector count, and index progress. |
| `ggnmem ai doctor` | Verifies model files, SHA-256 integrity, ONNX load, sample embedding, and `vectors.db` health. |
| `ggnmem ai models` | Lists available models (`all-MiniLM-L6-v2` / `minilm`, `bge-small-en-v1.5` / `bge-small`) and install status. |
| `ggnmem ai setup` | Interactive 5-step wizard (select model, download from Hugging Face, verify, reindex, test search). |
| `ggnmem ai install [model]` | Downloads & verifies a model (interactive menu if `[model]` omitted). |
| `ggnmem ai enable [--no-install]` / `ggnmem ai disable` | Enables or disables AI config flags (`--no-install` skips interactive model download prompt). |
| `ggnmem ai use <model>` | Switches active model in `config.toml` (requires `ggnmem ai reindex` afterward). |
| `ggnmem ai verify-model [model]` | Verifies ONNX files, checksums, and test inference. |
| `ggnmem ai reindex` | Rebuilds all command embeddings in `vectors.db`. |
| `ggnmem ai benchmark` | Benchmarks load and embedding latency across installed models. |
| `ggnmem ai remove <model>` | Deletes an installed model directory. |

---

## Configuration, Hooks & Updates

- `ggnmem config show` / `ggnmem config set <key> <value>` — Views or updates `config.toml`.
- `ggnmem profile list` / `ggnmem profile apply <name>` — Lists or applies built-in resource/search profiles.
- `ggnmem init <bash|zsh>` — Prints shell hook script (Unix only; `Ctrl+R` TUI binding + `ggnmem ingest` background hook).
- `ggnmem ingest --command CMD --cwd DIR [...]` — Internal command invoked by shell hooks; silently no-ops if daemon is stopped.
- `ggnmem install` / `ggnmem uninstall [--full]` — Sets up or removes config, hooks, and autostart.
- `ggnmem update check` / `ggnmem self-update [--dry-run|--download-only|--verify|--extract-test]` / `ggnmem upgrade --bundle PATH` — Update management (makes GitHub API / release download requests when invoked).
