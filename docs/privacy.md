# Privacidade e provedores

## Dados locais

O backend acrescenta a persona fixa e encaminha ao provedor conversacional a pergunta atual quando a pessoa escolhe esse provedor. Não envia métricas, histórico completo, áudio ou arquivos pessoais. Uma nota pessoal só segue junto quando revisada por **Usar uma vez** e confirmada para aquela pergunta. Não há gravação automática de conversas; notas explícitas usam `memoria.sqlite3` independente. O modo offline sem provedor não envia perguntas à rede; perguntas livres retornam indisponibilidade.

Com `--estado-local`, SQLite guarda contador de inicializações e amostras de métricas do processo/dispositivo quando disponíveis. Esse estado não inclui conversa, chave nem áudio. A flag é opcional em todos os modos e não altera provedor. Sem ela, monitoramento fica desligado e o banco já existente não é apagado.

## Seleção visual

`/settings` aceita apenas consultas e escolhas autenticadas da página local: Host permitido, sessão privada e Origin validada. O navegador recebe provedor, modelo e um booleano sobre a presença de chave, nunca o segredo. O formulário de escolha envia apenas modo, ID e confirmação de gratuidade. Aplicar escolha não consulta o provedor nem envia pergunta. **Testar modelo ativo** envia a persona e uma pergunta fixa após confirmação, sem memória. Perfis e resultados duram somente no processo; o teste pode consumir cota. A lista é local, não disponibilidade verificada na conta.

O formulário separado **Chave de API da NVIDIA** envia o segredo no corpo de um `POST /settings/key` ao servidor no próprio aparelho, com as mesmas verificações de sessão e origem. O campo é mascarado e limpo ao enviar, ocultar ou fechar o painel. A Sagi não grava a chave no navegador, nos logs nem no SQLite; o servidor não a devolve. Ela vale para o processo inteiro, inclusive outras abas conectadas. Não equivale a autenticação por usuário: use somente em aparelho confiável.

A digitação passa pelo navegador. Evite compartilhamento de tela e ferramentas de inspeção abertas. Recuse a oferta do navegador de guardar a chave e limpe a área de transferência depois de colar. O mascaramento não protege contra teclado, extensões ou software do aparelho com acesso à entrada. Para evitar essa passagem pelo navegador, configure `NVIDIA_API_KEY` no terminal.

A escolha fica na memória do backend, sem `localStorage`, arquivo de configuração ou tabela SQLite adicional. Reiniciar restaura o modo inicial. Uma pergunta de aba com provedor antigo é recusada antes de sair do aparelho; nenhuma pergunta ou escolha é reenviada automaticamente após falha.

## NVIDIA trial

No modo NVIDIA, a pergunta atual e a persona são enviadas ao endpoint hospedado pela NVIDIA. Os [NVIDIA API Trial Terms](https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf) §3.3 descrevem métricas de sessão, logs de erro/execução, feedback e coleta de conteúdo de usuário/gerado para melhorar produtos e modelos. §2.3 diz que conteúdo não é armazenado/usado após cada sessão API salvo exceções; §2.4 descreve retenção para serviços específicos. Os termos não definem prazo de retenção dos logs/conteúdo para este endpoint com clareza suficiente para afirmar retenção zero ou prazo fixo. Confirme termos e política vigentes na conta antes de enviar dados. Use apenas conteúdo sintético e sem dados pessoais, sensíveis ou segredos durante avaliação.

Trial é para avaliação interna, sujeito a conta, termos, créditos e limites, não promessa de gratuidade de produção. Consulte [NVIDIA](nvidia.md). Não envie a chave pelo chat, Git, argumentos nem logs. Não existe loader `.env`.

## Condições públicas dos provedores · 28/12/2026

Consulta documental, sem login, inferência, compra ou cota pessoal verificada. Gratuidade e confirmação no painel não garantem disponibilidade nem resolvem privacidade; confirme a conta antes de qualquer envio. Nenhum plano pago ou troca automática foi ativado.

