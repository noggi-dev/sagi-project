# 01 · Presença na tela

A primeira coisa que se vê é o rosto da Sagi. A interface deve funcionar em silêncio. Os textos aparecem por alguns segundos quando há uma interação. O painel técnico fica fora do caminho até ser solicitado.

## Desenho e movimento

A flecha de Sagitário e a gola laranja vieram do primeiro estudo. A versão 0.3 usa duas placas turquesa, olhos circulares assimétricos, uma crista em zigue-zague e uma estrela solta sob o queixo. As peças se afastam quando a Sagi escuta e voltam a se aproximar em repouso. O desenho em SVG está dentro do HTML para evitar arquivos de imagem externos.

| Situação | Comportamento |
| --- | --- |
| Repouso | Respira, olha ao redor, inclina a cabeça e pisca em intervalos variados |
| Toque | Olha para a posição do dedo e pode piscar um olho |
| Escuta | Inclina a cabeça, abre mais os olhos e mostra uma indicação temporária de microfone |
| Resposta | Move a boca e exibe uma legenda curta |
| Sono | Fecha os olhos e mantém a respiração. Um toque a acorda |
| Painel | Reduz o tamanho, olha para o painel e permanece no canto inferior direito |

O olhar responde às coordenadas de toque e ponteiro. A câmera não é usada. A boca usa movimento ilustrativo, sem sincronização com áudio. A preferência do sistema por movimento reduzido diminui a frequência dos movimentos e remove a transição do painel.

## Próximas avaliações

- [ ] Observar por dez minutos se a repetição do movimento incomoda.
- [ ] Testar retrato e paisagem, visibilidade da flecha e tamanho da personagem no canto.
- [ ] Conferir se a legenda de escuta some ao cancelar e ao sair da página.
- [ ] Validar a leitura do painel até a última linha sem obstrução pelo avatar.
- [ ] Avaliar uma postura de espera mais discreta e a direção de voz antes de gravar ou sintetizar falas.
