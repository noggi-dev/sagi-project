# Arquitetura

## Componentes

- `index.html` contém a experiência visual, animação, gestos, teclado, voz opcional e interface de conversa. Pode ser aberto offline; a interação com modelos requer servidor.
- `sagi.py` é a ponte HTTP em Python. Recebe pergunta e encaminha apenas ao provedor selecionado ao iniciar o processo: OpenRouter, Ollama ou Codex CLI.
- `testes/fluxo.cjs` verifica fluxos de interface simulados. `testes/test_server.py` exercita servidor e integrações simuladas. Testes não comprovam funcionamento em hardware ou contas reais.
- O SVG do avatar está embutido em `index.html`; `arte/` guarda referências visuais, não é carregada como asset da interface. `docs/` registra projeto e planejamento.

## Fluxo e limites

O navegador envia somente pergunta atual ao servidor local. O processo encaminha-a junto à persona para provedor configurado e retorna resposta para legenda; turnos anteriores não são incluídos, portanto não há memória de conversa. Não há histórico persistente, troca automática de provedor, voz sintetizada, acesso a arquivos do aparelho ou controle remoto. Reconhecimento de voz do navegador pode enviar áudio a serviço externo.

NVIDIA só funciona por seleção explícita para avaliação conversacional interna. O endpoint trial não é promessa de gratuidade de produção. O modelo é configurável; chave fica no ambiente privado do backend, nunca no navegador, tablet como cliente, Git ou logs. Veja [NVIDIA](nvidia.md) e [privacidade](privacy.md). A interface pode funcionar sem rede para explorar gestos e animação. A conversa depende do provedor, rede e credenciais quando aplicável. Cada provedor deve ser iniciado explicitamente; falha não autoriza migração automática nem cobrança.

