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
