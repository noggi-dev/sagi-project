# Diagnóstico de hardware

## Coleta local

Execute `python3 scripts/diagnostico.py` com ADB disponível. Se mais de um dispositivo aparecer, selecione explicitamente com `python3 scripts/diagnostico.py --transport-id ID`. O script aceita somente o tablet `M8_4G` autorizado por USB e confirma novamente `ro.product.model` pelo transporte selecionado. Sem alvo USB autorizado, com modelo diferente ou seleção inválida, bloqueia o relatório. Não use serial como seletor.

A consulta é somente leitura. A listagem `adb devices -l` fica apenas em memória; cada comando de shell usa `adb -t ID`. O script não imprime nem grava serial, nome pessoal, rede, chave, resposta bruta, dump ou arquivo local privado. Só mostra campos escolhidos. Não oferece REPL nem altera configurações. Erros não exibem mensagens de ADB nem saída do aparelho. Se uma consulta falhar ou não trouxer valor permitido, o relatório informa `indisponível`.

## Medições de referência

Medições coletadas via ADB e ferramentas locais em 25/12/2026, antes de instalar programas. Os valores variam ao longo do uso. A ABI `arm64-v8a` confirma suporte a ARM64.

- **Host:** Acer Aspire A515-45; Debian GNU/Linux 13 trixie, x86_64; kernel `6.12.115+deb13.1-amd64`; memória total `11581356 KiB`; SSD `476,9 GiB`; ADB `1.0.41`, `34.0.5-debian`.
- **Tablet:** Multilaser `M8_4G`; Android 13, SDK 33, patch `2025-08-05`; kernel `4.19.191 aarch64`; SoC `MT6762` (Mediatek), hardware `mt8768`, plataforma `mt6765`; 8 CPUs `0xd03`; ABIs `arm64-v8a,armeabi-v7a,armeabi`; tela `800x1280`.
- **Memória:** total `1850784 KiB`, disponível `794488 KiB`; swap total `1388084 KiB`, livre `897260 KiB`.
- **Armazenamento:** `/data`, total `24095712 KiB`, disponível `17945248 KiB`; capacidade nominal `32 GB`.
- **Bateria:** nível `14%`, carregando por USB, health `2`, `3838 mV`, `38,1 °C`.
- **Limites:** `low_ram=true`; Doze leve e profundo habilitados e `ACTIVE` enquanto carregava; economia `0`; `max_cached_processes=32`; `background_settle_time=60000`.
- **Segurança:** `no_install_unknown_sources` relatado pelo sistema. Isso não permite inferir efetividade para shell.
- **Programas:** Chrome `158.0.8127.107`; WebView `159.0.8154.107`. Antes da instalação manual, Termux e Termux:Boot ausentes. Em 25/12/2026, instalações manuais confirmadas: Termux `com.termux` 0.118.3 (code 1002) e Termux:Boot `com.termux.boot` 0.8.1 (code 1000). Ambos `stopped=false`, bucket 10 e `RUN_ANY_BACKGROUND=allow`; isso não comprova inicialização no boot. ADB recusou duas instalações, inclusive desbloqueado e sem aviso, com `INSTALL_FAILED_VERIFICATION_FAILURE: Install not allowed (-22)`; causa desconhecida.


## Segunda coleta pelo script

Saída coletada antes da instalação manual dos apps; estado atual de instalação consta na seção anterior.

Saída capturada diretamente do tablet via ADB em 25/12/2026. Valores voláteis refletem o momento da coleta. Nenhuma configuração foi alterada.

- Fabricante `Multilaser`; modelo `M8_4G`; SoC `MT6762`; ABI `arm64-v8a,armeabi-v7a,armeabi`.
- Android `13`; patch `2025-08-05`; `low_ram=true`; kernel `4.19.191 aarch64`.
- Memória: total `1850784 KiB`; disponível `769796 KiB`.
- `/data`: total `24095712 KiB`; usado `6103892 KiB`; disponível `17945224 KiB`.
- Bateria: nível `17%`; temperatura `37,6 °C`; status `2`; USB powered `true`.
- Doze: `mLightEnabled=true`; `mDeepEnabled=true`; `mState=ACTIVE`.
- Economia de energia `0`; Termux `absent`; Termux:Boot `absent`.

