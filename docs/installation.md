# Instalação, operação e reversão

Este guia reúne os passos técnicos que antes estavam no README e os registros históricos do Android. A prévia SemVer local é **0.4.0-rc.1**, datada de **28/12/2026**, sem commit, tag ou publicação nesta preparação; [notas da prévia](../CHANGELOG.md#040-rc1---2026-12-28). O tablet M8_4G (Android 13, 2 GB de RAM e 32 GB de armazenamento) é o aparelho principal. O Acer temporário não precisa permanecer ligado. A entrega atual não implica novo deploy, validação física no tablet ou teste de contas, voz e aplicativos pessoais reais.

## Navegador e servidor local

Para experimentar sem instalar, baixe e extraia o ZIP do projeto e abra `index.html` no navegador. Avatar, gestos e comandos básicos funcionam sem servidor, conta, chave, rede ou modelo. O arquivo `file://` não configura o backend nem concede pareamento; busca externa e voz têm requisitos próprios.

Para executar o servidor, use Python 3.10+ e, no terminal, entre na pasta que contém `index.html`, `sagi.py`, `companion.py` e `memory.py`. A interface usa HTML, CSS e JavaScript sem compilação; o servidor usa a biblioteca padrão do Python, sem `pip install`. No Linux, execute:

```bash
python3 -I -B sagi.py offline --estado-local
```

No Termux, use `python` no lugar de `python3`. Em Windows/macOS, a página no navegador é a alternativa disponível; não há instalador nativo ou integração desktop validada. Se avaliar o servidor nessas plataformas, use o executável Python 3.10+ disponível e os mesmos argumentos, sem assumir compatibilidade com os scripts Bash ou a janela GTK do Debian.

Abra <http://127.0.0.1:8765/> no mesmo aparelho. O servidor aceita uma pergunta por vez, restrito a loopback. Não exponha a porta à internet, não mude para todas as interfaces nem publique o serviço. Offline, perguntas livres recebem HTTP 503, sem envio ao modelo. Para encerrar o processo em primeiro plano, pressione `Ctrl+C`.

### Modos de execução

Os exemplos abaixo partem da raiz do projeto. Confira condições de conta antes de qualquer modo externo; não execute todos para testar a instalação.

| Modo | Comando | Requisitos e efeito |
| --- | --- | --- |
| Offline sem estado | `python3 -I -B sagi.py offline` | Sem rede, chave ou modelo; não habilita métricas ou memória. |
| Offline com estado | `python3 -I -B sagi.py offline --estado-local` | SQLite privado; métricas e cartão de memória disponíveis. Atividades exigem opção separada. |
| OpenRouter | `python3 -I -B sagi.py openrouter` | Internet e chave no prompt oculto ou `OPENROUTER_API_KEY`; padrão `openrouter/free`. |
| Ollama | `python3 -I -B sagi.py ollama` | Serviço no mesmo aparelho e `qwen3:1.7b` já baixado; alternativa `--modelo qwen3:0.6b`. |
| Codex CLI | `python3 -I -B sagi.py codex` | CLI autenticado, conta/cota conferidas e confirmação a cada pergunta no terminal interativo. |
| NVIDIA, avaliação interna | `python3 -I -B sagi.py nvidia --estado-local` | Chave privada `NVIDIA_API_KEY` e confirmação prévia por `NVIDIA_TRIAL_CONFIRMED=1`; não garante créditos ou produção gratuita. |

`--estado-local` é opcional com qualquer modo e não troca provedor. Sem ela, a coleta fica desligada e os bancos anteriores são preservados. `--notebook` disponibiliza o pareamento opcional, sem iniciar descoberta ou abrir o servidor HTTP à rede. O início automático do tablet continua offline; mudar o boot para um provedor remoto exigiria decisão manual autorizada e revisão de privacidade.

## Instalar no tablet Android

Não use root, não desbloqueie bootloader, não desative verificação de aplicativos nem substitua o Android. Instale [Termux de fonte oficial](https://github.com/termux/termux-app#installation) e complementos do **mesmo canal e assinatura compatível**. A configuração histórica usa F-Droid; os registros abaixo não comprovam a instalação desta entrega.

1. No Termux, instale Python e a ferramenta ZIP:

   ```bash
   pkg install python unzip
   ```

2. No computador, na raiz do projeto, crie o pacote em diretório temporário novo:

   ```bash
   pasta=$(mktemp -d) && python3 -m zipfile -c "$pasta/sagi-tablet.zip" index.html sagi.py companion.py memory.py scripts/tablet.sh && sha256sum "$pasta/sagi-tablet.zip"
   ```

   O ZIP contém cinco arquivos diretamente na raiz: `index.html`, `sagi.py`, `companion.py`, `memory.py` e `tablet.sh`. `zipfile` remove o prefixo `scripts/` do último arquivo. Registre o SHA-256 esperado por canal confiável. Transfira por USB ou outro canal de arquivos confiável; nunca copie credenciais ou bancos pessoais no pacote.

3. Importe o ZIP para um caminho acessível no Termux. Caso use `termux-setup-storage`, autorize somente para a transferência e depois revogue a permissão nas configurações Android; essa permissão não é necessária no uso diário. A [cópia privada manual](#cópia-privada-manual-do-script) documenta uma alternativa para o script homelab com ADB autorizado, não um instalador automático do pacote Sagi.
4. Confira o hash e extraia apenas em pasta privada nova. No exemplo, substitua os dois caminhos `/caminho/privado/` pelos caminhos reais do ZIP e de um arquivo SHA-256 confiável que aponte para esse ZIP. Não execute se o hash divergir ou se a pasta já existir:

   ```bash
   mkdir -m 700 "$HOME/sagi-offline-nova" && cd "$HOME/sagi-offline-nova" && sha256sum -c /caminho/privado/sagi-tablet.sha256 && python -m zipfile -e /caminho/privado/sagi-tablet.zip .
   ```

5. Se a instância estiver parada, inicie na nova pasta:

   ```bash
   python -I -B sagi.py offline --estado-local
   ```

   Abra <http://127.0.0.1:8765/> no Chrome do tablet. Não abra uma segunda instância se a porta já responder. Para ensaio paralelo, use o procedimento isolado aprovado para a prévia; não substitua instalação, banco, porta ou boot anteriores.
6. Para bateria e temperatura, instale opcionalmente [Termux:API](https://f-droid.org/packages/com.termux.api/) do mesmo canal e execute `pkg install termux-api`. Sem complemento/leitura disponível, os campos ficam indisponíveis. Não exige contatos, câmera, localização ou microfone.
7. Para início após reiniciar, instale opcionalmente [Termux:Boot](https://github.com/termux/termux-boot) do mesmo canal e **abra-o uma vez**. Depois de validar a cópia e autorizar a mudança, execute `bash tablet.sh ativar` na pasta extraída. Configura o próximo boot, sem iniciar servidor ou navegador agora. Para desfazer, execute `bash tablet.sh desativar` na mesma pasta; o script preserva o inicializador fora da pasta `boot` e não encerra o processo atual. Se recusar um inicializador de outra cópia, não o sobrescreva.

Sem computador, também é possível baixar o ZIP completo do repositório no tablet, conferir sua origem e extraí-lo no Termux em pasta privada nova. Entre na raiz extraída que contém `sagi.py` e inicie o servidor manualmente. Para usar o inicializador, gere o pacote de cinco arquivos do passo 2 no próprio Termux, trocando `python3` por `python`, e confira/extraia em outra pasta privada nova conforme o passo 4. O inicializador requer `tablet.sh` ao lado dos fontes, não dentro de `scripts/`. Nunca extraia sobre instalação existente. O [fluxo de importação no Termux](03-assistente.md#a--tablet-sozinho-com-internet) mostra a permissão temporária de armazenamento, que deve ser revogada ao terminar.

Estado e memória ficam separados da pasta do aplicativo. Antes de atualizar instalação existente, faça o [backup verificado](#backup-e-reversão-da-entrega). As pastas e portas das prévias históricas abaixo são registros, não instrução para sobrescrevê-las.

## Conectar o notebook

A janela opcional no Debian reutiliza o avatar; ela não copia conversas, memória nem chave de IA. Em GNOME Wayland, o compositor decide posição e sobreposição; Xwayland não equivale a uma sessão X11 nativa. A página no navegador é a alternativa sem integração GTK.

Siga [instalar e abrir](linux.md#instalar-e-abrir) para os pacotes GTK/WebKitGTK, teste da janela e criação do atalho por `python3 -I -B scripts/atalho-linux.py`. Sem atalho, execute `/usr/bin/python3 -I -B desktop.py`. O instalador recusa sobrescrita e não cria serviço automático. Não instale pacotes sem aprovação do administrador.

1. No notebook, abra **Sagi → Conversar → Receber tablet**, escolhendo o IPv4 da interface privada de confiança. A janela começa sem porta aberta. Não use rede pública nem encaminhamento no roteador.
2. No tablet, inicie uma cópia parada com `python -I -B sagi.py offline --estado-local --notebook`. O boot padrão não habilita esse canal.
3. Deslize para cima ou digite `Sagi, conecta no meu notebook`. Em **Dispositivos**, informe o IPv4 manualmente ou autorize o anúncio no notebook e use **Procurar na rede local**. Um anúncio não autentica o aparelho.
4. Toque em **Conectar**, compare o código completo nas duas telas e confirme em ambas somente se idêntico e iniciado por você. Em caso de dúvida, recuse.
5. **Desconectar** pausa o vínculo; **Esquecer** revoga o par. Esqueça nos dois lados para remover ambos os registros. Isso não fecha aplicativos já abertos nem apaga memória.

Para aprovar ações, o painel deve estar ativo e com foco na sessão GNOME desbloqueada. A consulta `org.gnome.ScreenSaver.GetActive` falha fechada quando não consegue comprovar esse estado; neste ambiente, `org.gnome.Shell.ScreenShield` estava indisponível. Não contorne a verificação; [detalhes e limite observado](linux.md#sessão-gnome-e-aprovação). Se o IPv4 mudar, informe o novo endereço privado: o registro só é atualizado atomicamente após autenticar o mesmo par, nunca por anúncio ou tentativa recusada.

Pareamento não dá acesso geral a arquivos, tela, teclado, mouse ou microfone. Cada abertura exige aprovação própria; não há fila nem repetição de tarefas após queda. Consulte [protocolo, recuperação e reversão do atalho](linux.md). O encaminhamento USB temporário para usar a ponte do notebook é outro fluxo, descrito em [provedores](03-assistente.md#usar-a-tela-do-tablet-nos-modos-b-e-c); exige ADB autorizado e remoção do encaminhamento ao terminar.

## Gestos, teclado e voz

- Toque ou mova o ponteiro: Sagi acompanha e pode piscar. Toque duas vezes: tenta alternar tela cheia; o navegador pode bloquear.
- Deslize para cima ou pressione `H`: abre/alterna o painel. Toque na Sagi compacta para voltar.
- Deslize à esquerda ou pressione `/`: abre o campo. `Enter` envia; `Esc` cancela a entrada.
- `abrir painel`, `voltar`, `dorme` e `acorda` são locais, sem modelo.
- Segure por 0,6 segundo ou use `V` para solicitar voz. Na primeira tentativa, confirme o aviso e repita o gesto em até 12 segundos. `Esc` cancela a escuta; os controles de parar/revogar ficam no painel.

Reconhecimento pode enviar áudio a terceiro mesmo com Ollama local. Digitar evita esse fluxo. Perguntas livres por voz passam por transcrição editável antes do envio. Síntese só usa voz pt-BR declarada `localService=true` pelo navegador; isso não é auditoria de tráfego do sistema. Não há escuta contínua nem voz real validada para esta entrega. Revogar na página não remove permissão de microfone do navegador; revise Configurações do site. [Voz e limites completos](assistente.md#c--voz-pt-br).

## Ações e autorizações

Pedidos de abertura partem do usuário, nunca de uma resposta do modelo. Sem destino explícito, valem para **este aparelho**, mesmo com notebook conectado. Um pedido **no notebook** desconectado não cai para execução local. Antes de **Permitir uma vez**, confira destino e efeito; proposta e aprovação no notebook são independentes. Autorizações não persistem, expiram em até 30 s nos fluxos de ferramentas e não são reaproveitadas após reconexão. Ticket, dispositivo, escopo, canal/provedor e identificador do pedido precisam corresponder à proposta atual; mudanças invalidam a decisão antiga.

### Navegador e pesquisa

- `Abra o navegador`: pede aba vazia local `about:blank`, sem rede. No notebook, solicita a página inicial `https://duckduckgo.com/` pelo sistema.
- `Pesquise fases da Lua`: mostra termo e destino antes de pedir `https://duckduckgo.com/?q=...`. `Pesquise este assunto` pede esclarecimento, sem inferir o termo da conversa. O termo do notebook tem 1 a 160 caracteres imprimíveis, até 320 bytes UTF-8, sem controles, invisíveis ou espaços nas bordas.
- Páginas locais pedidas explicitamente só aceitam URL HTTPS validada, sem credenciais. Não há URL arbitrária para abertura no notebook.

O navegador pode bloquear novas abas ou exigir gesto ativo. Abertura/encaminhamento não comprova página carregada, resultados da busca nem resposta ao assunto. Termos e URLs não entram no modelo, histórico ou logs da Sagi; DuckDuckGo e navegador podem conservar seus próprios registros. HTTPS não elimina rastreamento ou conteúdo enganoso. Não pesquise segredos.

### Aplicativos no notebook

`Abra minhas notas no notebook` solicita somente abrir **Gnote** (`org.gnome.Gnote.desktop`), sem selecionar, ler ou modificar nota. Não substitui por editor. Também há aberturas enumeradas para Editor de Texto (`org.gnome.TextEditor.desktop`) e Calculadora (`org.gnome.Calculator.desktop`), sem documento ou argumentos. Aplicativo ausente produz falha explícita, sem instalar nada. Um aplicativo existente pode exibir seu estado anterior por conta própria; a Sagi não leu esse conteúdo.

O pedido precisa de confirmação no painel e decisão sobre o pedido exato no notebook. Encaminhamento aceito pelo sistema não prova janela visível ou tarefa concluída. Recusa, expiração, perda de foco e desconexão invalidam autorização pendente. Após possível abertura com queda de conexão, confira manualmente o notebook antes de pedir novamente. Parar/desconectar não fecha aplicativo já encaminhado.

### Encontrar arquivo pelo nome

`Encontre o arquivo recibo` pede o seletor de pasta do navegador via `webkitdirectory`. Escolha uma pasta pequena deste aparelho: o navegador pode enumerar toda a pasta e subpastas antes de entregar a seleção. O limite da Sagi não limita esse trabalho anterior do navegador.

A escolha explícita da pasta consente somente com a consulta local dos nomes dessa seleção, não com leitura de conteúdo, envio ou acesso futuro. A Sagi examina **até 500 entradas** disponibilizadas e mostra **até 5 resultados**, buscando apenas nomes e exibindo caminhos relativos da seleção, inclusive subpastas. Não lê conteúdo, não abre documento nem envia arquivos, nomes ou caminhos ao modelo ou notebook. Seleção extensa pode produzir resultado parcial; ausência de resultado nesse limite não prova inexistência. Sem suporte a `webkitdirectory`, a ação fica indisponível, sem leitura alternativa por rede. Cancele o seletor para não fornecer a pasta. O navegador é responsável pelo comportamento da seleção; nomes vistos pela página não dão acesso geral ao disco.

### Consultar ontem

`O que fizemos ontem?` abre a memória e solicita o filtro no servidor com `--estado-local`. Retorna **até 30 últimos registros** do dia civil anterior no fuso local do **servidor**, não as últimas 24 horas nem necessariamente o dia do navegador. Pode incluir notas e atividades já salvas; não cria retrospectiva, não reconstrói conversas e não chama modelo. Sem registros, mostra vazio. Se o relógio/fuso do servidor estiver errado, o intervalo também estará.

O endpoint `/memory` exige sessão local quando habilitado. Atividades começam desligadas por sessão; o registro de ação web, se habilitado, guarda somente ferramenta, destino e resultado enumerados, rotulados como relato do navegador, sem termo/URL ou nomes de arquivos. Isso não prova sucesso remoto. Notas são manuais; concluir uma tarefa é declaração do usuário. Não há migração de esquema para esses comandos.

Continuam indisponíveis shell, publicação, exclusão/substituição de documentos, instalação de aplicativos, controle de tela, teclado, mouse ou microfone do notebook. O [contrato do assistente](assistente.md#e--ferramentas-e-permissões) e [privacidade](privacy.md) detalham os demais fluxos; os comandos de arquivos e ontem desta entrega estão descritos acima.

## Conectar um provedor

O padrão continua offline. Nenhuma opção garante gratuidade permanente: confira no provedor acesso ao modelo exato, cotas, retenção de dados e ausência de cobrança. Não habilite faturamento ou compra automática. Se houver dúvida, não envie perguntas.

### Primeiro teste com OpenRouter

1. Crie uma chave na [conta OpenRouter](https://openrouter.ai/settings/keys), somente se aceitar as condições. Na pasta do projeto, execute `python3 -I -B sagi.py openrouter` (`python` no Termux).
2. Cole a chave **somente no prompt oculto do terminal**. Nunca digite o segredo como argumento, no chat, HTML, Git ou captura. A variável privada `OPENROUTER_API_KEY` é alternativa; não há carregador `.env`.
3. Abra a página local e confira o provedor/modelo ativo em **Modelo**. O padrão `openrouter/free` usa o roteador do serviço; modelo e empresa executora podem variar. IDs `autor/modelo:free` também têm condições do serviço. Consulte [cotas e termos atuais](assistente.md#a--texto); saldo/cota da sua conta não foram verificados.
4. Envie somente conteúdo não confidencial. Erros ou cota esgotada não causam uso de modelo pago nem troca automática de provedor. `Ctrl+C` encerra o backend. Se usou variável no shell, remova com `unset OPENROUTER_API_KEY`; isso não revoga chave na conta.

### Escolha no painel e outras opções

Abra **Modelo → Modelo de conversa**, selecione provedor e modelo, confirme condições e toque em **Aplicar escolha**. Selecionar/aplicar não faz inferência. Enviar pergunta, **Testar modelo ativo** ou confirmar sugestão ao modelo pode consumir cota. **Salvar perfil** guarda favorito apenas no processo; reiniciar o servidor volta à configuração de inicialização. Abas antigas precisam consultar a nova escolha, sem reenvio automático.

Offline, NVIDIA, OpenRouter, GroqCloud, Gemini e Ollama são opções do painel. GroqCloud, Gemini e OpenRouter exigem chave no ambiente privado do servidor; NVIDIA também oferece campo mascarado local **Usar nesta sessão**, nunca o chat. A chave do painel fica no processo do servidor, não no SQLite ou armazenamento do navegador; recarregar preserva, reiniciar descarta essa chave. Para trocar/remover com NVIDIA ativa, aplique **Offline** primeiro. [Passos completos da NVIDIA e limpeza](nvidia.md#escolha-visual-e-teste).

- **NVIDIA:** avaliação interna sujeita a trial, termos e créditos, não produção gratuita. Confirme acesso a cada modelo; [NVIDIA](nvidia.md).
- **GroqCloud/Gemini:** faixas gratuitas condicionais por conta, modelo e projeto. Gemini gratuito pode usar conteúdo para melhoria e revisão humana. Não envie dados pessoais, sensíveis ou confidenciais. [Condições e variáveis](assistente.md#a--texto) · [Políticas de dados](privacy.md).
- **Ollama local:** serviço e modelo no próprio aparelho; baixe, por exemplo, `ollama pull qwen3:1.7b` antes de `python3 -I -B sagi.py ollama`. `qwen3:0.6b` é menor; memória/CPU reais precisam de medição. Não é recomendado no M8_4G sem essa avaliação. Não usa o notebook remotamente pelo pareamento. [Preparação e limites](03-assistente.md#b--acer-temporário-texto-local).
- **Codex CLI:** somente terminal interativo, login e cota conferidos; confirmação de cada envio. Sandbox de leitura não garante isolamento total do sistema. Não é backend da janela GTK. OpenAI API continua bloqueada por custo. [Procedimento](03-assistente.md#c--codex-para-perguntas-técnicas).

Nenhuma chave deve ir a mensagens, commits ou capturas. Para variáveis, use o prompt oculto documentado no [contrato de texto](assistente.md#a--texto). Pare o servidor e remova as variáveis ao terminar; isso não revoga credenciais no provedor. A alternativa Ollama após falha só existe se habilitada e exige confirmação nova para reenviar apenas a pergunta original, sem memória, sem mudar o modelo ativo. Não há fallback externo automático.

## Dados, métricas e diagnóstico

`~/.local/share/sagi/estado.sqlite3` guarda contador de inicializações e até **288 amostras**, não conversas, gravações ou chaves. O servidor tenta coletar métricas a cada cinco minutos, mesmo com painel fechado. Android pode suspender o processo; lacuna não prova queda. O painel consulta `/metrics` com sessão local a cada 30 s enquanto visível e mostra as 12 amostras mais recentes. Memória e CPU acumulada são do processo Python, não do tablet inteiro.

`memoria.sqlite3`, no mesmo diretório privado, guarda notas explícitas e atividades optativas separadas. Conversas não são salvas automaticamente. **Usar uma vez** anexa somente nota revisada e confirmada ao próximo envio para o destinatário mostrado. Exportar JSON inclui registros pessoais fora da área privada; trate o arquivo com cuidado. Memória não sincroniza com notebook. [Limites, revisão e exclusão](assistente.md#escolha-do-que-lembrar).

Para diagnóstico sem instalar a Sagi, `bash scripts/homelab.sh verificar` checa Python, SQLite em memória e espaço. Em Termux, `instalar`, `atualizar` e `recuperar` gerenciam apenas `sagi-homelab`; `iniciar` serve <http://127.0.0.1:8766/health>, não a ponte da Sagi ou arquivos pessoais. [Homelab](homelab.md).

Com ADB instalado e **autorização física no tablet**, `python3 scripts/diagnostico.py` consulta o M8_4G por USB em modo somente leitura. Não execute sem alvo autorizado, não exponha ADB à rede nem remova aplicativos do sistema. [Diagnóstico, seleção do transporte e reversão](hardware.md) · [Recuperação](troubleshooting.md).

## Testes e validação

Estes são comandos para a entrega consolidada, na raiz com Node.js e Python 3.10+. A revisão documental não executa a suíte:

```bash
node testes/fluxo.cjs
python3 -B -m unittest discover -s testes -v
```

Testes usam dados sintéticos e simulam gestos, reconhecimento de voz e provedores; não precisam de chaves nem consomem créditos. Verificam servidor local, persistência e scripts. Os testes de conexão exigem OpenSSL e TLS em loopback. Não abra aplicativos pessoais nem use credenciais reais em testes.

Opcionalmente, na sessão gráfica, `python3 -I -B testes/janela.py` abre/fecha janelas próprias com GTK/WebKitGTK reais e TLS em loopback. Os cenários de aprovação simulam o sinal de desbloqueio; a consulta GNOME real é separada e, neste ambiente, ficou indisponível, recusando ações. GIO real é exercitado em subprocesso com entradas `.desktop` e programas de teste em diretórios XDG temporários, sem abrir aplicativos reais do usuário; outros cenários simulam lançadores. Isso não comprova desbloqueio real nem uso de Gnote/editor/calculadora pessoais. [Escopo Linux](linux.md#escopo-dos-ensaios-da-prévia-local). Para navegador real, use instalações existentes de `playwright-core` e Chromium:

```bash
PLAYWRIGHT_PATH=/caminho/para/playwright-core CHROMIUM_PATH=/caminho/para/chromium node testes/browser.cjs
```

O navegador é real, mas voz, provedores e rede externa são simulados; o vínculo TLS usa loopback, não rede física com o tablet. Substitua os caminhos pelos reais. Não é dependência obrigatória nem instrução para baixar binários automaticamente. Exercite desktop e viewport móvel quando disponíveis; viewport não comprova execução no tablet. Registre o que não foi verificado e o motivo.

Para revisar os exemplos em ambiente isolado: confirme que navegador local pede aba vazia, pesquisa mostra o termo e `este assunto` pede esclarecimento, Gnote solicita só abertura e recusa não executa. Use pasta sintética pequena com `recibo` no nome de um arquivo em subpasta; confira ausência de leitura/envio de conteúdo, limite de 5 resultados e indicação parcial em seleção acima de 500 entradas. Para ontem, use registros sintéticos antes, dentro e depois do dia civil anterior do servidor e confira o máximo de 30. Não confunda relato de abertura com resultado real de pesquisa.

Os registros físicos anteriores estão em [hardware](hardware.md) e [Fase 3](architecture.md#fase-3); não são validação desta versão. Voz/IA reais, novas aberturas em aparelhos reais, autonomia, suspensão prolongada e estabilidade diária permanecem sem comprovação nesta entrega.

## Backup e reversão da entrega

Antes de atualizar dados reais, pare somente o processo da cópia escolhida e faça o [backup SQLite privado e verificado](assistente.md#b--banco-privado-e-reversão-antes-da-instalação). Use a API de backup SQLite; não copie apenas o arquivo principal de banco em uso. Preserve `estado.sqlite3`, `memoria.sqlite3`, eventuais auxiliares, fontes anteriores e inicializador. Não há migração de esquema para esta entrega.

1. Encerre a nova instância com `Ctrl+C`. Se estiver em segundo plano, identifique o PID pelo caminho **exato** da pasta nova e use `kill -TERM PID` somente após conferir; nunca encerre todos os processos Python.
2. Feche sua aba e aplicativos/navegações encaminhados manualmente. Revogar autorização não desfaz abertura, histórico do navegador ou dados do site.
3. Para desvincular, use **Desconectar** ou **Esquecer**; esqueça nos dois lados se quiser revogar o par. Não apague bancos para isso.
4. Para voltar à versão anterior, execute a cópia preservada depois de parar a nova. Não mantenha versões gravando no mesmo diretório. Ensaios não devem alterar o boot; se ativou um novo, desative pela mesma pasta com `bash tablet.sh desativar` e só então reative a cópia anterior conferida. O [registro de operação Android](#operação-e-reversão) explica os caminhos históricos, não substitui a conferência local.
5. Para remover provedor/chave, aplique **Offline**, use o controle de remover chave se aplicável, pare o backend e remova as variáveis do shell. Isso não revoga a chave na conta; revogue no provedor se necessário. Não mude silenciosamente o boot.
6. Se houver erro de integridade, preserve o original e os auxiliares em pasta privada nova. Não sobrescreva dados nem restaure automaticamente backup antigo. Investigue com uma cópia verificada; offline sem `--estado-local` não acessa o estado. Preserve também exportações pessoais desejadas e remova-as de locais públicos.

Não desinstale Termux, complementos ou aplicativos prévios para reverter código. Desinstalação pode apagar dados. Reverta somente o que foi criado e autorizado neste procedimento; não altere Android, permissões de segurança ou rede de outros aparelhos.

## Registros históricos do Android

Os registros a seguir preservam comandos, hashes, pastas e limitações de ensaios anteriores. Não indicam que esta entrega foi instalada no tablet; não execute caminhos antigos sem conferir sua instalação e o hash da cópia correspondente.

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

Para validação separada da revisão `720e2f0`, a pasta reservada é `~/sagi-720e2f0-preview`, com `HOME` de teste dentro dela, quatro fontes (`index.html`, `sagi.py`, `memory.py`, `companion.py`) e um `runner` local, sem `tablet.sh`. Usa `127.0.0.1:8772`, exclusivamente offline no início, sem copiar chaves, dados, permissões ou vínculo anterior. O instalador recusa pasta existente. Para reverter, pare somente o PID conferido pelo caminho exato dessa prévia, preserve a pasta e reabra a instância anterior. Não execute esse procedimento por cima da instalação principal nem troque o boot. Uma atualização real requer o backup privado indicado acima, sem migração de esquema nesta entrega.
