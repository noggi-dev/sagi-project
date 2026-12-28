# Assistente pessoal · operação e limites

## A · Texto

No homelab, escolha um modo e o modelo. **Salvar perfil** cria um favorito do processo (até 32 pares de provedor e modelo); **Remover perfil** tira o favorito inativo, não elimina a sugestão de fábrica, conta ou chave. **Aplicar escolha** muda a rota das próximas perguntas em todas as abas da instância. A página mostra o destino; uma aba com rótulo antigo recebe 409 e não reenvia. Selecionar não gasta cota. **Testar modelo ativo** pede confirmação, envia a persona e `Responda apenas: OK.` e mede a ida e volta. Horário, erro e duração são da última tentativa, não um monitor permanente. O provedor só é consultado ao testar ou conversar. O adaptador atual só anuncia **texto**; o suporte a ferramentas, voz ou imagem de um modelo não habilita essas capacidades na Sagi.

As rotas são fixas. Para uma chave privada, no Bash do Termux, antes de iniciar o servidor, use `read -rs -p 'Chave local: ' GEMINI_API_KEY; echo; export GEMINI_API_KEY` substituindo **o nome da variável**, nunca colocando a chave no comando. Remova com `unset GEMINI_API_KEY` ao encerrar. Não envie chaves no chat, nem salve no Git. Consulte sua conta e confirme o uso sem cobrança para o modelo exato. A confirmação não é um bloqueio de faturamento do provedor. Se houver dúvida, mantenha Offline. Nenhuma cota pessoal foi verificada.

