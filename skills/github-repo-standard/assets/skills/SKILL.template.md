---
name: your-project-name
description: Deploy, verify readiness, and call the core CLI/API of Your Project. Use when the user asks to install, configure, health-check, or integrate with this tool.
license: Apache-2.0
compatibility: Docker Compose v2, Python 3.12+
metadata:
  repository: https://github.com/<owner>/<repo>
  version: "0.1.0"
---

# Your Project Name (`your-project-name`)

> **Security**: Never hardcode production secrets, never commit `.env` or real customer data, and never run destructive volume commands (`docker compose down -v`) on environments with data.

## 1. Environment Detection & Adaptive Deployment

Detect the host environment before running commands instead of assuming POSIX Bash or `amd64`:

| Check | Linux / macOS | Windows (x64 or ARM) |
| :--- | :--- | :--- |
| **Container Engine** | Native Docker Engine / Docker Desktop | Docker Desktop with **WSL2 backend (Linux containers mode)** — never Windows Server native containers |
| **CPU Arch** | `uname -m` (`x86_64`→`amd64`, `arm64`/`aarch64`→`arm64`) | Multi-arch images (`linux/amd64` + `linux/arm64`) pull natively |
| **Shell / Scripts** | Run `bash` commands directly | Prefer **WSL2 Ubuntu Bash** (`wsl -e bash ...`) and keep the repo inside the WSL2 filesystem (avoid `/mnt/c`); in PowerShell use `$env:APP_VERSION="<version>"` before `docker compose ...` |
| **Optional Profiles on ARM64** | Inspect optional third-party images with `docker buildx imagetools inspect <image>` before enabling | Same — do not assume third-party profile images ship `linux/arm64` |

## 2. Quick Deployment

1. Copy/generate `.env` with strong random secrets (`mode 0600`).
2. Start services pinned to `<version>` (never `:latest`).

## 3. Health & Readiness Checks

- Liveness: `GET /health`
- Readiness (use for cutover/smoke): `GET /ready`
