# Sagi ↗

Sagi é uma assistente pessoal em desenvolvimento. Ela tem uma personagem animada que vive no tablet e foi pensada para acompanhar você em outros dispositivos, ajudar com tarefas e lembrar do que foi feito.

<p align="center">
  <img src="docs/imagens/sagi.png" width="30%" alt="Avatar geométrico da Sagi">
  <img src="docs/imagens/comando.png" width="30%" alt="Sagi recebendo um comando">
  <img src="docs/imagens/homelab.png" width="30%" alt="Painel da Sagi">
</p>

As capturas foram feitas em Chromium. Os números do painel nas imagens são simulados.

## O que a Sagi já faz

- Aparece animada no navegador e reage ao toque ou ponteiro.
- Abre o painel com gestos ou com o comando `abrir painel`.
- Executa comandos locais simples, como `voltar`, `dorme` e `acorda`.
- Pode receber perguntas por texto e encaminhá-las ao provedor configurado.
- Pode tentar reconhecer voz no navegador mediante autorização. O navegador pode enviar áudio a um serviço externo.
- Mostra métricas locais quando o servidor está configurado para coletá-las.

A interface e os comandos locais funcionam sem internet. Para conversar com um modelo, é preciso iniciar o servidor e configurar um provedor disponível. Voz real e provedores com contas reais ainda precisam de validação no tablet.

## Experimente agora

1. Baixe o projeto em **Code → Download ZIP** e extraia o arquivo.
2. Abra `index.html` no navegador.
3. Deslize para cima para abrir o painel. No computador, pressione `H`.
4. Toque na Sagi no canto para voltar.

Essa demonstração funciona sem instalar um modelo de IA. Deslize para a esquerda ou pressione `/` para digitar um comando local.

Para instalar no tablet e iniciar os serviços, siga o [guia de instalação](docs/installation.md). O [guia de provedores](docs/03-assistente.md) explica como testar OpenRouter, Ollama e Codex CLI. Disponibilidade, limites e custos dependem do provedor e da conta.

## A Sagi em vários dispositivos

O tablet é a casa principal da Sagi. A ideia é que ela também acompanhe você no notebook e, futuramente, em outros aparelhos, mantendo uma experiência reconhecível e lembrando o que foi feito.

| Dispositivo | Situação atual |
| --- | --- |
| Tablet Android | Interface e servidor local testados no M8_4G. Algumas etapas de instalação ainda são manuais. |
| Notebook Linux | A interface pode ser aberta no navegador. Avatar sobre o desktop e pareamento estão planejados. |
| Outros dispositivos | Planejados. Compatibilidade e instalação ainda precisam ser avaliadas. |

O tablet pode funcionar com o notebook desligado. A conexão entre aparelhos ainda não está implementada.

## O que queremos que ela faça

A Sagi está sendo construída para ajudar com tarefas cotidianas. Entre os objetivos estão pesquisar no navegador, abrir aplicativos e arquivos, conversar por voz e executar tarefas no dispositivo autorizado.

Exemplos do que queremos tornar possível:

- “Sagi, abra o navegador e pesquise este assunto.”
- “Abra o aplicativo de notas no notebook.”
- “Encontre aquele arquivo e me diga onde ele está.”
- “O que fizemos ontem?”

Esses exemplos são objetivos do projeto. Ações no navegador e em aplicativos, controle de tela e memória de conversas ou tarefas ainda não estão implementados. As capacidades dependerão das permissões e dos limites de cada sistema.

A Sagi deve mostrar o que está fazendo e permitir que você autorize e interrompa ações nos seus dispositivos.

## Conversa e privacidade

Hoje existem modos para OpenRouter, Ollama e Codex CLI. A escolha é feita ao iniciar o servidor. Perguntas enviadas ao OpenRouter ou ao Codex usam serviços externos. O Ollama usa um serviço local na máquina em que está instalado.

O banco local atual guarda inicializações e métricas opcionais. Ele ainda não guarda conversas nem histórico de tarefas. Não coloque chaves, gravações ou dados pessoais no repositório.

## Próximos passos

- Simplificar a instalação e a configuração.
- Ampliar a escolha de modelos e provedores.
- Criar memória e histórico de atividades.
- Desenvolver voz e escuta em português.
- Parear o tablet ao notebook e exibir a Sagi no desktop.
- Permitir ações em aplicativos e arquivos com autorização.

## Para desenvolver

A interface usa HTML, CSS e JavaScript. O servidor usa Python e sua biblioteca padrão. Para executar os testes na raiz do projeto:

```bash
node testes/fluxo.cjs
python3 -B -m unittest discover -s testes -v
```

Os testes simulam provedores e interações. Consulte as [validações no tablet](docs/hardware.md#validação-física-do-monitoramento) para conhecer o que já foi testado fisicamente.

- [Arquitetura e limitações](docs/architecture.md)
- [Instalação e reversão](docs/installation.md)
- [Homelab](docs/homelab.md)
- [Planos para outros dispositivos](docs/04-dispositivos.md)
- [Contribuição](CONTRIBUTING.md) e [segurança](SECURITY.md)
- [Histórico de mudanças](CHANGELOG.md)

O código e a documentação estão sob a [licença MIT](LICENSE). As artes possuem suas próprias considerações de origem e direitos.
