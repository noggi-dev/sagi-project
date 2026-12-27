# Arquitetura

## Componentes

- `index.html` contém a experiência visual, animação, gestos, teclado, voz opcional e interface de conversa. Pode ser aberto offline; a interação com modelos requer servidor.
- `sagi.py` é a ponte HTTP em Python. Recebe pergunta e encaminha apenas ao provedor ativo: offline, NVIDIA, OpenRouter, Ollama ou Codex CLI. Offline e NVIDIA podem ser escolhidos explicitamente no painel.
- `testes/fluxo.cjs` verifica fluxos de interface simulados. `testes/test_server.py` exercita servidor e integrações simuladas. Testes não comprovam funcionamento em hardware ou contas reais.
- O SVG do avatar está embutido em `index.html`; `arte/` guarda referências visuais, não é carregada como asset da interface. `docs/` registra projeto e planejamento.
- `desktop.py` carrega a mesma página em uma janela GTK/WebKit efêmera. Não abre o HTTP do tablet, não recebe a sessão do navegador nem pergunta a um modelo. `companion.py` implementa o vínculo TLS opcional e o rascunho local. O aplicativo solicita interação do usuário antes de ouvir conexões. [Decisões, protocolo e alternativas Linux](linux.md).

## Fluxo e limites

No chat, o navegador envia somente a pergunta atual ao servidor local. O processo encaminha-a junto à persona para provedor configurado e retorna resposta para legenda; turnos anteriores não são incluídos, portanto não há memória de conversa. Não há histórico persistente, troca automática de provedor, voz sintetizada, acesso a arquivos do aparelho ou controle remoto. Reconhecimento de voz do navegador pode enviar áudio a serviço externo.

NVIDIA só funciona por seleção explícita para avaliação conversacional interna. O endpoint trial não é promessa de gratuidade de produção. O modelo é configurável; a chave pode vir do painel ou do ambiente, sem ser incorporada ao HTML, ao Git ou aos logs. Veja [NVIDIA](nvidia.md) e [privacidade](privacy.md). A interface pode funcionar sem rede para explorar gestos e animação. A conversa depende do provedor, rede e credenciais quando aplicável. Toda troca é explícita; falha não autoriza migração automática nem cobrança.

