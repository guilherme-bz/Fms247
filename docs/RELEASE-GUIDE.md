# Guia de release — como publicar `.exe` no GitHub

Este projeto segue o padrão **fonte no repo + binários nas Releases**.
O código fica aberto pra auditoria/forks, e usuários leigos baixam
instaladores prontos sem precisar compilar.

## Modelo

```
github.com/SEU-USUARIO/fms247/
├── (código fonte principal) ← dev clona isso
│   ├── server/
│   ├── agent/
│   ├── .github/workflows/release.yml  ← builda .exe automático
│   └── ...
└── releases/                   ← usuários finais baixam daqui
    └── v1.1.9/
        ├── Fms247-v1.1.9-Setup.exe       (35 MB, standalone)
        ├── Fms247-Agent-v1.9.1-Setup.exe (15 MB)
        └── CHANGELOG.md
```

## Dois caminhos pra criar release

### Opção A: automática via GitHub Actions (recomendada)

Já está configurada em `.github/workflows/release.yml`. Precisa só pushar
uma tag:

```bash
# 1. Garante que app.py tem a VERSION correta
grep '^VERSION' server/app.py
# VERSION = "1.1.9"

# 2. Commita o estado final
git add -A
git commit -m "release v1.1.9"

# 3. Cria e pusha a tag
git tag v1.1.9
git push origin main --tags
```

GitHub Actions dispara:
1. Sobe runner Windows (grátis até 2000min/mês em repos públicos)
2. Instala Python 3.13, Inno Setup, baixa nssm + python-installer
3. Roda `iscc.exe installer.iss` no server e agent
4. Cria a Release com os 2 `.exe` anexados
5. Usa `CHANGELOG.md` como descrição

Acompanha em **Actions** no GitHub. Leva ~5 minutos.

Se der erro, abre o log do workflow — normalmente é path quebrado
no `.iss` ou asset faltando.

### Opção B: manual (upload do seu PC)

Se preferir não configurar Actions ainda:

1. Localmente, roda `build.bat` no server e agent (tem que ter Windows)
2. Abre https://github.com/SEU-USUARIO/fms247/releases/new
3. **Tag**: `v1.1.9` (cria nova)
4. **Título**: `v1.1.9 — correções do card de servidor + autodiscovery`
5. **Description**: copia da entrada correspondente do `CHANGELOG.md`
6. **Attach files**: arrasta os 2 `.exe` de `server/output/` e `agent/output/`
7. Publish release

## Boas práticas

- **Tag = versão do server** (`v1.1.9` corresponde ao `VERSION` do app.py)
- **Agent pode ter versão diferente** (ele evolui no próprio ritmo, pode
  ser v1.9.1 enquanto o server é v1.1.9). Inclua o nome completo no .exe.
- **Pre-releases** (`v2.0.0-beta.1`): marca o toggle "This is a pre-release"
  na UI, ou `prerelease: true` no workflow. Fica em separado da latest.
- **Breaking changes**: bump major (`v2.0.0`), inclui seção "Breaking
  changes" no CHANGELOG com step-by-step de migração.
- **Nunca edita uma release já publicada** — cria v1.1.9.1 pra hotfix.
  Usuários que já baixaram vão querer que o hash seja estável.

## Code signing (futuro)

O `.exe` gerado hoje dispara o SmartScreen do Windows ("Editor
desconhecido") porque não está assinado. Isso assusta usuários.

Para assinar:
1. Compra certificado de code signing (**DigiCert**, **Sectigo**,
   **SSL.com** — ~US$ 200-400/ano)
2. Adiciona no workflow um step pré-ISCC:
   ```
   SignTool sign /fd SHA256 /a /n "Fms247 Contributors" ...
   ```
3. Após ~20 instalações o SmartScreen libera automaticamente
4. Use **EV code signing** (extended validation) pra liberação imediata,
   custa 2-3x mais

Prioridade baixa enquanto o projeto é jovem — a maioria dos admins sabe
"Mais informações → Executar assim mesmo" ou roda via `cmd` elevado.

## Checklist pré-release

- [ ] `VERSION` em `server/app.py` bumped
- [ ] `agent/agent.py` bumped se tiver mudança no agent
- [ ] `CHANGELOG.md` tem entrada da nova versão com data correta
- [ ] `py_compile` em todos os `.py` passa
- [ ] `build.bat` roda local sem erros
- [ ] Instala o `.exe` numa VM Windows limpa e verifica que sobe
- [ ] Testa troca de idioma PT/EN/ES
- [ ] Testa autodiscovery do agent
- [ ] Commita com mensagem `release v1.1.9`
- [ ] `git tag v1.1.9 && git push --tags`
- [ ] Acompanha o Action, confirma que .exe foi anexado
- [ ] Posta no LinkedIn / Twitter / r/selfhosted (opcional)
