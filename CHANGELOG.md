# Changelog

Mudanças notáveis do projeto registradas conforme [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/). Versões seguem [SemVer](https://semver.org/lang/pt-BR/).

## [Unreleased]

### Added
- Modo offline local sem chave ou modelo, com perguntas livres respondendo HTTP 503 sem transporte externo; script Termux de boot local reversível e contador SQLite privado, opcional fora do boot.
- Script de homelab local temporário e independente, com verificação, health check restrito a loopback, atualização e recuperação.
- Instruções Android, diagnóstico e reversão do homelab; testes locais sem dispositivo ou `pkg` real.
- Diagnóstico local, somente leitura, de hardware autorizado M8_4G e medições de referência.
- Documentação de arquitetura, contribuição e segurança.
- Inventário da importação e materiais de arte sem duplicação.

### Changed
- Teste de despertar aguarda o fim da piscada natural antes de validar abertura dos olhos e confirma estado adormecido.
- Documentação Android atualizada com instalações manuais confirmadas, falhas ADB de causa desconhecida, cópia privada verificada e limites de validação.
- README e arquitetura registram testes Chromium em desktop e móvel emulado; validação física, voz e provedores reais seguem pendentes.

## [0.3.0] - 2026-12-25

### Added
- Avatar geométrico animado, interações por gestos e texto e ponte Python para provedores selecionados.
- Testes simulados de interface e ponte.

### Changed
- Base importada sem alteração a partir do projeto ativo Sagi v0.3.
