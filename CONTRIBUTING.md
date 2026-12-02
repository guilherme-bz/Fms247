# Contributing to Fms247

Thank you for considering contributing! All help is welcome — from bug
reports to large new features.

**Financial support is also appreciated** to help keep the project active —
see [docs/DONATE.md](docs/DONATE.md). It's not required, but if Fms247
saved you money or time, consider it.

## Reporting bugs

Before opening a new issue, check [open issues](../../issues) in case the
problem has already been reported.

To report a bug, open an issue including:

- **Fms247 version** (`http://<server>:9100/api/health` returns `version`)
- **Python version + operating system** of the server
- **Agent version** (if the bug is in the agent)
- **Steps to reproduce**
- **Expected vs actual behavior**
- **Relevant logs** from `C:\ProgramData\Fms247\logs\fms-*.log` (filter by
  keyword related to your problem — don't paste the entire log)

A template is available at `.github/ISSUE_TEMPLATE/bug_report.md`.

## Suggesting features

Issues with the `enhancement` label are always welcome. Describe:

- **Use case**: what do you want to do that isn't possible today?
- **Proposed solution** (optional, if you have one in mind)
- **Alternatives considered**

## Pull requests

1. Fork the repository
2. Create a branch with a descriptive name (`feature/notifications-telegram`,
   `fix/wmi-timeout`)
3. Make small commits with clear messages (see below)
4. **Run local tests** (see "Testing" below)
5. Open the PR describing what changed and why
6. Link related issues if applicable (`Closes #123`)

### Commit convention

Simple format, in English preferred:

```
type: short description in the imperative mood

Longer explanation if needed (optional, up to ~70 col).
Issue references: Closes #42 / Fixes #99
```

Types used:
- `feat:` new feature
- `fix:` bug fix
- `refactor:` code change without behavior change
- `docs:` documentation only
- `chore:` build/deploy/maintenance

### Code convention

- **Python**: follow PEP 8. Use 4 spaces, never tabs.
- **Comments**: in English preferably (so international contributors can read).
  Comment on what **isn't obvious** from the code — don't restate the obvious.
- **No emojis in code/logs** (the dashboard may use them in the UI where it makes sense).
- **No heavy dependencies** — any new library in `requirements.txt` must be
  justified in the PR.

## Testing

The code is testable without heavy dependencies:

```bash
cd server
python3 -c "import py_compile; [py_compile.compile(f, doraise=True) for f in ['app.py', 'labels.py', 'dashboard_html.py', 'host_html.py', 'wmi_probe.py', 'database.py', 'retention.py']]"
```

If you changed server logic, write a quick smoke test like the ones scattered
across previous commits (mock `fastapi`, `conn` replaced by an SQLite tempdir).

CI runs these checks automatically on PRs — see
`.github/workflows/ci.yml`.

## Local development setup

### Server (on Windows or WSL)

```bash
python3 -m venv venv
# Windows
venv\Scripts\activate
# WSL / Linux
source venv/bin/activate

pip install -r server/requirements.txt
cd server
python app.py  # or: uvicorn app:app --port 9100
```

Access `http://localhost:9100`.

### Agent

On Windows, inside a venv:

```bash
pip install -r agent/requirements.txt
cd agent
python agent.py  # asks for the server URL on first run
```

## Areas that need help

Pick your preference on an issue with the `help wanted` label:

- **i18n**: more languages beyond EN/PT/ES for the dashboard
- **Notifications**: email/webhook/Telegram on critical alerts
- **Docker**: official server image
- **Linux agents**: psutil already covers it, systemd install is missing
- **Automated tests**: today we only have smoke tests
- **Code-signing certificate**: so the installer stops triggering SmartScreen

## Questions?

Open an [issue with the `question` label](../../issues/new?labels=question).
We respond as soon as possible.

---

By submitting a PR you agree your contribution will be licensed under
[Apache 2.0](LICENSE), consistent with the rest of the project.