- **OpenRouter**: [coleta de dados](https://openrouter.ai/docs/guides/privacy/data-collection) informa não armazenar conteúdo por padrão, com exceções de opt-in, investigação/preservação de possível CSAM e endpoints com retenção de segurança. A política da empresa executora também vale. `openrouter/free` varia o modelo e um ID fixo `:free` não fixa destinatário: o serviço pode alternar provedores. A Sagi não garante destinatário único nem retenção zero.
- **GroqCloud**: [dados e retenção](https://console.groq.com/docs/your-data) informa não reter inferência por padrão; investigação de abuso/falhas pode guardar entradas e saídas por até 30 dias, ou mais por obrigação legal. Metadados de uso são retidos; dados retidos ficam nos EUA. Controles ZDR documentados não comprovam a configuração da conta.
- **Gemini**: nos [serviços gratuitos](https://aistudio.google.com/docs/terms), entradas e respostas podem melhorar produtos/modelos e ser vistas por **revisores humanos**. Os termos dizem não enviar informações pessoais, confidenciais ou sensíveis, inclusive em notas anexadas. Há exceções regionais para EEE, Suíça e Reino Unido, e enquadramento diferente com faturamento ativo; não presuma uma exceção para sua conta. Consentir com envio ou gratuidade não remove esse risco.
- **NVIDIA**: avaliação interna apenas; termos permitem coleta de entradas/saídas, melhoria de modelos, logs de segurança e compartilhamento com prestadores para essa finalidade. Sem garantia de retenção zero ou cota. Ver seção anterior e [limites](nvidia.md#trial-e-limites).
- **OpenAI API**: [dados da API](https://developers.openai.com/api/docs/guides/your-data.md) não treinam modelos por padrão, salvo opt-in; logs de abuso podem guardar conteúdo por até 30 dias, com exceções. A API continua desabilitada por custo. Não confundir com termos do ChatGPT.
- **Ollama local**: a [FAQ](https://docs.ollama.com/faq) informa que execução local não envia prompts à Ollama. Isso não cobre o reconhecimento de voz do navegador nem navegação externa.

Condições comerciais e fontes de cotas ficam no [contrato operacional](assistente.md#a--texto); nenhuma cota é garantida por esta consulta.

## Voz do navegador

Reconhecimento via Web Speech é separado da conversa digitada e do provedor configurado. O navegador pode enviar áudio a terceiro para reconhecimento, inclusive quando Ollama é local. A tela pede consentimento antes de abrir microfone. Consentir é opcional; digitar evita esse fluxo. Não presumir que áudio permanece no aparelho.

## Reversão

Aplique **Offline** e toque em **Remover chave** para limpar a chave do processo sem reiniciar. Isso não revoga a credencial na NVIDIA. Se usou o ambiente, a chave pode voltar no próximo início. Interrompa o backend com Ctrl+C e remova variáveis do shell com `unset NVIDIA_API_KEY NVIDIA_TRIAL_CONFIRMED`. Sem `--estado-local`, coleta de métricas para; isso preserva banco existente. Para apagar notas e atividades, use os controles de **Memória e atividades**; exportações JSON em Downloads não são privadas nem apagadas pela exclusão no banco. A página não reenvia automaticamente uma pergunta após falha ou recuperação.
## Companhia opcional no notebook

O endereço privado digitado no tablet é tratado pelo servidor local. A página com `--notebook` consulta `/device` com a sessão local e envia escolhas, código de confirmação local, estados de animação e pedidos enumerados autorizados. A busca no notebook envia também o termo aprovado pelo vínculo TLS; não transmite a conversa ao notebook. A busca UDP é optativa e limitada à rede privada; anúncios revelam presença do serviço, não identidade autenticada. Compare o código TLS mesmo após descoberta. Ela não recebe o segredo do par. A rede transporta presença e ações enumeradas por TLS, não a ponte HTTP nem shell remoto; [pareamento e limites](linux.md#protocolo-e-limites). Quem está pareado pode inferir horários de uso e estados como escuta ou resposta. O notebook não recebe áudio, texto de perguntas de conversa, respostas, credenciais NVIDIA, métricas ou banco. Encerrar o navegador não revoga o par: use **Desconectar** ou **Esquecer**.

`~/.local/share/sagi/notebook/peer.json` no tablet e `~/.local/share/sagi/desktop/peer.json` no Linux guardam identificação do par e credencial exclusiva do vínculo em pasta privada `0700`, arquivo `0600`. O certificado e a chave privada do notebook ficam na pasta `desktop`. O bloqueio é por permissões de arquivo, não criptografia separada em disco. Não inclua esses dados em backup público. Na prévia, o `HOME` aponta à pasta isolada. Esquecer apaga o registro daquele aparelho, não a identidade TLS do notebook. Em caso de perda do tablet, revogue no notebook; se perder o notebook, esqueça no tablet. Não use a mesma pasta em duas instâncias simultâneas. Se o IPv4 mudar, o registro privado só é substituído atomicamente após autenticar o mesmo par no novo endereço; tentativa recusada preserva o registro anterior. Digitar um endereço ou receber um anúncio não autoriza essa substituição.

## Memória, voz e ferramentas

Consulte o [contrato operacional](assistente.md). Notas explícitas são corrigíveis e apagáveis; atividades do sistema guardam só metadados e podem ser apagadas, não reescritas. Registro começa desligado e exige opção por sessão. O filtro de segredos não garante anonimização. A memória pertence ao tablet e não é sincronizada com o notebook.

Reconhecimento exige gesto e consentimento, tem limite de 12 s e não grava áudio na Sagi. Perguntas livres ficam em transcrição editável antes do envio. Cancelar a revisão limpa o texto; ocultar a página também descarta a transcrição e a referência temporária à última conversa. Síntese exige voz pt-BR com `localService=true`; essa declaração do navegador não prova ausência de tráfego do sistema. Revogar escuta da página não remove permissão do navegador: confira Configurações do site.

Sugestões de ferramenta enviam somente o pedido ao modelo sob confirmação; nunca executam por si. Autorizações têm alvo e escopo fixos, uso único e prazo de 30 s. Além do exemplo sintético e rascunho, o usuário pode pedir navegação ou abertura dos aplicativos enumerados; isso não concede leitura de conteúdo de arquivos, acesso geral a aplicativos nem execução de comandos. A busca local recebe somente os nomes e caminhos relativos da pasta escolhida no seletor do navegador, sem ler conteúdo ou enviá-los ao modelo/notebook; [consentimento e limites](installation.md#encontrar-arquivo-pelo-nome). A [consulta de ontem](installation.md#consultar-ontem) filtra registros locais já existentes, sem reconstruir conversas ou enviar dados ao modelo.

## Ações web e abertura de aplicativos

O [contrato de ações](assistente.md#e--ferramentas-e-permissões) separa gesto local, confirmação do destino e aprovação no notebook. Ticket, dispositivo, escopo, canal/provedor e identificador do pedido correlacionam as decisões; uma aprovação antiga não autoriza um pedido novo. O notebook exige painel ativo e sessão GNOME comprovadamente desbloqueada; [consulta indisponível falha fechada](linux.md#sessão-gnome-e-aprovação). Termos e URLs não entram no histórico, logs ou modelo da Sagi. Busca externa entrega termo e dados da conexão ao DuckDuckGo; o navegador/site pode conservar histórico, cookies e outros registros fora do controle da Sagi. HTTPS protege o transporte, não assegura conteúdo confiável, ausência de rastreamento nem carregamento bem-sucedido. Não pesquise segredos ou dados sensíveis.

O termo aprovado atravessa o vínculo TLS só para a busca no notebook; o estado devolvido ao tablet não inclui esse termo. Gnote, editor e calculadora recebem apenas o pedido de abrir o aplicativo, sem texto, documento ou acesso de leitura. Um aplicativo já configurado pode exibir seu próprio estado anterior; não compartilhe a tela sem conferir. Falha ou resultado indeterminado não provoca reenvio. Registro optativo guarda só metadados enumerados, nunca termo/URL, e começa desligado a cada sessão; `--estado-local` permanece opcional e `/memory` exige sessão quando habilitado. Sem esquema novo ou migração do banco; antes de atualizar/restaurar dados, siga [backup e reversão](assistente.md#b--banco-privado-e-reversão-antes-da-instalação).

Revogue pelo pedido, por **Desconectar** ou **Esquecer**; isso não desfaz navegação nem fecha aplicativo já encaminhado. Feche-o manualmente e revise registros do próprio navegador. `file://` continua independente do backend, sem conceder vínculo ou permissões persistentes.
