# Instalação Android do homelab

## Estado confirmado em 25/12/2026

O ADB autorizado recusou duas tentativas de instalação, inclusive com o tablet desbloqueado e sem aviso visível: `INSTALL_FAILED_VERIFICATION_FAILURE: Install not allowed (-22)`. A causa é desconhecida. Depois da autorização, os APKs foram copiados para `Download/Sagi-0.3.0` sem sobrescrever arquivos; hashes conferidos. No Android, pelo app Arquivos em **Armazenamento interno > Download > Sagi-0.3.0**, a instalação manual dos dois APKs foi confirmada:

- Termux 0.118.3, pacote `com.termux`, código 1002; `stopped=false`, bucket 10, `RUN_ANY_IN_BACKGROUND=allow`.
- Termux:Boot 0.8.1, pacote `com.termux.boot`, código 1000; `stopped=false`, bucket 10, `RUN_ANY_IN_BACKGROUND=allow`.

Esses estados não garantem inicialização no boot. A validação física de interface e execução offline, medições e limitações constam em [Fase 3](architecture.md#fase-3). Voz real não foi validada.

## Termux:API

O monitoramento usa Termux:API para bateria e temperatura; sem leitura disponível, esses campos podem faltar. Não requer acesso a contatos, microfone, câmera ou localização. Em 26/12/2026, instalado manualmente `com.termux.api` 0.54.1, código 1004, do [F-Droid](https://f-droid.org/repo/com.termux.api_1004.apk), SHA-256 `db1c0f87fa09453566ed3298a505a6dbac4817b0606351a68964ab921c03baf4`; GPG `.asc` e certificado conferidos. Cliente oficial instalado no Termux com `apt install -y --no-install-recommends termux-api`.

Para desativar monitoramento, encerre o servidor e inicie `offline` sem `--estado-local`; isso não apaga banco nem histórico. Para remover somente o cliente Termux:API, use `apt remove termux-api`. Preserve Termux, Termux:Boot, `~/.local/share/sagi/estado.sqlite3` e cópias de segurança. Não remova apps prévios.

## APKs oficiais e integridade

- [Termux 0.118.3 no F-Droid](https://f-droid.org/repo/com.termux_1002.apk) — SHA-256 `e6265a57eb5ca363808488e3b01955958bed93bc0c8a0d281849b363b11027ec`.
- [Termux:Boot 0.8.1 no F-Droid](https://f-droid.org/repo/com.termux.boot_1000.apk) — SHA-256 `6f7cf9b94f539d3efd4af3544ff819947b49395275d8cfa7e5f80de14f3d9cf8`.

Assinaturas `.asc` foram verificadas com GnuPG; a chave primária oficial é `37D2C98789D8311948394E3E41E7044E1DBA2E89`, conforme [chaves de assinatura do F-Droid](https://f-droid.org/en/docs/Release_Channels_and_Signing_Keys/). Certificados Android presentes nos APKs também conferidos como iguais. Não contorne a verificação do Android nem use root ou instalação forçada.

## Cópia privada manual do script

Alternativa sem permissão de armazenamento compartilhado. Requer ADB autorizado, Termux aberto e `curl` disponível no Termux. No notebook, na raiz do repositório, sirva apenas `scripts/` em loopback e configure encaminhamento temporário:

```bash
python3 -m http.server 18766 --bind 127.0.0.1 --directory scripts
```

Em outro terminal do notebook:

```bash
adb -d reverse --no-rebind tcp:18766 tcp:18766
```

No Termux, copie para destino privado novo, recusando qualquer destino existente, e confira o hash antes de executar:

```bash
set -eu
arquivo="$HOME/sagi-3b5f123a8c.sh"
test ! -e "$arquivo" && test ! -L "$arquivo" || exit 1
(set -C; curl --fail --silent --show-error http://127.0.0.1:18766/homelab.sh > "$arquivo")
printf '%s  %s\n' '3b5f123a8c72cd318ddaf60e6d28f376c84eddc929ac3bdbb4dbb88e8cb943b9' "$arquivo" | sha256sum -c -
```

O nome e SHA-256 acima são da cópia privada verificada. Não execute se a conferência falhar. Após a transferência, no notebook remova o encaminhamento com `adb -d reverse --remove tcp:18766` e encerre o servidor com Ctrl+C. Esse envio foi confirmado; o encaminhamento já foi removido. Nenhuma permissão de armazenamento compartilhado foi solicitada ou concedida.

## Iniciar, testar e recuperar

No Termux, execute somente após conferir o hash:

```bash
bash ~/sagi-3b5f123a8c.sh instalar
bash ~/.local/bin/sagi-homelab verificar
bash ~/.local/bin/sagi-homelab iniciar
```

`iniciar` mantém o servidor em primeiro plano, restrito a `127.0.0.1:8766`; encerre com Ctrl+C. A verificação local não comprova funcionamento de Sagi no tablet. Confira `http://127.0.0.1:8766/health` no navegador do tablet.

Para atualização, transfira outra cópia para um nome privado novo e confira seu hash antes de executar `bash ~/NOME-VERIFICADO.sh atualizar`. Para recuperar após atualização, use a cópia original confiável: `bash ~/NOME-VERIFICADO.sh recuperar`. Não sobrescreva cópia existente nem backup; detalhes em [homelab](homelab.md).

## Sagi local offline no Termux

A cópia inicial verificada foi `~/sagi-7057b9cbb4`, executada offline sem banco e sem túnel. A cópia privada `~/sagi-5e2208da37` foi anterior; `~/sagi-98bfc22` é a cópia mais recente confirmada nesta documentação, com ZIP conferido e arquivos `index.html`, `sagi.py` e `tablet.sh`. `sagi-offline-nova` abaixo é somente um nome de exemplo para futuras cópias. Em 26/12/2026, prévia física offline autorizada rodou isolada em `~/sagi-1be6b55-preview` na porta 8767, com banco de teste dentro da pasta. A transferência confirmou `Preview callback: started`; fontes e ZIP têm hashes documentados em [Fase 3](architecture.md#fase-3). A cópia real `~/sagi-98bfc22`, o banco real, o inicializador e a porta 8765 não foram alterados. Não foi deploy padrão diário. A prévia pode ser encerrada com Ctrl+C se estiver em primeiro plano; em segundo plano, identifique o PID pelo caminho exato `sagi-1be6b55-preview` e use `kill -TERM` somente nesse PID. Preserve arquivos e banco. Só volte à porta 8765 após iniciar separadamente a instalação antiga, caso esteja parada. Não use `cp` nem extraia sobre destino existente: crie pasta privada nova e recuse colisões.

No notebook, gere pacote com cinco arquivos na raiz:

```bash
pasta=$(mktemp -d) && python3 -m zipfile -c "$pasta/sagi-tablet.zip" index.html sagi.py companion.py memory.py scripts/tablet.sh && sha256sum "$pasta/sagi-tablet.zip"
```

Registre o hash esperado por canal confiável. O ZIP contém `index.html`, `sagi.py`, `companion.py`, `memory.py` e `tablet.sh` diretamente na raiz; `zipfile` remove o prefixo `scripts/` do último arquivo. No Termux, confira o SHA-256 antes de extrair; não extraia se divergir. Extraia somente em pasta privada nova, nunca sobre pasta existente:

```bash
mkdir -m 700 "$HOME/sagi-offline-nova" && cd "$HOME/sagi-offline-nova" && sha256sum -c /caminho/privado/sagi-tablet.sha256 && python -m zipfile -e /caminho/privado/sagi-tablet.zip .
```

A cópia real atual é `~/sagi-98bfc22`; `~/sagi-5e2208da37` é a versão anterior preservada. `sagi-offline-nova` acima é apenas nome de exemplo, não caminho instalado. O pacote atual foi verificado antes da extração; não extraia sobre pasta existente. Estado fica em `~/.local/share/sagi/estado.sqlite3`, separado das cópias do aplicativo.

### Pareamento opcional

Inclua `companion.py` no pacote novo. Para iniciar uma instalação parada com a integração disponível no painel, use `python -I -B sagi.py offline --estado-local --notebook`. Sem essa opção o servidor continua local sem o canal de presença. O script padrão de boot não ativa o pareamento. O [guia do notebook](linux.md) inclui o lançamento pelo GNOME, a verificação do código e a revogação. Na [prévia independente de teste](hardware.md#prévia-do-homelab-com-notebook), a página está em `http://127.0.0.1:8771/`. Ela não substitui a porta padrão nem configura autoinício.

### Operação e reversão

O arquivo `~/.termux/boot/90-sagi` executa `~/sagi-98bfc22/sagi.py` com `offline --estado-local`. Este script continua configurado para iniciar offline. `--estado-local` também pode acompanhar modo escolhido manualmente, sem alterar o modo. Trocar o inicializador para provedor remoto exigiria mudança manual autorizada e revisão de privacidade, fora do escopo desta revisão. O Termux:Boot inicia somente o servidor. Abra `http://127.0.0.1:8765/` no Chrome e toque duas vezes para tela cheia. Deslize para cima para ver o histórico. Perguntas livres sem modelo recebem HTTP 503. O modo local usa `termux-battery-status` quando disponível e não grava conversas.

Para iniciar manualmente uma instância parada, execute `sh ~/.termux/boot/90-sagi`. Não abra outra se a página já responde. Se o processo estiver no seu terminal, Ctrl+C o encerra. Para um processo iniciado em segundo plano, identifique no Termux o PID cujo comando contém a pasta exata da Sagi e use `kill -TERM PID` substituindo PID pelo número conferido. Nunca encerre todos os processos Python.

Para voltar à versão anterior sem apagar dados:

1. Pare apenas a instância atual e confira o caminho de `sagi.py` em `~/.termux/boot/90-sagi`.
2. Execute `bash "$HOME/sagi-98bfc22/tablet.sh" desativar`. O script só move o inicializador que corresponde a essa cópia. O arquivo fica guardado fora de `boot`. Não use `mv` sugerido por scripts antigos: pode substituir arquivos.
3. Execute `bash "$HOME/sagi-5e2208da37/tablet.sh" ativar` e depois `sh ~/.termux/boot/90-sagi`. Para voltar ao monitoramento, inverta as pastas nos passos 2 e 3. Para atualizar, ative a nova pasta verificada no lugar da anterior.
4. Recarregue a página. A versão anterior usa o mesmo contador e não exibe métricas. Preserve o banco e ambas as pastas. O arquivo `~/sagi-98bfc22/estado-anterior.sqlite3` é uma cópia anterior à migração, não o banco ativo.

Se houver erro de integridade, pare o servidor e preserve o banco e eventuais arquivos auxiliares em uma pasta privada nova. Não sobrescreva o original nem restaure automaticamente uma cópia antiga. Enquanto investiga, use `python -I -B "$HOME/sagi-98bfc22/sagi.py" offline` sem a opção de estado. Isso não altera o próximo boot.

Veja [NVIDIA](nvidia.md) para configuração manual sem alterar boot e [arquitetura](architecture.md#fluxo-e-limites) e [medições no aparelho](hardware.md#validação-física-do-monitoramento).

## Reversão

Encerre o teste. Remova somente `~/.local/bin/sagi-homelab` se confirmar que foi criado por este procedimento. Remova a cópia privada do script apenas se não precisar dela. Como não houve permissão de armazenamento compartilhado, não há permissão a revogar; se conceder alguma em outro fluxo, revogue-a nas configurações Android. Preserve APKs e dados desejados. Desinstale Termux ou Termux:Boot somente se instalados para este teste e após preservar seus dados, pois a desinstalação pode apagá-los.

## Atualização do assistente pessoal

Antes de instalar a entrega atual, siga o [backup SQLite e reversão](assistente.md#b--banco-privado-e-reversão-antes-da-instalação): `estado.sqlite3` não é migrado; notas usam `memoria.sqlite3` separado. Inclua `memory.py` mesmo no pacote offline. Não extraia sobre cópia existente nem altere o boot para ensaiar. O painel oferece NVIDIA, OpenRouter, GroqCloud, Gemini e Ollama, com aplicação explícita e sem mudança automática; Codex fica no terminal. Esta entrega foi ensaiada localmente, sem novo deploy, ADB ou validação física de voz/IA.

### Ensaio isolado do assistente

Para validação separada da revisão `720e2f0`, a pasta reservada é `~/sagi-720e2f0-preview`, com `HOME` de teste dentro dela, quatro fontes (`index.html`, `sagi.py`, `memory.py`, `companion.py`) e um `runner` local, sem `tablet.sh`. Usa `127.0.0.1:8772`, exclusivamente offline no início, sem copiar chaves, dados, permissões ou vínculo anterior. O instalador recusa pasta existente. Para reverter, pare somente o PID conferido pelo caminho exato dessa prévia, preserve a pasta e reabra a instância anterior. Não execute esse procedimento por cima da instalação principal nem troque o boot. Uma migração real requer o backup privado indicado acima.
