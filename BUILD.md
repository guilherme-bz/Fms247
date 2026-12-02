# Build & Deploy — Fms247

Detailed instructions to generate the installers and push to production.

## Prerequisites

### On the machine that will **build** the installers

- Windows (any version 10/11/Server 2019+)
- Python 3.11 or newer (to run PyInstaller on the agent build)
- Inno Setup 6 (to generate the `.exe` — https://jrsoftware.org/isdl.php)
- Packages: `pip install -r agent/requirements.txt` (includes `pyinstaller`)

### On the target machines (server and workstations running Fms247)

- Windows 10/11/Server 2019+
- **NO external prerequisites** — the Setup.exe bundles everything:
  - `nssm.exe` 2.24 x64 (in `server/assets/nssm.exe` and `agent/assets/nssm.exe`)
  - **Bundled Python 3.13.1 Windows installer** (in `server/assets/python-installer.exe`)
    - The Fms247 installer detects any existing Python 3.11+ first
    - If none is found, it installs the bundled Python silently (without touching PATH)
    - Supports Python 3.11, 3.12, 3.13, 3.14 — uses whichever is available

### Optional files in `server/assets/`

- `python-installer.exe` — Python 3.13.x Windows installer (~27 MB).
  - Download from: https://www.python.org/ftp/python/3.13.1/python-3.13.1-amd64.exe
  - Rename to `python-installer.exe` and place in `server/assets/`
  - If omitted, the Setup.exe is ~5 MB but requires Python 3.11+ preinstalled
  - If included, the Setup.exe is ~35 MB but fully standalone

## Step 1 — Prepare Python for the build

Any Python 3.11+ on the build machine will do (to run PyInstaller).
No specific install path is required — `py -3` or `python` is enough.

## Step 2 — Build the server

Inside the `server/` folder:

```batch
build.bat
```

This invokes Inno Setup and produces:

```
server/output/Fms247-vX.Y.Z-Setup.exe
```

## Step 3 — Install the server on the local server

Right-click the `.exe` → **Run as administrator**.

The installer does everything on its own:

1. Copies the Python code to `C:\Program Files\Fms247\`
2. Creates `C:\ProgramData\Fms247\` (database + logs + agent packages)
3. Installs Python dependencies (`pip install -r requirements.txt`)
4. Opens the firewall for TCP 9100 inbound
5. Registers the `Fms247` Windows service via NSSM
6. Starts the service
7. Opens the browser at `http://localhost:9100`

**First screen** — wizard:

- Create the initial admin user (e.g., `admin` + password ≥ 6 chars)

After logging in, go to **Credentials** and register:

| Name | Type | User | Password |
|---|---|---|---|
| `ad_bind` | ldap | `domain\support` | (real password) |
| `wmi_default` | windows | `domain\support` | (real password) |

In **Config**, double-check:

- `subnets` = `192.168.1.0/24` (or more, comma-separated)
- `ad_enabled` = `1`
- `ad_domain` = `your-domain.local`

Go back to **Overview** and click **Scan** on the top-right. In ~1 min the hosts table fills in.

## Step 4 — Build the agent (optional)

Inside the `agent/` folder:

```batch
build.bat
```

This:

1. Runs `build_exe.bat` — PyInstaller packs `agent.py` + Python + deps into `dist/Fms247-Agent.exe` (one-file, ~15 MB)
2. Runs Inno Setup — produces `output/Fms247-Agent-vX.Y.Z-Setup.exe` (~17 MB)

## Step 5 — Publish the agent installer

Copy the installer to the server:

```powershell
# From the build machine:
Copy-Item .\agent\output\Fms247-Agent-vX.Y.Z-Setup.exe `
          -Destination \\server\c$\ProgramData\Fms247\agents\

# On the server, create latest.txt so it knows the current version:
Set-Content -Path C:\ProgramData\Fms247\agents\latest.txt -Value "X.Y.Z"
```

Now the endpoint `http://server:9100/download/agent` redirects to the latest `.exe`.

## Step 6 — Roll out the agent to end machines

Open the dashboard → **Agents** tab, copy the installer link and send it to users by chat/email:

> Install the IT monitoring agent:
> http://server:9100/download/agent
> Right-click → Run as administrator

If all users are local admins, the install runs in seconds. The agent shows up in the Agents tab in ~60 s.

## Troubleshooting

### "The server doesn't start on the local server"

```powershell
# View the service log
Get-Content C:\ProgramData\Fms247\logs\service-stderr.log -Tail 50

# Test manually:
cd "C:\Program Files\Fms247"
& "C:\Program Files\Python314\python.exe" app.py
```

Common errors:
- **Service enters "paused" state with exit code 2** (NSSM: `ran for less than 1500 ms`) →
  dependencies ended up in the user's site-packages instead of global, due to PEP 668.
  Run the `hotfix_servico_pausado.bat` in `C:\Program Files\Fms247\`.
  v1.1.11+ installs correctly from the start.
- `ModuleNotFoundError` → did you run `pip install` as administrator? Retry with:
  `& "C:\Program Files\Python314\python.exe" -m pip install --break-system-packages -r requirements.txt`
- Port 9100 already in use → change in `config.ini` + firewall rule + restart

### "Scan does not find hosts"

- Local-server Windows Firewall blocking outbound ICMP → unblock
- Target hosts blocking inbound ICMP → `netsh advfirewall firewall add rule name="ICMPv4" protocol=icmpv4:8,any dir=in action=allow` (via GPO)

### "AD does not populate hosts"

- `ad_bind` credential missing or wrong
- `domain\support` has no read permission on AD (rare — domain users usually do)
- Manual test with `ldap3`:
  ```powershell
  & "C:\Program Files\Python314\python.exe" -c "from ldap3 import Server, Connection; c = Connection(Server('domain.local'), user='support@domain.local', password='YOUR_PASSWORD', auto_bind=True); print('OK')"
  ```

### "WMI collects nothing from any machine"

- Wrong `wmi_default` credential, or the client's firewall blocking DCOM (port 135 + dynamic range)
- On the client, check: `netsh advfirewall firewall show rule name="Windows Management Instrumentation (DCOM-In)"`
- If blocked, use GPO: Computer Configuration → Policies → Windows Settings → Security Settings → Windows Defender Firewall → Rules → predefined "Windows Management Instrumentation" → Allow

### "Agent does not appear in the dashboard after installing"

```powershell
# On the client:
Get-Content C:\ProgramData\Fms247\Agent\logs\agent-*.log -Tail 30
```

Common causes:
- Wrong server URL in `C:\ProgramData\Fms247\Agent\config.ini` → fix it and `Restart-Service Fms247-Agent`
- Norton 360 blocking the `.exe` → add an exclusion for `C:\Program Files\Fms247\Agent\`
- Client firewall blocking outbound 9100 → unblock

## Updates

To publish a new version:

1. Bump `VERSION` in `server/app.py`, `server/installer.iss` and `server/database.py` (if the schema changed)
2. Run `server/build.bat`
3. On the local server, run the new Setup — it stops the service, updates files, restarts
4. (Optional) For the agent: bump `VERSION` in `agent/agent.py` and `agent/installer.iss`, build, copy to `agents/`, update `latest.txt`
5. Or, more automated: push a `vX.Y.Z` git tag — GitHub Actions builds both installers and attaches them to the new Release (see `.github/workflows/release.yml`)
