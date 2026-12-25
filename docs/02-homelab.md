# 02 · Plano do M8_4G

O aparelho informado usa Android 13, 2 GB de RAM e 32 GB de armazenamento total. Ainda faltam a quantidade de espaço livre, a arquitetura do processador, a versão do navegador e a atualização de segurança. O nome M8_4G sozinho não confirma a variante.

## Distribuição inicial

| Local | Responsabilidade proposta |
| --- | --- |
| Tablet | Renderizar a Sagi, receber gestos, exibir o painel e, se estável, hospedar um pequeno serviço local de estado |
| Notebook temporário ou serviço gratuito | Rodar o modelo conversacional e assumir o processamento de voz mais pesado |
| Aplicativo no notebook, na fase 4 | Exibir a Sagi, validar permissões e executar as ações aprovadas |

Com 2 GB compartilhados pelo Android, navegador e demais aplicativos, a primeira meta é manter a personagem responsiva. Não reservar espaço para pesos de modelos antes de medir a memória disponível. Para usar o tablet sem ligar o notebook, testar o OpenRouter gratuito pela ponte local descrita na [fase 3](03-assistente.md). Modelos locais pequenos podem ser avaliados depois.

## Ensaio sem alterar o sistema

1. Manter o Android original e registrar versão do navegador, espaço livre, data do patch e condição da bateria. Fazer backup antes de mudanças no sistema. Não divulgar números de série ou contas.
2. Abrir a prévia, alternar a tela cheia, tocar, deslizar e voltar dez vezes em cada orientação. A frequência mostrada é da execução da rotina de animação, limitada deliberadamente no modo compacto. Não representa os quadros efetivamente exibidos pela tela.
3. Em uma próxima etapa, iniciar um único serviço local de teste que informe a hora de inicialização e seu estado. Limitar o primeiro teste ao próprio tablet. Comparar o horário de início antes e depois do repouso. O Android pode restringir processamento e rede com a tela apagada.
4. Testar a passagem do modo avião para Wi-Fi com dados fictícios. Verificar se a Sagi continua respondendo a gestos sem internet e se o serviço se recupera. Testar a reinicialização separadamente.
5. Se o Android suspender o serviço, manter a personagem no tablet e transferir o serviço para um equipamento disponível na rede privada. Não expor a administração do homelab diretamente à internet.

| Ensaio | Duração | Travou ou recarregou? | O serviço voltou sozinho? |
| --- | --- | --- | --- |
| Personagem em primeiro plano | 20 min | A testar | Não se aplica |
| Serviço e tela ligada | 30 min | A testar | A testar |
| Repouso fora do carregador | 1 h | A testar | A testar |
| Wi-Fi reconectado | 3 ciclos | A testar | A testar |
| Reinício | 2 ciclos | A testar | A testar |

## Próximo painel real

Exibir a última verificação de cada serviço, tempo de atividade, falhas e espaço livre somente quando o serviço do aparelho puder fornecer esses dados. Se perder contato, indicar “desconectado” e a hora da última atualização. Exigir confirmação para desligar ou reiniciar serviços.

[Restrições do Android em repouso](https://developer.android.com/training/monitoring-device-state/doze-standby)
