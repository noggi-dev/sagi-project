# Arquitetura

## Componentes

- `index.html` contém a experiência visual, animação, gestos, teclado, voz opcional e interface de conversa. Pode ser aberto offline; a interação com modelos requer servidor.
- `sagi.py` é a ponte HTTP em Python. Recebe pergunta e encaminha apenas ao provedor selecionado ao iniciar o processo: OpenRouter, Ollama ou Codex CLI.
- `testes/fluxo.cjs` verifica fluxos de interface simulados. `testes/test_server.py` exercita servidor e integrações simuladas. Testes não comprovam funcionamento em hardware ou contas reais.
- O SVG do avatar está embutido em `index.html`; `arte/` guarda referências visuais, não é carregada como asset da interface. `docs/` registra projeto e planejamento.

## Fluxo e limites

O navegador envia pergunta ao servidor local. O processo encaminha para um provedor configurado e retorna resposta para legenda. Não há histórico persistente, troca automática de provedor, voz sintetizada, acesso a arquivos do aparelho ou controle remoto. Reconhecimento de voz do navegador pode enviar áudio a serviço externo.

A interface pode funcionar sem rede para explorar gestos e animação. A conversa depende do provedor, rede e credenciais quando aplicável. Cada provedor deve ser iniciado explicitamente; falha não autoriza migração automática nem cobrança.

## Decisões e operação

Python usa biblioteca padrão para reduzir dependências, custo e consumo. A interface concentra animação no navegador; servidor só deve rodar no aparelho escolhido e permanecer restrito a loopback conforme implementação. O tablet modesto exige evitar serviços pesados e execução contínua desnecessária.

Não usar root, não expor serviços administrativos ou ADB à internet e não conceder controle permanente de outros aparelhos. Credenciais e dados pessoais ficam fora do repositório. Alterações de implantação devem documentar autorização, limites e reversão.

Para reverter uma execução local, encerre o processo com Ctrl+C e feche a página. Remova apenas arquivos locais criados pela tarefa, após confirmar que não contêm dados necessários. Não use remoção destrutiva indiscriminada.

## Estado de validação

Testes automatizados simulados verificam lógica de interface e ponte. Ainda não há confirmação nesta fase de tablet configurado, medições de consumo, navegador móvel/desktop específico, voz real, contas reais ou implantação persistente. Registre cada resultado como simulado ou físico.
