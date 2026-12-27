# NVIDIA · avaliação conversacional interna

NVIDIA é provedor opcional e explícito para avaliar conversa. O modo `offline` continua padrão para boot e funcionamento sem rede; NVIDIA pode ser escolhida no painel com chave fornecida pelo próprio painel ou pelo ambiente privado do servidor. Não há fallback nem troca automática. Nenhuma chamada real foi feita para validar latência ou qualidade em português brasileiro; o cartão oficial não declara PT-BR entre idiomas suportados.

## Comparação do endpoint

| Opção | Uso documentado | Observação para esta avaliação |
| --- | --- | --- |
| Nemotron 3.5 Lightning · `nvidia/nemotron-3.5-lightning-30b-a3b` | Cartão declara 30B total, 3B ativos, contexto até 1M e foco em fluxos agentivos; schema documenta tools. | Idiomas suportados listados não incluem português; português aparece na descrição do corpus, não como promessa de suporte. Escolha provisória para chamadas curtas, sem benchmark local. |
| Nemotron 3 Nano 30B-A3B · `nvidia/nemotron-3-nano-30b-a3b` | Cartão declara 30B total, 3,5B ativos e contexto até 1M; benchmarks publicados incluem tarefas com tools. | Idiomas suportados listados não incluem português. Nenhuma evidência prova superioridade em PT-BR ou latência. |
| Nemotron Nano 9B v2 · `nvidia/nvidia-nemotron-nano-9b-v2` | Cartão declara 9B e contexto 128K; docs mostram tool-calling no caminho vLLM. | Uma lista de propriedades menciona português, mas a lista de idiomas suportados não; isso não prova PT-BR. |
| Ollama local · `qwen3:1.7b` | Alternativa local já documentada; requer Ollama/modelo baixado. | Após download, pergunta não precisa sair para provedor remoto. |

