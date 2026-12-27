# Privacidade e provedores

## Dados locais

O backend acrescenta a persona fixa e encaminha ao provedor conversacional somente a pergunta atual quando a pessoa escolhe esse provedor. Não envia métricas, histórico de conversa, áudio, arquivos ou ferramentas. Não há armazenamento local de conversa. O modo offline sem provedor não envia perguntas à rede; perguntas livres retornam indisponibilidade.

Com `--estado-local`, SQLite guarda contador de inicializações e amostras de métricas do processo/dispositivo quando disponíveis. Esse estado não inclui conversa, chave nem áudio. A flag é opcional em todos os modos e não altera provedor. Sem ela, monitoramento fica desligado e o banco já existente não é apagado.

## Seleção visual

`/settings` aceita apenas consultas e escolhas autenticadas da página local: Host permitido, sessão privada e Origin validada. O navegador recebe provedor, modelo e um booleano sobre a presença de chave, nunca o segredo. O formulário de escolha envia apenas modo, ID e confirmação de gratuidade. Aplicar escolha não consulta a NVIDIA nem envia pergunta. A lista é local, não disponibilidade verificada na conta.

O formulário separado **Chave de API da NVIDIA** envia o segredo no corpo de um `POST /settings/key` ao servidor no próprio aparelho, com as mesmas verificações de sessão e origem. O campo é mascarado e limpo ao enviar, ocultar ou fechar o painel. A Sagi não grava a chave no navegador, nos logs nem no SQLite; o servidor não a devolve. Ela vale para o processo inteiro, inclusive outras abas conectadas. Não equivale a autenticação por usuário: use somente em aparelho confiável.

A digitação passa pelo navegador. Evite compartilhamento de tela e ferramentas de inspeção abertas. Recuse a oferta do navegador de guardar a chave e limpe a área de transferência depois de colar. O mascaramento não protege contra teclado, extensões ou software do aparelho com acesso à entrada. Para evitar essa passagem pelo navegador, configure `NVIDIA_API_KEY` no terminal.

A escolha fica na memória do backend, sem `localStorage`, arquivo de configuração ou tabela SQLite adicional. Reiniciar restaura o modo inicial. Uma pergunta de aba com provedor antigo é recusada antes de sair do aparelho; nenhuma pergunta ou escolha é reenviada automaticamente após falha.

## NVIDIA trial

No modo NVIDIA, a pergunta atual e a persona são enviadas ao endpoint hospedado pela NVIDIA. Os [NVIDIA API Trial Terms](https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf) §3.3 descrevem métricas de sessão, logs de erro/execução, feedback e coleta de conteúdo de usuário/gerado para melhorar produtos e modelos. §2.3 diz que conteúdo não é armazenado/usado após cada sessão API salvo exceções; §2.4 descreve retenção para serviços específicos. Os termos não definem prazo de retenção dos logs/conteúdo para este endpoint com clareza suficiente para afirmar retenção zero ou prazo fixo. Confirme termos e política vigentes na conta antes de enviar dados. Use apenas conteúdo sintético e sem dados pessoais, sensíveis ou segredos durante avaliação.

Trial é para avaliação interna, sujeito a conta, termos, créditos e limites, não promessa de gratuidade de produção. Consulte [NVIDIA](nvidia.md). Não envie a chave pelo chat, Git, argumentos nem logs. Não existe loader `.env`.

## Voz do navegador

Reconhecimento via Web Speech é separado da conversa digitada e do provedor configurado. O navegador pode enviar áudio a terceiro para reconhecimento, inclusive quando Ollama é local. A tela pede consentimento antes de abrir microfone. Consentir é opcional; digitar evita esse fluxo. Não presumir que áudio permanece no aparelho.

## Reversão

Aplique **Offline** e toque em **Remover chave** para limpar a chave do processo sem reiniciar. Isso não revoga a credencial na NVIDIA. Se usou o ambiente, a chave pode voltar no próximo início. Interrompa o backend com Ctrl+C e remova variáveis do shell com `unset NVIDIA_API_KEY NVIDIA_TRIAL_CONFIRMED`. Sem `--estado-local`, coleta de métricas para; isso preserva banco existente. Não há conversa local a apagar. A página não reenvia automaticamente uma pergunta após falha ou recuperação.