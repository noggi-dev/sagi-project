# 03 · Conversa sem servidor dedicado

O M8_4G tem 2 GB de RAM e 32 GB de armazenamento total. O Acer Aspire 5 tem 12 GB de RAM e SSD de 512 GB. O notebook continua disponível para uso pessoal. Não é necessário deixá-lo ligado, configurar início automático ou contratar uma VPS para o primeiro teste.

## A · Tablet sozinho com internet

O Python no tablet serve a interface e encaminha a pergunta ao OpenRouter. A conversa é processada na nuvem. `openrouter/free` é a sugestão inicial; o painel também aceita IDs `autor/modelo:free`. O roteador escolhe o modelo no serviço, portanto o destinatário varia; selecione ID específico para evitar essa variação. Faça perguntas não confidenciais. Uma chave do OpenRouter é necessária. Confirme acesso, cota e ausência de cobrança na própria conta; não há garantia pessoal verificada.

1. Baixe o ZIP no tablet e mantenha o nome `Sagi-v0.3.zip` na pasta Download. Instale o [Termux por uma fonte oficial](https://github.com/termux/termux-app#installation). Use um único canal de instalação para os componentes.
2. No Termux, execute os comandos abaixo. O acesso ao armazenamento é usado para copiar a pasta do projeto para o diretório privado. Também é possível importar os arquivos manualmente e evitar essa permissão.

```bash
pkg update
pkg install python unzip
termux-setup-storage
```

3. Depois de conceder a permissão, extraia em uma pasta nova. O programa não precisa de acesso permanente à pasta de downloads.

```bash
mkdir -p ~/sagi-v03
unzip -n ~/storage/downloads/Sagi-v0.3.zip -d ~/sagi-v03
cd ~/sagi-v03/sagi
python sagi.py openrouter
```

4. Crie uma [chave do OpenRouter](https://openrouter.ai/settings/keys). Cole a chave somente quando o terminal pedir. A entrada é oculta. O programa também aceita a variável de ambiente OPENROUTER_API_KEY. Não inclua o segredo no HTML, no Git ou em mensagens.
5. Abra [a Sagi local](http://127.0.0.1:8765/) no navegador do tablet. Deslize para a esquerda e digite “Sagi, por que a Lua muda de fase?”. Um pedido de painel testa a interface, mas não aciona o modelo.
6. Para encerrar, pressione Ctrl+C no Termux. Para voltar, entre na pasta e repita o comando de inicialização. Se o Android encerrar o processo durante o repouso, reabra-o e atualize a página.

A chave fica no processo da ponte. O texto sai do tablet e passa pelo OpenRouter e pelo provedor selecionado. A política de retenção pode variar. O roteador usa apenas modelos gratuitos, sujeitos a cota e disponibilidade. Se houver bloqueio, o erro volta para a tela. Não há tentativa em um modelo pago. [Limites publicados](https://openrouter.ai/collections/free-models) · [Seleção automática](https://openrouter.ai/openrouter/free).

## B · Acer temporário, texto local

Instale o [Ollama](https://ollama.com/download) no notebook e mantenha o serviço em execução na interface local padrão. Se a instalação não iniciar o serviço, execute `ollama serve` em outro terminal. Na pasta do projeto, execute uma vez o download e depois inicie a ponte.

```bash
ollama pull qwen3:1.7b
python3 sagi.py ollama
```

Abra [a interface no notebook](http://127.0.0.1:8765/). Digite perguntas curtas e compare o impacto enquanto usa seus aplicativos habituais. O perfil inicial solicita duas threads de CPU, contexto de 2.048 tokens, resposta de até 240 tokens e descarregamento do modelo após a resposta. Não é um teto rígido para RAM ou CPU do processo. O próximo carregamento pode aumentar a espera. Verifique com `ollama ps`. Para encerrar, use Ctrl+C na ponte. Se iniciou `ollama serve` manualmente, encerre-o também.

| Modelo | Download aproximado | Quando avaliar |
| --- | --- | --- |
| qwen3:0.6b | 523 MB | Se o Acer ficar lento |
| qwen3:1.7b | 1,4 GB | Primeiro teste, equilibrando tamanho e uso ocasional |
| qwen3:4b | 2,5 GB | Se houver memória livre e faltar qualidade nas respostas |

Os tamanhos são de arquivos, não de RAM em uso. Para mudar, baixe o modelo com `ollama pull qwen3:4b` e inicie `python3 sagi.py ollama --modelo qwen3:4b`. A mesma opção aceita `qwen3:0.6b`. A lista local é restrita a esses três modelos. O modo texto funciona sem internet após o download se a instalação local estiver completa.

[Modelos Qwen3](https://ollama.com/library/qwen3) · [Opções de memória do Ollama](https://docs.ollama.com/faq) · [API de conversa](https://docs.ollama.com/api/chat)

## C · Codex para perguntas técnicas

Este modo é opcional e requer um terminal interativo, uma versão compatível do Codex CLI e login ChatGPT. Não use se não souber se o plano ainda tem cota incluída ou se a conta permite gastar créditos extras. A ponte não consegue consultar o saldo. Confirme a configuração e evite a compra automática de créditos. O acesso à API da OpenAI tem cobrança independente.

```bash
codex login status
python3 sagi.py codex
```

Se necessário, faça `codex login` pelo fluxo do ChatGPT antes de iniciar. Abra a página local. A cada pergunta livre, o terminal do Acer mostra o texto escapado. Digite SIM no terminal somente se quiser enviar aquele pedido. As outras respostas recusam. A ponte usa `codex exec` com entrada padrão, diretório temporário, sessão efêmera, login ChatGPT exigido, configuração pessoal ignorada e sandbox de leitura. Não transmite chaves de API ao processo. O modo de leitura restringe escrita, mas não garante isolamento completo de leitura do sistema. Use apenas com perguntas próprias e sem segredos. Não há conexão direta do tablet com a conta do Codex.

[Autenticação](https://developers.openai.com/codex/auth) · [Execução não interativa](https://developers.openai.com/codex/noninteractive) · [Cotas do plano](https://help.openai.com/en/articles/6950777-what-is-chatgpt-plus)

## Usar a tela do tablet nos modos B e C

A ponte só escuta no próprio equipamento. Para um teste temporário sem abrir portas na rede Wi-Fi, encerre a ponte do tablet, inicie a do Acer e use um cabo de dados e o Android Platform Tools. Ative a depuração USB apenas para este teste, aceite apenas o notebook de confiança e confirme o dispositivo com `adb devices`. No Acer, execute o encaminhamento.

```bash
adb reverse tcp:8765 tcp:8765
```

Abra http://127.0.0.1:8765/ no tablet e recarregue a página. Para desfazer, execute `adb reverse --remove tcp:8765`, desconecte o cabo e desative a depuração USB. Esse procedimento não equivale ao pareamento permanente previsto para a fase 4. [Encaminhamento local no Android](https://developer.android.com/develop/ui/views/layout/webapps/access-local-server?hl=pt).

## Limites e alternativa pesquisada

A API local aceita apenas uma pergunta por vez. O navegador envia a pergunta atual e, somente por confirmação de **Usar uma vez**, uma nota revisada. Não envia capturas, histórico completo ou arquivos pessoais. Outros aplicativos no mesmo aparelho podem alcançar a interface local. Use em equipamento pessoal confiável e encerre quando terminar. Não publique a porta nem aponte o servidor para todas as interfaces.

GroqCloud e Gemini estão integrados ao seletor de texto, com chave privada no ambiente e ID explícito; cotas, acesso e qualidade não foram validados em contas reais. Memória revisável, voz opcional e ferramentas de escopo fixo já têm fluxo local, descrito no [contrato atual](assistente.md), sem validar voz ou IA física. NVIDIA é opção explícita de avaliação conversacional interna, com setup, limites, recuperação e privacidade em [NVIDIA](nvidia.md) e [privacidade](privacy.md); não muda o padrão offline nem o boot.
