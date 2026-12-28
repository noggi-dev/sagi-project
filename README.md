# Sagi · Projeto Sagitário

Sagi é uma assistente pessoal experimental com avatar geométrico animado. O tablet Android é sua casa principal; o notebook Linux é uma companhia opcional. A interface e os comandos locais funcionam sem conta ou modelo, e o tablet não depende do notebook ligado. Conversar com IA exige servidor local e provedor escolhido por você.

<p align="center">
  <a href="docs/imagens/sagi.png"><img src="docs/imagens/sagi.png" width="32%" alt="Sagi geométrica em tela cheia"></a>
  <a href="docs/imagens/comando.png"><img src="docs/imagens/comando.png" width="32%" alt="Sagi recebendo um comando"></a>
  <a href="docs/imagens/homelab.png"><img src="docs/imagens/homelab.png" width="32%" alt="Painel local com a Sagi no canto"></a>
</p>

As capturas do painel foram geradas em Chromium, com servidor loopback, banco temporário e sem tablet pareado. Os números ilustram esse ambiente, não o M8_4G. [Paisagem](docs/imagens/paisagem.png) · [Janela Linux](docs/imagens/desktop.png) · [Medições e limites](docs/hardware.md).

## Experimente sem instalar

1. Baixe o projeto em **Code → Download ZIP** e extraia, ou use uma cópia local.
2. Abra [`index.html`](index.html) no navegador. Não precisa de servidor, internet, chave ou modelo para o avatar e os comandos básicos.
3. Deslize para cima ou pressione `H` para abrir o painel. Toque na Sagi no canto para voltar.
4. Deslize à esquerda ou pressione `/`, digite `abrir painel` e pressione `Enter`.

O arquivo aberto diretamente não configura provedor, memória no servidor ou pareamento. Pesquisa externa precisa de internet; voz depende do navegador e de consentimento.

## Instale no seu aparelho

