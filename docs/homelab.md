# Homelab mínimo: teste local

Homelab é etapa isolada e temporária, não integração da Sagi. `scripts/homelab.sh` usa Bash e Python padrão, sem serviço permanente, wake lock, instalação da Sagi ou persistência de dados do aplicativo. A validação física da Sagi ocorreu separadamente; veja [Fase 3](architecture.md#fase-3).

## Comandos

- `bash scripts/homelab.sh verificar`: Python 3.10+, consulta SQLite `:memory:` e espaço livre; funciona em Debian e Termux.
- `bash scripts/homelab.sh instalar`: somente Termux real. Se Python não existir, roda `pkg update` e `pkg install -y python`; não faz upgrade geral nem concede permissões. Copia com modo privado para `~/.local/bin/sagi-homelab`, sem sobrescrever caminho existente ou link.
- `bash ~/.local/bin/sagi-homelab iniciar`: servidor em primeiro plano, apenas `127.0.0.1:8766`, rota `GET /health`; Ctrl+C encerra. Não publica arquivos, segredos, logs, diretórios ou rotas administrativas. Hosts não locais e rotas diferentes são recusados. Resposta contém estado mínimo, uptime, espaço livre, CPU do processo e pico de RAM medido por `resource` em Linux.
- `bash ~/NOME-VERIFICADO.sh atualizar`: execute uma nova cópia privada revisada, não a instalação em `~/.local/bin`, pois versão idêntica é recusada. Valida sintaxe e Python/SQLite, então atualiza somente esse script. Cria backup único em `~/.local/share/sagi-homelab/backups/sagi-homelab.sh`; se backup ou destino impeditivo existir, recusa sobrescrever.
- `bash ~/NOME-VERIFICADO.sh recuperar`: execute cópia original confiável, não a instalação potencialmente corrompida; restaura backup validado por sintaxe e preserva backup e demais dados.

Em Debian, use `verificar` e `iniciar`; `instalar`, `atualizar` e `recuperar` recusam execução fora do Termux. Servidor não acessa arquivos nem rede remota. Health check não atesta disponibilidade, segurança ou desempenho da Sagi.

## Estado no tablet

Em 25/12/2026, duas instalações via ADB falharam com `INSTALL_FAILED_VERIFICATION_FAILURE: Install not allowed (-22)`, inclusive desbloqueado e sem aviso; causa desconhecida. Depois, instalação manual pelo app Arquivos foi confirmada para Termux 0.118.3 e Termux:Boot 0.8.1. Os dois pacotes estavam `stopped=false`, bucket 10 e `RUN_ANY_IN_BACKGROUND=allow`; isso não garante boot. Cópia privada do script teve hash conferido e encaminhamento temporário removido. Python e SQLite passaram no teste local do tablet. Detalhes e procedimento seguro em [instalação Android](installation.md); diagnóstico em [troubleshooting](troubleshooting.md).

### Ensaio do homelab no M8_4G em 25/12/2026

O instalador preservou `openssl.cnf` com a opção padrão. O Termux executou Python 3.14.11 e a consulta SQLite 3.55.0 em memória. Sem encaminhamento USB, `GET /health` retornou 200, `/` retornou 404 e um `Host` externo retornou 400. Com 15,545 s de execução, o processo consumiu 0,44 s de CPU e atingiu pico de 21.118.976 bytes de RAM. Nova leitura aos 49.94 s: 0.453 s de CPU e pico de 21118976 bytes. Bateria em 22%, 40,4 °C, com alimentação USB. Não é uma medida de autonomia. Este serviço de teste deve ser encerrado antes de iniciar a Sagi.
