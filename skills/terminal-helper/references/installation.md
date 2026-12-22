# Terminal_helper (`ggnmem`) Installation Guide

Users must install **Terminal_helper** (`ggnmem` and `ggnmem-daemon`) independently on their own machine. This skill does **not** bundle binaries and must **never** download or execute remote installers, modify `PATH`, edit shell RC files, or register startup services without explicit user approval.

---

## Supported Platforms

| Platform | Architecture | Official Release | Live Shell Hooks (`ggnmem init`) | Daemon IPC |
|----------|--------------|------------------|----------------------------------|------------|
| Linux | `x86_64`, `aarch64` | Yes (`ggnmem-linux-*.tar.gz`) | `bash`, `zsh` | Unix Domain Socket (`$XDG_RUNTIME_DIR/ggnmem/daemon.sock`) |
| WSL | `x86_64`, `aarch64` | Yes (`ggnmem-linux-*.tar.gz`) | `bash`, `zsh` | Unix Domain Socket (`$XDG_RUNTIME_DIR/ggnmem/daemon.sock`) |
| Windows | `x86_64` | Yes (`ggnmem-windows-x86_64.zip`) | **Not implemented** (`bash`/`zsh` only) | Windows Named Pipe (`\\.\pipe\ggnmem_ipc`) |
| macOS | `x86_64`, `arm64` | **Not supported** | Unsupported | Unsupported in official releases (`install.sh` rejects non-Linux) |

---

## Linux / WSL Installation

### Option 1: Official Online Bootstrap Installer (User-Initiated)
Review the installer script first if desired, then run:
```bash
curl -fsSL https://raw.githubusercontent.com/gagansokhal-coder/Terminal_helper/main/scripts/install-online.sh | bash
```

### Option 2: Manual Release Tarball
Download the latest release from GitHub Releases (`gagansokhal-coder/Terminal_helper`):
```bash
# x86_64:
wget https://github.com/gagansokhal-coder/Terminal_helper/releases/latest/download/ggnmem-linux-x86_64.tar.gz
# or aarch64:
wget https://github.com/gagansokhal-coder/Terminal_helper/releases/latest/download/ggnmem-linux-aarch64.tar.gz

tar xzf ggnmem-linux-*.tar.gz
bash install.sh
```

### Option 3: Build from Source (Rust 1.76+)
```bash
git clone https://github.com/gagansokhal-coder/Terminal_helper.git
cd Terminal_helper
cargo build --release
mkdir -p ~/.local/bin
cp target/release/ggnmem-cli ~/.local/bin/ggnmem
cp target/release/ggnmem-daemon ~/.local/bin/ggnmem-daemon
chmod +x ~/.local/bin/ggnmem ~/.local/bin/ggnmem-daemon
ggnmem install
```

### Linux / WSL Directory Layout
- **Binaries**: `~/.local/bin/ggnmem`, `~/.local/bin/ggnmem-daemon`
- **Config**: `$XDG_CONFIG_HOME/ggnmem/config.toml` (default `~/.config/ggnmem/config.toml`)
- **Database**: `$XDG_DATA_HOME/ggnmem/ggnmem.db` (default `~/.local/share/ggnmem/ggnmem.db`)
- **AI models & vectors**: `$XDG_DATA_HOME/ggnmem/models/` and `$XDG_DATA_HOME/ggnmem/ai/vectors.db`
- **State / PID / Logs**: `$XDG_STATE_HOME/ggnmem/` (default `~/.local/state/ggnmem/`)
- **IPC Socket**: `$XDG_RUNTIME_DIR/ggnmem/daemon.sock` (requires `$XDG_RUNTIME_DIR` to be set)

---

## Windows (`x86_64`) Installation

### Option 1: Official PowerShell Installer (User-Initiated, PowerShell 5.1+)
```powershell
irm https://ggnmem.mytechy.in/install.ps1 | iex
```
This verifies SHA-256 checksums, installs binaries to `%LOCALAPPDATA%\ggnmem\bin\`, adds that directory to User `PATH`, creates `%APPDATA%\ggnmem\config.toml`, and starts the daemon.

### Option 2: Manual Release ZIP or Build from Source
1. Download `ggnmem-windows-x86_64.zip` and `checksums.txt` from [GitHub Releases](https://github.com/gagansokhal-coder/Terminal_helper/releases), verify the SHA-256 checksum, extract `ggnmem.exe` and `ggnmem-daemon.exe` into `%LOCALAPPDATA%\ggnmem\bin\`, and add `%LOCALAPPDATA%\ggnmem\bin` to User `PATH`.
2. Or build from source with Rust 1.76+ (note `.cargo/config.toml` and MSVC `/MD` CRT requirements in `release.yml` when building with `ort` / `onnx` on Windows):
   ```powershell
   cargo build --release
   ```
   Copy `target\release\ggnmem-cli.exe` to `%LOCALAPPDATA%\ggnmem\bin\ggnmem.exe` and `target\release\ggnmem-daemon.exe` to `%LOCALAPPDATA%\ggnmem\bin\ggnmem-daemon.exe`, then run `ggnmem install`.

### Windows Directory Layout
- **Binaries**: `%LOCALAPPDATA%\ggnmem\bin\ggnmem.exe`, `%LOCALAPPDATA%\ggnmem\bin\ggnmem-daemon.exe`
- **Config**: `%APPDATA%\ggnmem\config.toml`
- **Database**: `%LOCALAPPDATA%\ggnmem\data\ggnmem.db`
- **AI models & vectors**: `%LOCALAPPDATA%\ggnmem\ai\models\` and `%LOCALAPPDATA%\ggnmem\data\ai\vectors.db`
- **State / PID / Logs**: `%LOCALAPPDATA%\ggnmem\daemon.pid` and `%LOCALAPPDATA%\ggnmem\logs\`
- **IPC Named Pipe**: `\\.\pipe\ggnmem_ipc` (overridable via `GGNMEM_NAMED_PIPE`)

### Windows Limitations
- `ggnmem init` only supports `bash` and `zsh`. Native PowerShell (`PSReadLine`) and `cmd.exe` live shell hooks are **not** implemented in the current release.
- Users on Windows can still run the daemon, query/import history files (e.g., from Git Bash/WSL paths via `ggnmem import bash --file <path>`), use `ggnmem search`, `ggnmem semantic`, `ggnmem ask`, `ggnmem explain`, and `ggnmem ui`.

---

## Initial Verification & Setup (After User Installs)

```bash
# 1. Verify binaries and environment
ggnmem version
ggnmem doctor

# 2. Start the background daemon
ggnmem start
ggnmem status

# 3. (Linux/WSL) Preview and import existing shell history
ggnmem import auto --dry-run
ggnmem import auto

# 4. (Optional) Enable local AI semantic search (~80 MB MiniLM-L6-v2 or ~130 MB BGE-Small)
ggnmem ai setup
# Or non-interactively:
ggnmem ai enable --no-install
ggnmem ai install all-MiniLM-L6-v2
```

After initial model download, all command capture, FTS5 search, and ONNX semantic inference run 100% offline.
