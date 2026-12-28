# Assistente pessoal · operação e limites

## A · Texto

No homelab, escolha um modo e o modelo. **Salvar perfil** cria um favorito do processo (até 32 pares de provedor e modelo); **Remover perfil** tira o favorito inativo, não elimina a sugestão de fábrica, conta ou chave. **Aplicar escolha** muda a rota das próximas perguntas em todas as abas da instância. A página mostra o destino; uma aba com rótulo antigo recebe 409 e não reenvia. Selecionar não gasta cota. **Testar modelo ativo** pede confirmação, envia a persona e `Responda apenas: OK.` e mede a ida e volta. Horário, erro e duração são da última tentativa, não um monitor permanente. A rede só é usada ao testar ou conversar. O adaptador atual só anuncia **texto**; o suporte a ferramentas, voz ou imagem de um modelo não habilita essas capacidades na Sagi.

As rotas são fixas. Para uma chave privada, no Bash do Termux, antes de iniciar o servidor, use `read -rs -p 'Chave local: ' GEMINI_API_KEY; echo; export GEMINI_API_KEY` substituindo **o nome da variável**, nunca colocando a chave no comando. Remova com `unset GEMINI_API_KEY` ao encerrar. Não envie chaves no chat, nem salve no Git. Consulte sua conta e confirme o uso sem cobrança para o modelo exato. A confirmação não é um bloqueio de faturamento do provedor. Se houver dúvida, mantenha Offline. Nenhuma cota pessoal foi verificada.

| Modo / configuração | Escopo e fontes consultadas em 27/12/2026 |
| --- | --- |
| NVIDIA · `NVIDIA_API_KEY` | [Lightning](https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b) aparecia com endpoint gratuito de avaliação, não garantia de gratuidade de produção. [Termos e limites](nvidia.md). |
| OpenRouter · `OPENROUTER_API_KEY` | Somente `openrouter/free` (roteador que escolhe modelo no serviço) ou `autor/modelo:free`. Não é uma garantia de cota. A [página de limites](https://openrouter.ai/docs/api/reference/limits) recusou consulta automatizada. Para não variar o destinatário, não use o roteador. |
| GroqCloud · `GROQ_API_KEY` | [SDK oficial](https://github.com/groq/groq-python) e [compatibilidade](https://console.groq.com/docs/openai). Informe o ID de texto da conta. [Limites](https://console.groq.com/docs/rate-limits) não reconfirmados: a página recusou a consulta. Não há afirmação de plano ou disponibilidade. |
| Gemini · `GEMINI_API_KEY` | [API compatível](https://ai.google.dev/gemini-api/docs/openai). [Tabela oficial](https://ai.google.dev/gemini-api/docs/pricing) listava entrada e saída do `gemini-3.1-flash-lite` sem custo na faixa gratuita, com faixa paga separada. Confira região, regras de dados e cota. |
| Ollama | [API local](https://docs.ollama.com/api/chat) em `127.0.0.1:11434`, Qwen3 já instalado no mesmo aparelho. Não baixa pesos, não usa modelos `:cloud`. Não recomendado no M8_4G sem medições. |
| OpenAI API | [Cobrança por uso](https://developers.openai.com/api/docs/pricing). Desabilitada nesta fase; não reutiliza assinatura do ChatGPT. |
| Codex CLI | [Autenticação oficial](https://developers.openai.com/codex/auth/). Somente inicialização técnica em terminal interativo (`python3 -I -B sagi.py codex`), autenticação ChatGPT própria, confirmação a cada pedido, sandbox de leitura, sem teste automático. Não é o backend de presença GTK. |

**Alternativa local** é optativa e vale só no processo. Após uma falha, a página pede nova confirmação para enviar apenas a pergunta original a `qwen3:1.7b` no Ollama do próprio aparelho. Não aciona serviços externos automaticamente, não muda o modelo ativo e não transfere memória. Para aceitar um novo provedor externo, selecione-o e envie a pergunta novamente. Configuração e seleção não são sincronizadas pelo vínculo do notebook.

## B · Banco privado e reversão antes da instalação

O banco `estado.sqlite3` continua reservado ao contador e às métricas. A memória usará um arquivo irmão `memoria.sqlite3` independente. Não é necessário executar `ALTER TABLE`, copiar conversas ou migrar o banco existente. Antes de uma atualização real, pare somente o processo da cópia escolhida e faça uma cópia SQLite em diretório privado novo; nunca copie apenas o arquivo principal de um banco em uso. No Termux:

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

O servidor aceita somente as duas propostas em `TOOLS` por `POST /tools` autenticado. **Ver proposta de leitura local** funciona offline. **Sugerir ação** é opcional: confirme o envio do pedido curto ao modelo ativo. O retorno tem de ser exatamente `sample` ou `draft`; outros textos, código, caminhos, URLs, argumentos, páginas e resultados de ferramentas não são interpretados. O texto normal do chat nunca aciona uma ferramenta. O servidor determina o alvo e o escopo, não o modelo. A proposta expira em 30 s e não é permissão persistente. Cada nova proposta substitui a anterior. Apenas decisão local com identificador válido consome o pedido; mudar de provedor ou de canal invalida a operação. O painel não fornece autorização geral.

| Dispositivo | Disponível agora | Restrições e próxima etapa |
| --- | --- | --- |
| M8_4G / servidor local | `sample`: criar e ler `exemplo.txt` com texto fixo em pasta temporária nova e descartá-la; estado local e sensores quando disponíveis; fala sob gesto e reprodução opcional | O Android isola aplicativos e diretórios. Uma futura pasta exige seleção do usuário pelo seletor do sistema e permissão revogável do Storage Access Framework. Abrir outra página/app exige gesto e intent permitido. Nenhum acesso a outras abas, conteúdo de aplicativos ou controle de tela. |
| Notebook Linux | `draft`: solicitar rascunho fixo na própria janela GTK; o notebook precisa aprovar novamente. O pedido não comprova sucesso. **Recusar**, **Parar agora**, `Esc`, perder foco ou desconectar cancelam a autorização conforme a fase. | Sem acesso ao microfone, som de outras aplicações, terminal, tela, arquivos, navegador, teclado e mouse. [Plano de portais Linux](04-dispositivos.md). Codex é modo técnico separado com autenticação e confirmação individuais, não terminal remoto. |

Envio/publicação de arquivos, exclusão ou substituição de documentos, instalação de programas e controle de entrada não estão implementados. Devem permanecer indisponíveis até existir permissão nativa apropriada, escopo e destino verificáveis, prévia da consequência, confirmação local imediatamente antes do efeito e parada independente. Não usar permissões de acessibilidade, root, automação de confirmação nem captura global para contornar esses limites. **Desconectar** e **Esquecer** interrompem o vínculo; não concedem nem restauram permissões. O histórico opcional distingue solicitação, estado observado e resultado local. O resultado lido da pasta de teste não retorna ao modelo.
