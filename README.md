# Sagi ↗ Projeto Sagitário

Uma personagem digital que vive na tela de um tablet. A versão 0.3 tem um rosto geométrico animado, um painel que aparece por gesto ou voz e três opções para responder a perguntas. O notebook pode ficar desligado no modo OpenRouter executado no tablet.

![Sagi com olhos assimétricos, rosto de polígonos e flecha de Sagitário](arte/sagi.png)

## Experimentar

Abra [index.html](index.html) para ver a Sagi offline. Para fazer perguntas a um modelo, execute [sagi.py](sagi.py) no aparelho escolhido e abra a página que ele servir. A ponte requer Python 3.10 ou mais recente e usa somente a biblioteca padrão.

| Objetivo | Modo | Requisito |
| --- | --- | --- |
| Ver a Sagi sem internet | Abrir o HTML | Navegador |
| Conversar sem ligar o notebook | `python sagi.py openrouter` | Termux no tablet, internet e chave do OpenRouter |
| Manter a pergunta digitada no notebook | `python3 sagi.py ollama` | Ollama com Qwen3 baixado no Acer |
| Pedir ajuda técnica | `python3 sagi.py codex` | Codex CLI autenticado pelo ChatGPT, internet e confirmação no terminal |

**[Instalação, escolha de modelo e limites](docs/03-assistente.md)**

Cada processo usa um único provedor. Encerre com Ctrl+C antes de trocar e recarregue a página. A Sagi não troca de serviço ao falhar. Cada pergunta é independente, sem histórico persistente. As respostas aparecem em legenda. A versão não inclui voz sintetizada, monitoramento do sistema, acesso a arquivos, pareamento ou controle de dispositivos.

## Interações

| Gesto | Resultado |
| --- | --- |
| Tocar ou mover o dedo | Piscar ou acompanhar o toque |
| Dois toques | Alternar a tela cheia, se permitido |
| Deslizar para cima | Abrir o painel. Um toque na Sagi no canto volta à tela principal |
| Deslizar para a esquerda ou pressionar / | Mostrar o campo de texto. Enter envia, Esc cancela |
| Segurar por 0,6 segundo | Ativar a opção de voz. Na primeira vez, leia o aviso e segure novamente se concordar |
| Teclado | H alterna o painel, V ativa a voz, Esc cancela a escuta |

Os pedidos “abrir painel”, “volta”, “dorme” e “acorda” são tratados pela própria interface, sem chamada ao modelo. Ao usar voz, o navegador pode processar áudio em servidores externos, inclusive no modo Ollama. Prefira digitar para uma experiência local. [Compatibilidade da Web Speech API](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition).

## Testes e colaboração

Execute na pasta do projeto.

```bash
node testes/fluxo.cjs
python3 -B -m unittest discover -s testes -v
```

O primeiro teste simula eventos, voz e a resposta da ponte. O segundo sobe um servidor temporário em loopback e simula as respostas dos três provedores. Não há uso de créditos nos testes. A validação em aparelhos físicos e com contas reais continua pendente.

Consulte a [direção de arte](docs/01-personagem.md), o [plano para o M8_4G](docs/02-homelab.md), a [etapa de dispositivos](docs/04-dispositivos.md) e o [guia de publicação](docs/publicacao.md). Licença proposta para o código e a documentação em [LICENSE](LICENSE). O conceito visual foi gerado com IA e redesenhado em SVG. Não distribuímos pesos de modelos.
