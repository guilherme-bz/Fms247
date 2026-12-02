# Release guide — how to publish `.exe` on GitHub

This project follows the pattern **source in the repo + binaries in the Releases**.
The code stays open for audits/forks, and end users download prebuilt
installers without having to compile.

## Model

```
github.com/guilherme-bz/Fms247/
├── (main source code) ← developers clone this
│   ├── server/
│   ├── agent/
│   ├── .github/workflows/release.yml  ← builds .exe automatically
│   └── ...
└── releases/                   ← end users download from here
    └── v1.1.15/
        ├── Fms247-Setup.exe             (stable, always points to latest)
        ├── Fms247-v1.1.15-Setup.exe     (30 MB, standalone)
        ├── Fms247-Agent-Setup.exe       (stable)
        ├── Fms247-Agent-v1.9.1-Setup.exe (15 MB)
        └── CHANGELOG.md
```

## Two paths to create a release

### Option A: automated via GitHub Actions (recommended)

Already configured in `.github/workflows/release.yml`. You only need to push
a tag:

```bash
# 1. Make sure app.py has the correct VERSION
grep '^VERSION' server/app.py
# VERSION = "1.1.15"

# 2. Commit the final state
git add -A
git commit -m "release v1.1.15"

# 3. Create and push the tag
git tag v1.1.15
git push origin main --tags
```

GitHub Actions fires:
1. Spins up a Windows runner (free up to 2000 min/month on public repos)
2. Installs Python 3.13, Inno Setup, downloads nssm + python-installer
3. Runs `iscc.exe installer.iss` in server and agent
4. Creates the Release with both `.exe` files attached (plus "stable" copies)
5. Uses `CHANGELOG.md` as the description

Watch it under **Actions** on GitHub. Takes ~5 minutes.

If it fails, open the workflow log — usually it's a broken path in the
`.iss` file or a missing asset.

### Option B: manual (upload from your PC)

If you prefer not to configure Actions yet:

1. Locally, run `build.bat` in server and agent (Windows required)
2. Open https://github.com/guilherme-bz/Fms247/releases/new
3. **Tag**: `v1.1.15` (create new)
4. **Title**: `v1.1.15 — short description`
5. **Description**: copy from the matching entry in `CHANGELOG.md`
6. **Attach files**: drag the 2 `.exe` files from `server/output/` and `agent/output/`
7. Publish release

The workflow also triggers on `release: published`, so a release created
through the UI will have the stable-copy step run automatically.

## Best practices

- **Tag = server version** (`v1.1.15` matches the `VERSION` in app.py)
- **Agent may have a different version** (it evolves at its own pace, it may
  be v1.9.1 while the server is v1.1.15). Include the full name in the .exe.
- **Pre-releases** (`v2.0.0-beta.1`): tick the "This is a pre-release" toggle
  in the UI, or set `prerelease: true` in the workflow. Stays separate from "latest".
- **Breaking changes**: bump major (`v2.0.0`), include a "Breaking
  changes" section in the CHANGELOG with step-by-step migration.
- **Never edit a published release** — create v1.1.15.1 for hotfixes.
  Users who already downloaded want the hash to be stable.

## Code signing (future)

Today the `.exe` triggers Windows SmartScreen ("Unknown publisher") because
it is unsigned. This scares users.

To sign it:
1. Buy a code signing certificate (**DigiCert**, **Sectigo**,
   **SSL.com** — ~US$ 200-400/year)
2. Add a pre-ISCC step to the workflow:
   ```
   SignTool sign /fd SHA256 /a /n "Fms247 Contributors" ...
   ```
3. After ~20 installs SmartScreen automatically whitelists the file
4. Use **EV code signing** (extended validation) for immediate whitelisting,
   costs 2-3x more

Low priority while the project is young — most admins know how to click
"More info → Run anyway" or run via elevated cmd.

## Pre-release checklist

- [ ] `VERSION` in `server/app.py` bumped
- [ ] `agent/agent.py` bumped if there was an agent change
- [ ] `CHANGELOG.md` has an entry for the new version with the correct date
- [ ] `py_compile` on every `.py` passes
- [ ] `build.bat` runs locally without errors
- [ ] Install the `.exe` on a clean Windows VM and verify it starts
- [ ] Test language switching EN/PT/ES
- [ ] Test agent auto-discovery
- [ ] Commit with message `release v1.1.15`
- [ ] `git tag v1.1.15 && git push --tags`
- [ ] Watch the Action, confirm the `.exe` was attached
- [ ] Post on LinkedIn / Twitter / r/selfhosted (optional)
