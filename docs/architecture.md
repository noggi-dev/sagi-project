# Arquitetura

## Componentes

- `index.html` contém a experiência visual, animação, gestos, teclado, voz opcional e interface de conversa. Pode ser aberto offline; a interação com modelos requer servidor.
- `sagi.py` é a ponte HTTP em Python. Recebe pergunta e encaminha apenas ao provedor selecionado ao iniciar o processo: OpenRouter, Ollama ou Codex CLI.
- `testes/fluxo.cjs` verifica fluxos de interface simulados. `testes/test_server.py` exercita servidor e integrações simuladas. Testes não comprovam funcionamento em hardware ou contas reais.
- O SVG do avatar está embutido em `index.html`; `arte/` guarda referências visuais, não é carregada como asset da interface. `docs/` registra projeto e planejamento.

## Fluxo e limites

O navegador envia pergunta ao servidor local. O processo encaminha para um provedor configurado e retorna resposta para legenda. Não há histórico persistente, troca automática de provedor, voz sintetizada, acesso a arquivos do aparelho ou controle remoto. Reconhecimento de voz do navegador pode enviar áudio a serviço externo.

A interface pode funcionar sem rede para explorar gestos e animação. A conversa depende do provedor, rede e credenciais quando aplicável. Cada provedor deve ser iniciado explicitamente; falha não autoriza migração automática nem cobrança.

O modo de tablet `python -I -B sagi.py offline --estado-local` grava somente um contador de inicializações bem-sucedidas do servidor em `~/.local/share/sagi/estado.sqlite3`, com diretório modo 700 e banco modo 600. O contador aparece na linha existente Servidor da Sagi; GET em `/` e `/index.html` não altera o valor. A flag não inicia daemon paralelo e não muda o modo sem flag. Portas ocupadas não contam. SQLite usa apenas biblioteca padrão; cada incremento confirma e fecha a conexão antes de servir. Conversas, voz, dispositivo, chaves e histórico nunca são persistidos. Apenas `~/.local/share/sagi` precisa ser privada (modo 700); pastas ancestrais não mudam de permissão. Banco é criado exclusivamente (modo 600); arquivo vazio e banco sem `application_id` Sagi são recusados sem sobrescrita.

## Decisões e operação

Python usa biblioteca padrão para reduzir dependências, custo e consumo. A interface concentra animação no navegador; servidor só deve rodar no aparelho escolhido e permanecer restrito a loopback conforme implementação. O tablet modesto exige evitar serviços pesados e execução contínua desnecessária.

Não usar root, não expor serviços administrativos ou ADB à internet e não conceder controle permanente de outros aparelhos. Credenciais e dados pessoais ficam fora do repositório. Alterações de implantação devem documentar autorização, limites e reversão.

Para reverter uma execução local, encerre o processo com Ctrl+C e feche a página. Remova apenas arquivos locais criados pela tarefa, após confirmar que não contêm dados necessários. Não use remoção destrutiva indiscriminada.

## Estado de validação

Em Chromium com Playwright, desktop 1366x768 e móvel emulado 390x844, `file`, `/` e `/index.html` passaram com provedor fictício. Abertura por comando e retorno por toque, cancelar, entrada vazia, sono, despertar, aviso de voz, resposta e erro sem cota passaram. Isso não valida tablet físico. Testes físicos da Sagi, voz real e provedores reais seguem pendentes; instalação Python no tablet foi iniciada, resultado não confirmado. Registre cada resultado como simulado ou físico.
