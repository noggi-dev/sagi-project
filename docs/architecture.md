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

## Fase 3

Primeira cópia privada `~/sagi-7057b9cbb4` rodou no Termux/Android 13 offline, sem banco e sem túnel. No Chrome do M8_4G, deslize abriu painel, Sagi no canto e toque retornou; digitar `abrir painel` funcionou. Pergunta livre sem modelo deu erro controlado. Toque duplo simulado expirou; dois toques nativos Android confirmaram `document.fullscreenElement === true`. Voz real não validada.

Sagi ficou visível aos 123 s. Rotina de animação marcou 20 fps numa amostra; isso não mede quadros do display. Python aos 12 s: RSS 27208 KiB. Aos 9 min 24 s: RSS 7152 KiB e CPU acumulada 1 s. Chrome principal aos 9 min 12 s: RSS 170576 KiB e CPU 45 s, sem subprocessos. `MemAvailable` caiu de 719568 para 568316 KiB. Bateria USB: 23%, temperaturas 39,8 °C e 40,9 °C em duas amostras. Não inferir autonomia nem atribuir todo consumo à Sagi.

Após medições, ativados SQLite e Termux:Boot na pasta privada real `~/sagi-5e2208da37`; arquivos `index.html`, `sagi.py` e `tablet.sh` confirmados e ZIP verificado. Execução manual inicial do script de boot retornou HTTP 200 em `/` e `/index.html`, contador 1. Depois, operador autorizou reboot via ADB e desbloqueou sem abrir Termux manualmente: uptime Android caiu de 7242 s para 144 s; Python estava ativo havia 73 s na segunda leitura, sem `adb reverse`; ambas rotas retornaram HTTP 200 com contador 2. Usuário abriu Chrome; Playwright e eventos nativos confirmaram painel e retorno, `/index.html` e `/`, contador 2, nova tela cheia e aviso de voz após toque longo, sem consentimento nem escuta. Áudio real não foi testado. Sem túnel USB ou encaminhamento. Após desconectar USB, usuário recarregou a página e informou painel com contador 2; esse último resultado é relato manual, não telemetria. Procedimento em [instalação Android](installation.md#sagi-local-offline-no-termux).

Chromium desktop e móvel emulado verificaram duas rotas (`/`, `/index.html`), abertura, recarga, erro HTTP 503, contador com flag nos valores 1 e 2 e ausência de contador sem flag. Esses testes de navegador são distintos da validação física.

## Próximos passos

Voz real e provedores reais não foram validados. Resfriar o tablet fora de carga antes de ensaios longos; medir autonomia sem cabo e consumo em repouso. A última coleta antes de desconectar USB registrou bateria 23%, 42,8 °C, status térmico Android 0, Python RSS 6832 KiB e CPU acumulada 1 s após 12 min 23 s. Não atribuir todo aquecimento à Sagi. Termux:Boot inicia somente o servidor: abra `http://127.0.0.1:8765/` manualmente no Chrome e dê dois toques para tela cheia.

Chromium Playwright desktop 1366x768 e móvel emulado 390x844 também verificaram `file`, `/`, `/index.html`, abertura, comandos, resposta fictícia e erro sem cota; testes simulados não substituem validação física.