Com qualquer modo e `--estado-local` (por exemplo, `python -I -B sagi.py offline --estado-local`), o banco SQLite privado guarda contador e até 288 amostras circulares. `/metrics` é loopback e exige cabeçalho de sessão; painel consulta a cada 30 s enquanto visível e exibe até 12 registros. A amostragem tenta ocorrer a cada 300 s, sujeita ao Android. CPU acumulada e RSS medem o processo Python, não o tablet; bateria/temperatura dependem do Termux:API. Lacunas não comprovam queda nem autonomia. Não há conta, nuvem ou persistência de conversas. O modo offline usa `termux-battery-status` para leitura de bateria quando disponível. Sem a flag, métricas não são coletadas e banco existente não é apagado. A flag não muda modo, provedor nem fluxo de boot; o boot continua offline. Banco fica em `~/.local/share/sagi/estado.sqlite3`, com diretório modo 700 e arquivo modo 600; arquivo vazio ou sem `application_id` Sagi é recusado sem sobrescrita. Procedimento e reversão em [instalação](installation.md#sagi-local-offline-no-termux).

## Decisões e operação

Python usa biblioteca padrão para reduzir dependências, custo e consumo. A interface concentra animação no navegador; servidor só deve rodar no aparelho escolhido e permanecer restrito a loopback conforme implementação. O tablet modesto exige evitar serviços pesados e execução contínua desnecessária.

Não usar root, não expor serviços administrativos ou ADB à internet e não conceder controle permanente de outros aparelhos. Credenciais e dados pessoais ficam fora do repositório. Alterações de implantação devem documentar autorização, limites e reversão.

Para reverter uma execução local, encerre o processo com Ctrl+C e feche a página. Remova apenas arquivos locais criados pela tarefa, após confirmar que não contêm dados necessários. Não use remoção destrutiva indiscriminada.

## Fase 3

Em 26/12/2026, `node testes/browser.cjs` passou em seis rotas (`/` e `/index.html`) nos viewports 1366×900, 800×1280 e 390×844. Cobriu indicador de voz com microfone simulado no DOM, relógio isolado de sono/despertar, métricas locais reais e cenários vazio/falha/recuperação, erros simulados sem troca de provedor, cancelamento Escape com atraso, gestos via mouse/pointer, movimento reduzido estático, reinício de sessão na mesma porta com 403 e recarga, e modo offline `file://`. Visibilidade oculta foi emulada; não equivale a tela apagada. Esse teste não mede desempenho físico nem chama API real. Cópia offline privada de prévia autorizada na porta 8767 não foi implantada; 8765, banco e inicializador foram preservados.

Primeira cópia privada `~/sagi-7057b9cbb4` rodou no Termux/Android 13 offline, sem banco e sem túnel. No Chrome do M8_4G, deslize abriu painel, Sagi no canto e toque retornou; digitar `abrir painel` funcionou. Pergunta livre sem modelo deu erro controlado. Toque duplo simulado expirou; dois toques nativos Android confirmaram `document.fullscreenElement === true`. Voz real não validada.

Sagi ficou visível aos 123 s. Rotina de animação marcou 20 fps numa amostra; isso não mede quadros do display. Python aos 12 s: RSS 27208 KiB. Aos 9 min 24 s: RSS 7152 KiB e CPU acumulada 1 s. Chrome principal aos 9 min 12 s: RSS 170576 KiB e CPU 45 s, sem subprocessos. `MemAvailable` caiu de 719568 para 568316 KiB. Bateria USB: 23%, temperaturas 39,8 °C e 40,9 °C em duas amostras. Não inferir autonomia nem atribuir todo consumo à Sagi.

Após medições, SQLite e Termux:Boot foram ativados na pasta privada real `~/sagi-5e2208da37`; arquivos `index.html`, `sagi.py` e `tablet.sh` confirmados e ZIP verificado. Execução manual inicial do script de boot retornou HTTP 200 em `/` e `/index.html`, contador 1. Depois, operador autorizou reboot via ADB e desbloqueou sem abrir Termux manualmente: uptime Android caiu de 7242 s para 144 s; Python estava ativo havia 73 s na segunda leitura, sem `adb reverse`; ambas rotas retornaram HTTP 200 com contador 2. Usuário abriu Chrome; Playwright e eventos nativos confirmaram painel e retorno, `/index.html` e `/`, contador 2, nova tela cheia e aviso de voz após toque longo, sem consentimento nem escuta. Áudio real não foi testado. Sem túnel USB ou encaminhamento. Após desconectar USB, usuário recarregou a página e informou painel com contador 2; esse último resultado é relato manual, não telemetria. Procedimento em [instalação Android](installation.md#sagi-local-offline-no-termux).

A validação física do monitoramento e as medições de 26/12/2026 estão em [hardware](hardware.md#validação-física-do-monitoramento). Implantação e reversão estão em [instalação](installation.md#sagi-local-offline-no-termux).

## Evidência automatizada desta revisão

`node testes/fluxo.cjs` executa interface com relógio, eventos e respostas simulados. A suíte Python usa integrações simuladas; nenhum pedido foi enviado à API real. Estes testes rodam no notebook e não validam tablet. `testes/browser.cjs` é uma verificação separada em navegador no notebook; está em execução nesta revisão, portanto resultado ainda não confirmado. Não afirmar conclusão de navegador nem validação física do tablet.

## Próximos passos

Provedores reais não foram validados nesta revisão; API NVIDIA, latência e qualidade PT-BR não foram testadas. Voz real também não foi validada. Resfriar o tablet fora de carga antes de ensaios longos; medir autonomia sem cabo e consumo em repouso. A coleta de 25/12 antes de desconectar USB registrou bateria 23%, 42,8 °C, status térmico Android 0, Python RSS 6832 KiB e CPU acumulada 1 s após 12 min 23 s. Não atribuir todo aquecimento à Sagi. Termux:Boot inicia somente o servidor: abra `http://127.0.0.1:8765/` manualmente no Chrome e dê dois toques para tela cheia.

Registros anteriores dizem que Chromium Playwright desktop 1366x768 e móvel emulado 390x844 verificaram `file`, `/`, `/index.html`, abertura, comandos, resposta fictícia e erro sem cota; testes simulados não substituem validação física.
