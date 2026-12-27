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