O relatório atual pode divergir desta referência. A coleta não instala nem remove programas.

## Validação física do monitoramento

Em 26/12/2026, antes da migração, usuário confirmou indicador 2 e bateria 61% após ausência do notebook, sem saber tempo em carga. Na reconexão USB, servidor anterior estava ativo havia 22 h 14 min 50 s; processo Python RSS 6948 KiB e CPU acumulada 7 s; HTTP 200, contador 2, bateria 59% e 39,2 °C. Durante USB, temperatura chegou a 43 °C; desconectado para resfriar, sem atribuição causal. Termux não acessou três sensores sysfs. Termux:API 0.54.1 e CLI `termux-api` foram instalados; `termux-battery-status` confirmou 59%, `CHARGING`, 42,9 °C.

Servidor commit `98bfc22` foi transferido para `~/sagi-98bfc22`; ZIP SHA-256 `b2f15483210a020c79a03889863bda13cf0d6952677897f5976142fc5ce7c70e` conferido. Cópia privada pré-migração `estado-anterior.sqlite3` comparada nessa pasta; `~/sagi-5e2208da37` preservada. Inicializador anterior desativado, novo ativado pelos `tablet.sh`; servidor reiniciado de forma controlada e novo `~/.termux/boot/90-sagi` chamado manualmente, sem reiniciar Android. Contador avançou de 2 para 3, como esperado; isso não comprova reboot novo.

No Chrome físico, `/` e `/index.html` retornaram HTTP 200. Painel abriu por texto e deslize; histórico abriu e retornou ao avatar. Painel mostrou 3 inicializações, 59%, carregando e 40,0 °C às 13:34:29. Aos 71 s no painel, Python usava 16,6 MiB RSS e 1,0 s de CPU acumulada. Sem conta ou encaminhamentos restantes. A segunda amostra automática veio 300 s depois, com a mesma inicialização 3, 59% de bateria em carga, 40,7 °C, 17.108 KiB de memória residente do Python e 1,27 s de CPU acumulada. A rota `/metrics` sem sessão respondeu HTTP 403. Duas amostras durante a carga não medem autonomia.

Chromium no notebook passou em 1366×768, 390×844, 320×568 e 533×725: `file`, sem flag, Ollama sem modelo invocado, `/`, `/index.html`, histórico, abertura por teclado/toque, estado vazio, erro e recuperação. `node testes/fluxo.cjs` e 27 testes Python passaram. Esses resultados não demonstram inteligência, disponibilidade futura ou recuperação automática.

## Medições da Sagi em execução

Na Fase 3 de 25/12/2026, Python RSS foi 27208 KiB aos 12 s; aos 9 min 24 s, 7152 KiB e 1 s de CPU acumulada. Processo principal Chrome aos 9 min 12 s: 170576 KiB RSS e 45 s de CPU, sem subprocessos. `MemAvailable` caiu de 719568 para 568316 KiB. Bateria USB marcou 23%, com temperaturas 39,8 °C e 40,9 °C em duas amostras. Não são medidas de autonomia nem atribuem consumo total à Sagi. Rotina de animação registrou 20 fps numa amostra, não quadros do display. Mais contexto em [Fase 3](architecture.md#fase-3).

## Diagnóstico autorizado posterior

Em 26/12/2026, nova sessão ADB autorizada encontrou dispositivo conectado. Diagnóstico somente leitura reportou bateria em 65%, temperatura de 34,5 °C e memória disponível de 646888 KiB (total 1850784 KiB). São leituras instantâneas de hardware; não medem CPU, Chrome, memória de processo, fluidez nem comportamento com tela apagada nesta revisão.

Foi autorizada cópia offline privada para prévia na porta 8767, preservando a instância da porta 8765, banco e inicializador de boot. Deploy não foi realizado: foco/prontidão do terminal não foram confirmados e NotificationShade/tela preta bloquearam a tentativa. Nenhuma conclusão sobre instalação ou execução dessa cópia; ver [instalação](installation.md).

## Reversão

Nenhuma alteração de configuração ou instalação é feita; não há reversão necessária. Para encerrar o acesso USB, desconecte o cabo e desative a depuração USB nas opções do desenvolvedor.
