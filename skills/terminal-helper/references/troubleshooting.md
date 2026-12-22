# Terminal_helper (`ggnmem`) Troubleshooting Guide

---

## 1. `ggnmem: command not found`
- **Cause:** Not installed, or install bin directory is not in `PATH`.
- **Check:**
  - Linux/WSL: check `~/.local/bin/ggnmem` and `~/.local/bin/ggnmem-daemon`.
  - Windows: check `%LOCALAPPDATA%\ggnmem\bin\ggnmem.exe` and `%LOCALAPPDATA%\ggnmem\bin\ggnmem-daemon.exe`.
- **Action:** Direct the user to [installation.md](installation.md). Do not modify `PATH` or install binaries without explicit user consent.

---

## 2. Daemon Not Running / IPC Connection Failed
**Symptoms:**
- `connect to ggnmem daemon` (IPC connection failure to `ggnmem-daemon`)
- `ggnmem status` or `ggnmem search` fails immediately.

**Checks:**
1. Run `ggnmem status` or `ggnmem doctor`.
2. Inspect daemon logs: `ggnmem logs --lines 50`.
3. **Linux/WSL specific (`MissingRuntimeDir`):** `ggnmem-daemon` and `ggnmem` require `$XDG_RUNTIME_DIR` to place `daemon.sock`.
   - Check `echo "$XDG_RUNTIME_DIR"`.
   - If empty (common in minimal containers or some WSL setups), the user can export `XDG_RUNTIME_DIR="/tmp/xdg-$UID"` (with `0700` permissions) before running `ggnmem start`.
4. **Stale PID / Socket files:** `ggnmem start` automatically cleans stale `daemon.pid` and `daemon.sock` if the advisory `fs2` lock is not held. If `ggnmem` still reports issues, check `ggnmem logs`.
5. **Daemon-free alternatives while daemon is stopped:**
   - `ggnmem semantic "<query>" --json` (if AI is enabled and indexed)
   - `ggnmem explain "<cmd>"`
   - `ggnmem ask "<query>"`

---

## 3. `daemon protocol mismatch`
**Symptom:**
`daemon protocol mismatch: CLI uses IPC protocol v2, daemon uses v...`
- **Cause:** CLI and running daemon were built from different versions (or an older daemon remained running after an upgrade).
- **Fix (with user approval):**
  ```bash
  ggnmem restart
  ```

---

## 4. Search Returns Empty Results
**Possible causes:**
1. **No commands captured yet:** Run `ggnmem count` (requires daemon) or `ggnmem doctor`.
   - On Linux/WSL, check if shell hooks are installed (`grep "ggnmem init" ~/.bashrc ~/.zshrc`) and import existing history with `ggnmem import auto --dry-run` -> `ggnmem import auto`.
2. **Windows shell capture limitation:** `ggnmem init` only supports `bash` and `zsh`. Native PowerShell and `cmd.exe` do not auto-ingest commands into `ggnmem`. Users on Windows can import existing bash/zsh/fish history files via `ggnmem import <shell> --file <path>`.
3. **Filtered by pre-ingestion rules (`ggnmem-db/src/filter.rs`):**
   `ggnmem` intentionally refuses to store:
   - Empty or 1-character commands.
   - `ggnmem` / `ggnmem-*` commands.
   - Shell control/navigation/env noise: `exit`, `logout`, `clear`, `reset`, `history`, `true`, `false`, `:`, `source`, `.`, `cd`, `pushd`, `popd`, `export`, `unset`, `set`, `alias`, `unalias`, `eval`.
   - Commands containing inline secret patterns: `password=`, `passwd=`, `secret=`, `token=`, `api_key=`, `apikey=`.
4. **JSON parsing error on empty results:**
   Both `ggnmem search ... --json` and `ggnmem semantic ... --json` output plain-text (`no matching commands found for: ...` or `no semantic results for: ...`) when 0 matches exist instead of `[]`. Treat non-`[` output as an empty result set.

---

## 5. Semantic Search Issues
- **`AI features are disabled`:** Enable AI via `ggnmem ai setup` (interactive) or `ggnmem ai enable --no-install` + `ggnmem ai install all-MiniLM-L6-v2`.
- **`no semantic results` or `0 / N` index progress:** Live daemon ingestion writes to `ggnmem.db` without computing embeddings inline. Run `ggnmem ai reindex` to populate `vectors.db`.
- **N-gram fallback instead of ONNX:** If `ggnmem ai status` shows `N-gram (fallback)` / `feature hashing`, the ONNX model files (`model.onnx`, `tokenizer.json`) are not installed. Run `ggnmem ai doctor` and `ggnmem ai install all-MiniLM-L6-v2`.
- **Model mismatch note:** In `v0.4.0-alpha`, `ggnmem semantic` reads `model_name` from `config.toml`, whereas the daemon's hybrid/semantic search path (`ggnmem-daemon/src/storage.rs`) initializes `AiConfig::default()` (`all-MiniLM-L6-v2`). If using `bge-small-en-v1.5`, prefer `ggnmem semantic` for pure vector queries or keep `all-MiniLM-L6-v2` active for daemon hybrid search.
