# Sagi · Projeto Sagitário

Sagi é uma companhia pessoal de IA com avatar digital expressivo e infraestrutura auto-hospedada planejada. Integração entre dispositivos também é plano futuro, não funcionalidade disponível nesta versão. A versão 0.3 oferece personagem geométrica animada, interação por gestos e texto e uma ponte Python para provedores de respostas. O modo offline permite explorar a interface sem instalar dependências.

![Sagi com olhos assimétricos, rosto de polígonos e flecha de Sagitário](arte/sagi.png)

## Começar

Para abrir offline, sem servidor, execute `xdg-open index.html` no Linux ou abra o arquivo `index.html` diretamente no navegador. Os comandos “abrir painel”, “volta”, “dorme” e “acorda” funcionam sem modelo. Para conversar com um modelo, execute a ponte no aparelho escolhido e abra `http://127.0.0.1:8765` no mesmo aparelho:

| Modo | Comando | Requisitos |
| --- | --- | --- |
| OpenRouter | `python3 sagi.py openrouter` | Python 3.10+, internet e chave configurada localmente |
| Ollama | `python3 sagi.py ollama` | Python 3.10+ e Ollama acessível no Acer |
| Codex CLI | `python3 sagi.py codex` | Python 3.10+, Codex CLI autenticado e confirmação no terminal |

A ponte usa a biblioteca padrão do Python. Não coloque chaves no código, HTML, histórico de shell ou Git. Consulte [docs/03-assistente.md](docs/03-assistente.md) antes de configurar um provedor.

Cada processo usa um único provedor. A Sagi não troca de serviço ao falhar. Cada pergunta é independente e não há histórico persistente. No tablet, `offline --estado-local` registra apenas inicializações bem-sucedidas do servidor em `~/.local/share/sagi/estado.sqlite3`; o painel mostra o contador na linha Servidor da Sagi. O banco privado não guarda conversas. Para iniciar manualmente: `python -I -B sagi.py offline --estado-local`; sem a flag, não grava estado. As instruções de recuperação e limites estão em [instalação Android](docs/installation.md#sagi-local-offline-no-termux). As respostas aparecem em legenda. A versão não inclui voz sintetizada, monitoramento do sistema, acesso a arquivos, pareamento ou controle de dispositivos.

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

Os testes simulam eventos da interface e respostas da ponte; não usam créditos. Chromium via Playwright passou em desktop 1366x768 e móvel emulado 390x844, com `file`, `/` e `/index.html` e provedor fictício. Testes físicos da Sagi, voz real e provedores reais continuam pendentes; consulte [arquitetura e validação](docs/architecture.md).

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