Com qualquer modo e `--estado-local` (por exemplo, `python -I -B sagi.py offline --estado-local`), o banco SQLite privado guarda contador e até 288 amostras circulares. `/metrics` é loopback e exige cabeçalho de sessão; painel consulta a cada 30 s enquanto visível e exibe até 12 registros. A amostragem tenta ocorrer a cada 300 s, sujeita ao Android. CPU acumulada e RSS medem o processo Python, não o tablet; bateria/temperatura dependem do Termux:API. Lacunas não comprovam queda nem autonomia. Não há conta, nuvem ou persistência de conversas. O modo offline usa `termux-battery-status` para leitura de bateria quando disponível. Sem a flag, métricas não são coletadas e banco existente não é apagado. A flag não muda modo, provedor nem fluxo de boot; o boot continua offline. Banco fica em `~/.local/share/sagi/estado.sqlite3`, com diretório modo 700 e arquivo modo 600; arquivo vazio ou sem `application_id` Sagi é recusado sem sobrescrita. Procedimento e reversão em [instalação](installation.md#sagi-local-offline-no-termux).

## Presença e painel

`--notebook` habilita `GET/POST /device` com os controles de sessão do servidor no próprio tablet. É o Python do tablet, não o navegador, que inicia a conexão TLS de saída ao IPv4 fornecido. O serviço opcional do Linux não tem rotas de administração. Para não mexer no banco do monitor, cada lado tem um registro de pareamento separado. Não há transferência de conteúdo da conversa, modelo, chave, voz, tela ou arquivos. A desconexão não altera o provedor. O painel indica leituras com mais de dez minutos ou com relógio futuro inconsistente como desatualizadas. As consultas de interface pausam com a página oculta; o vínculo de presença permanece sob controle dos processos até ser desativado.

## Seleção visual

O painel usa controles HTML nativos e `/settings` GET/POST, com a mesma proteção de sessão, Host e Origin da ponte. Modelo e modo ativos são mantidos no processo e usados ao renderizar novas páginas; não há persistência extra nem polling de configuração. O servidor captura a chave privada do ambiente ao iniciar ou recebe a chave mascarada pelo `POST /settings/key` local. Só devolve um indicador booleano. A chave do painel fica em memória, sem arquivo de segredos ou mudança no SQLite. Essa escolha evita guardar uma credencial em disco, mas exige fornecê-la de novo se o Android encerrar o processo. A troca ou remoção é bloqueada enquanto a NVIDIA estiver ativa; aplique Offline antes. A confirmação visual específica do modelo habilita a instância NVIDIA; a CLI mantém sua confirmação por ambiente.

Trocas compartilham o bloqueio de conversa: uma pergunta em andamento impede reconfiguração. Cada chat da interface envia o rótulo esperado em `X-Sagi-Provider`; se outra aba mudou o provedor, retorna 409 antes de chamar modelo. Modelos sugeridos são uma lista local e IDs customizados usam a mesma validação restrita do backend. Aplicar não faz inferência, não altera métricas/banco/boot e não habilita fallback. Para reverter, selecione Offline ou reinicie com o modo original. [Fluxo e preparação privada](nvidia.md).

## Decisões e operação

Python usa biblioteca padrão para reduzir dependências, custo e consumo. A interface concentra animação no navegador; servidor só deve rodar no aparelho escolhido e permanecer restrito a loopback conforme implementação. O tablet modesto exige evitar serviços pesados e execução contínua desnecessária.

Não usar root, não expor serviços administrativos ou ADB à internet e não conceder controle permanente de outros aparelhos. Credenciais e dados pessoais ficam fora do repositório. Alterações de implantação devem documentar autorização, limites e reversão.

Para reverter uma execução local, encerre o processo com Ctrl+C e feche a página. Remova apenas arquivos locais criados pela tarefa, após confirmar que não contêm dados necessários. Não use remoção destrutiva indiscriminada.

## Fase 3

Em 26/12/2026, `node testes/browser.cjs` passou em seis rotas (`/` e `/index.html`) nos viewports 1366×900, 800×1280 e 390×844. Cobriu indicador de voz com microfone simulado no DOM, relógio isolado de sono/despertar, métricas locais reais e cenários vazio/falha/recuperação, erros simulados sem troca de provedor, cancelamento Escape com atraso, gestos via mouse/pointer, movimento reduzido estático, reinício de sessão na mesma porta com 403 e recarga, e modo offline `file://`. Visibilidade oculta foi emulada; não equivale a tela apagada. Esse teste não mede desempenho físico nem chama API real.

Primeira cópia privada `~/sagi-7057b9cbb4` rodou no Termux/Android 13 offline, sem banco e sem túnel. No Chrome do M8_4G, deslize abriu painel, Sagi no canto e toque retornou; digitar `abrir painel` funcionou. Pergunta livre sem modelo deu erro controlado. Toque duplo simulado expirou; dois toques nativos Android confirmaram `document.fullscreenElement === true`. Voz real não validada.

Sagi ficou visível aos 123 s. Rotina de animação marcou 20 fps numa amostra; isso não mede quadros do display. Python aos 12 s: RSS 27208 KiB. Aos 9 min 24 s: RSS 7152 KiB e CPU acumulada 1 s. Chrome principal aos 9 min 12 s: RSS 170576 KiB e CPU 45 s, sem subprocessos. `MemAvailable` caiu de 719568 para 568316 KiB. Bateria USB: 23%, temperaturas 39,8 °C e 40,9 °C em duas amostras. Não inferir autonomia nem atribuir todo consumo à Sagi.

Após medições, SQLite e Termux:Boot foram ativados na pasta privada real `~/sagi-5e2208da37`; arquivos `index.html`, `sagi.py` e `tablet.sh` confirmados e ZIP verificado. Execução manual inicial do script de boot retornou HTTP 200 em `/` e `/index.html`, contador 1. Depois, operador autorizou reboot via ADB e desbloqueou sem abrir Termux manualmente: uptime Android caiu de 7242 s para 144 s; Python estava ativo havia 73 s na segunda leitura, sem `adb reverse`; ambas rotas retornaram HTTP 200 com contador 2. Usuário abriu Chrome; Playwright e eventos nativos confirmaram painel e retorno, `/index.html` e `/`, contador 2, nova tela cheia e aviso de voz após toque longo, sem consentimento nem escuta. Áudio real não foi testado. Sem túnel USB ou encaminhamento. Após desconectar USB, usuário recarregou a página e informou painel com contador 2; esse último resultado é relato manual, não telemetria. Procedimento em [instalação Android](installation.md#sagi-local-offline-no-termux).

A validação física do monitoramento e as medições anteriores de 26/12/2026 estão em [hardware](hardware.md#validação-física-do-monitoramento). Implantação e reversão estão em [instalação](installation.md#sagi-local-offline-no-termux).

### Prévia física isolada posterior — 26/12/2026

Foi autorizada e executada uma prévia offline isolada em `~/sagi-1be6b55-preview`, servida pelo runner independente na porta 8767. O runner definiu `HOME` como o caminho da pasta privada da prévia, sem privilégios root, e executou Python offline com banco de teste em `.local/share/sagi/estado.sqlite3` dentro dessa pasta; o log permaneceu privado. A transferência via `/tmp/sagi-preview-validate.py` terminou com `Preview callback: started`. Não houve edição do inicializador `~/.termux/boot/90-sagi`, da cópia real `~/sagi-98bfc22` nem do banco real. Não era deploy padrão diário. A porta 8765 não foi alterada nem confirmada ativa; não foi enviado comando para encerrar ou investigar o serviço antigo.

Hashes SHA-256 das fontes transferidas: `sagi.py` `49295510507f043faa80938cb731d85d1fce29222c825af67ec25e6a3a31fc8e`; `index.html` `4dc15f40b1bef21099125beb2da65ab8b8b27d066888a4ec4f1020b77fb0659b`; ZIP determinístico `dd940df6bed3d4483e3d885a281f2aa9fd4f8885cc2788c2ee3ce3aab1ffd8bd`.

No Chrome do tablet, CDP selecionou somente a aba `127.0.0.1:8767`. `/` e `/index.html` retornaram HTTP 200; swipe para cima abriu painel, histórico abriu, Escape voltou e swipe à esquerda abriu entrada. Pergunta livre offline mostrou aviso sem modelo e limpou o campo. Estado de avatar foi confirmado por CDP: `dorme` entrou em `sleep` com olhos fechados; toque por CDP despertou para `surprised`; após o cooldown, toque chegou a `happy`; `curious` não foi confirmado. Após pergunta offline, aviso sem modelo apareceu; sono e despertar posteriores ao erro também passaram. Eventos CDP não equivalem a gestos humanos. O primeiro teste de movimento reduzido durante reação mudou a pose; em página nova, após 2,5 s de idle, `match=true` e `reduce=true`, e cinco propriedades SVG permaneceram iguais em snapshots separados por 700 ms. Isso confirma apenas a pose observada em repouso, não ausência universal de movimento.

Servidor Python: RSS 27,2 MiB, CPU acumulada 0,8 s e uptime 109 s. Diagnóstico do tablet: bateria 71% e temperatura 37 °C. Painel compacto mediu avatar 112×112 CSS px em viewport 533×648 CSS px, com margens direita e inferior de 12 px. Em janelas de cerca de 5 s, `TaskDuration` foi +1,0457 s no modo normal e +0,9031 s com movimento reduzido; heap JS foi 4.628.716→4.723.700 bytes e 4.757.628→4.809.740 bytes, respectivamente. São métricas da página, não CPU total, RAM total do Chrome ou FPS. `ps %CPU` do Chrome é média acumulada desde o início do processo, não medida instantânea nem atribuível à página. Não inferir autonomia ou aquecimento total.

Não foram testados tela apagada, reboot novo, voz real, NVIDIA, `thinking` remoto ou curiosidade. Sem root, bypass de keyguard, chaves NVIDIA ou cobranças. A verificação final restaurou preferência e navegação da prévia; encaminhamentos foram removidos. Se precisar encerrar a prévia depois, use Ctrl+C se estiver em primeiro plano; em segundo plano, confirme o PID pelo caminho exato `sagi-1be6b55-preview` e envie `kill -TERM` somente a esse PID. Preserve arquivos e banco. Volte à porta 8765 apenas depois de iniciar separadamente a instalação antiga, se estiver parada.

## Evidência automatizada desta revisão

`node testes/fluxo.cjs` executa interface com relógio, eventos e respostas simulados. A suíte Python usa integrações simuladas; nenhum pedido foi enviado à API real. Estes testes rodam no notebook e não validam tablet. `testes/browser.cjs` verifica o navegador, inclusive pareamento TLS em loopback com confirmação simulada no outro lado. [Ensaio GTK](linux.md#verificação-em-27122026) e [resultados físicos](hardware.md#prévia-do-homelab-com-notebook) têm escopos distintos.

## Próximos passos

Provedores reais não foram validados nesta revisão; API NVIDIA, latência e qualidade PT-BR não foram testadas. Voz real também não foi validada. Resfriar o tablet fora de carga antes de ensaios longos; medir autonomia sem cabo e consumo em repouso. A coleta de 25/12 antes de desconectar USB registrou bateria 23%, 42,8 °C, status térmico Android 0, Python RSS 6832 KiB e CPU acumulada 1 s após 12 min 23 s. Não atribuir todo aquecimento à Sagi. Termux:Boot inicia somente o servidor: abra `http://127.0.0.1:8765/` manualmente no Chrome e dê dois toques para tela cheia.

Registros anteriores dizem que Chromium Playwright desktop 1366x768 e móvel emulado 390x844 verificaram `file`, `/`, `/index.html`, abertura, comandos, resposta fictícia e erro sem cota; testes simulados não substituem validação física.