Fontes NVIDIA publicam opções e recursos diferentes por cartão/modelo. A licença dos pesos não é licença do endpoint hospedado. Não se infere desempenho, compatibilidade de ferramentas, latência nem suporte de idioma a partir do tamanho ou do catálogo. Fontes: [catálogo LLM](https://docs.api.nvidia.com/nim/reference/llm-apis), [Lightning](https://docs.api.nvidia.com/nim/reference/nvidia-nemotron-3-5-lightning-30b-a3b), [schema Lightning](https://docs.api.nvidia.com/nim/reference/nvidia-nemotron-3-5-lightning-30b-a3b-infer), [Nemotron 3 Nano 30B-A3B](https://docs.api.nvidia.com/nim/reference/nvidia-nemotron-3-nano-30b-a3b), [Nano 9B v2](https://docs.api.nvidia.com/nim/reference/nvidia-nvidia-nemotron-nano-9b-v2), [Build.NVIDIA Lightning](https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b).

## Trial e limites

Build.NVIDIA identifica o endpoint como **Free Endpoint** e publica até **40 requests por minuto** e **10.000 por dia**. Quotas podem variar por modelo/conta, mudar ou sofrer throttling. Isso descreve disponibilidade de avaliação, não garante gratuidade permanente nem uso de produção. Os [termos NVIDIA API Trial](https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf) restringem trial a avaliação interna; confirmar na própria conta créditos, acesso, termos vigentes e qualquer custo antes de ativar. Não habilitar cobrança nem tratar o endpoint como serviço de produção gratuito.

## Escolha visual e teste

1. Abra a Sagi pelo servidor local, deslize para cima ou pressione `H`. Em **Serviços → Modelo de conversa**, cole a chave no campo mascarado **Chave de API da NVIDIA** e toque em **Usar nesta sessão**. Se o servidor já tiver chave, pule este passo.
2. Em **Serviços → Modelo de conversa**, escolha **NVIDIA** e o modelo. A lista contém sugestões locais; **Outro ID NVIDIA** permite informar um ID compatível sem fixar a arquitetura à lista.
3. Confira no catálogo da sua conta o acesso, os termos e a gratuidade desse modelo. Marque a confirmação específica e toque **Aplicar escolha**. Mudar o modelo desmarca a confirmação.
4. Confira o provedor ativo indicado pelo servidor e toque **Conversar com a Sagi**. Digite uma pergunta livre e envie. Selecionar ou aplicar modelo não executa inferência nem confirma disponibilidade remota; só uma resposta real bem-sucedida valida o caminho conversacional.
5. Para voltar, escolha **Offline** e aplique. Falhas não trocam de provedor automaticamente.

O servidor verifica apenas o formato da chave, sem consultar a NVIDIA. O campo é limpo após o envio. Para **Substituir chave** ou **Remover chave**, aplique **Offline** primeiro se a NVIDIA estiver ativa. Remover a chave da sessão não a revoga na conta nem altera o ambiente que iniciou o processo. Os controles funcionam somente quando a página é servida pelo backend; `file://` continua disponível para avatar e comandos locais. A seleção fica apenas na memória do processo: recarregar a página preserva a escolha, reiniciar o servidor volta ao modo de inicialização. Banco e boot não são alterados. Outras abas com seleção antiga são impedidas de enviar perguntas ao novo provedor até consultar a configuração; não há reenvio automático.

A prévia `8767` antecede o seletor; a `8769` permite escolher o modelo, mas ainda exige a chave no ambiente. O campo de chave requer a versão atualizada de `index.html` e `sagi.py`.

## Alternativa: configurar no terminal em vez do painel

Use shell privado do Termux ou computador autorizado, na pasta da cópia atualizada. Não coloque chave em chat, argumentos, arquivos versionados, JavaScript ou logs. O projeto não tem loader `.env`.

```bash
read -r -s -p 'NVIDIA API key: ' NVIDIA_API_KEY; printf '\n'; export NVIDIA_API_KEY
python3 -I -B sagi.py offline --estado-local
```

O servidor inicia offline e captura a chave para o processo; a confirmação de gratuidade será feita visualmente para cada modelo selecionado. `--estado-local` é opcional e usa o banco normal dessa execução; omita-a para testar sem monitoramento e sem acessar o banco. Abra `http://127.0.0.1:8765/`. Depois desse preparo, a escolha cotidiana de modelo acontece na interface, sem novos comandos.

Como alternativa para iniciar diretamente pela CLI, confirme previamente os termos e a gratuidade e use `NVIDIA_TRIAL_CONFIRMED=1` com `python3 -I -B sagi.py nvidia --modelo nvidia/ID`. Essa variável não verifica conta ou preços e não substitui confirmação visual de um novo modelo. Para encerrar, Ctrl+C no processo. Depois remova variáveis do shell com `unset NVIDIA_API_KEY NVIDIA_TRIAL_CONFIRMED`; isso não revoga chave já capturada por outro processo ainda ativo.

## Limites e recuperação

- Envia somente a pergunta atual junto à persona; sem histórico, memória de conversa, áudio, arquivos ou tools. Cada chamada não recebe turnos anteriores.
- Contexto local limitado a 700 caracteres; resposta limitada a 320 tokens e chamada HTTP a 30 s. Interface cancela espera após 35 s.
- Sem streaming. Timeout, erro de rede, 429 ou 5xx mostra erro sem troca de provedor.
- Em 401/403, confira chave, acesso e termos. Para corrigir uma chave, aplique **Offline**, substitua a chave no painel e confirme de novo as condições do modelo. A recuperação não reenvia automaticamente a pergunta anterior.
- Cancelar na interface aborta a solicitação do navegador, mas não garante que upstream pare processamento ou cobrança.

Esta seleção visual foi testada com respostas simuladas, sem chamada NVIDIA real, medição de latência real ou avaliação de qualidade PT-BR. Ver [privacidade](privacy.md), [arquitetura](architecture.md) e [instalação](installation.md).