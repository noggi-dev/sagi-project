# 01 · Presença na tela

A primeira coisa que se vê é o rosto da Sagi. A interface deve funcionar em silêncio. Os textos aparecem por alguns segundos quando há uma interação. O painel técnico fica fora do caminho até ser solicitado.

## Desenho e movimento

A flecha de Sagitário e a gola laranja vieram do primeiro estudo. A versão 0.3 usa duas placas turquesa, olhos circulares assimétricos, uma crista em zigue-zague e uma estrela solta sob o queixo. Em pensamento, as asas se afastam; durante a escuta, a atenção aparece pela inclinação da cabeça, olhos e sobrancelha. O desenho em SVG está dentro do HTML para evitar arquivos de imagem externos.

| Estado | Comportamento |
| --- | --- |
| `idle` (repouso) | Respira, olha ao redor e inclina a cabeça; boca fica estática e pisca em intervalos variados |
| Toque / `happy` | Olha para a posição do dedo e pode piscar um olho; alegria é temporária |
| `listening` | Inclina a cabeça, abre mais os olhos e mantém indicador de microfone visível enquanto escuta; tem prioridade sobre os demais estados |
| `thinking` / `responding` | Pensamento e resposta têm animação própria; resposta move a boca e exibe legenda curta |
| `sleep` | Fecha os olhos e mantém pose estática. Um toque a acorda |
| `curious` / `surprised` / painel | Curiosidade e surpresa são temporárias; painel reduz o tamanho, olha para o painel e permanece no canto inferior direito |
| `disconnected` | Pose estática sinaliza falta de rede ou falha do provedor; não troca de provedor |
| `hidden` | Documento oculto interrompe animação e escuta; ao voltar, retoma sem tentar recuperar tempo |

O olhar responde às coordenadas de toque e ponteiro. A câmera não é usada. A boca usa movimento ilustrativo, sem sincronização com áudio. A preferência `prefers-reduced-motion: reduce` mantém pose decorativa estática e remove transições; página oculta pausa o ciclo. Repouso automático usa `data-sleep-seconds` entre 30 e 3600 segundos, padrão 120; valores fora do intervalo usam o padrão. O teste de navegador verificou relógio isolado para repouso e despertar e reação a movimento reduzido; visibilidade oculta foi emulada, não tela apagada real.

## Próximas avaliações

- [ ] Observar por dez minutos se a repetição do movimento incomoda.
- [ ] Testar retrato e paisagem, visibilidade da flecha e tamanho da personagem no canto.
- [ ] Conferir se a legenda de escuta some ao cancelar e ao sair da página.
- [ ] Validar a leitura do painel até a última linha sem obstrução pelo avatar.
- [ ] Avaliar uma postura de espera mais discreta e a direção de voz antes de gravar ou sintetizar falas.

## Referência e autoria

Capri Desktop serviu apenas como referência de comportamento semântico de estados. O repositório Capri declara [PolyForm Noncommercial 1.0.0](https://github.com/lachydotmcg/capri-desktop/blob/main/LICENSE.md), mas essa licença não se aplica ao código novo da Sagi, licenciado separadamente sob MIT. Nenhuma arte, sprite, código ou animação Capri foi copiada ou adaptada; arte de Capri e materiais de terceiros permanecem de seus respectivos titulares.
