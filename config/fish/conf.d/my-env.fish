# Homebrew on Apple Silicon / Intel, including shells launched outside Terminal.
if not type -q brew
    for brew_bin in /opt/homebrew/bin/brew /usr/local/bin/brew
        if test -x $brew_bin
            $brew_bin shellenv | source
            break
        end
    end
end
fish_add_path --path $HOME/.local/bin $HOME/.docker/bin

if status is-interactive
    if type -q mise
        mise activate fish | source
    end
    if type -q direnv
        direnv hook fish | source
    end
    if type -q zoxide
        zoxide init fish | source
    end
end

if status is-interactive
    set -g fish_greeting

    # eza aliases
    alias ls='eza'
    alias ll='eza -l'
    alias la='eza -la'
    alias lt='eza --tree'

    # git abbreviations
    abbr -a ga 'git add'
    abbr -a gc 'git commit'
    abbr -a gp 'git push'
    abbr -a gpl 'git pull'
    abbr -a gs 'git status'
    abbr -a gd 'git diff'
    abbr -a gco 'git checkout'
    abbr -a gb 'git branch'
    abbr -a gl 'git log'
    abbr -a gm 'git merge'
end

if status is-interactive; and type -q starship
    starship init fish | source
end
