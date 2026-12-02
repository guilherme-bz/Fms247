# Assets necessários (não commitados)

Esta pasta precisa de **3 arquivos** que **não** estão no repositório:

## 1. `nssm.exe` (obrigatório)

Gerenciador de serviços Windows usado pra rodar o servidor como serviço.

1. Baixe de https://nssm.cc/release/nssm-2.24.zip
2. Extraia e copie `nssm-2.24/win64/nssm.exe` pra esta pasta
   (`server/assets/nssm.exe`)

Licença: public domain.

## 2. `icone.ico` (obrigatório pro build do instalador)

Ícone do instalador .exe e atalhos do menu iniciar. Qualquer `.ico`
quadrado serve (recomendado: 256×256 com múltiplas resoluções).

Pode gerar o seu em https://www.icoconverter.com a partir de um PNG ou SVG.

Ou, se só quer rodar o servidor sem gerar instalador, abra `installer.iss`
e comente as 2 linhas que referenciam `icone.ico` (`SetupIconFile` e
`UninstallDisplayIcon`).

## 3. `logo.jpg` (opcional)

Logo exibida no header do dashboard, 200×60px recomendado (JPEG).

Se não existir, o dashboard sobe normal sem logo (vai só aparecer um warning
no log na primeira execução).

Pra customizar com o logo da sua empresa, coloque o arquivo aqui como
`logo.jpg`.

---

Esses arquivos são ignorados pelo `.gitignore` — ficam só no seu deploy local.