A consulta pública de **28/12/2026** complementa a de 27/12: páginas de limites antes recusadas puderam ser consultadas, sem login, inferência ou validação de conta. A consulta não demonstrou necessidade de mudar endpoints. Os planos abaixo não garantem cota pessoal, acesso ou gratuidade permanente; não habilite cobrança. Condições de dados e revisão humana estão em [privacidade](privacy.md#condições-públicas-dos-provedores--28122026).

| Modo / configuração | Escopo e condições verificadas em 28/12/2026 |
| --- | --- |
| NVIDIA · `NVIDIA_API_KEY` | Lightning e Bolt E4B exibiam endpoint gratuito para avaliação interna, não produção. Créditos e limites dependem da conta; [termos e ressalvas](nvidia.md). |
| OpenRouter · `OPENROUTER_API_KEY` | Somente `openrouter/free` ou `autor/modelo:free`. O roteador escolhe modelo aleatoriamente; ID fixo não fixa a empresa executora, pois há fallback entre provedores no serviço. [FAQ](https://openrouter.ai/docs/faq.md) e [limites](https://openrouter.ai/docs/api_reference/limits.md): 50 pedidos gratuitos/dia sem compra de pelo menos 10 créditos; 1.000/dia após essa compra, condição comercial, não recomendação. Saldo negativo pode causar 402 até em modelos gratuitos. |
| GroqCloud · `GROQ_API_KEY` | [Free Plan](https://console.groq.com/docs/rate-limits) publicado, com limites por organização/modelo; exemplo `openai/gpt-oss-20b`: 10 RPM, 100 RPD, 8 mil TPM e 200 mil TPD, sem selecionar esse modelo. O [catálogo](https://console.groq.com/docs/models) também tem preços pagos. Informe o ID de texto autorizado na conta. |
| Gemini · `GEMINI_API_KEY` | [API compatível](https://aistudio.google.com/docs/openai) documentada. [Preços](https://aistudio.google.com/docs/pricing) mantêm `gemini-3.1-flash-lite` sem custo na Free Tier, com faixa paga separada; [cotas](https://aistudio.google.com/docs/rate-limits) dependem do projeto/modelo/faixa e devem ser conferidas no AI Studio. Serviços gratuitos podem usar entradas e respostas para melhoria, inclusive com revisores humanos; não enviar dados pessoais, confidenciais ou sensíveis. |
| Ollama | [API local](https://docs.ollama.com/api/chat) em `127.0.0.1:11434`, Qwen3 já instalado no mesmo aparelho. Não baixa pesos, não usa modelos `:cloud`. Não recomendado no M8_4G sem medições; execução local não equivale a custo operacional zero. |
| OpenAI API | [Cobrança por uso](https://developers.openai.com/api/docs/pricing.md), sem franquia gratuita universal garantida identificada. Desabilitada nesta fase. Faturamento separado do ChatGPT; créditos promocionais de assinaturas elegíveis não equivalem a API ilimitada. |
| Codex CLI | [Autenticação oficial](https://learn.chatgpt.com/docs/auth.md) distingue ChatGPT de chave API com cobrança por uso. Somente inicialização técnica interativa (`python3 -I -B sagi.py codex`), confirmação a cada pedido e sandbox de leitura, sem teste automático. Não é backend da presença GTK; conta/cota não verificadas. |

**Alternativa local** é optativa e vale só no processo. Após uma falha, a página pede nova confirmação para enviar apenas a pergunta original a `qwen3:1.7b` no Ollama do próprio aparelho. Não aciona serviços externos automaticamente, não muda o modelo ativo e não transfere memória. Para aceitar um novo provedor externo, selecione-o e envie a pergunta novamente. Configuração e seleção não são sincronizadas pelo vínculo do notebook.

## B · Banco privado e reversão antes da instalação

O banco `estado.sqlite3` continua reservado ao contador e às métricas. A memória usa um arquivo irmão `memoria.sqlite3` independente. Não é necessário executar `ALTER TABLE`, copiar conversas ou migrar o banco existente. Antes de uma atualização real, pare somente o processo da cópia escolhida e faça uma cópia SQLite em diretório privado novo; nunca copie apenas o arquivo principal de um banco em uso. No Termux:

```bash
umask 077
python -I -B - <<'PY'
import sqlite3, tempfile
from contextlib import closing
from pathlib import Path
base = Path.home()/'.local/share/sagi'
backup = Path(tempfile.mkdtemp(prefix='backup-sagi-', dir=Path.home()))
for name in ('estado.sqlite3','memoria.sqlite3'):
    path = base/name
    if not path.exists(): continue
    if path.is_symlink(): raise SystemExit('Confira o caminho privado antes de continuar.')
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro', uri=True)) as src, closing(sqlite3.connect(backup/name)) as dst:
        src.backup(dst)
        if dst.execute('PRAGMA integrity_check').fetchone() != ('ok',): raise SystemExit('Cópia não validada.')
print(backup)
PY
```

Para reverter a aplicação, pare a nova instância e volte à pasta anterior sem alterar os bancos. A versão antiga ignora a memória. Para recuperar dados, mantenha o original e restaure uma cópia verificada em pasta privada **nova**; compare antes de escolher. Não deixe uma versão antiga e outra nova gravarem no mesmo diretório. Não altere o boot para testar.

### Escolha do que lembrar

O cartão **Memória e atividades** funciona com `--estado-local`. Ao abri-lo pela primeira vez, é criado o arquivo privado separado `memoria.sqlite3` (`0600` dentro de diretório `0700`, identificador SQLite próprio). Comandos, falas, arquivos e perguntas não são gravados automaticamente. A última pergunta e a resposta ficam disponíveis temporariamente na página para **Nova memória → Revisar última conversa**. Revise e resuma em até 1.200 caracteres antes de salvar; a resposta não prova execução. A referência temporária é descartada ao ocultar ou recarregar a página. Notas pessoais ficam marcadas como **você**. Uma tarefa nasce pendente e **Concluí** é uma declaração do usuário. Atividades **sistema** registram só metadados, sem texto da pergunta. Para não falsificar fatos, elas podem ser apagadas mas não reescritas: adicione uma nota de correção. Não confie no filtro de segredos como garantia de anonimização. O arquivo JSON exportado inclui tudo e sai da área privada do Termux.

A gravação de atividades começa desligada e dura até ser desmarcada ou o servidor reiniciar. A busca é por trecho, sem distinção de caixa, em até 512 notas e 256 atividades (as mais antigas destas últimas expiram). São exibidos até 30 registros. A escala limitada evita extensão de busca ou banco vetorial. **Usar uma vez** mostra a nota e o destinatário para confirmação e anexa uma única revisão à próxima pergunta digitada. A nota vai na mensagem do usuário como dado, não na instrução de sistema. A Sagi não envia as demais notas, nenhuma nota a um teste nem ao Codex. A personalidade é comum e uma preferência só é compartilhada quando anexada. Se a revisão mudou ou a aba está antiga, recuse o envio e selecione novamente.

O tablet é a única fonte da memória. Nenhuma réplica ou fila de reenvio existe no notebook. Não há mesclagem automática. Uma futura sincronização deverá exigir opt-in por par e finalidade, identificador estável de origem e evento para deduplicação, versão de base e registro de exclusões; divergências exigirão comparação e decisão humana antes de substituir dados. Uma queda nunca repete tarefa, autorização ou conversa.

## C · Voz pt-BR

Segure a personagem por 0,6 s ou use `V`. Confirme o aviso inicial repetindo o gesto. **Microfone ativo · Parar** encerra a tentativa. O reconhecimento [Web Speech](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition) pode enviar áudio a terceiros mesmo no modo offline. Não há áudio salvo pela aplicação. Comandos simples como `dorme` e `abrir painel` permanecem locais. Para perguntas livres, revise a transcrição antes de tocar em **Enviar transcrição revisada**. A fala só começa sob gesto; cada sessão tem timeout de 12 s. **Parar e revogar escuta da página** cancela a escuta e exige confirmação nova. A permissão do navegador pode ser removida em Configurações do site no Chrome.

Ative **Falar respostas neste aparelho** no painel. Síntese e reprodução usam `speechSynthesis` somente com voz pt-BR cujo [localService](https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesisVoice/localService) seja verdadeiro. Trata-se da informação do navegador, não de auditoria de rede do sistema. Vozes remotas não entram como substitutas. Sem esse suporte, o texto continua disponível. **Parar fala** interrompe a reprodução, **Silenciar** também desmarca a preferência. A página interrompe ambos os componentes quando oculta. A boca acompanha a duração da fala, não fonemas. Configuração por página, sem clonagem de voz.

- [Android SpeechRecognizer](https://developer.android.com/reference/android/speech/SpeechRecognizer): serviço escolhido pelo sistema, potencialmente remoto. Android 13 permite verificar suporte no aparelho, mas o navegador/Termux não fornece automaticamente acesso nativo ao serviço local.
- [Vosk](https://alphacephei.com/vosk/models): [Python 0.3.45](https://pypi.org/project/vosk/), modelo `vosk-model-small-pt-0.3` de 31 MB, Apache 2.0. Esse tamanho não mede RAM ou precisão no M8_4G. Uma biblioteca Linux para glibc não comprova compatibilidade com o Android/Termux.
- [Piper 1.9.2](https://github.com/OHF-Voice/piper1-gpl/releases/tag/v1.9.2), GPL-3.0, e [Faber medium pt_BR](https://huggingface.co/rhasspy/piper-voices/blob/main/pt/pt_BR/faber/medium/MODEL_CARD), ficha indicando conjunto CC0 e derivação de outra voz. Conferir direitos de voz, pesos e distribuição separadamente. Nada instalado, embutido ou redistribuído.
- A [transcrição externa da Groq](https://console.groq.com/docs/speech-to-text) não teve cota reconfirmada, e exigiria enviar áudio. Não habilitada. Não há escuta contínua. Antes de propor palavra de ativação: medir consumo, aquecimento, falsos positivos, confiabilidade após suspensão e suporte a captação local com consentimento. O ensaio automático usa vozes simuladas, não comprova voz local no Android.

## D · Encontrar o notebook

No GNOME escolha a interface privada, marque **Anunciar Sagi na rede privada por até 90 s** e clique em **Receber tablet**. Essa escolha, desmarcada por padrão, envia um identificador genérico de serviço (`SAGI-DESKTOP/1`) por multicast IPv4 local, grupo `239.255.83.71:8788`, TTL 1. O anúncio para ao conectar, ao desconectar ou ao esgotar o prazo. Não há anúncio permanente, varredura de IPs nem transmissão de credenciais. Pessoas na mesma rede podem ver que existe uma Sagi e o IPv4 de origem.

No tablet, use **Procurar na rede local** ou o comando de conexão. Durante até 2,6 s, o servidor procura anúncios válidos e exibe no máximo seis endereços privados. Um candidato não é identidade autenticada: tocar em seu nome apenas preenche o endereço. Toque em **Conectar** e confira o mesmo código nas duas telas. Android, roteadores, redes de convidados e firewalls podem bloquear multicast. Use o endereço manual nesse caso. Nenhum dado de memória, áudio, transcrição ou chave é divulgado ao notebook. Consulte [Linux](linux.md) para o vínculo TLS, a recuperação e a revogação.

## E · Ferramentas e permissões

O chat normal nunca executa ferramentas. **Sugerir ação** exige confirmação para enviar o pedido curto ao modelo; a resposta só pode selecionar `sample` ou `draft`. Código, caminhos, URLs, argumentos e resultados não são interpretados como instruções. Ações web e de abertura de aplicativos partem exclusivamente do usuário, nunca de `/tools suggest` ou da resposta do modelo.

### Destino e confirmação

Sem destino explícito, a ação vale para **este aparelho**, mesmo com notebook conectado. Um pedido explicitamente destinado ao notebook não cai para execução local se ele estiver desconectado. Mostre destino e efeito exatos antes de **Permitir uma vez**; recusa ou expiração não executam. Não há permissão persistente.

| Destino | Ação e efeito autorizado | Limites |
| --- | --- | --- |
| Navegador deste aparelho | `browser`: nova aba vazia `about:blank`; `search`: nova aba em `https://duckduckgo.com/?q=...`; `page`: URL HTTPS validada, sem credenciais | Confirmação única, incluindo termo ou URL exatos. Abrir aba/encaminhar navegação não confirma carregamento, resultado ou resposta da busca. Sem acesso a outras abas ou conteúdo de aplicativos. |
| Servidor local | `sample`: criar, ler e descartar `exemplo.txt` fixo em pasta temporária nova | `POST /tools` autenticado, proposta de uso único válida por 30 s. O resultado não retorna ao modelo. |
| Notebook pareado | `draft`: rascunho fixo na própria janela GTK; `browser`: página inicial `https://duckduckgo.com/`; `search`: termo enviado ao mesmo site; `editor`, `calculator`, `notes`: abrir somente o aplicativo correspondente | Proposta confirmada no painel e aprovação independente no notebook. Abrir aplicativo não seleciona documento nem lê notas pessoais. [Aplicativos, TLS e recuperação](linux.md). |

As aberturas no notebook usam `POST /tools` com `action: 'propose'` e ferramenta enumerada; somente `search` aceita `query`. O termo precisa ter 1 a 160 caracteres imprimíveis, até 320 bytes UTF-8, sem controles, invisíveis ou espaços nas bordas. As demais ações não aceitam argumentos. A proposta devolve dispositivo e escopo, com o termo exato apenas para aprovação. **Permitir uma vez** ou **Recusar** usa o ticket vinculado ao canal; nova proposta substitui a anterior. O ticket fica correlacionado ao dispositivo, escopo, canal e provedor da proposta; mudanças invalidam a autorização, sem reaproveitar uma decisão antiga.

No notebook, o pedido ativo tem identificador próprio, renovado inclusive após reconexão. Só a decisão sobre esse pedido pode abrir o aplicativo, na thread GTK; a thread de rede não executa ações. O painel precisa estar ativo e a sessão GNOME comprovadamente desbloqueada; consulta indisponível recusa a permissão, conforme o [limite observado no GNOME](linux.md#sessão-gnome-e-aprovação). Recusa, prazo de 30 s, perda de foco, desconexão ou parada invalidam a autorização pendente. Apenas `draft` usa `running`/`done` e parada durante a animação; abertura aceita pelo sistema é `dispatched`, não conclusão da tarefa. Exceção, aplicativo ausente ou recusa do sistema resultam em `failed`, sem instalar nem substituir aplicativos. Queda após possível encaminhamento deixa resultado indeterminado: confira o aparelho antes de fazer novo pedido; nunca há replay ou fila.

Busca e navegação enviam dados ao site externo, separadamente do provedor de IA; HTTPS não elimina rastreamento, histórico do navegador, cookies, downloads perigosos nem conteúdo enganoso. Não inclua segredos no termo ou URL. Termos e URLs não vão ao modelo, histórico ou logs da Sagi; o site e o navegador têm políticas próprias. Se habilitado na sessão, o registro de atividades guarda apenas ferramenta, destino e estado sanitizados. Um relato do navegador não prova sucesso remoto. Consulte [privacidade](privacy.md#ações-web-e-abertura-de-aplicativos).

A busca local (`files`) por nome em pasta escolhida, incluindo subpastas, está disponível no navegador; [seleção, consentimento e limites de 500 entradas/5 resultados](installation.md#encontrar-arquivo-pelo-nome). A [consulta de ontem](installation.md#consultar-ontem) mostra até 30 registros já salvos do dia civil anterior no fuso do servidor, sem modelo. Não há busca de arquivos pela rede. Permanecem indisponíveis envio/publicação, exclusão ou substituição de documentos, instalação, shell e controle de tela, teclado, mouse ou microfone do notebook. Não usar acessibilidade, root, captura global ou automação de confirmação para contornar limites; [evolução por portais](04-dispositivos.md).

**Desconectar** interrompe o vínculo; **Esquecer** revoga o par, não fecha abas ou aplicativos já encaminhados. Feche-os manualmente e confira eventual histórico/download no navegador. Para voltar à versão anterior, preserve primeiro as cópias SQLite verificadas da seção B, encerre a instância nova e restaure os fontes sem alterar esquema nem bancos; não mantenha versões gravando no mesmo diretório.
