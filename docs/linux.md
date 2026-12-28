# Sagi no Debian · presença opcional

## Decisões antes da conexão

O M8_4G é a instância principal. Somente o tablet mantém o provedor, os comandos de voz e as métricas dele. A companhia no Debian é uma janela independente, sem cópia de memória ou chave de API. A primeira versão compartilha estados visuais, não conversas. O campo local aceita comandos simples; perguntas livres ao modelo continuam no tablet.

| Alternativa | Janela e interação | Custo e distribuição |
| --- | --- | --- |
| GTK 3 + WebKitGTK 4.1 (escolhida) | Superfície RGBA, região de entrada e arrasto pelo compositor. Reusa o HTML, o SVG e o movimento reduzido. | Bibliotecas do Debian já instaladas neste Acer; WebKit usa subprocessos. Não empacota navegador. |
| GTK + Cairo | Mesmas limitações de janelas; desenho nativo mais enxuto. | Exigiria manter outra versão das expressões e arte. |
| Electron / Avalonia | Janelas sem moldura, também sujeitas ao compositor. | Chromium próprio ou runtime .NET e novo empacotamento para este projeto. |
| Página no navegador | Alternativa sem sobreposição ou transparência do desktop. | Basta abrir o HTML; sem integração nativa. |

O ambiente observado é Debian 13 com GNOME Wayland e Xwayland também presente; isso não equivale a uma sessão X11 nativa. [xdg-shell](https://wayland.app/protocols/xdg-shell) permite solicitar [arrasto interativo](https://docs.gtk.org/gtk3/method.Window.begin_move_drag.html), não impor a posição global, seguir outra janela ou garantir sobreposição. [Layer shell](https://github.com/wmww/gtk-layer-shell) não é suportado pelo GNOME Wayland. No X11 com compositor, GTK pode pedir [posição](https://docs.gtk.org/gtk3/method.Window.move.html) e [manter acima](https://docs.gtk.org/gtk3/method.Window.set_keep_above.html); o gerenciador decide. O recorte de entrada exclui cantos transparentes, não cada pixel animado. Sem composição pode aparecer fundo opaco. Nenhum gancho global de entrada.

O [Capri Desktop](https://github.com/lachydotmcg/capri-desktop#mac-and-linux-preview) descreve apoio sobre janelas no X11, posição inferior no Wayland e controles discretos. [LINUX.md](https://github.com/lachydotmcg/capri-desktop/blob/main/LINUX.md) também documenta integrações específicas do Hyprland, não generalizáveis ao GNOME. Retivemos a ideia de alternar presença, arrasto e conversa curta, não sua implementação. [PolyForm Noncommercial 1.0.0](https://github.com/lachydotmcg/capri-desktop/blob/main/LICENSE.md) e [avisos de terceiros](https://github.com/lachydotmcg/capri-desktop/blob/main/THIRD-PARTY-NOTICES.md) pertencem ao projeto de referência. Nenhuma arte, fonte, biblioteca empacotada, personagem ou trecho de código foi importado. A direção gráfica do painel usa as cores da Sagi e recortes próprios, sem material de Edgerunners.

## Protocolo e limites

- O tablet não abre porta na rede. Por opção explícita, conecta ao IPv4 privado escolhido, na porta TCP 8787. O notebook precisa autorizar escuta em uma interface privada específica. Sem acesso ao serviço administrativo local. Não configurar encaminhamento no roteador. A descoberta UDP é optativa: o notebook só anuncia após autorização e o tablet só procura sob gesto. O IPv4 manual evita depender de descoberta; nenhum anúncio autentica o candidato. O código curto substitui o QR.
- Primeira conexão: [TLS do Python/OpenSSL](https://docs.python.org/3/library/ssl.html), TLS 1.2 com ECDHE e AES-GCM. Conferir em ambas as telas o mesmo código derivado do vínculo da sessão `tls-unique` (RFC 5929), nunca enviado na rede. TLS 1.3 não define esse vínculo. Sem autoridade pública para o certificado local: a comparação humana completa e a confirmação em ambos os lados são indispensáveis. Recusar divergências. Prazo de 90 s. Um par por vez.
- Após confirmação, o tablet guarda a impressão SHA-256 do certificado e uma credencial aleatória de pareamento, não a chave de API. Na volta, confere a impressão antes de enviar a credencial dentro do TLS. Enquanto ativados, os aplicativos retomam a conexão após queda. Uma identidade diferente exige intervenção. Desconectar pausa; esquecer invalida a credencial local e encerra a sessão. Esquecer também no outro lado para limpar o registro dele. Nunca sincronizar bancos nem repetir tarefas interrompidas.
- Dados permitidos: presença, nome de exibição, estado visual e pedidos de ação enumerados; só busca leva o termo aprovado. Sem comandos de sistema, execução de código, conteúdo de arquivos pessoais, áudio, tela, mouse ou teclado. Exemplo sintético no tablet é separado do vínculo. Pareamento não autoriza ação: proposta no painel e decisão independente no notebook têm escopo fixo e uso único; o modelo não propõe essas aberturas.
- Cada pedido estendido tem identificador único, com decisão vinculada ao pedido ainda ativo; reconexão troca a identidade do pedido. Há limite de **256 pedidos estendidos por conexão TLS**, sem descarte da proteção contra repetição para aceitar mais. Exceder o limite encerra o canal. Reconectar não reapresenta nem reexecuta pedidos antigos; só um novo pedido explícito, com novas confirmações, pode iniciar outra ação.

## Sessão GNOME e aprovação

Para aprovar ações, o painel precisa estar ativo, com foco, na sessão GNOME desbloqueada. A consulta D-Bus `org.gnome.ScreenSaver.GetActive` deve retornar um booleano válido indicando que o bloqueio não está ativo. Tela bloqueada recusa a permissão; erro, timeout ou resposta inválida também recusam, sem presumir desbloqueio. Neste ambiente, a consulta falhou porque `org.gnome.Shell.ScreenShield` estava indisponível; o estado foi tratado como `unavailable`, com falha fechada, não como prova de tela bloqueada. Não desative nem contorne essa verificação. Sem confirmação válida, não há execução autorizada no notebook; os comandos locais do tablet continuam independentes.

## Aberturas autorizadas

O [contrato operacional](assistente.md#e--ferramentas-e-permissões) define destino, confirmação e validação do termo. No notebook, GIO encaminha `browser` para `https://duckduckgo.com/` e `search` para a busca DuckDuckGo com o termo aprovado. Não recebe URL arbitrária, shell ou argumentos adicionais. A ação local no navegador do tablet é distinta e não requer vínculo.

- `editor`: `org.gnome.TextEditor.desktop`, apenas abrir o editor.
- `calculator`: `org.gnome.Calculator.desktop`, apenas abrir a calculadora.
- `notes`: `org.gnome.Gnote.desktop`, apenas abrir o **Gnote**, sem selecionar, ler ou modificar notas. “Abra minhas notas no notebook” não significa abrir notas pessoais nem substituir Gnote por editor.

A aprovação do pedido exato ocorre na thread GTK, nunca na thread de rede. Aplicativo ausente, exceção ou retorno falso produzem falha explícita, sem instalação ou substituto automático. `dispatched` só confirma encaminhamento aceito pelo sistema, não janela visível, carregamento nem resultado da busca. Não vira `done` por tempo: apenas o rascunho de demonstração usa `running`/`done`. Se cair a conexão após possível abertura, resultado pode ficar indeterminado; confira o notebook, sem replay nem fila.

Recusar, expirar, perder foco ou desconectar invalida aprovação pendente. Após encaminhamento, **Parar agora**, **Desconectar** ou **Esquecer** não fecham o aplicativo nem desfazem a navegação: feche manualmente e confira o histórico do navegador. Não há controle de tela, teclado, mouse, microfone, dados pessoais ou outros aplicativos. Não abra aplicativos pessoais em testes automatizados; use lançadores simulados ou programas de teste em ambiente isolado. Nenhum ensaio físico das novas aberturas é afirmado aqui.

## Antes de transferir ao tablet

Antes de tocar em dados, faça e verifique o [backup SQLite e a reversão](assistente.md#b--banco-privado-e-reversão-antes-da-instalação); não há alteração de esquema nem migração. Preservar `~/sagi-98bfc22`, `~/.termux/boot/90-sagi`, os bancos e as prévias `8767`, `8769`, `8770`. Usar outra pasta privada exclusiva, `HOME` isolado, porta local 8771 e fontes verificadas. Não transportar credenciais nem reaproveitar a sessão NVIDIA. Para voltar, encerrar apenas o processo da nova pasta, fechar sua aba e voltar à página anterior se ainda estiver ativa. Não reinstalar Android nem alterar o boot.

## Instalar e abrir

No Debian, use `/usr/bin/python3` com o GTK 3 e o WebKitGTK 4.1 da distribuição. Instale apenas pacotes ausentes, com aprovação do administrador:

```bash
sudo apt install python3-gi python3-cairo python3-gi-cairo gir1.2-gtk-3.0 gir1.2-webkit2-4.1 openssl iproute2
python3 -I -B testes/janela.py
python3 -I -B scripts/atalho-linux.py
```

A última linha cria um atalho de usuário, não um serviço. Mantenha a pasta do projeto no mesmo caminho. O atalho recusa sobrescrita. Para desfazer, confira e remova apenas `${XDG_DATA_HOME:-$HOME/.local/share}/applications/sagi-companion.desktop`. Nenhum ajuste do compositor é necessário. Para testar sem atalho: `/usr/bin/python3 -I -B desktop.py`. `python3-gi-cairo` é opcional para o recorte: sem ele, mesmo pixels invisíveis da janela retangular podem interceptar cliques. O recorte aproximado foi exercitado com o pacote Debian extraído em pasta temporária, sem instalação no sistema.

No tablet, inclua `companion.py` e `memory.py` junto de `sagi.py` e `index.html`, com as [precauções de atualização](installation.md#sagi-local-offline-no-termux). Para iniciar uma cópia normal parada, use `python -I -B sagi.py offline --estado-local --notebook`. Abra `http://127.0.0.1:8765/` no mesmo aparelho. A prévia isolada já transferida usa **8771**, não 8765. `--notebook` habilita a opção local, não começa a procurar dispositivos nem muda o boot. Sem a opção, o painel avisa que a conexão está indisponível. Sem `--estado-local`, o pareamento funciona, mas não há monitoramento.

## Uso diário

1. Abra **Sagi** no menu do GNOME. Arraste pela personagem para mover. Clique com o botão direito nela ou em **Conversar**. Há comandos locais (`oi`, `dorme`, `acorda`), **Ocultar Sagi**, **Mostrar Sagi** e **Encerrar**. Fechar o painel com a Sagi oculta restaura a janela. O aplicativo começa sem porta aberta.
2. Conecte os dois aparelhos à mesma rede privada de confiança. Selecione o IPv4 da interface correta no notebook e clique em **Receber tablet**. Não use uma rede pública ou a interface de uma VPN. Ouvindo significa disponível para conexão, não microfone ligado.
3. No tablet, deslize para cima ou digite/diga **Sagi, conecta no meu notebook** com o reconhecimento de voz já autorizado. A frase abre **Dispositivos** e solicita busca. Autorize **Anunciar Sagi na rede privada por até 90 s** no notebook e use **Procurar na rede local**, ou digite o IPv4 exibido, sem porta; escolha o candidato e toque em **Conectar**. O nome de exibição é fixo para cada papel e não identifica o hardware. Confirme o código, não apenas o nome.
4. Compare os três grupos de três dígitos em até 90 segundos. Se forem idênticos e o pedido tiver sido iniciado por você, toque em **Códigos iguais** nos dois dispositivos. Em caso de dúvida, use **Recusar**. A autorização não é uma senha para digitar ou compartilhar.
5. O tablet mostra **Conectado**. O notebook espelha estados breves como escuta, pensamento e resposta sem receber áudio ou texto. **Permissões e teste → Solicitar demonstração** pede uma única animação de texto fixo no próprio painel do notebook. A janela mostra o texto e aceita **Permitir uma vez** ou **Recusar** por 30 s. Durante os 6 s da demonstração, use **Parar agora** ou `Esc`; perder foco, fechar a janela de controle ou detectar desconexão também interrompe. Nada é digitado no sistema. O estado pode levar alguns segundos para atualizar no tablet.
6. **Desconectar** interrompe novas tentativas naquele lado. **Reconectar** reutiliza a identidade. Depois de fechar o aplicativo ou reiniciar o servidor, habilite o recebimento e reconecte pelo painel; não há ativação silenciosa. Se o endereço mudar, informe o novo IPv4 privado. O registro `peer.json` só atualiza esse endereço após autenticar o mesmo par, com substituição atômica e permissões privadas; tentativa recusada preserva o endereço anterior. Uma identidade diferente não é aceita como simples mudança de endereço. Para desfazer, use **Esquecer** nas duas telas. Interrupção na gravação inicial pode deixar apenas um registro: esqueça-o antes de repetir o procedimento.

O serviço do notebook aceita um único canal TLS. Sem conexão, a Sagi local continua animada; perder o Wi-Fi não desliga o servidor do tablet. Quando a opção está ativa e já há vínculo, o cliente tenta novamente após 3 s. A detecção depende dos prazos da rede e do agendamento do Android; não há garantia em suspensão. A identidade diferente ou revogada interrompe tentativas automáticas. Não há sincronização de conversas nem fila de tarefas para executar depois. Uma rede local sem internet serve para presença, não para modelos hospedados. Com o notebook desligado, os comandos locais do tablet continuam disponíveis.

## Verificação em 27/12/2026

- No GNOME Wayland, janela GTK com WebKit efêmero, sem permissão de mídia, respondeu ao botão de conversa, comando, ocultação, restauração e saída. O estado `ABOVE` retornou falso. O teste também passou com `GDK_BACKEND=x11` **sob XWayland**, não em uma sessão X11 nativa. O ensaio verifica a região geométrica, mas não assegura o destino de cada clique em outro aplicativo nem a persistência do arrasto entre monitores. Não há leitura de outras janelas. O GNOME decide a posição; se quiser, procure **Sempre acima** no menu de janela do compositor (`Alt+Espaço`, conforme o ambiente).
- Medição curta em repouso visível no Wayland, três processos (Python e WebKit): cerca de 227 MiB de memória proporcional somada (PSS de `/proc/*/smaps_rollup`) e 0,56 s acumulados de CPU em 6,02 s. Inclui renderização da própria superfície para inspeção. Não é estimativa de consumo de energia, de toda a sessão gráfica ou de desempenho sustentado. O WebKit fica somente no notebook, não no Android.
- [Painel e medições físicas](hardware.md#prévia-do-homelab-com-notebook). O ensaio de TLS, permissões e reconexão usou duas instâncias locais com endereços de teste, sem expor porta à rede. Não substitui a confirmação humana entre os aparelhos. `testes/janela.py` é opcional, abre e fecha janelas próprias e não controla o teclado do sistema. Os testes de TLS exigem o executável OpenSSL.

## Escopo dos ensaios da prévia local

O ensaio `testes/janela.py` usa GTK/WebKitGTK reais e TLS em loopback; o estado de desbloqueio é simulado nos cenários de aprovação, separado da consulta GNOME real que pode falhar fechada. Há cenários com lançadores simulados e um subprocesso GIO real com entradas `.desktop` e programas de teste em diretórios XDG temporários: não abre navegador, Gnote, editor ou calculadora reais do usuário. Isso verifica encaminhamento e argumentos, não uso dos aplicativos pessoais nem desbloqueio real bem-sucedido.

Os ensaios de navegador usam navegador real com voz, provedores e rede externa simulados; não comprovam tablet físico ou contas reais. [Comandos, limites e pendências](installation.md#testes-e-validação).

[Retrato](imagens/homelab.png) · [Paisagem](imagens/paisagem.png) · [Janela nativa](imagens/desktop.png)
