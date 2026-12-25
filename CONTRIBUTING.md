# Contribuir

Contribuições devem preservar privacidade, compatibilidade e baixo consumo. Consulte `AGENTS.md`, README e documentação da área antes de editar.

## Fluxo

1. Confira `git status`, branch e versão; preserve alterações existentes.
2. Crie branch curta `feat/`, `fix/`, `docs/` ou `refactor/` para uma tarefa.
3. Faça mudanças focadas e documente limitações, decisões arquiteturais e reversão quando relevantes.
4. Rode `node testes/fluxo.cjs` e `python3 -B -m unittest discover -s testes -v`.
5. Revise `git diff --check`, diff e arquivos staged. Não inclua credenciais, identificadores, gravações, bancos pessoais ou outros dados privados.
6. Use mensagens pequenas Conventional Commits em inglês, com escopo útil quando apropriado.

## Qualidade e segurança

Não adicione serviço pago, cobrança, troca automática de provedor, dependência desnecessária ou requisito incompatível com dispositivos modestos sem autorização e alternativa documentada. Não use root nem exponha serviços sem justificativa e autorização. Não altere ou descarte trabalho alheio. Não publique sem aprovação.

Mudanças de interface devem ser testadas em desktop e móvel quando disponíveis; declare quais navegadores foram realmente verificados. Testes simulados não substituem validação física. Relate testes, limitações e passos para reproduzir.

Mudanças relevantes entram em `CHANGELOG.md` sob `Unreleased`. Mudanças apenas documentais não precisam de release. Entregas consolidadas seguem SemVer e usam tag anotada; nunca mova tag existente.
