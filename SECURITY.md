# Política de segurança

## Reportando vulnerabilidades

**Não abra issue pública** pra problemas de segurança.

Em vez disso, envie um email privado pro mantenedor:

- **Email**: `<coloque-seu-email>`  _(trocar quando publicar)_
- **Assunto**: `[Fms247 Security] <descrição curta>`

Inclua no email:

1. Versão do Fms247 afetada
2. Descrição da vulnerabilidade
3. Passos pra reproduzir (prova de conceito, se tiver)
4. Impacto potencial
5. Qualquer sugestão de correção (opcional)

Resposta em até **7 dias**. Correção coordenada com você antes do
disclosure público.

## Escopo

Considere problema de segurança:

- RCE (Remote Code Execution) no servidor ou no agente
- Injection (SQL, command, template) via qualquer endpoint/campo
- Bypass de autenticação ou escalação de privilégio
- Vazamento de credenciais armazenadas (DPAPI/cofre)
- CSRF em endpoints sensíveis
- XSS no dashboard
- SSRF
- Qualquer coisa que permita um usuário não-admin executar ações admin

Não é problema de segurança:

- Comportamento esperado mas inseguro **por design** (ex: WMI com
  `LocalAccountTokenFilterPolicy=1` reduz segurança do Windows — isso é
  escolha do operador, documentada)
- Falta de HTTPS no deploy (responsabilidade do operador — proxy reverso
  é recomendado)
- Problema em dependência (`fastapi`, `pywin32`, etc) sem exploit
  reproduzível no contexto do Fms247 — reporte direto no projeto da dep

## Boas práticas pra operadores

- **Nunca** exponha a porta 9100 na internet pública. Use VPN ou proxy
  reverso com autenticação adicional.
- **Use HTTPS** em produção (nginx/Caddy/IIS na frente).
- **Troque a senha** do admin inicial imediatamente.
- Credencial WMI deve ser conta dedicada (nunca Domain Admin pessoal).
- Faça backup regular de `C:\ProgramData\Fms247\fms.db` — ele contém
  configuração e credenciais criptografadas.
- Monitore `fms-*.log` por entradas `WARNING 401:` suspeitas (tentativas
  de auth).
