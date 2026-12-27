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

A [primeira implementação Linux](linux.md) oferece presença, comparação de código e um rascunho descartável de texto fixo dentro da janela. Não há controle do computador. O teste de mouse da tabela acima continua futuro. O pareamento nunca equivale a autorização por ação.

Cada nova capacidade deverá apresentar dispositivo solicitante e destino, operação exata, objeto, duração curta e botão de recusa local. Cada aprovação terá validade única, indicador durante a execução e cancelamento local; mudança de foco, sessão bloqueada, identidade diferente, perda de conexão ou parada invalidam a autorização antes de prosseguir. Nenhuma instrução do provedor é um pedido autorizado.

1. **Pasta**: escolha local com [FileChooser](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.FileChooser.html), somente leitura e nomes relativos conferidos sem seguir links para fora. Limite de tamanho e prévia do que sairia do notebook.
2. **Documento ou aplicativo**: ação enumerada do sistema para o documento específico, como [OpenURI](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.OpenURI.html), sem comandos de shell enviados pela rede.
3. **Tela**: [Screenshot](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.Screenshot.html) para uma imagem, ou ScreenCast/PipeWire para uma fonte escolhida, nunca o desktop inteiro por padrão. Exigir confirmação do sistema quando apresentada. Não persistir a imagem sem autorização específica.
4. **Entrada**: no GNOME Wayland, o [portal RemoteDesktop](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.RemoteDesktop.html) pode exigir seleção e consentimento próprios ou negar o recurso. A autorização da Sagi não substitui a do compositor. No X11, a falta de isolamento equivalente exige manter o recurso desligado até existir limitação de escopo e parada independente comprovadas. Sem captura global de teclas, automação de prompt ou habilitação de controle nesta versão.
