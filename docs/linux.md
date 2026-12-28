# Sagi no Debian · presença opcional

## Decisões antes da conexão

O M8_4G é a instância principal. Somente o tablet mantém o provedor, os comandos de voz e as métricas dele. A companhia no Debian é uma janela independente, sem cópia de memória ou chave de API. A primeira versão compartilha estados visuais, não conversas. O campo local aceita comandos simples; perguntas livres ao modelo continuam no tablet.

| Alternativa | Janela e interação | Custo e distribuição |
| --- | --- | --- |
| GTK 3 + WebKitGTK 4.1 (escolhida) | Superfície RGBA, região de entrada e arrasto pelo compositor. Reusa o HTML, o SVG e o movimento reduzido. | Bibliotecas do Debian já instaladas neste Acer; WebKit usa subprocessos. Não empacota navegador. |
| GTK + Cairo | Mesmas limitações de janelas; desenho nativo mais enxuto. | Exigiria manter outra versão das expressões e arte. |
| Electron / Avalonia | Janelas sem moldura, também sujeitas ao compositor. | Chromium próprio ou runtime .NET e novo empacotamento para este projeto. |
| Página no navegador | Alternativa sem sobreposição ou transparência do desktop. | Basta abrir o HTML; sem integração nativa. |

Neste Debian 13, GNOME usa Wayland. [xdg-shell](https://wayland.app/protocols/xdg-shell) permite solicitar [arrasto interativo](https://docs.gtk.org/gtk3/method.Window.begin_move_drag.html), não impor a posição global, seguir outra janela ou garantir sobreposição. [Layer shell](https://github.com/wmww/gtk-layer-shell) não é suportado pelo GNOME Wayland. No X11 com compositor, GTK pode pedir [posição](https://docs.gtk.org/gtk3/method.Window.move.html) e [manter acima](https://docs.gtk.org/gtk3/method.Window.set_keep_above.html); o gerenciador decide. O recorte de entrada exclui cantos transparentes, não cada pixel animado. Sem composição pode aparecer fundo opaco. Nenhum gancho global de entrada.

O [Capri Desktop](https://github.com/lachydotmcg/capri-desktop#mac-and-linux-preview) descreve apoio sobre janelas no X11, posição inferior no Wayland e controles discretos. [LINUX.md](https://github.com/lachydotmcg/capri-desktop/blob/main/LINUX.md) também documenta integrações específicas do Hyprland, não generalizáveis ao GNOME. Retivemos a ideia de alternar presença, arrasto e conversa curta, não sua implementação. [PolyForm Noncommercial 1.0.0](https://github.com/lachydotmcg/capri-desktop/blob/main/LICENSE.md) e [avisos de terceiros](https://github.com/lachydotmcg/capri-desktop/blob/main/THIRD-PARTY-NOTICES.md) pertencem ao projeto de referência. Nenhuma arte, fonte, biblioteca empacotada, personagem ou trecho de código foi importado. A direção gráfica do painel usa as cores da Sagi e recortes próprios, sem material de Edgerunners.

## Protocolo e limites

- O tablet não abre porta na rede. Por opção explícita, conecta ao IPv4 privado escolhido, na porta TCP 8787. O notebook precisa autorizar escuta em uma interface privada específica. Sem acesso ao serviço administrativo local. Não configurar encaminhamento no roteador. A descoberta UDP é optativa: o notebook só anuncia após autorização e o tablet só procura sob gesto. O IPv4 manual evita depender de descoberta; nenhum anúncio autentica o candidato. O código curto substitui o QR.
- Primeira conexão: [TLS do Python/OpenSSL](https://docs.python.org/3/library/ssl.html), TLS 1.2 com ECDHE e AES-GCM. Conferir em ambas as telas o mesmo código derivado do vínculo da sessão `tls-unique` (RFC 5929), nunca enviado na rede. TLS 1.3 não define esse vínculo. Sem autoridade pública para o certificado local: a comparação humana completa e a confirmação em ambos os lados são indispensáveis. Recusar divergências. Prazo de 90 s. Um par por vez.
- Após confirmação, o tablet guarda a impressão SHA-256 do certificado e uma credencial aleatória de pareamento, não a chave de API. Na volta, confere a impressão antes de enviar a credencial dentro do TLS. Enquanto ativados, os aplicativos retomam a conexão após queda. Uma identidade diferente exige intervenção. Desconectar pausa; esquecer invalida a credencial local e encerra a sessão. Esquecer também no outro lado para limpar o registro dele. Nunca sincronizar bancos nem repetir tarefas interrompidas.
- Dados permitidos: presença, nome de exibição, estado visual enumerado e pedido fixo de demonstração. Sem comandos de sistema, execução de código, arquivos pessoais, áudio, tela, mouse ou teclado. A leitura de exemplo sintético no tablet é separada do vínculo e exige consentimento único no painel. O pedido para o rascunho da própria janela mostra o texto e expira; aprovação vale uma única vez. O notebook pode parar ou recusar localmente.

## Antes de transferir ao tablet

Preservar `~/sagi-98bfc22`, `~/.termux/boot/90-sagi`, os bancos e as prévias `8767`, `8769`, `8770`. Usar outra pasta privada exclusiva, `HOME` isolado, porta local 8771 e fontes verificadas. Não transportar credenciais nem reaproveitar a sessão NVIDIA. Para voltar, encerrar apenas o processo da nova pasta, fechar sua aba e voltar à página anterior se ainda estiver ativa. Não reinstalar Android nem alterar o boot.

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
6. **Desconectar** interrompe novas tentativas naquele lado. **Reconectar** reutiliza a identidade. Depois de fechar o aplicativo ou reiniciar o servidor, habilite o recebimento e reconecte pelo painel; não há ativação silenciosa. Se o endereço mudar, informe o novo IPv4. Para desfazer, use **Esquecer** nas duas telas. Interrupção na gravação inicial pode deixar apenas um registro: esqueça-o antes de repetir o procedimento.

O serviço do notebook aceita um único canal TLS. Sem conexão, a Sagi local continua animada; perder o Wi-Fi não desliga o servidor do tablet. Quando a opção está ativa e já há vínculo, o cliente tenta novamente após 3 s. A detecção depende dos prazos da rede e do agendamento do Android; não há garantia em suspensão. A identidade diferente ou revogada interrompe tentativas automáticas. Não há sincronização de conversas nem fila de tarefas para executar depois. Uma rede local sem internet serve para presença, não para modelos hospedados. Com o notebook desligado, os comandos locais do tablet continuam disponíveis.

## Verificação em 27/12/2026

- No GNOME Wayland, janela GTK com WebKit efêmero, sem permissão de mídia, respondeu ao botão de conversa, comando, ocultação, restauração e saída. O estado `ABOVE` retornou falso. O teste também passou com `GDK_BACKEND=x11` **sob XWayland**, não em uma sessão X11 nativa. O ensaio verifica a região geométrica, mas não assegura o destino de cada clique em outro aplicativo nem a persistência do arrasto entre monitores. Não há leitura de outras janelas. O GNOME decide a posição; se quiser, procure **Sempre acima** no menu de janela do compositor (`Alt+Espaço`, conforme o ambiente).
- Medição curta em repouso visível no Wayland, três processos (Python e WebKit): cerca de 227 MiB de memória proporcional somada (PSS de `/proc/*/smaps_rollup`) e 0,56 s acumulados de CPU em 6,02 s. Inclui renderização da própria superfície para inspeção. Não é estimativa de consumo de energia, de toda a sessão gráfica ou de desempenho sustentado. O WebKit fica somente no notebook, não no Android.
- [Painel e medições físicas](hardware.md#prévia-do-homelab-com-notebook). O ensaio de TLS, permissões e reconexão usou duas instâncias locais com endereços de teste, sem expor porta à rede. Não substitui a confirmação humana entre os aparelhos. `testes/janela.py` é opcional, abre e fecha janelas próprias e não controla o teclado do sistema. Os testes de TLS exigem o executável OpenSSL.

[Retrato](imagens/homelab.png) · [Paisagem](imagens/paisagem.png) · [Janela nativa](imagens/desktop.png)
