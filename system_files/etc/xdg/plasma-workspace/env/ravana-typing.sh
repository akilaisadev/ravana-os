# Older apps need to be told who helps with typing. Only for people who use it (see ravana-typing).
[ -e "${XDG_CONFIG_HOME:-$HOME/.config}/ravana-typing" ] || /usr/local/bin/ravana-typing --first-start
if grep -qs '^InputMethod=.*[Ff]citx' "${XDG_CONFIG_HOME:-$HOME/.config}/kwinrc"; then
    export XMODIFIERS=@im=fcitx
fi
