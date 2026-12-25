# Diagnóstico e reversão do homelab

## Verificações locais

Rode `bash scripts/homelab.sh verificar` em Debian ou Termux. Erros de Python indicam versão ausente ou anterior a 3.10; SQLite deve passar com banco somente em memória. Erro ao medir espaço indica caminho `$HOME` inacessível ou `df` indisponível. Em Termux, `instalar`, `atualizar` e `recuperar` também exigem `TERMUX_VERSION`, `PREFIX` esperado e `pkg`.

Se a porta 8766 estiver ocupada, `iniciar` falha sem escolher outra porta. Encerre apenas o processo local que você reconhece e tente novamente. Teste aceita apenas Host local e `GET /health`; demais rotas retornam erro. Ctrl+C encerra. Não exponha a porta por encaminhamento, proxy ou configuração de rede.

## Instalação recusada no Android

Não desative proteções, não use root e não force instalação por ADB. ADB ao vivo foi autorizado, mas houve duas recusas, inclusive com tela desbloqueada: `INSTALL_FAILED_VERIFICATION_FAILURE: Install not allowed (-22)`. Causa ainda desconhecida e instalação não confirmada. Verifique origem e SHA-256 no notebook contra fonte segura, confirme versão e integridade dos APKs e consulte as instruções oficiais do [Termux](https://github.com/termux/termux-app#installation) e [Termux:Boot](https://github.com/termux/termux-boot). Pare se a proteção continuar bloqueando; peça diagnóstico autorizado do fabricante/Android em vez de contornar a política.

## Reversão

Após primeira instalação, não há backup automático: pare o processo e remova apenas `~/.local/bin/sagi-homelab` criado neste procedimento; restaure permissões temporárias, remova cópias privadas do script e remova Termux/Termux:Boot somente se instalados para este teste e após preservar os dados desejados. Remover esses apps pode apagar seus dados próprios; mantenha originais e demais dados intactos. Atualize executando nova cópia revisada privada, por exemplo `bash ~/homelab.sh atualizar`; executar o arquivo instalado é recusado porque é idêntico a si mesmo. Atualização mantém backup fora da pasta de boot em `~/.local/share/sagi-homelab/backups/sagi-homelab.sh`. Use `bash ~/homelab.sh recuperar` a partir da cópia original confiável para restaurá-lo sem apagar backup nem dados. Backup existente faz `atualizar` recusar; não o sobrescreva manualmente sem revisão.

## O que falta validar

Testes locais cobrem verificação, HTTP/Host/rota e operações de arquivo em fixture temporária sem chamar `pkg` real. Não validam armazenamento compartilhado, permissões Android, APK, instalação física, comportamento em Termux real, consumo no tablet ou interação com Sagi. Não foi confirmada cópia para o aparelho. Preserve cópias; valide cada etapa no tablet somente após autorização e diagnóstico, sem inferir sucesso local.
