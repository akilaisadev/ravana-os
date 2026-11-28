# Ravana OS dev shell defaults (safe for non-interactive shells)
case "$-" in
    *i*)
        export PATH="/usr/local/bin:$PATH"
        if command -v nvim >/dev/null 2>&1; then
            export EDITOR="nvim"
            export VISUAL="nvim"
        fi
        if [ -n "${BASH_VERSION:-}" ] && command -v starship >/dev/null 2>&1; then
            eval "$(starship init bash)"
        fi
        ;;
esac
