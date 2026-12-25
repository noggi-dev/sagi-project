# Diagnóstico de hardware

## Coleta local

Execute `python3 scripts/diagnostico.py` com ADB disponível. Se mais de um dispositivo aparecer, selecione explicitamente com `python3 scripts/diagnostico.py --transport-id ID`. O script aceita somente o tablet `M8_4G` autorizado por USB e confirma novamente `ro.product.model` pelo transporte selecionado. Sem alvo USB autorizado, com modelo diferente ou seleção inválida, bloqueia o relatório. Não use serial como seletor.

A consulta é somente leitura. A listagem `adb devices -l` fica apenas em memória; cada comando de shell usa `adb -t ID`. O script não imprime nem grava serial, nome pessoal, rede, chave, resposta bruta, dump ou arquivo local privado. Só mostra campos escolhidos. Não oferece REPL nem altera configurações. Erros não exibem mensagens de ADB nem saída do aparelho. Se uma consulta falhar ou não trouxer valor permitido, o relatório informa `indisponível`.

## Referência coletada ao vivo

Saída capturada diretamente do tablet via ADB em 25/12/2026. Valores voláteis refletem o momento da coleta. Nenhuma configuração foi alterada.

- Fabricante `Multilaser`; modelo `M8_4G`; SoC `MT6762`; ABI `arm64-v8a,armeabi-v7a,armeabi`.
- Android `13`; patch `2025-08-05`; `low_ram=true`; kernel `4.19.191 aarch64`.
- Memória: total `1850784 KiB`; disponível `769796 KiB`.
- `/data`: total `24095712 KiB`; usado `6103892 KiB`; disponível `17945224 KiB`.
- Bateria: nível `17%`; temperatura `37,6 °C`; status `2`; USB powered `true`.
- Doze: `mLightEnabled=true`; `mDeepEnabled=true`; `mState=ACTIVE`.
- Economia de energia `0`; Termux `absent`; Termux:Boot `absent`.

O relatório atual pode divergir desta referência. A coleta não instala nem remove programas.

## Reversão

Nenhuma alteração de configuração ou instalação é feita; não há reversão necessária. Para remover o utilitário, apague `scripts/diagnostico.py`, `testes/test_diagnostico.py` e esta documentação, e reverta as referências em README e changelog.
