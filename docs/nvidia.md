# NVIDIA · avaliação conversacional interna

NVIDIA é provedor opcional e explícito para avaliar conversa. O modo `offline` continua padrão para boot e funcionamento sem rede; NVIDIA pode ser escolhida no painel com chave fornecida pelo próprio painel ou pelo ambiente privado do servidor. Não há troca automática. A alternativa Ollama local é optativa e só reenvia a pergunta após confirmação nova, sem memória. Nenhuma chamada real foi feita para validar latência ou qualidade em português brasileiro; o cartão oficial não declara PT-BR entre idiomas suportados.

## Comparação do endpoint

| Opção | Uso documentado | Observação para esta avaliação |
| --- | --- | --- |
| Nemotron 3.5 Lightning · `nvidia/nemotron-3.5-lightning-30b-a3b` | Cartão declara 30B total, 3B ativos, contexto até 1M e foco em fluxos agentivos; schema documenta tools. | Idiomas suportados listados não incluem português; português aparece na descrição do corpus, não como promessa de suporte. Escolha provisória para chamadas curtas, sem benchmark local. |
| Nemotron 3.5 Bolt E4B · `nvidia/nemotron-3.5-bolt-e4b` | Modelo compacto de texto com exemplo oficial para `/v1/chat/completions`. | Alternativa para teste manual. A presença no catálogo não confirma acesso na conta, latência ou qualidade em português. |
| Ollama local · `qwen3:1.7b` | Alternativa local já documentada; requer Ollama/modelo baixado. | Após download, pergunta não precisa sair para provedor remoto. |

Na consulta à [lista pública de modelos](https://integrate.api.nvidia.com/v1/models), [Lightning](https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b) e [Bolt E4B](https://build.nvidia.com/nvidia/nemotron-3.5-bolt-e4b) constavam como disponíveis, com **Free Endpoint Available** nas páginas oficiais. A NVIDIA marcava **Free Endpoint Deprecated** para [Nano 30B](https://build.nvidia.com/nvidia/nemotron-3-nano-30b-a3b) e [Nano 9B v2](https://build.nvidia.com/nvidia/nvidia-nemotron-nano-9b-v2). Ambos saíram das sugestões. A licença dos pesos não é a licença do serviço hospedado.

## Trial e limites

Na consulta pública de **28/12/2026**, Lightning e Bolt E4B mantinham **Free Endpoint Available**. Os números **40 requests por minuto** e **10.000 por dia**, registrados anteriormente nesta documentação, **não foram reconfirmados**; não representam cota garantida. A FAQ tentada em `docs.api.nvidia.com/nim/docs/api-trial-faq` retornou 404. Limites podem variar por modelo/conta, mudar ou sofrer throttling; nenhuma conta ou cota pessoal foi validada.

Os [termos NVIDIA API Trial](https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf) restringem trial a teste e **avaliação interna, não produção**, com créditos, limites e eventual contratação separada. §3.3 permite coleta de entradas/saídas para melhorar produtos, inclusive modelos, logs de segurança e compartilhamento com prestadores para essa finalidade. Não há garantia de retenção zero; use somente conteúdo sintético, sem dados pessoais, sensíveis ou segredos. Confirmar créditos, acesso, termos e qualquer custo na conta antes de ativar. Não habilitar cobrança nem tratar avaliação como gratuidade permanente. A consulta foi documental, sem inferência; não exigiu troca de endpoint ou modelo demonstrada. [Condições de dados dos demais provedores](privacy.md#condições-públicas-dos-provedores--28122026).

## Escolha visual e teste

1. Abra a Sagi pelo servidor local, deslize para cima ou pressione `H`. Em **Modelo → Modelo de conversa**, cole a chave no campo mascarado **Chave de API da NVIDIA** e toque em **Usar nesta sessão**. Se o servidor já tiver chave, pule este passo.
2. Em **Modelo → Modelo de conversa**, escolha **NVIDIA** e o modelo. A lista contém sugestões locais; **Outro ID NVIDIA** permite informar um ID compatível sem fixar a arquitetura à lista.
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

- Envia a pergunta atual junto à persona e, somente após **Usar uma vez**, uma nota revisada. Não envia histórico completo, áudio ou arquivos pessoais; o teste de modelo não inclui memória. Uma sugestão de ferramenta envia o pedido confirmado, mas não concede execução.
- Contexto local limitado a 700 caracteres; resposta limitada a 320 tokens e chamada HTTP a 30 s. Interface cancela espera após 35 s.
- Sem streaming. Timeout, erro de rede, 429 ou 5xx mostra erro sem troca de provedor. **Testar modelo ativo** pede confirmação e pode consumir cota; tempo e erro exibidos são da última tentativa, não monitor contínuo.
- Em **HTTP 410**, confira o ID mostrado no erro: o recurso solicitado deixou de estar disponível nesse serviço. Lightning e Nano 30B são modelos distintos. Consulte o catálogo antes de escolher outro modelo. Nas versões com lista antiga, use **Outro ID NVIDIA** e cole `nvidia/nemotron-3.5-bolt-e4b` se disponível sem cobrança na sua conta. A Sagi não troca o modelo nem repete a pergunta.
- Em 401/403, confira chave, acesso e termos. Para corrigir uma chave, aplique **Offline**, substitua a chave no painel e confirme de novo as condições do modelo. A recuperação não reenvia automaticamente a pergunta anterior.
- Cancelar na interface aborta a solicitação do navegador, mas não garante que upstream pare processamento ou cobrança.

Esta seleção visual foi testada com respostas simuladas, sem chamada NVIDIA real, medição de latência real ou avaliação de qualidade PT-BR. Ver [privacidade](privacy.md), [arquitetura](architecture.md) e [instalação](installation.md).