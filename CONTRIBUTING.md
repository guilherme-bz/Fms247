# Contribuindo para Fms247

Obrigado por considerar contribuir! Qualquer ajuda é bem-vinda — desde
reportar bugs até adicionar features grandes.

**Também aceito apoio financeiro** pra ajudar a manter o projeto ativo —
veja [docs/DONATE.md](docs/DONATE.md). Isso não é obrigatório, mas se o
Fms247 te economizou dinheiro ou tempo, considere.

## Relatando bugs

Antes de abrir uma issue nova, confere nas [issues abertas](../../issues)
se o problema já foi reportado.

Pra reportar um bug, abra uma issue com:

- **Versão do Fms247** (`http://<servidor>:9100/api/health` retorna `version`)
- **Versão do Python + sistema operacional** do servidor
- **Versão do agente** (se o bug é no agente)
- **Passos pra reproduzir**
- **Comportamento esperado vs atual**
- **Logs relevantes** de `C:\ProgramData\Fms247\logs\fms-*.log` (filtre pela
  palavra-chave do seu problema, não cole o log inteiro)

Template disponível em `.github/ISSUE_TEMPLATE/bug_report.md`.

## Sugerindo features

Issues com a tag `enhancement` são sempre bem-vindas. Descreva:

- **Caso de uso**: o que você quer fazer que hoje não dá?
- **Solução proposta** (opcional, se tiver uma em mente)
- **Alternativas consideradas**

## Pull requests

1. Faça um fork do repositório
2. Crie uma branch com nome descritivo (`feature/notifications-telegram`,
   `fix/wmi-timeout`)
3. Faça commits pequenos e com mensagem clara (ver abaixo)
4. **Rode os testes locais** (ver "Testando" abaixo)
5. Abra o PR descrevendo o que mudou e por quê
6. Marque uma issue relacionada se houver (`Closes #123`)

### Convenção de commit

Formato simples, em português ou inglês:

```
tipo: descrição curta no imperativo

Explicação mais longa se precisar (opcional, até ~70 col).
Referências a issues: Closes #42 / Fixes #99
```

Tipos usados:
- `feat:` nova feature
- `fix:` correção de bug
- `refactor:` mudança de código sem mudar comportamento
- `docs:` só documentação
- `chore:` build/deploy/manutenção

### Convenção de código

- **Python**: siga PEP 8. Use 4 espaços, nunca tabs.
- **Comentários**: em português ou inglês, mas consistente dentro do arquivo.
  Coloque comentário no que **não é óbvio** do código — não repita o óbvio.
- **Sem emojis em código/logs** (dashboard pode usar na UI quando fizer sentido).
- **Sem deps pesadas** — qualquer nova biblioteca em `requirements.txt`
  precisa ser justificada no PR.

## Testando

O código é testável sem instalar deps pesadas:

```bash
cd servidor
python3 -c "import py_compile; [py_compile.compile(f, doraise=True) for f in ['app.py', 'labels.py', 'dashboard_html.py', 'host_html.py', 'wmi_probe.py', 'database.py', 'retention.py']]"
```

Se mudou lógica do servidor, escreva um smoke test rápido tipo o que já
existe espalhado nos commits anteriores (mock de `fastapi`, `conn`
substituído por SQLite tempdir).

CI roda esses checks automaticamente em PRs — veja
`.github/workflows/ci.yml`.

## Setup local de desenvolvimento

### Servidor (num Windows ou WSL)

```bash
python3 -m venv venv
# Windows
venv\Scripts\activate
# WSL / Linux
source venv/bin/activate

pip install -r server/requirements.txt
cd servidor
python app.py  # ou: uvicorn app:app --port 9100
```

Acesse `http://localhost:9100`.

### Agente

No Windows, dentro de um venv:

```bash
pip install -r agent/requirements.txt
cd agente
python agent.py  # pede URL do servidor na primeira execução
```

## Áreas que precisam de ajuda

Marca sua preferência numa issue com a tag `help wanted`:

- **i18n**: PT/EN/ES do dashboard (centenas de strings)
- **Notificações**: email/webhook/Telegram em alertas críticos
- **Docker**: image oficial do servidor
- **Agents Linux**: psutil já cobre, falta instalar via systemd
- **Testes automatizados**: hoje só smoke tests

## Dúvidas?

Abra uma [issue com tag `question`](../../issues/new?labels=question).
Respondemos o mais rápido possível.

---

Ao enviar um PR você concorda que sua contribuição será licenciada sob
[Apache 2.0](LICENSE), consistente com o resto do projeto.
