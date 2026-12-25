# Instalação de homelab no Android

Este roteiro prepara apenas um teste local e independente. Não instala Sagi, não inicia serviço no boot e não grava dados do aplicativo. A validação física do tablet ainda não ocorreu.

## Antes de copiar

No notebook, obtenha os SHA-256 de `com.termux_1002.apk` (Termux 0.118.3), `com.termux.boot_1000.apk` (Termux:Boot 0.8.1) e `homelab.sh` e compare cada valor com fonte segura antes de executar. APKs originais F-Droid e referências oficiais:

- [Instalação oficial do Termux](https://github.com/termux/termux-app#installation)
- [Termux:Boot](https://github.com/termux/termux-boot)

Não confie em hash publicado junto de cópia não verificada. Não desative proteções do Android nem aceite avisos de instalação sem entender a origem. Se o app Arquivos permitir instalação, use-o; se não permitir, pare e investigue, sem contornar a proteção. Instale Termux:Boot somente se necessário e abra-o uma vez para inicializar; este roteiro não configura boot automático.

## Copiar e instalar

1. Preserve `Download/Sagi-0.3.0` e cópias anteriores. No app Arquivos, abra explicitamente `com.termux_1002.apk`; depois, abra explicitamente `com.termux.boot_1000.apk` se a instalação do segundo app for permitida. Pare se Android impedir a abertura; não desative proteção.
2. Abra Termux. Se precisar conceder acesso compartilhado temporário, rode `termux-setup-storage`, autorize somente se compreender o pedido e revogue essa permissão Android após a cópia. Copie `homelab.sh` para diretório privado no Termux; não confira hash nem execute a cópia diretamente de Download.
3. No notebook, obtenha SHA-256 do script revisado por fonte segura. No Termux, confira a cópia privada antes de executar, por exemplo `sha256sum ~/homelab.sh`, e compare os valores. Não rode se não coincidir.
4. No Termux, execute a partir do diretório privado: `bash ~/homelab.sh instalar`. O script aceita instalação apenas no Termux, instala Python via `pkg update` e `pkg install -y python` somente se necessário, testa Python e SQLite e recusa destino existente, inclusive link simbólico.
5. Rode `bash ~/.local/bin/sagi-homelab verificar`. Não rode `sagi.py`: este estágio termina antes de validar o tablet.

A verificação local de Python/SQLite, servidor e cópia em fixture não confirma instalação APK, cópia física ou funcionamento do tablet. Não foi confirmada instalação: ADB ao vivo teve duas recusas, inclusive com tela desbloqueada, `INSTALL_FAILED_VERIFICATION_FAILURE: Install not allowed (-22)`. Causa permanece desconhecida; não repetir tentativa nem contornar proteções sem diagnóstico autorizado.

## Reversão

Primeira instalação não cria backup: para reverter, encerre qualquer teste e remova somente `~/.local/bin/sagi-homelab` após conferir que esse é o arquivo criado por este procedimento. Não remova dados de outros apps nem cópias de origem.

Para atualizar, copie nova versão revisada para diretório privado, valide seu SHA-256 contra fonte segura e rode essa cópia: `bash ~/homelab.sh atualizar`. Rodar `bash ~/.local/bin/sagi-homelab atualizar` tenta comparar o instalado consigo mesmo e é recusado como versão idêntica. Atualização preserva a instalação anterior em `~/.local/share/sagi-homelab/backups/sagi-homelab.sh`, fora de diretórios de boot. `bash ~/homelab.sh recuperar` usa a cópia original confiável e restaura o backup validado, mesmo se instalado estiver corrompido, sem apagá-lo nem apagar outros dados. Backup existente impede nova atualização; preserve-o e revise manualmente.

Para reverter primeira instalação, pare o teste e remova somente o script `~/.local/bin/sagi-homelab` criado aqui; restaure permissões de armazenamento que você concedeu, remova os arquivos copiados para diretório privado e remova Termux/Termux:Boot somente se você os instalou para este teste e não precisar deles. Antes de remover apps, preserve cópias e dados desejados; desinstalação pode apagar dados próprios desses apps. Não remova nem altere dados de outros apps.
