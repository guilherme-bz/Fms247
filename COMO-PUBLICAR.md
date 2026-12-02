# Como publicar no GitHub — passo a passo

Esse arquivo NÃO vai pro repo (adicione ao `.gitignore` depois de ler, ou
simplesmente delete antes do primeiro push).

## 1. Prepare sua conta e repo

1. Crie uma conta em https://github.com (se não tiver)
2. Instale o `git` no seu computador: https://git-scm.com/download/win
3. Crie um novo repositório **vazio** em https://github.com/new:
   - **Repository name**: `fms247`
   - **Description**: "Sistema leve de monitoramento Windows (24/7) em Python"
   - **Public** (pra pessoas poderem contribuir)
   - **Não marque** "Add a README" nem "Add .gitignore" nem "Add license"
     (já temos os três)
   - Clique "Create repository"

## 2. Antes do primeiro push, revise

Abra o `README.md` e troque:

- `../../releases` → URL real depois que publicar a primeira release
- `../../issues/new?labels=question` → vai funcionar automático quando subir

Abra o `SECURITY.md` e coloque seu **email real** no campo:

- `<coloque-seu-email>` → seu-email@domain.com

Apague este arquivo `COMO-PUBLICAR.md` antes do push (ou adicione ao
`.gitignore`).

## 3. Primeiro push

Abra CMD/PowerShell dentro da pasta `fms247-v1.0.0/`:

```cmd
cd C:\caminho\pra\fms247-v1.0.0

REM Configura git (uma vez por máquina)
git config --global user.name "Seu Nome"
git config --global user.email "seu-email@domain.com"

REM Inicializa o repo local
git init
git branch -M main

REM Confere o que vai ser commitado (NUNCA deve ter nssm.exe, .db, logo.jpg)
git status

REM Adiciona tudo que está em .gitignore filtrado
git add .

REM Confere novamente - deve ter LICENSE, README.md, server/*.py, etc
git status

REM Commit inicial
git commit -m "chore: initial public release v1.0.0"

REM Conecta ao repo remoto (TROCAR SEU_USUARIO!)
git remote add origin https://github.com/SEU_USUARIO/fms247.git

REM Primeiro push
git push -u origin main
```

Vai pedir login do GitHub — use um **Personal Access Token** no lugar da
senha (https://github.com/settings/tokens → "Generate new token (classic)"
→ marque `repo` → copie o token e cole quando pedir senha).

## 4. Depois do primeiro push

### Crie a primeira release

1. No repositório no GitHub → **Releases** (direita) → **Draft a new release**
2. **Tag**: `v1.0.0` (criar tag nova em `main`)
3. **Title**: `v1.0.0 — Primeira release pública`
4. **Description**: copie o conteúdo da seção `[1.0.0]` do `CHANGELOG.md`
5. Opcional: anexe um ZIP com os arquivos (facilita quem não quer usar git)
6. **Publish release**

### Configure labels úteis

Em `Issues → Labels`, adicione:

- `good first issue` (azul claro) — pra quem quer começar a contribuir
- `help wanted` (verde) — áreas que precisam de ajuda
- `question` (roxo) — já configurado nos templates

### Opcional: adicione badges ao README

Depois do push, já funcionam automaticamente. O README já tem 3.
Adicionais úteis:

```
[![CI](https://github.com/SEU_USUARIO/fms247/actions/workflows/ci.yml/badge.svg)](https://github.com/SEU_USUARIO/fms247/actions)
[![Release](https://img.shields.io/github/v/release/SEU_USUARIO/fms247)](https://github.com/SEU_USUARIO/fms247/releases)
```

### Divulgue

Lugares onde projetos de monitoramento Windows se discutem:

- Reddit: r/sysadmin, r/Python, r/selfhosted
- Hacker News (Show HN:)
- Awesome lists do GitHub (envie PR pra awesome-python, awesome-selfhosted)
- Fóruns de MSP/outsource de TI no Brasil

## 5. Primeiros passos depois do lançamento

- Responda issues/PRs em <1 semana (no começo é raro mas crucial)
- Marque PRs bem-vindos com `good first issue`
- Adicione um **GitHub Discussions** pra conversa geral (opcional)
- Periodicamente faça `git pull upstream main` e merge se outros forkaram

---

## FAQ

**Posso trocar de licença depois?** Sim, mas é burocrático (precisa aprovação
de todos os contribuidores). Melhor decidir bem agora.

**Posso aceitar PR anônimo?** Sim. Apache 2.0 não precisa de CLA.

**O NSSM que deixei fora pode ser distribuído junto?** Pode (é public
domain), mas convenção é manter dependências binárias **fora** do repo
e o usuário baixa separado. Já tá configurado assim.

**Sem screenshots fica feio?** Fica. Tira 3-4 screenshots do seu deploy
(ofusca IPs/hostnames sensíveis), joga em `docs/screenshots/` e faz um PR
pra si mesmo adicionando ao README. Melhora MUITO a adoção.
