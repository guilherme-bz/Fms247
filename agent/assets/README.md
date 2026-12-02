# Assets necessários (não commitados)

Esta pasta precisa de **2 arquivos** que **não** estão no repositório:

## 1. `nssm.exe` (obrigatório)

Gerenciador de serviços Windows usado pra rodar o agente como serviço.

1. Baixe de https://nssm.cc/release/nssm-2.24.zip
2. Extraia e copie `nssm-2.24/win64/nssm.exe` pra esta pasta
   (`agent/assets/nssm.exe`)

Licença: public domain.

## 2. `icone.ico` (obrigatório pro build do instalador do agente)

Ícone do instalador .exe. Pode usar o mesmo do servidor (copie
`server/assets/icone.ico` pra cá).

---

Esses arquivos são ignorados pelo `.gitignore` — ficam só no seu deploy local.
