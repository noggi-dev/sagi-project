# Projeto Sagitário · Sagi

## Início de cada sessão

- Leia este `AGENTS.md` antes de iniciar. Consulte a documentação da tarefa e da área afetada.
- Confira raiz do repositório, estado do Git, branch ativa e versão mais recente. Preserve alterações locais; nunca use `reset --hard` indiscriminadamente.
- Não descarte trabalho de terceiros, não reescreva histórico e nunca faça force push.
- Mantenha `main` verificável. Use branches curtas `feat/`, `fix/`, `docs/` ou `refactor/` por tarefa.
- Registre pendências e limitações conhecidas antes de concluir.

## Git e versões

- Escreva commits pequenos em inglês com Conventional Commits. Tipos permitidos: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` e `revert`. Use escopo útil quando ajudar; evite mensagens genéricas. Exemplo: `feat(android): add USB deployment checks`.
- Escreva documentação em português brasileiro. Registre mudanças relevantes no `CHANGELOG.md` em `Unreleased`, usando `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed` ou `Security` conforme necessário. Mudanças apenas documentais não exigem release.
- Use SemVer `MAJOR.MINOR.PATCH`. Durante `0.x`, incremente `MINOR` para funcionalidades e incompatibilidades documentadas; use `PATCH` para correções compatíveis. Depois de `1.0`, incremente `MAJOR` para incompatibilidades. Pré-lançamentos usam `alpha`, `beta` ou `rc`.
- Não crie uma versão a cada commit. A cada entrega consolidada, rode testes, revise diff e documentação, atualize versão e notas e crie commit e tag anotada. Não recrie nem mova tags existentes. Avance `main` por fast-forward somente após verificação integral.
- Solicite aprovação antes da primeira publicação pública ou ação destrutiva. Nunca publique sem aprovação.

## Produto, privacidade e operação

- O tablet M8_4G tem Android 13, 2 GB de RAM e 32 GB de armazenamento. Priorize baixo consumo. A tela inicial mostra Sagi geométrica em movimento, sem controles permanentes; no painel, fica no canto.
- O Acer Aspire 5, com 12 GB de RAM e SSD de 512 GB, é temporário. O funcionamento diário não deve exigir que ele fique ligado.
- Prefira soluções gratuitas e de código aberto. Não habilite cobranças nem migração automática para modelos pagos. Preserve escolha de provedor; não troque provedor automaticamente. Não adicione dependência paga sem autorização.
- Preserve Android original. Não use root, não desbloqueie bootloader, não remova aplicativos do sistema, não formate nem substitua o Android. Não desative mecanismos de segurança. Não abra serviços à rede sem autorização e necessidade documentada. Não exponha ADB ou serviços administrativos à internet. Explique como reverter alterações.
- Credenciais, identificadores, dados do usuário, gravações e bancos pessoais ficam fora do Git. Não inclua segredos, registros sensíveis ou artefatos pessoais em commits.
- Exija autorização para controlar outros aparelhos. Peça intervenção humana para ações que não possam ser feitas com segurança local.
- Não introduza recurso incompatível com hardware ou plataforma sem alternativa documentada. Diferencie simulações de medições reais.

## Verificação e arquitetura

- Na raiz execute `node testes/fluxo.cjs` e `python3 -B -m unittest discover -s testes -v`.
- Toda mudança exige testes antes de concluir. Nos fluxos web, valide navegadores desktop e móvel quando disponíveis; registre qualquer validação não feita e motivo.
- Documente decisões arquiteturais, alternativas relevantes e reversão. Preserve baixo consumo e compatibilidade com dispositivos modestos.
- Não declare tablet, contas reais ou dispositivos configurados sem validação física correspondente.

## Entrega

- Informe resumo, arquivos alterados, testes e resultados, branch, commits, versão, pendências e próximo passo.
