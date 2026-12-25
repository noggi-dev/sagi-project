# Publicação no GitHub

O nome sugerido para o repositório é `sagi`. Esta versão inclui uma proposta de licença MIT para o código e a documentação. Confira a licença, a atribuição e as condições de distribuição das artes antes de publicar. Registre a origem e os termos de qualquer voz, fonte ou modelo que vier a ser incluído.

## Primeira publicação

Em uma pasta nova, com o pacote extraído e o GitHub CLI autenticado, confira a lista de arquivos antes de fazer o primeiro commit. Os comandos abaixo pressupõem que você está dentro da pasta que contém o README.

```bash
git init -b main
git add .gitignore LICENSE README.md arte docs index.html sagi.py testes
git diff --cached --stat
git status --short
```

Verifique que não há chaves, endereços privados, áudios, históricos, identificadores dos dispositivos nem capturas pessoais. Se o nome estiver disponível e a intenção for tornar o conteúdo público, use os comandos a seguir. O último cria um repositório público e envia os arquivos.

```bash
git commit -m "feat: adiciona avatar geométrico e provedores de texto"
gh repo create sagi --public --source=. --remote=origin --push
```

Se já houver um repositório, prefira uma branch e uma revisão antes da integração. Não sobrescreva o histórico existente.

## Registro das próximas etapas

Criar uma issue por pergunta de projeto e fechar com evidência. Para a primeira, registrar se as expressões são legíveis no tablet. Para a segunda, preencher a tabela de repouso e reinício. Para a terceira, comparar o desempenho em português. Para a quarta, registrar se a interrupção realmente impede novas entradas.

Usar `feat:` para novas funções, `fix:` para correções e `docs:` para documentação. Descrever cada mudança em uma frase e incluir como testá-la.

[Licenciamento de repositórios](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository) · [Criação de repositórios com GitHub CLI](https://cli.github.com/manual/gh_repo_create)
