# Changelog

Mudanças notáveis do projeto registradas conforme [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/). Versões seguem [SemVer](https://semver.org/lang/pt-BR/).

## [Unreleased]

### Added
- Monitoramento local opcional com `/metrics` autenticado por sessão, amostragem periódica e histórico limitado; estado e dados permanecem locais.
- Modo offline local sem chave ou modelo, com perguntas livres respondendo HTTP 503 sem transporte externo; script Termux de boot local reversível e contador SQLite privado, opcional fora do boot.
- Script de homelab local temporário e independente, com verificação, health check restrito a loopback, atualização e recuperação.
- Instruções Android, diagnóstico e reversão do homelab; testes locais sem dispositivo ou `pkg` real.
- Diagnóstico local, somente leitura, de hardware autorizado M8_4G e medições de referência.
- Documentação de arquitetura, contribuição e segurança.
- Inventário da importação e materiais de arte sem duplicação.

### Changed
- README público reestruturado em pt-BR, com galeria, teste offline sem servidor e orientação de uso seguro.
- Teste de despertar aguarda o fim da piscada natural antes de validar abertura dos olhos e confirma estado adormecido.
- Documentação Android atualizada com instalações manuais confirmadas, falhas ADB de causa desconhecida, cópia privada verificada e limites de validação.
- Documentada evidência medida da Fase 3 em [arquitetura](docs/architecture.md#fase-3), com reboot automático confirmado e teste de recarga sem cabo relatado pelo usuário; autonomia e repouso ainda pendentes.

## [0.3.0] - 2026-12-25

### Added
- Avatar geométrico animado, interações por gestos e texto e ponte Python para provedores selecionados.
- Testes simulados de interface e ponte.

### Changed
- Base importada sem alteração a partir do projeto ativo Sagi v0.3.
