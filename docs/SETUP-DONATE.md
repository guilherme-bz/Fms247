# Como ativar cada plataforma de doação

Ordem recomendada (do mais fácil pro mais trabalhoso).

## 1. Ko-fi (5 minutos) ⭐ começa aqui

Jeito mais rápido de aceitar doações, sem burocracia:

1. Entre em https://ko-fi.com, crie conta com email
2. Escolha um slug (`ko-fi.com/SEU-SLUG`)
3. Configure pagamentos: você pode receber em **PayPal** (zero taxa em
   one-time) ou **Stripe** (pede CPF/CNPJ brasileiro)
4. Edite o perfil: logo, bio, botões de valor sugerido (R$ 10, R$ 25, R$ 50)
5. No `.github/FUNDING.yml`, troque `seu-slug-kofi` pelo slug real
6. Commita e dá push — botão "Sponsor" já aparece no repo

**Taxa**: 0% em doações únicas quando recebido via PayPal. Ko-fi cobra 5%
+ taxas de cartão se via Stripe.

## 2. PIX / QR code (10 minutos)

Pra brasileiros é a forma mais direta de receber:

1. Gere um QR Pix em https://gerarpix.com.br/ ou https://picpay.com/qr-code
   - Chave: seu email, celular, CPF ou chave aleatória
   - Pode gerar com valor pré-definido ou "livre"
2. Baixe o PNG, salve como `docs/assets/pix-qr.png`
3. Edite `docs/DONATE.md`:
   - Descomente a linha `![QR Code PIX](assets/pix-qr.png)`
   - Troque `sua-chave-aqui@email.com` pela sua chave real
4. Edite `.github/FUNDING.yml`:
   - Troque o primeiro `custom:` por `"https://github.com/SEU-USUARIO/fms247/blob/main/docs/DONATE.md"`

**Taxa**: 0% (Pix é gratuito pra pessoa física).

## 3. GitHub Sponsors (30 minutos + 1-7 dias pra aprovar)

Melhor opção a longo prazo, mas tem processo de aprovação:

1. Entre em https://github.com/sponsors
2. Clique em **"Join the waitlist"** (ou "Set up GitHub Sponsors" se já aprovado)
3. Preencha o perfil:
   - País (Brasil é aceito desde 2020)
   - Documentos: RG + comprovante de endereço + conta bancária
   - Dados fiscais (CPF, GitHub paga via Stripe)
4. Crie tiers (ex: $5, $10, $25, $50 mensal + one-time)
5. Descreva o projeto, benefícios de cada tier
6. Submete. GitHub analisa em 1-7 dias.
7. Depois de aprovado, edite `.github/FUNDING.yml` com seu handle

**Diferencial**: GitHub faz **matching 1:1 até $5.000** no primeiro ano —
cada dólar que você recebe, eles doam outro. E taxa de 0% (GitHub cobre).

## 4. PayPal (15 minutos)

Pra doadores internacionais que não querem usar cartão:

1. Entre em https://paypal.me, crie seu link `paypal.me/SEU-USUARIO`
2. Vincule a conta bancária brasileira (PayPal cobra taxa de conversão
   de dólar → real, ~4%)
3. Edite `.github/FUNDING.yml` com o segundo `custom:` apontando pro paypal.me

**Taxa**: 4.99% + R$ 0.60 fixo por transação internacional.

## 5. Buy Me a Coffee (opcional, alternativa ao Ko-fi)

Mesma ideia do Ko-fi, interface diferente:

1. https://buymeacoffee.com, cria conta
2. Escolhe slug
3. Edita `.github/FUNDING.yml` → `buy_me_a_coffee: SEU-SLUG`

Prefira Ko-fi se quiser receber em PIX; prefira Buy Me a Coffee se o seu
público é mais internacional.

## 6. Criptomoedas (opcional)

Se você tem wallet própria (MetaMask, Trust Wallet, etc.):

1. Pega o endereço de recebimento BTC ou USDT
2. Edita `docs/DONATE.md`, descomenta as linhas de crypto e cola os endereços
3. **Cuidado**: nunca cole chave privada, só endereço público

Taxa: só o gas da rede (ETH ~$1, USDT TRC-20 ~$0.50).

## Checklist pós-setup

Depois de ativar pelo menos 1 plataforma:

- [ ] Botão "❤️ Sponsor" aparece no topo do repo (confere em
      `github.com/SEU-USUARIO/fms247`)
- [ ] `docs/DONATE.md` abre sem placeholders (nenhum "SEU-USUARIO" sobrando)
- [ ] README.md tem a seção "Apoie o projeto" com links funcionais
- [ ] Posta em algum lugar (LinkedIn, Twitter, r/selfhosted) anunciando
      o projeto open source e mencionando que aceita apoio

## Comunicação boa vs ruim

**Evite**:
- "Por favor, doem" em todo lugar
- Popups ou banners durante o uso do app
- Threats tipo "se não doar vou abandonar"

**Faça**:
- Menção discreta no README e no `--help` CLI
- Agradece quem doa (listando na página de sponsors ou no release notes)
- Mantém o projeto funcional pra quem não doa — doação é bonus, não
  gatekeeping
