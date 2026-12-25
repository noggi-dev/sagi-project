#!/data/data/com.termux/files/usr/bin/bash
set -eu

fail() { printf '%s\n' "$*" >&2; exit 1; }
[ "$#" -eq 1 ] || fail 'Uso: bash tablet.sh ativar|desativar'
command=$1
[ "$command" = ativar ] || [ "$command" = desativar ] || fail 'Uso: bash tablet.sh ativar|desativar'
case "${PREFIX-}" in */data/data/com.termux/files/usr|/data/data/com.termux/files/usr) ;; *) fail 'Execute no Termux.' ;; esac
[ -n "${HOME-}" ] && [ -d "$HOME" ] || fail 'HOME privado inválido.'
home=$(cd -P -- "$HOME" && pwd) || fail 'HOME privado inválido.'
termux_home=$(cd -P -- "${PREFIX%/usr}/home" 2>/dev/null && pwd) || fail 'Pasta privada do Termux inválida.'
case "$home" in "$termux_home"|"$termux_home"/*) ;; *) fail 'HOME não está abaixo da pasta privada do Termux.' ;; esac
root=$(cd -P -- "$(dirname -- "$0")" && pwd) || fail 'Pasta Sagi inválida.'
case "$root" in "$home"/*) ;; *) fail 'Sagi deve ficar abaixo do HOME privado.' ;; esac
case "$root" in *[!a-zA-Z0-9_./-]*) fail 'Caminho Sagi contém caracteres não permitidos.' ;; esac
[ -f "$root/index.html" ] && [ ! -L "$root/index.html" ] || fail 'index.html deve ser arquivo regular, sem link.'
[ -f "$root/sagi.py" ] && [ ! -L "$root/sagi.py" ] || fail 'sagi.py deve ser arquivo regular, sem link.'
termux="$home/.termux"
boot="$termux/boot"
if [ -e "$termux" ] || [ -L "$termux" ]; then
    [ -d "$termux" ] && [ ! -L "$termux" ] || fail '.termux não pode ser link nem arquivo irregular.'
else
    mkdir -- "$termux" || fail 'Não foi possível criar .termux.'
fi
expected=$(mktemp "$termux/.90-sagi.expected.XXXXXX") || fail 'Não foi possível preparar validação.'
trap 'rm -f -- "$expected"' EXIT
umask 077
printf '#!/data/data/com.termux/files/usr/bin/sh\nexec python -I -B '\''%s/sagi.py'\'' offline --estado-local\n' "$root" > "$expected"
if [ "$command" = ativar ]; then
    if [ -e "$boot" ] || [ -L "$boot" ]; then
        [ -d "$boot" ] && [ ! -L "$boot" ] || fail 'Pasta boot não pode ser link nem arquivo irregular.'
    else
        mkdir -- "$boot" || fail 'Não foi possível criar pasta boot.'
    fi
    target="$boot/90-sagi"
    if [ -e "$target" ] || [ -L "$target" ]; then
        [ -f "$target" ] && [ ! -L "$target" ] && cmp -s -- "$expected" "$target" || fail '90-sagi já existe e não corresponde; nada foi alterado.'
        printf 'Boot já configurado para esta pasta Sagi.\n'
        exit 0
    fi
    cp -- "$expected" "$target" || fail 'Não foi possível criar 90-sagi.'
    chmod 700 "$target" || fail 'Não foi possível proteger 90-sagi.'
    printf 'Boot configurado. Termux:Boot inicia Sagi após reiniciar; servidor não iniciado agora.\n'
else
    [ ! -L "$boot" ] || fail 'Pasta boot não pode ser link; nada foi alterado.'
    [ -d "$boot" ] || { printf 'Boot já desativado.\n'; exit 0; }
    target="$boot/90-sagi"
    [ -e "$target" ] || { printf 'Boot já desativado.\n'; exit 0; }
    [ -f "$target" ] && [ ! -L "$target" ] && cmp -s -- "$expected" "$target" || fail '90-sagi não corresponde a esta pasta Sagi; nada foi alterado.'
    saved_dir=$(mktemp -d "$termux/sagi-boot-disabled.XXXXXX") || fail 'Não foi possível criar destino privado.'
    mv -- "$target" "$saved_dir/90-sagi" || { rmdir -- "$saved_dir"; fail 'Não foi possível guardar o script fora de boot.'; }
    printf 'Boot desativado. Script guardado em %s/90-sagi; restaure com mv -- %s/90-sagi %s\n' "$saved_dir" "$saved_dir" "$target"
fi
