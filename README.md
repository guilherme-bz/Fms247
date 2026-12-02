# Fms247

**Lightweight 24/7 Windows network monitoring, written in pure Python.**

> 🌐 **Read in:** **English** · [Português](README.pt-BR.md) · _Español coming soon_

Fms247 is a FastAPI server + Windows agents that delivers the essentials you'd
find in Zabbix, PRTG or Pandora FMS — but configured in minutes, no license,
no Java. Designed for offices and factories with 10 to 300 Windows hosts,
printers, switches, DVRs and IoT devices on the same network.

![license](https://img.shields.io/badge/license-Apache%202.0-blue)
![python](https://img.shields.io/badge/python-3.11%2B-blue)
![windows](https://img.shields.io/badge/platform-Windows-lightgrey)
[![latest](https://img.shields.io/github/v/release/guilherme-bz/Fms247?label=download)](https://github.com/guilherme-bz/Fms247/releases/latest)

> **Status**: v1.1.x — first public series. Used in production since 2026.
> See [CHANGELOG.md](CHANGELOG.md) for the development history.

---

## ⬇️ Download & install (no compiling needed)

If you just want to **use** Fms247, grab the prebuilt installers from the
releases page — they are standalone (Python, nssm, everything bundled):

<p align="center">
  <a href="https://github.com/guilherme-bz/Fms247/releases/latest/download/Fms247-Setup.exe">
    <img src="https://img.shields.io/badge/⬇️%20Download%20Server-Latest-brightgreen?style=for-the-badge" alt="Download server installer" />
  </a>
  <a href="https://github.com/guilherme-bz/Fms247/releases/latest/download/Fms247-Agent-Setup.exe">
    <img src="https://img.shields.io/badge/⬇️%20Download%20Agent-Latest-blue?style=for-the-badge" alt="Download agent installer" />
  </a>
</p>

Clicking a button starts the download directly. The [GitHub Releases page](https://github.com/guilherme-bz/Fms247/releases/latest) is also available for version history and SHA256 verification.

**On the server** (1 Windows machine that stays up 24/7):
1. Download `Fms247-Setup.exe` (~30 MB)
2. Double-click → Next → Install → Open dashboard
3. Create the admin on the setup screen → done, dashboard at `http://localhost:9100`

**On monitored workstations/servers** (machines to be monitored):
1. From the dashboard, Agents tab → "Download ZIP" (or grab `Fms247-Agent-Setup.exe` from releases)
2. Run as administrator on each machine — the agent discovers the server automatically (UDP broadcast)

Devices without an agent (switches, printers, cameras) are monitored via
ping/WMI automatically after the first scan.

### Verify integrity (optional)

Each release ships SHA256 hashes of the `.exe` files. Compare with your download:

```powershell
Get-FileHash .\Fms247-Setup.exe -Algorithm SHA256
```

---

## Main features

**Discovery**
- ARP + ping + reverse DNS scan of the local network
- Automatic classification into 15+ categories (server, workstation, printer,
  switch, firewall, access point, camera, DVR, VoIP, Raspberry Pi, IoT, etc.)
- OUI enrichment from IEEE (identifies vendor by MAC)
- LDAP query against Active Directory for OU/computer data

**Monitoring**
- **Native Windows agents** (Python 3.11+, service via NSSM) reporting every
  1 min: CPU, RAM, disk, uptime, logged-in users, top 10 processes,
  **Windows Event Log** (BSOD, Kernel-Power, disk/driver failures)
- **Remote WMI** optional for agent-less machines (CPU/RAM/disk/OS)
- Continuous ping to classify online/offline
- Keeps 24h of process snapshots for forensic analysis

**Dashboard**
- Overview with KPIs (total hosts, online, offline, active agents)
- Automatic "hosts to watch" (CPU/RAM/disk ≥ 85% or offline)
- Per-host detail page: gauges, 2h/24h/7d charts, top-10 processes,
  event history, **last crash diagnostic** (correlates checkin gap +
  Windows Event Log)
- Label printing with QR codes (4 formats including A4 3×8 grid with cut guides)
- Dark/light mode
- Agents tab, Credentials (DPAPI), Discovery, Config
- **Trilingual dashboard** (EN/PT/ES)

**Operation**
- Zero heavy dependencies: `fastapi`, `uvicorn`, `bcrypt`, `wmi`, `pywin32`,
  `ldap3`, `qrcode`. SQLite database.
- Hot-swap: a single `aplicar_update.bat` updates with no perceivable downtime
- Automatic retention (metrics 7d, events 180d — configurable)
- 30-day web session, cookie refreshes on every request

---

## Screenshots

_(screenshots in `docs/screenshots/` — contribute one from your deployment!)_

---

## How it works (architecture)

```
  [ Windows Agent ]  ---POST---> [ Fms247 Server ]  <---HTTP---  [ Admin Browser ]
   (each workstation)             (FastAPI + SQLite)              (Dashboard)
       |                              |
       +- CPU, RAM, disk              +- ARP/ICMP network scan
       +- uptime, processes           +- Remote WMI (if credentialed)
       +- Windows Event Log           +- LDAP to AD (optional)
       +- hwinfo (CPU model, etc.)    +- Heuristic classification
       |                              +- Daily retention
       +- Automatic re-enroll
```

- The agent is a Windows service (`nssm.exe`) running `python agent.py` inside a venv
- The server is also a Windows service, listening at `http://<server>:9100`
- Communication is HTTP, token per agent (generated on enroll)
- Single database at `C:\ProgramData\Fms247\fms.db`

---

## Install — options

### 🙂 Easy mode: download & install (above)

See the **⬇️ Download & install** section at the top. Nothing extra needed.

### 🛠️ Dev mode: build from source

Only if you want to **modify** Fms247 or audit before running.
Requires Windows + Python 3.11+ + [Inno Setup 6](https://jrsoftware.org/isdl.php).

```cmd
git clone https://github.com/guilherme-bz/Fms247.git
cd Fms247\server
build.bat
```

Produces `output\Fms247-vX.Y.Z-Setup.exe` identical to the release.
Details in [BUILD.md](BUILD.md).

### WMI credential (optional — for agentless hosts)

After installing, if you want to monitor hosts without installing an agent on them
(switches, legacy workstations), go to **Credentials → New credential**:
- Name: `wmi_default`
- User: `.\administrator` (or `DOMAIN\user`)
- Password: the password

For local Windows accounts, enable UAC Remote Restrictions on the monitored machine:
```cmd
reg add HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System /v LocalAccountTokenFilterPolicy /t REG_DWORD /d 1 /f
```

---

## Requirements

| Component | Minimum version | Notes |
|---|---|---|
| Python | 3.11 | Tested on 3.11, 3.12, 3.13, 3.14 |
| Windows (server) | Server 2019 / Win10 20H2 | Service via NSSM |
| Windows (agents) | 10 / Server 2016 | Python needed in PATH |
| Network | Flat or routed LAN | Agents need to reach `http://server:9100` |
| Ports | 9100/TCP (dashboard), 135/TCP (WMI optional), 9101/UDP (discovery) | |

---

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for:
- How to open issues (bug report / feature request)
- How to open pull requests
- Code and commit conventions
- Development environment setup

Security issues: **do not** open an issue — see [SECURITY.md](SECURITY.md).

---

## 💛 Support the project

Fms247 is maintained in my spare time and used in a few factories in production.
If it saved you money on monitoring licenses or saved your IT team hours,
consider supporting:

- **[☕ Ko-fi](https://ko-fi.com/guilhermedj)** — one-time, accepts credit card
- **[☕ Buy Me a Coffee](https://buymeacoffee.com/guilhermedj)** — one-time or monthly
- **PIX** (Brazil): scan the QR in [docs/DONATE.md](docs/DONATE.md)

Companies using it in production: consider opening an issue with the
`enterprise-support` label on [GitHub Issues](https://github.com/guilherme-bz/Fms247/issues)
for paid support, custom features or training.

**Non-monetary ways to help:**
- ⭐ Star the repository (hugely helps discoverability)
- 📝 Translate messages, open PRs with better technical terms in your language
- 🐛 File detailed issues when you find bugs
- 📣 Share with other admins / infra teams

---

## Roadmap

Backlog ideas (order TBD):

- [x] Internationalization (EN/PT/ES) of the installer + dashboard
- [ ] Notifications (email/webhook/Telegram) on critical alerts
- [ ] LDAP authentication (today only local users)
- [ ] Documented public API (OpenAPI/Swagger)
- [ ] Server Docker image
- [ ] Linux agents (partially possible — psutil works)
- [ ] Multi-tenant (today single-org)
- [ ] Plugins / custom-scan webhooks
- [ ] Code-signing certificate (stop SmartScreen)

Open an issue if you want to work on something!

---

## License

[Apache 2.0](LICENSE) — use freely in commercial or personal contexts,
just keep the credits.

---

## Credits

Developed from a real deployment at a factory with ~120 hosts.
Thanks to the Python, FastAPI, NSSM, qrcode and SQLite communities —
projects that make this kind of system viable in days, not months.
