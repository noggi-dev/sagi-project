# 04 · Acompanhar a pessoa no notebook

Começar na rede privada. O tablet solicita uma ação e o aplicativo do notebook decide se ela pode acontecer. O modelo não recebe controle direto de teclado ou mouse.

## Primeiro pareamento

1. Abrir o aplicativo nos dois dispositivos. Usar um mecanismo estabelecido de conexão autenticada e criptografada. Conferir o dispositivo nas duas telas, confirmar o pareamento e oferecer remoção local.
2. Mostrar a Sagi em uma janela compacta que o usuário pode mover ou ocultar. A presença da personagem não autoriza captura de tela, leitura de arquivos nem controle de entrada.
3. No notebook, abrir um rascunho de teste. Mostrar a janela de destino, o texto exato e o botão **Permitir uma vez**. Recusar ou deixar o pedido expirar deve encerrar a tentativa.
4. Durante a ação, manter o indicador de controle e um botão de parada visíveis. Prever um atalho local independente do modelo. Interromper se o foco mudar, a tela bloquear, a conexão cair ou a pessoa revogar o controle.
5. Invalidar a permissão ao finalizar. Não repetir tarefas pendentes após reconexão. Guardar apenas horário, dispositivo, tipo de ação e resultado em um registro local opcional, sem teclas, áudio ou capturas.

## Critérios de aceite

| Teste | Resultado esperado |
| --- | --- |
| Recusar a digitação | Nenhum caractere aparece |
| Permitir uma vez | O texto aprovado entra no rascunho uma única vez |
| Trocar de janela durante a ação | A operação para e nenhuma entrada segue para a nova janela |
| Perder a conexão e voltar | A sessão de controle anterior termina |
| Revogar o notebook | Um novo pedido exige pareamento |
| Mover o mouse em teste | O cursor alcança um alvo na janela de teste sem clicar fora dela |

Preferir ações específicas do aplicativo quando disponíveis. Confirmar o sistema e a sessão gráfica do notebook antes de escolher a integração. Em Linux com Wayland, avaliar o [portal RemoteDesktop](https://github.com/flatpak/xdg-desktop-portal/blob/main/data/org.freedesktop.portal.RemoteDesktop.xml) e o suporte do ambiente gráfico aos pedidos de teclado e ponteiro. Não presumir que uma autorização permite todas as operações.

## Entregue e limites de evolução

A [primeira implementação Linux](linux.md) ofereceu presença, comparação de código e rascunho descartável de texto fixo dentro da janela. A etapa de aberturas enumeradas acrescenta navegador/busca DuckDuckGo e abertura de editor, calculadora e Gnote, sem escolher documento ou ler notas; aplicativo ausente falha, sem instalação ou substituição. O ambiente observado é Debian 13 GNOME Wayland, com Xwayland presente. O teste de mouse da tabela acima continua futuro; não há controle geral do computador. O pareamento nunca equivale a autorização por ação. A [busca local por nomes](installation.md#encontrar-arquivo-pelo-nome), incluindo subpastas, já usa seleção no navegador deste aparelho, não acesso a arquivos do notebook; a [consulta de ontem](installation.md#consultar-ontem) usa somente registros locais existentes.

O [contrato operacional](assistente.md#e--ferramentas-e-permissões) concentra destinos, consentimento e restrições; [Linux](linux.md#protocolo-e-limites) detalha TLS e limite de 256 pedidos estendidos por conexão. Ação nasce do usuário, nunca do modelo, exige ticket local correlacionado ao dispositivo, escopo, canal e provedor, além da aprovação do identificador do pedido exato no notebook. O [GNOME ativo e desbloqueado](linux.md#sessão-gnome-e-aprovação) é obrigatório; consulta indisponível recusa, sem contorno. A [mudança de endereço](linux.md#uso-diário) só é persistida após autenticar o mesmo par. Encaminhamento não prova carregamento nem conclusão. Falha ou resultado indeterminado após queda nunca provoca replay; um novo pedido exige confirmações novas.

Cada nova capacidade deverá apresentar dispositivo solicitante e destino, operação exata, objeto, duração curta e botão de recusa local. Cada aprovação terá validade única, indicador durante a execução e cancelamento local; mudança de foco, sessão bloqueada, identidade diferente, perda de conexão ou parada devem invalidar a autorização antes de prosseguir. Os [ensaios locais](linux.md#escopo-dos-ensaios-da-prévia-local) distinguem GTK/GIO reais com programas de teste, sinal simulado de desbloqueio e TLS em loopback; não validam tablet físico ou aplicativos reais do usuário. Depois de encaminhar uma abertura ao sistema, cancelar o vínculo não fecha o aplicativo nem desfaz a navegação. Nenhuma instrução do provedor é um pedido autorizado.

1. **Pasta no notebook (futuro)**: distinta da busca local já disponível no navegador, exigirá escolha com [FileChooser](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.FileChooser.html), somente leitura e nomes relativos conferidos sem seguir links para fora. Limite de tamanho e prévia do que sairia do notebook.
2. **Documento específico**: além da abertura de aplicativos já enumerada, uma futura seleção de documento exigirá ação do sistema para o objeto aprovado, como [OpenURI](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.OpenURI.html), sem comandos de shell enviados pela rede.
3. **Tela**: [Screenshot](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.Screenshot.html) para uma imagem, ou ScreenCast/PipeWire para uma fonte escolhida, nunca o desktop inteiro por padrão. Exigir confirmação do sistema quando apresentada. Não persistir a imagem sem autorização específica.
4. **Entrada**: no GNOME Wayland, o [portal RemoteDesktop](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.RemoteDesktop.html) pode exigir seleção e consentimento próprios ou negar o recurso. A autorização da Sagi não substitui a do compositor. No X11, a falta de isolamento equivalente exige manter o recurso desligado até existir limitação de escopo e parada independente comprovadas. Sem captura global de teclas, automação de prompt ou habilitação de controle nesta versão.
