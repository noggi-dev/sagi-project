# NVIDIA · avaliação conversacional interna

NVIDIA é provedor opcional e explícito para avaliar conversa. O modo `offline` continua padrão para boot e funcionamento sem rede; escolher NVIDIA exige iniciar manualmente `nvidia`. Não há fallback nem troca automática. Nenhuma chamada real foi feita para validar latência ou qualidade em português brasileiro; o cartão oficial não declara PT-BR entre idiomas suportados.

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

## Configuração manual

Pré-requisitos: conta e termos trial confirmados, Python 3.10+, rede e uma chave criada na NVIDIA. Execute na raiz do projeto no shell privado do Termux ou computador autorizado. O prompt oculta a chave; não use chat, argumento de comando, arquivo `.env` ou arquivo versionado. O projeto não tem loader `.env`. A chave fica na variável de ambiente do shell privado e é herdada pelo processo Python que executa o backend; após encerrar o backend, ela continua no shell até `unset`. Nunca a coloque em JavaScript, navegador, chat, Git ou logs. Em Termux, mantenha a sessão local privada; não capture nem compartilhe terminal com a variável exportada.

```bash
read -r -s -p 'NVIDIA API key: ' NVIDIA_API_KEY; printf '\n'; export NVIDIA_API_KEY
export NVIDIA_TRIAL_CONFIRMED=1
python3 -I -B sagi.py nvidia --estado-local
```

Defina `NVIDIA_TRIAL_CONFIRMED=1` somente depois de confirmar acesso e termos da conta; a variável não valida conta nem custo. Para usar outro ID permitido, passe `--modelo nvidia/ID` explicitamente; padrão atual é `nvidia/nemotron-3.5-lightning-30b-a3b`. `--estado-local` habilita apenas métricas locais; não altera provedor, não grava conversa e não muda o boot offline. Abra `http://127.0.0.1:8765/`; Ctrl+C encerra. Para remover segredo do shell, rode `unset NVIDIA_API_KEY NVIDIA_TRIAL_CONFIRMED`.

## Limites e recuperação

- Envia somente a pergunta atual junto à persona; sem histórico, memória de conversa, áudio, arquivos ou tools. Cada chamada não recebe turnos anteriores.
- Contexto local limitado a 700 caracteres; resposta limitada a 320 tokens e chamada HTTP a 30 s. Interface cancela espera após 35 s.
- Sem streaming. Timeout, erro de rede, 429 ou 5xx mostra erro sem troca de provedor.
- Em 401/403, confira chave, acesso e termos; encerre e reinicie o processo local, recarregue a página e só então decida se fará uma pergunta nova. A recuperação não reenvia automaticamente a pergunta anterior.
- Cancelar na interface aborta a solicitação do navegador, mas não garante que upstream pare processamento ou cobrança.

Nenhuma API real, latência, qualidade PT-BR ou desempenho físico foi validado nesta revisão. Ver [privacidade](privacy.md), [arquitetura](architecture.md) e [instalação](installation.md).