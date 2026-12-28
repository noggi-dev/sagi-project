# Changelog

Mudanças notáveis do projeto registradas conforme [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/). Versões seguem [SemVer](https://semver.org/lang/pt-BR/).

## [Unreleased]

## [0.4.0-rc.1] - 2026-12-28

Prévia local, sem publicação ou instalação no tablet. Os registros físicos de versões anteriores não validam esta prévia no M8_4G.

### Added
- Ações explícitas do usuário para navegador/busca e abertura enumerada de Gnote, editor e calculadora no notebook, sem leitura de documentos; [consentimento e operação](docs/installation.md#ações-e-autorizações).
- Busca local por nomes em pasta escolhida no navegador, incluindo subpastas, limitada a 500 entradas e 5 resultados, sem leitura/envio de conteúdo; consulta de ontem com até 30 registros existentes do dia civil anterior no fuso do servidor, sem modelo.
- Ensaios com GTK/GIO reais e programas de teste isolados, sinal simulado de desbloqueio e TLS em loopback; navegador real com voz, provedores e rede externa simulados, sem tablet físico ou aplicativos reais do usuário nesta prévia.
- Registro da validação física parcial da prévia offline do assistente no M8_4G, porta 8772: gesto de painel, foco por seção, disponibilidade declarada de voz e modo Offline conferidos; memória após recarga, exclusão, recusa de ferramenta, execução local autorizada e métricas verificadas. Sem áudio/modelos reais ou mudança de boot; túnel temporário removido e painel deixado no topo, desconectado.
- Assistente pessoal: perfis de texto NVIDIA, OpenRouter, GroqCloud, Gemini e Ollama; teste explícito sem memória, alternativa local consentida e OpenAI API bloqueada por custo. Codex permanece no terminal.
- Memória revisável em `memoria.sqlite3` separado, atividades optativas, contexto de uso único, exportação e exclusão; voz com transcrição revisada e síntese pt-BR local declarada pelo navegador.
- Descoberta UDP optativa e ferramentas de exemplo/rascunho com consentimento único por escopo e prazo. Consulte [contrato operacional](docs/assistente.md).
- Janela opcional GTK/WebKitGTK para Linux, com comandos locais, arrasto, estado do tablet e atalho reversível do usuário.
- Pareamento por IPv4 privado, TLS e código conferido nas duas telas. Reconexão durante a sessão ativa e revogação explícita. Demonstração de texto fixo com aprovação temporária e parada no notebook, sem controle de outros aplicativos.
- Ensaios de janela e de conexão em loopback; prévia `8771` do painel verificada no Chrome do M8_4G sem parear a rede física.
- Cadastro, substituição e remoção da chave NVIDIA pelo painel local, sem reiniciar o servidor. A chave informada pela interface dura apenas enquanto o processo estiver ativo e não ativa o modelo automaticamente.
- Seleção visual de Offline ou modelo NVIDIA no homelab, com sugestões locais, ID customizado, confirmação de gratuidade por modelo e entrada direta para conversar; nenhuma inferência ao aplicar.
- Configuração local autenticada em `/settings`, chave mantida no backend e bloqueio de perguntas de abas com provedor antigo; seleção em memória, sem alterar banco ou boot.
- Provedor NVIDIA selecionável explicitamente para avaliação conversacional interna, com modelo configurável, confirmação da conta trial e chave mantida na memória do backend; sem fallback automático.
- Estados e transições de presença `idle`, `happy`, `curious`, `listening`, `thinking`, `responding`, `surprised`, `sleep`, `disconnected` e `hidden`, com pausa por página oculta e respeito a movimento reduzido.
- Guia NVIDIA com comparação documental, trial, limites, privacidade, setup e recuperação; documentação de privacidade, referência Capri sem reutilização e estados do avatar.
- Teste de navegador real com provider e voz simulados: seis rotas/viewports, sono/despertar, métricas, erros, cancelamento, gestos, movimento reduzido, reinício de sessão e `file://`; visibilidade oculta emulada, sem tela apagada real. Não houve chamadas à API NVIDIA real.
- Testes simulados do provedor NVIDIA, da opção `--estado-local` em modos diferentes, falhas 401/403/429/5xx, cancelamento e respostas. Não houve chamadas à API real.
- Monitoramento local opcional com `/metrics` autenticado por sessão, amostragem periódica e histórico limitado; estado e dados permanecem locais.
- Modo offline local sem chave ou modelo, com perguntas livres respondendo HTTP 503 sem transporte externo; script Termux de boot local reversível e contador SQLite privado.
- Script de homelab local temporário e independente, com verificação, health check restrito a loopback, atualização e recuperação.
- Instruções Android, diagnóstico e reversão do homelab; testes locais sem dispositivo ou `pkg` real.
- Diagnóstico local, somente leitura, de hardware autorizado M8_4G e medições de referência.
- Documentação de arquitetura, contribuição e segurança.
- Inventário da importação e materiais de arte sem duplicação.

### Changed
- Guia central de [instalação](docs/installation.md) reúne operação, consentimento e limites; documentos relacionados apontam para os detalhes, distinguem histórico físico de ensaios locais e registram backup/reversão sem migração de esquema.
- Galeria pública de homelab e paisagem regenerada sem credenciais, com banco temporário; validação Chromium de navegação/foco em 800×1280, 533×669, 1280×800 e 320×568, sem novo ensaio físico.
- Homelab com links internos Modelo, Voz e Memória, foco explícito e escolha de provedor antes do formulário de chave; controles e tela inicial preservados. Pacote Android passa a incluir `memory.py` (cinco arquivos).
- Homelab responsivo com geometria própria, seção Dispositivos, permissões, alerta de amostra antiga e avatar compacto. A tela inicial continua dedicada à Sagi.
- `--estado-local` aceita acompanhar qualquer modo, sem mudar provedor nem modo offline do boot.
- README registra preferência por testes conversacionais via NVIDIA sem prometer gratuidade de produção e preserva imagens e fluxo offline.
- Falha upstream NVIDIA 403 retorna HTTP 503 à interface como indisponibilidade do provedor; HTTP 403 da interface indica sessão local reiniciada, recuperável ao recarregar sem reiniciar o processo. Cancelamento local não promete cancelamento upstream.
- Teste de despertar aguarda o fim da piscada natural antes de validar abertura dos olhos e confirma estado adormecido.
- Documentação Android atualizada com instalações manuais confirmadas, falhas ADB históricas de causa desconhecida, cópia privada verificada e limites de validação.
- Documentada evidência medida da Fase 3 em [arquitetura](docs/architecture.md#fase-3), com reboot automático confirmado e teste de recarga sem cabo relatado pelo usuário; autonomia e repouso ainda pendentes.
- Documentada validação física posterior de prévia offline isolada na porta 8767, sem alterar instalação real, banco ou inicializador; limites e reversão registrados.

### Fixed
- Autorizações correlacionadas ao ticket, dispositivo, escopo, canal/provedor e pedido ativo; decisões antigas não autorizam novos pedidos nem repetem tarefas após reconexão.
- Mudança de IPv4 privado só substitui atomicamente o registro após autenticar o mesmo par; tentativa recusada preserva o endereço anterior.
- A página recusa alterações de destinatário durante uma revisão, exibe o consentimento de voz em paisagem e descarta respostas pendentes ao ficar oculta. IDs de perfil com credenciais são recusados. O instalador verifica `memory.py` antes de ativar o boot.
- Cancelar revisão de voz limpa a transcrição; atalhos da personagem ignoram controles nativos do painel.
- O painel sugere Lightning e Bolt E4B em vez das opções Nano 30B e Nano 9B descontinuadas no serviço gratuito. O erro NVIDIA HTTP 410 identifica o modelo e orienta a escolha manual sem repetir a pergunta.

### Security
- Aprovação no notebook exige painel ativo e sessão GNOME comprovadamente desbloqueada. `org.gnome.ScreenSaver.GetActive` falha fechada quando indisponível; neste ambiente, `org.gnome.Shell.ScreenShield` estava indisponível. Não contornar a verificação; ensaios com sinal simulado não validam desbloqueio real.

## [0.3.0] - 2026-12-25

### Added
- Avatar geométrico animado, interações por gestos e texto e ponte Python para provedores selecionados.
- Testes simulados de interface e ponte.

### Changed
- Base importada sem alteração a partir do projeto ativo Sagi v0.3.
