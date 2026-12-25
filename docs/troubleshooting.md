# Diagnóstico e reversão do homelab

## Verificações locais

Rode `bash scripts/homelab.sh verificar` em Debian ou Termux. Erros de Python indicam versão ausente ou anterior a 3.10; SQLite deve passar com banco somente em memória. Erro ao medir espaço indica `$HOME` inacessível ou `df` indisponível. Em Termux, `instalar`, `atualizar` e `recuperar` também exigem `TERMUX_VERSION`, `PREFIX` esperado e `pkg`.

Se a porta 8766 estiver ocupada, `iniciar` falha sem escolher outra porta. Encerre apenas processo local que reconhece e tente de novo. Teste aceita apenas Host local e `GET /health`; demais rotas retornam erro. Ctrl+C encerra. Não exponha porta por encaminhamento, proxy ou configuração de rede.

## Android e cópia do script

Em 25/12/2026, ADB autorizado recusou duas instalações, inclusive com tablet desbloqueado e sem aviso: `INSTALL_FAILED_VERIFICATION_FAILURE: Install not allowed (-22)`. Causa desconhecida. Não force a instalação, não use root nem desative proteções. Depois, Termux 0.118.3 e Termux:Boot 0.8.1 foram instalados manualmente pelo app Arquivos. Ambos constavam `stopped=false`, bucket 10 e `RUN_ANY_IN_BACKGROUND=allow`; isso não garante inicialização no boot. Os APKs oficiais, hashes e assinaturas conferidas estão em [installation](installation.md).

Cópia privada do script do homelab foi transferida via `adb reverse` temporário e hash conferido; instrução em [installation](installation.md). A validação física separada da Sagi está em [Fase 3](architecture.md#fase-3).

## Reversão

Encerre o processo com Ctrl+C. Remova apenas `~/.local/bin/sagi-homelab` se confirmar que este procedimento o criou. Preserve backups e outros dados. Cópia privada do script pode ser removida se não for mais necessária. Nenhuma permissão de armazenamento compartilhado foi solicitada; se conceder em outro fluxo, revogue nas configurações Android. Desinstalar Termux ou Termux:Boot pode apagar dados próprios; preserve-os antes.

Para atualizar, rode uma nova cópia revisada e verificada: `bash ~/NOME-VERIFICADO.sh atualizar`. Para recuperação, use cópia original confiável: `bash ~/NOME-VERIFICADO.sh recuperar`. Atualização guarda backup em `~/.local/share/sagi-homelab/backups/sagi-homelab.sh`; backup existente impede sobrescrita.

## O que falta validar

Testes locais cobrem verificação, HTTP/Host/rota e operações de arquivo em fixture temporária sem chamar `pkg` real. Não comprovam reinício físico, operação sem cabo, voz real, provedores reais, autonomia ou comportamento prolongado no tablet. O reinício foi confirmado por ADB e a recarga sem cabo foi confirmada pelo usuário. Veja [Fase 3](architecture.md#fase-3).
