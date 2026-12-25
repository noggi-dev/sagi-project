# Homelab mínimo: teste local

Homelab é etapa isolada e temporária, não integração da Sagi. Script único `scripts/homelab.sh` usa Bash e Python padrão, sem dependências novas, servidor permanente, serviço de boot, wake lock, instalação da Sagi, persistência de dados ou alteração do app. Faça este teste terminar antes de usar `sagi.py`.

## Comandos

- `bash scripts/homelab.sh verificar`: Python 3.10+, consulta SQLite `:memory:` e espaço livre; funciona em Debian e Termux.
- `bash scripts/homelab.sh instalar`: somente Termux real. Se Python não existir, roda `pkg update` e `pkg install -y python`; não faz upgrade geral nem concede permissões. Copia o script com modo privado para `~/.local/bin/sagi-homelab`, sem sobrescrever caminho existente ou link.
- `bash ~/.local/bin/sagi-homelab iniciar`: servidor em primeiro plano, apenas `127.0.0.1:8766`, rota `GET /health`; Ctrl+C encerra. Não publica arquivos, segredos, logs, diretórios ou rotas administrativas. Hosts não locais e rotas diferentes são recusados. Resposta contém estado mínimo, uptime, espaço livre, CPU do processo e pico de RAM medido por `resource` em Linux.
- `bash ~/homelab.sh atualizar`: rode nova cópia revisada, não a instalação em `~/.local/bin`, pois versão idêntica é recusada. Valida sintaxe e Python/SQLite, então atualiza somente esse script. Cria um backup único em `~/.local/share/sagi-homelab/backups/sagi-homelab.sh`; se backup ou destino impeditivo existir, recusa sobrescrever.
- `bash ~/homelab.sh recuperar`: execute a cópia original confiável, não o instalado potencialmente corrompido; restaura backup validado por sintaxe e preserva backup e demais dados.

Em Debian, use `verificar` e `iniciar`; comandos de instalar, atualizar e recuperar recusam execução fora do Termux. Servidor não acessa arquivos nem rede remota. Este health check não atesta disponibilidade, segurança ou desempenho de Sagi.

Para copiar APKs originais F-Droid e script com verificação de SHA-256, consulte [instalação Android](installation.md). Não presuma sucesso da cópia ou da instalação física; ADB recusou instalação duas vezes e causa segue desconhecida. Consulte [diagnóstico e limites](troubleshooting.md).