- **Tablet Android, principal:** use Termux para executar o servidor no próprio tablet. Termux:API oferece métricas opcionais; Termux:Boot pode iniciar o servidor offline, não o navegador. Componentes devem vir do mesmo canal e ter assinatura compatível. [Pacote, integridade, instalação e reversão](docs/installation.md#instalar-no-tablet-android).
- **Notebook Linux:** a interface funciona no navegador; no Debian, a janela opcional usa GTK e WebKitGTK, com atalho no GNOME. O pareamento já oferece presença e pedidos limitados, não controle geral do computador. [Instalar e abrir](docs/linux.md#instalar-e-abrir) · [Conectar e revogar](docs/installation.md#conectar-o-notebook).
- **Windows, macOS e outros aparelhos:** experimente o HTML no navegador. Um servidor Python local pode ser avaliado, mas não há instalador nativo nem integração desktop validada para essas plataformas. [Requisitos e limites](docs/installation.md#navegador-e-servidor-local).

Com Python 3.10+ disponível, na raiz do projeto:

```bash
python3 -I -B sagi.py offline --estado-local
```

Abra <http://127.0.0.1:8765/> no mesmo aparelho. `--estado-local` habilita métricas, notas e atividades optativas; sem essa opção, esses recursos ficam desligados e dados anteriores são preservados. Perguntas livres sem modelo retornam indisponibilidade. Para parar, use `Ctrl+C`. [Modos e comandos completos](docs/installation.md#modos-de-execução).

## Comandos e limites desta entrega

Abra o campo com `/` ou deslize à esquerda. Sem destino explícito, a ação vale para **este aparelho**; pedir **no notebook** nunca executa localmente se ele estiver desconectado.

- `abrir painel`, `voltar`, `dorme` e `acorda`: comandos locais, sem modelo. [Gestos, teclado e voz](docs/installation.md#gestos-teclado-e-voz).
- `Abra o navegador`: após confirmação, solicita nova aba vazia `about:blank` neste aparelho, sem rede. No notebook, solicita a página inicial do DuckDuckGo.
- `Pesquise fases da Lua`: pede confirmação do termo e destino antes de abrir DuckDuckGo. `Pesquise este assunto` pede esclarecimento; não deduz assunto da conversa.
- `Abra minhas notas no notebook`: solicita abrir **Gnote**, com confirmação no painel e aprovação no notebook. Não seleciona nem lê notas; aplicativo ausente causa falha, sem instalação ou substituição por editor.
- `Encontre o arquivo recibo`: solicita o seletor de pasta do navegador (`webkitdirectory`). Busca **apenas nomes**, inclusive em subpastas, sem ler conteúdo ou enviar arquivos. Exibe até **5 resultados**, examina até **500 entradas** e pode ficar parcial. Use pastas pequenas; não pesquisa arquivos do notebook pela rede.
- `O que fizemos ontem?`: com servidor `--estado-local`, mostra até **30 últimos registros de ontem**, pelo dia civil do servidor. Só encontra notas salvas e atividades optativas existentes; não reconstrói conversas nem prova execução.

Ações partem do usuário, não de respostas do modelo. Autorizações têm destino e efeito explícitos, uso único e prazo curto; parear não autoriza ações. O navegador pode bloquear abas ou não oferecer seleção de pasta. Encaminhar abertura não comprova janela visível, carregamento ou resposta da pesquisa. Não há shell, controle de tela, teclado ou mouse, leitura de documentos pessoais nem repetição automática após falha. [Detalhes dos comandos e autorizações](docs/installation.md#ações-e-autorizações).

## Conecte um provedor com opção gratuita

1. Confirme na sua conta acesso ao **modelo exato**, cota, termos de dados e ausência de cobrança. Não habilite faturamento nem compra automática. Sem certeza, mantenha **Offline**.
2. Para começar com OpenRouter, execute `python3 -I -B sagi.py openrouter` e informe a chave somente no prompt oculto do terminal. O padrão é `openrouter/free`, sujeito a limites e disponibilidade. Nunca cole chave no chat ou no Git.
3. Abra a página local e confira o destino em **Modelo**. Outros provedores são escolhidos com **Aplicar escolha**; aplicar não faz inferência. **Testar modelo ativo** e enviar perguntas podem consumir cota e pedem ação explícita.

NVIDIA é opção de avaliação interna, não promessa de produção gratuita. GroqCloud e Gemini têm faixas gratuitas condicionais; no Gemini gratuito, conteúdo pode ser usado para melhoria e revisão humana. Ollama é alternativa local após baixar modelo no próprio aparelho, sem recomendação para os 2 GB do M8_4G sem medições. Codex CLI exige terminal e conta/cota conferidas; OpenAI API fica bloqueada por custo. Sem troca automática de provedor; a alternativa local só reenvia após nova confirmação. [Configuração completa e limpeza de chaves](docs/installation.md#conectar-um-provedor) · [Condições dos provedores](docs/assistente.md#a--texto) · [NVIDIA](docs/nvidia.md).

## Privacidade e estado conhecido

Voz é opcional: o reconhecimento do navegador pode enviar áudio a terceiros, mesmo com modelo local. Digitar evita esse fluxo. Notas só seguem ao modelo por **Usar uma vez**, após revisão e confirmação; conversas não são salvas automaticamente. Atividades começam desligadas por sessão e guardam metadados, não termos de pesquisa ou URLs. DuckDuckGo e o navegador têm histórico e políticas próprios. Não envie segredos ou dados sensíveis. [Privacidade](docs/privacy.md) · [Memória, voz e ferramentas](docs/assistente.md).

Esta entrega não declara validação no tablet, voz real, aplicativos pessoais ou serviços de IA reais. Registros físicos anteriores estão separados em [hardware](docs/hardware.md). Autonomia, suspensão prolongada e estabilidade diária continuam pendentes. [Testes, verificações de navegador e limites da evidência](docs/installation.md#testes-e-validação) · [Backup e reversão](docs/installation.md#backup-e-reversão-da-entrega).

## Próximos passos e guias

Planejamos simplificar a instalação, medir consumo no tablet, validar voz pt-BR com privacidade e avaliar novas plataformas e ações com permissões delimitadas. Sincronização de memória, escuta contínua e controle geral de aparelhos não são recursos atuais.

- [Arquitetura e decisões](docs/architecture.md) · [Assistente e provedores](docs/03-assistente.md)
- [Homelab](docs/homelab.md) · [Diagnóstico e recuperação](docs/troubleshooting.md) · [Plano do M8_4G](docs/02-homelab.md)
- [Personagem](docs/01-personagem.md) · [Dispositivos e permissões](docs/04-dispositivos.md)
- [Publicação](docs/publicacao.md) · [Contribuição](CONTRIBUTING.md) · [Segurança](SECURITY.md) · [Histórico](CHANGELOG.md)
- [Interface](index.html) · [Servidor](sagi.py) · [Tablet](scripts/tablet.sh) · [Homelab](scripts/homelab.sh) · [Diagnóstico](scripts/diagnostico.py) · [Testes](testes/)

## Artes e licença

O avatar usa SVG embutido no HTML. Estudos em [`arte/`](arte/): [conceito](arte/01-conceito.png), [expressões](arte/02-expressoes.png), [avatar digital](arte/03-avatar-digital.png), [estudo vetorial](arte/03-avatar-digital.svg), [avatar geométrico](arte/04-avatar-geometrico.svg) e [referência visual](arte/sagi.png). [Diagrama da arquitetura](docs/imagens/arquitetura.svg).

Conceito visual gerado com IA e redesenhado em SVG. Confira origem e atribuição antes de reutilizar artes; a [licença MIT](LICENSE) do código e da documentação não concede automaticamente direitos sobre imagens ou materiais de terceiros. `v0.3.0` identifica a importação; mudanças desta branch permanecem em `Unreleased`.
