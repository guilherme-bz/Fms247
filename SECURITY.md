# Security policy

## Reporting vulnerabilities

**Do not open a public issue** for security problems.

Instead, send a private email to the maintainer:

- **Email**: `<put-your-email-here>`  _(update before publishing)_
- **Subject**: `[Fms247 Security] <short description>`

Include in the email:

1. Affected Fms247 version
2. Description of the vulnerability
3. Steps to reproduce (proof of concept, if you have one)
4. Potential impact
5. Any suggested fix (optional)

Response within **7 days**. Fix coordinated with you before public disclosure.

## Scope

Consider the following as security issues:

- RCE (Remote Code Execution) on the server or agent
- Injection (SQL, command, template) via any endpoint/field
- Authentication bypass or privilege escalation
- Leak of stored credentials (DPAPI/vault)
- CSRF on sensitive endpoints
- XSS in the dashboard
- SSRF
- Anything that lets a non-admin user perform admin actions

Not a security issue:

- Expected but insecure **by design** behavior (e.g., WMI with
  `LocalAccountTokenFilterPolicy=1` reduces Windows security — this is
  the operator's choice, documented)
- Lack of HTTPS on the deployment (operator's responsibility — reverse
  proxy is recommended)
- Dependency problem (`fastapi`, `pywin32`, etc.) without a reproducible
  exploit in the Fms247 context — report it to the dependency project

## Best practices for operators

- **Never** expose port 9100 to the public internet. Use VPN or a reverse
  proxy with additional authentication.
- **Use HTTPS** in production (nginx/Caddy/IIS in front).
- **Change the admin password** immediately after the initial setup.
- The WMI credential should be a dedicated account (never a personal Domain Admin).
- Regularly back up `C:\ProgramData\Fms247\fms.db` — it contains
  configuration and encrypted credentials.
- Monitor `fms-*.log` for suspicious `WARNING 401:` entries (auth attempts).
