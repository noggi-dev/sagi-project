# Sagi · Projeto Sagitário

Sagi é uma companhia digital experimental com avatar geométrico animado. A interface roda no navegador; gestos e comandos básicos funcionam sem conta, rede, chave ou modelo. Para conversar com um modelo, inicie o servidor Python no próprio aparelho e escolha um provedor. O tablet pode funcionar com o notebook desligado.

## Veja a Sagi

As capturas abaixo mostram a tela inicial, a abertura do painel por comando e a interface compacta no painel. Clique em qualquer imagem para vê-la em tamanho original.

<p align="center">
  <a href="docs/imagens/sagi.png"><img src="docs/imagens/sagi.png" width="32%" alt="Sagi geométrica em tela cheia, com olhos assimétricos e flecha de Sagitário"></a>
  <a href="docs/imagens/comando.png"><img src="docs/imagens/comando.png" width="32%" alt="Campo de texto da Sagi com o comando para abrir o painel"></a>
  <a href="docs/imagens/homelab.png"><img src="docs/imagens/homelab.png" width="32%" alt="Painel local aberto com a Sagi compacta no canto"></a>
</p>

As capturas atuais de homelab e paisagem foram geradas em Chromium por servidor temporário loopback, sem credenciais e com banco temporário, sem tablet pareado. As leituras do processo são ilustrativas desse ambiente, não do M8_4G. [Painel em paisagem](docs/imagens/paisagem.png) · [Medições no aparelho](docs/hardware.md#prévia-do-homelab-com-notebook).

## Sagi também no Linux

<img src="docs/imagens/desktop.png" width="232" alt="Janela da Sagi com botão Conversar e estado Desconectado">

A janela opcional do notebook usa o mesmo avatar. Abra **Sagi** no menu do GNOME depois de [instalar o atalho](docs/linux.md#instalar-e-abrir). Arraste para mover, use **Conversar** para comandos locais e para ocultar, mostrar ou encerrar. O tablet continua principal com ou sem o notebook.

1. No notebook, abra **Conversar → Receber tablet** e confira o endereço IPv4 da rede privada.
2. No tablet, com o servidor iniciado com `--notebook`, deslize para cima ou diga/digite **Sagi, conecta no meu notebook**. Em **Dispositivos**, use **Procurar na rede local** após autorizar o anúncio no notebook, ou informe o IPv4 manualmente; toque em **Conectar** e compare os códigos.
3. Confira o código completo nas duas telas e confirme em ambas. **Desconectar** pausa; **Esquecer** revoga. O primeiro pareamento não dá acesso a arquivos, tela, teclado, mouse ou microfone. [Guia completo, riscos e limites](docs/linux.md).


## Teste em um minuto

Baixe e extraia o ZIP do projeto em **Code > Download ZIP** ou use uma cópia local do repositório. Abra o arquivo [`index.html`](index.html) dessa pasta no navegador. Não precisa instalar nada, iniciar servidor, conectar à rede ou configurar modelo. Deslize para a esquerda (ou pressione `/`), digite `abrir painel` e pressione `Enter`. Toque na Sagi compacta para voltar.

Para ver as métricas do servidor, execute o comando abaixo na raiz do projeto com Python 3.10 ou mais recente:

```bash
python3 -I -B sagi.py offline --estado-local
```

Abra <http://127.0.0.1:8765/> no mesmo aparelho. Esse modo mantém contador e amostras em SQLite privado; não usa modelo nem envia perguntas à rede. Pressione `Ctrl+C` no terminal para parar. A opção `--estado-local` habilita monitoramento local com qualquer modo, sem alterar o provedor escolhido; sem ela, monitoramento fica desligado.

## Gestos, teclado e comandos

- Toque ou mova o ponteiro: Sagi acompanha o movimento e pode piscar.
- Toque duas vezes: tenta alternar tela cheia; o navegador pode bloquear.
- Deslize para cima: abre o painel. Toque na Sagi compacta para voltar.
- Deslize à esquerda ou pressione `/`: abre o campo de texto. `Enter` envia; `Esc` cancela.
- `H`: alterna o painel. `V`: solicita voz. `Esc`: cancela a escuta.
- Segure por 0,6 segundo: inicia o fluxo de voz, se o navegador oferecer suporte.

Comandos locais incluem `abrir painel`, `voltar`, `dorme` e `acorda`. Eles não exigem modelo. A voz é opcional: na primeira tentativa, a tela pede consentimento antes de abrir o microfone. O reconhecimento de fala do navegador pode enviar áudio a um serviço externo, mesmo com Ollama local. Se concordar, segure novamente em até 12 segundos. Prefira digitar para manter o áudio no aparelho.

## Assistente pessoal e privacidade

Os links **Modelo**, **Voz** e **Memória** no topo do homelab levam aos cartões sem sair do painel. O [contrato do assistente](docs/assistente.md) detalha perfis, teste explícito, memória revisável, voz e ferramentas com consentimento único. A voz continua opcional; síntese exige voz pt-BR local declarada pelo navegador. Notas só são anexadas por **Usar uma vez**, com confirmação do destinatário.

### NVIDIA

Abra a página pelo servidor local, deslize para cima ou pressione `H` e procure **Modelo → Modelo de conversa**. Cole a chave no campo mascarado **Chave de API da NVIDIA** e toque em **Usar nesta sessão**. Não cole a chave no chat. Se preferir evitar a digitação no navegador, use a [variável de ambiente](docs/nvidia.md).

Escolha **NVIDIA** e um modelo sugerido ou **Outro ID NVIDIA**. Confira acesso e gratuidade na sua conta antes de marcar a confirmação e tocar em **Aplicar escolha**. A lista é local. Aplicar não faz inferência. Enviar pergunta, **Testar modelo ativo** ou pedir uma sugestão de ferramenta usa o provedor escolhido e pode consumir cota, sempre sob ação explícita.

A chave fornecida pelo painel fica na memória do servidor, sem gravação pela Sagi no banco ou no armazenamento do navegador. Recarregar a página mantém a configuração; reiniciar o servidor descarta a chave do painel. Para remover ou trocar a chave com NVIDIA ativa, aplique **Offline** primeiro. A inicialização automática não muda.

Preferimos NVIDIA para testes conversacionais explícitos, sujeitos à conta trial e sem promessa de gratuidade de produção; isso não altera o boot offline. Consulte [NVIDIA](docs/nvidia.md), [privacidade](docs/privacy.md) e [estados do personagem](docs/01-personagem.md).

## Arquitetura e privacidade

![Diagrama do fluxo local entre navegador, ponte e provedor escolhido](docs/imagens/arquitetura.svg)

`index.html` contém interface, animação e interações. `sagi.py` oferece uma ponte HTTP restrita a `127.0.0.1:8765`; ela recebe uma pergunta por vez e encaminha somente ao provedor ativo, escolhido no início ou explicitamente no painel. A tela offline não precisa da ponte. O desenho SVG do avatar também está embutido no HTML.

### Modos de execução

| Modo | Comando | Pré-requisitos e fluxo |
| --- | --- | --- |
| Offline sem estado | `python3 -I -B sagi.py offline` | Python 3.10+; sem rede, chave ou modelo; perguntas livres retornam HTTP 503. |
| Offline com estado local | `python3 -I -B sagi.py offline --estado-local` | Python 3.10+; SQLite da biblioteca padrão; banco privado. Termux:API opcional para bateria e temperatura. |
| OpenRouter | `python3 sagi.py openrouter` | Python 3.10+, internet e chave OpenRouter digitada no prompt ou em `OPENROUTER_API_KEY`. Usa `openrouter/free`; disponibilidade e cotas variam. |
| Ollama | `python3 sagi.py ollama` | Python 3.10+, Ollama na mesma máquina, com o modelo padrão `qwen3:1.7b` já baixado. Para usar o modelo menor, acrescente `--modelo qwen3:0.6b`. |
| Codex CLI | `python3 sagi.py codex` | Python 3.10+, Codex CLI autenticado, terminal interativo e confirmação de cada envio. |
| NVIDIA (avaliação interna explícita) | `python3 -I -B sagi.py nvidia --estado-local` | Conta e termos trial confirmados, internet e `NVIDIA_API_KEY` privada no ambiente. |

A interface usa HTML, CSS e JavaScript sem etapa de compilação. O servidor usa a biblioteca padrão do Python. Offline, NVIDIA, OpenRouter, GroqCloud, Gemini e Ollama podem ser escolhidos no painel; **Aplicar escolha** confirma a rota, **Salvar perfil** mantém um favorito só no processo. OpenRouter, GroqCloud e Gemini exigem chave no ambiente privado do servidor; NVIDIA também aceita o formulário local. Codex CLI continua exclusivo do terminal interativo. OpenRouter, NVIDIA, GroqCloud, Gemini e Codex CLI enviam perguntas a serviços externos; Ollama usa serviço local na mesma máquina. NVIDIA é opção explícita de avaliação conversacional interna, não padrão offline nem promessa de serviço gratuito em produção; consulte [NVIDIA](docs/nvidia.md) e [privacidade](docs/privacy.md). Não envie segredos. Erros e cotas esgotadas não provocam troca automática de provedor ou fallback. `openrouter/free` não garante disponibilidade, cota ou gratuidade universal. Codex usa sandbox de leitura, que não garante isolamento total do sistema. OpenAI API permanece bloqueada por custo. Não há controle geral do sistema de outros dispositivos. Ferramentas limitam-se ao exemplo sintético e ao rascunho da janela, com autorização de uso único. O pareamento opcional não sincroniza memória nem conversas. O script de início automático continua configurado para modo offline. Alterá-lo para um provedor remoto exige decisão manual autorizada e revisão de privacidade; não é parte desta mudança. Não compartilhe chaves em mensagens, commits ou capturas de tela.

## Android e uso no tablet

Use o [Termux](https://github.com/termux/termux-app#installation) para executar o servidor no tablet. Instale os complementos **do mesmo canal** e com a mesma assinatura. A configuração testada usa o F-Droid. O [Termux:Boot](https://github.com/termux/termux-boot) é opcional; se o instalar, **abra o Termux:Boot uma vez** para habilitar a inicialização automática.

Para montar o pacote no computador, a partir da raiz do repositório, use diretório temporário novo. O comando grava `index.html`, `sagi.py`, `companion.py`, `memory.py` e `tablet.sh` na raiz do ZIP, sem incluir a árvore do repositório:

```bash
pasta=$(mktemp -d) && python3 -m zipfile -c "$pasta/sagi-tablet.zip" index.html sagi.py companion.py memory.py scripts/tablet.sh && sha256sum "$pasta/sagi-tablet.zip"
```

1. Transfira o ZIP por USB ou por um canal de arquivos confiável. Compare o SHA-256 com o exibido no computador antes de extrair. Nunca extraia sobre uma instalação anterior.
2. No Termux, execute `pkg install python unzip`. Extraia os cinco arquivos em uma pasta nova dentro de `$HOME` e entre nessa pasta. Consulte o [guia de instalação e reversão](docs/installation.md) para os detalhes da transferência.
3. Para medir bateria e temperatura, instale também o aplicativo [Termux:API](https://f-droid.org/packages/com.termux.api/) e rode `pkg install termux-api` no Termux. Sem o complemento, esses campos ficam indisponíveis.
4. Se quiser iniciar o servidor após reiniciar o Android, execute `bash tablet.sh ativar`. Esse comando configura o próximo início; não abre o navegador. Para desfazer, execute `bash tablet.sh desativar` na mesma pasta. Isso não encerra o processo atual.
5. Para iniciar agora, se o servidor estiver parado, execute `python -I -B sagi.py offline --estado-local`. Abra <http://127.0.0.1:8765/> no Chrome. Toque duas vezes para alternar a tela cheia.

### O que fica salvo

O SQLite privado em `~/.local/share/sagi/estado.sqlite3` guarda o contador de inicializações e até 288 amostras de métricas. Não guarda conversas, gravações ou chaves. Notas explícitas e atividades optativas usam o arquivo irmão privado `memoria.sqlite3`; conversas não são gravadas automaticamente. Exportar JSON inclui os registros pessoais e exige cuidado fora da área privada. O servidor tenta coletar dados a cada cinco minutos, mesmo com o painel fechado. O Android pode suspender o processo; uma lacuna não comprova uma queda.

O painel consulta `/metrics` com a sessão local a cada 30 segundos enquanto está visível. **Histórico de serviço** mostra as 12 amostras mais recentes. A memória e o tempo acumulado de CPU são do processo Python, não do tablet inteiro. Sem `--estado-local`, a coleta fica desligada e os dados existentes são preservados.

## Homelab e diagnóstico

O script `homelab.sh` permite testar o ambiente antes de instalar a Sagi. `bash scripts/homelab.sh verificar` checa Python, SQLite em memória e espaço. Em Termux, `instalar`, `atualizar` e `recuperar` gerenciam somente o script `sagi-homelab`; `iniciar` serve uma verificação de saúde em `http://127.0.0.1:8766/health`. Não expõe arquivos nem substitui a ponte da Sagi.

Com o Android Debug Bridge (ADB) instalado, conecte o M8_4G por USB e autorize a depuração no tablet. `python3 scripts/diagnostico.py` consulta o aparelho em modo somente leitura. Não use root nem desative proteções Android. Em caso de erro, pare apenas o processo identificado; preserve banco e backup. O guia de diagnóstico descreve verificações e reversão.

## Arte e evolução visual

A interface usa SVG embutido no HTML. Estudos e etapas anteriores ficam em [`arte/`](arte/): [conceito inicial](arte/01-conceito.png), [expressões](arte/02-expressoes.png), [avatar digital](arte/03-avatar-digital.png) e [estudo vetorial](arte/03-avatar-digital.svg), além do [avatar geométrico vetorial](arte/04-avatar-geometrico.svg). A imagem abaixo é referência visual, não é carregada pela interface.

<img src="arte/sagi.png" width="320" alt="Estudo do avatar geométrico da Sagi, com placas turquesa, olhos assimétricos e flecha de Sagitário">

O conceito visual foi gerado com IA e redesenhado em SVG. Confira origem, atribuição e ressalvas antes de reutilizar artes. A licença MIT do código e da documentação não concede automaticamente direitos sobre imagens ou materiais de terceiros.

## Testes e estado conhecido

Na raiz, com Node.js e Python 3.10+ disponíveis, execute:

```bash
node testes/fluxo.cjs
python3 -B -m unittest discover -s testes -v
```

Os testes de conexão usam OpenSSL e TLS em loopback. Para testar a janela na sessão gráfica, execute `python3 -I -B testes/janela.py`. Os testes simulam gestos, reconhecimento de voz e respostas de provedores. Também verificam o servidor HTTP local, a persistência, os limites do histórico e os scripts de manutenção. Não precisam de chaves nem consomem créditos. A verificação de navegador é opcional: configure `PLAYWRIGHT_PATH` para um `playwright-core` existente e `CHROMIUM_PATH` para Chromium existente, então execute `node testes/browser.cjs`; não há dependência nova obrigatória. Sem esses binários, os testes principais não comprovam navegador real.

O M8_4G tem 2 GB de RAM e 32 GB de armazenamento. Consulte [medições físicas e limites](docs/hardware.md#validação-física-do-monitoramento) e [Fase 3](docs/architecture.md#fase-3). Autonomia, repouso prolongado, operação estável de longo prazo, API real e voz real seguem pendentes. A verificação de navegador é opcional e depende das instalações existentes; testes simulados não substituem execução em aparelho ou uso real de provedores.

## Guias e código

- [Arquitetura, limites e validações](docs/architecture.md)
- [Instalação Android, Termux e reversão](docs/installation.md)
- [Assistente, provedores e encaminhamento USB temporário](docs/03-assistente.md)
- [Homelab mínimo e comandos](docs/homelab.md)
- [Diagnóstico e recuperação](docs/troubleshooting.md)
- [Medições e diagnóstico de hardware](docs/hardware.md)
- [Plano de avaliação do M8_4G](docs/02-homelab.md)
- [Presença visual e avaliações pendentes](docs/01-personagem.md)
- [Desktop e pareamento](docs/linux.md) · [Plano de permissões](docs/04-dispositivos.md)
- [Publicação e estado da importação](docs/publicacao.md)
- [Contribuição](CONTRIBUTING.md) · [Segurança e privacidade](SECURITY.md) · [Histórico](CHANGELOG.md)
- [Interface](index.html) · [Ponte Python](sagi.py) · [script do tablet](scripts/tablet.sh) · [homelab](scripts/homelab.sh) · [diagnóstico](scripts/diagnostico.py) · [testes](testes/)

Código e documentação usam licença MIT ([LICENSE](LICENSE)). A tag `v0.3.0` identifica a importação; as alterações desta branch ainda estão em `Unreleased`. Mudanças futuras devem seguir SemVer e commits Conventional Commits. Para contribuir, consulte [CONTRIBUTING.md](CONTRIBUTING.md); não inclua credenciais, dados pessoais, bancos, registros ou capturas identificáveis.
