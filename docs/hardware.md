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

## Medições da Sagi em execução

Na Fase 3 de 25/12/2026, Python RSS foi 27208 KiB aos 12 s; aos 9 min 24 s, 7152 KiB e 1 s de CPU acumulada. Processo principal Chrome aos 9 min 12 s: 170576 KiB RSS e 45 s de CPU, sem subprocessos. `MemAvailable` caiu de 719568 para 568316 KiB. Bateria USB marcou 23%, com temperaturas 39,8 °C e 40,9 °C em duas amostras. Não são medidas de autonomia nem atribuem consumo total à Sagi. Rotina de animação registrou 20 fps numa amostra, não quadros do display. Mais contexto em [Fase 3](architecture.md#fase-3).

## Reversão

Nenhuma alteração de configuração ou instalação é feita; não há reversão necessária. Para encerrar o acesso USB, desconecte o cabo e desative a depuração USB nas opções do desenvolvedor.
