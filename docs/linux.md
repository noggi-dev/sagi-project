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

- O tablet não abre porta na rede. Por opção explícita, procura apenas o IPv4 privado indicado, na porta TCP 8787. O notebook precisa autorizar escuta em uma interface privada específica. Sem acesso ao serviço administrativo local. Não configurar encaminhamento no roteador. A alternativa a mDNS/DNS-SD (RFC 6762/6763) é mostrar o endereço no aplicativo: evita anunciar o aparelho, depender de multicast no Android ou instalar um serviço de descoberta. O código curto substitui o QR.
- Primeira conexão: [TLS do Python/OpenSSL](https://docs.python.org/3/library/ssl.html), TLS 1.2 com ECDHE e AES-GCM. Conferir em ambas as telas o mesmo código derivado do vínculo da sessão `tls-unique` (RFC 5929), nunca enviado na rede. TLS 1.3 não define esse vínculo. Sem autoridade pública para o certificado local: a comparação humana completa e a confirmação em ambos os lados são indispensáveis. Recusar divergências. Prazo de 90 s. Um par por vez.
- Após confirmação, o tablet guarda a impressão SHA-256 do certificado e uma credencial aleatória de pareamento, não a chave de API. Na volta, confere a impressão antes de enviar a credencial dentro do TLS. Enquanto ativados, os aplicativos retomam a conexão após queda. Uma identidade diferente exige intervenção. Desconectar pausa; esquecer invalida a credencial local e encerra a sessão. Esquecer também no outro lado para limpar o registro dele. Nunca sincronizar bancos nem repetir tarefas interrompidas.
- Dados permitidos: presença, nome de exibição, estado visual enumerado e pedido fixo de demonstração. Sem comandos de sistema, execução de código, arquivos, áudio, tela, mouse ou teclado. O pedido para o rascunho da própria janela mostra o texto e expira; aprovação vale uma única vez. O notebook pode parar ou recusar localmente.

## Antes de transferir ao tablet

Preservar `~/sagi-98bfc22`, `~/.termux/boot/90-sagi`, os bancos e as prévias `8767`, `8769`, `8770`. Usar outra pasta privada exclusiva, `HOME` isolado, porta local 8771 e fontes verificadas. Não transportar credenciais nem reaproveitar a sessão NVIDIA. Para voltar, encerrar apenas o processo da nova pasta, fechar sua aba e voltar à página anterior se ainda estiver ativa. Não reinstalar Android nem alterar o boot.
