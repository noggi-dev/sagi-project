# Sagi · Projeto Sagitário

Sagi é companhia pessoal de IA com avatar digital expressivo. O modo offline funciona sem conta, chave, rede ou modelo: oferece animação, gestos e comandos locais; perguntas livres retornam erro controlado. Conversa com provedores requer configuração explícita. Integração entre dispositivos continua plano futuro.

![Sagi com olhos assimétricos, rosto de polígonos e flecha de Sagitário](arte/sagi.png)

## Começar

Para abrir offline, sem servidor, execute `xdg-open index.html` no Linux ou abra o arquivo `index.html` diretamente no navegador. Os comandos “abrir painel”, “volta”, “dorme” e “acorda” funcionam sem modelo. Para conversar com um modelo, execute a ponte no aparelho escolhido e abra `http://127.0.0.1:8765` no mesmo aparelho:

| Modo | Comando | Requisitos |
| --- | --- | --- |
| Local offline (sem conta) | `python3 -I -B sagi.py offline` | Python 3.10+, sem rede, chave ou modelo; perguntas livres retornam HTTP 503 |
| Monitor local | `python3 -I -B sagi.py offline --estado-local` | Python 3.10+ com SQLite; Termux:API para bateria e temperatura |
| OpenRouter | `python3 sagi.py openrouter` | Python 3.10+, internet e chave configurada localmente |
| Ollama | `python3 sagi.py ollama` | Python 3.10+ e Ollama acessível no Acer |
| Codex CLI | `python3 sagi.py codex` | Python 3.10+, Codex CLI autenticado e confirmação no terminal |

A ponte usa a biblioteca padrão do Python. Não coloque chaves no código, HTML, histórico de shell ou Git. Consulte [docs/03-assistente.md](docs/03-assistente.md) antes de configurar um provedor.

Cada processo usa um único provedor e não troca de serviço ao falhar. Perguntas são independentes; conversas não são persistidas. `offline --estado-local` também habilita monitoramento opcional, local e sem conta ou nuvem. API `/metrics` exige sessão; coleta tenta ocorrer a cada 300 s, mantém até 288 amostras e painel mostra 12 mais recentes, atualizando a cada 30 s enquanto visível. CPU/RAM são do processo Python, não do tablet. Lacunas não provam queda nem autonomia. Sem a flag, monitoramento não inicia e dados existentes ficam preservados. Privacidade e reversão em [instalação Android](docs/installation.md#sagi-local-offline-no-termux).

## Interações

- Toque ou mova o dedo para piscar ou acompanhar o toque.
- Toque duas vezes para alternar tela cheia, se permitido.
- Deslize para cima para abrir painel; toque na Sagi no canto para voltar.
- Deslize à esquerda ou pressione `/` para abrir texto; Enter envia e Esc cancela.
- Segure por 0,6 segundo para ativar voz. Na primeira vez, leia o aviso de consentimento; segure de novo somente se concordar.
- `H` alterna painel, `V` ativa voz e Esc cancela escuta.

O navegador pode processar áudio em servidores externos ao usar reconhecimento de voz, inclusive no modo Ollama. Voz é opcional; prefira digitar para uma experiência local.

## Testes

Na raiz do projeto:

```bash
node testes/fluxo.cjs
python3 -B -m unittest discover -s testes -v
```

Os testes simulam eventos da interface e respostas da ponte; não usam créditos. Chromium desktop e móvel emulado verificaram `/` e `/index.html`, abertura, recarga, erro 503 e contador 1/2 com flag e ausente sem flag. Fase 3 física confirmou painel, toque, digitação, erro sem modelo e tela cheia por toque duplo nativo. Voz real não validada. Reboot via ADB validou inicialização automática do servidor; Chrome continua manual. Operador relatou recarga sem cabo com painel e contador 2, sem telemetria. Evidências e limites em [Fase 3](docs/architecture.md#fase-3).

## Documentação

- [Instalação Android do homelab](docs/installation.md)
- [Homelab mínimo e comandos](docs/homelab.md)
- [Diagnóstico e reversão](docs/troubleshooting.md)
- [Arquitetura e limites](docs/architecture.md)
- [Direção de arte](docs/01-personagem.md)
- [Plano para M8_4G](docs/02-homelab.md)
- [Assistente e provedores](docs/03-assistente.md)
- [Dispositivos](docs/04-dispositivos.md)
- [Publicação](docs/publicacao.md)
- [Diagnóstico de hardware](docs/hardware.md)
- [Contribuição](CONTRIBUTING.md)
- [Segurança e privacidade](SECURITY.md)
- [Histórico de mudanças](CHANGELOG.md)

Código e documentação sob licença MIT, conforme [LICENSE](LICENSE). O conceito visual foi gerado com IA e redesenhado em SVG; pesos de modelos não são distribuídos.
