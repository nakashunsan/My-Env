# 実機と旧My-Envの差分（2026-11-27）

このレポートは読み取り専用の実機調査に基づきます。このMacへの更新・設定適用は実行していません。

## PR #116との統合方針

mise統一・複数エディタ対応を採用し、fish / Starship・設定バックアップ・dry-runを追加しました。
実機にあるnodenv / pyenvは新規導入対象から外し、既存端末には手動移行のガードを設けています。
Nodeは24.22.1、Pythonは3.12.13を `.mise.toml` で管理します。
VS Code拡張の実機29件は調査記録であり、最終構成は共通12件＋追加セットです。VeturはVue.volarへ置換しました。
下記の実機調査一覧には、初回調査時点の比較を残しています。最終導入対象は各Brewfileを参照してください。

## シェルと依存管理

| 項目 | 旧My-Env | 実機と今回の反映 |
| --- | --- | --- |
| シェル | YADR + zsh | fish + Starship設定と最小zsh設定を収録。OSの既定シェルは取得できず未確認 |
| ls代替 | exa | eza |
| Node | 10.1.0 | globalは24.0.0、24.18.0 / 24.22.1も導入済み。移行先は24.22.1 |
| Python | 3.6.3 / 3.7.3 | 3.12.13 |
| Homebrew | Ruby版installer・重複リスト | 公式導入手順 + 正式なBrewfile構文に統一 |
| Docker Cask | docker | docker-desktop |
| PowerShell | 旧Caskと固定パス | Formulaのpowershell、コマンドはpwsh |
| フォント | Ricty生成 | 実機のUDEV Gothic NF、追加2種類 |
| Python依存 | 大量の推移依存・旧Jupyter/Slack関連 | 実機の直接依存7件、専用venvへ |
| VS Code拡張 | 2リストが不一致 | 標準プロファイルの登録29件を調査、共通・追加リストへ整理 |

インストール記録の `powershell` Caskは現行Homebrewで解決できず、`brew list --cask --versions` が失敗しました。
Formula版は既に存在します。旧Caskの削除は実行していません。
`speedtest-cli` は実機のHomebrewメタデータでdeprecatedのため任意導入へ移動しました。
Homebrewの推移依存ライブラリは自動解決に任せ、直接導入するツールだけを定義しています。

## Brewfileの差分

旧BrewfileになかったFormula（スクリプトには存在したものも含む）:

`apfel`, `bat`, `dump1090-fa`, `eza`, `fish`, `gh`, `macvim`, `mise`, `pandoc`, `powershell`, `procs`, `starship`

旧Brewfileから明示指定を外したFormula（推移依存、実機にないツール、旧版を含む）:

`autoconf`, `azure-cli`, `brew-file`, `cairo`, `cscope`, `fontconfig`, `fontforge`, `freetype`, `fribidi`, `gdbm`, `gettext`, `giflib`, `glib`, `go`, `graphite2`, `harfbuzz`, `icu4c`, `jpeg`, `libevent`, `libffi`, `libpcap`, `libpng`, `libspiro`, `libtiff`, `libtool`, `libuninameslist`, `lua`, `luajit`, `mas`, `ncurses`, `node`, `oniguruma`, `openssl`, `pango`, `pcre`, `pcre2`, `pixman`, `pkg-config`, `python`, `python@2`, `readline`, `ricty`, `sqlite`, `thefuck`, `todolist`, `winexe`, `xz`


旧アプリのDBeaver / MacDown / OnyX / Divvy、旧Remote Desktop Betaは実機構成にないため自動導入から外しました。
Xcode / Pagesの旧App Store固定版、YADR、旧Go dep / ameshも自動導入から外しました。
必要になった際は個別に追加してください。Chrome / Firefox / Slackは実機に手動導入済みで、Full側に保持しました。

## Homebrew以外で確認したアプリ

1Password、Adobe製品、Amphetamine、Antigravity、Apple Configurator、Blender、ChatGPT、Claude、
Clipy、DB Browser for SQLite、Discord、GarageBand、Keynote、Kiro、Linear、Logic Pro、Minecraft、
NordVPN、Numbers、OBS、Raycast、ScreenBrush、Sequel Ace、VRoid Studio、Windows App、modul8、rekordbox。
これらはインストール元・会社の配布方法・ライセンスが異なるため、自動導入せず移行確認用の一覧にしています。

## iTerm2の表示設定

Starshipに合わせたGruvbox DarkとUDEV Gothic NF 14ptのDynamic Profileを追加しました。
このMacのiTerm2既定フォントはUbuntu Mono Nerd Font 24ptでしたが、移行用には基本構成に含まれるUDEV Gothic NFで統一しています。
既存のiTerm2プロファイルを上書きせず、My-Env (Gruvbox)を選択して使用します。

## 初回導入

Command Line Tools未導入時はmacOSの導入画面を開き、完了後の再実行を案内します。
Homebrew未導入時は公式インストーラーを実行します。導入済みならスキップします。

## 中断からの復旧

実行記録、設定変更前のバックアップ、手編集を保護した復元、再開・復旧コマンドを追加しました。
パッケージ導入は保持し、設定だけを復元します。強制終了後はディスク上の記録から復旧できます。
復旧処理を含むテスト31件を一時HOMEで実施。書き込みエラー・SIGKILL・手編集競合・同時実行を検証しています。

## 検証範囲

構文検査、全プロファイルのdry-run、一時HOMEでの設定導入・再実行・バックアップを検証済みです。
実Macのアップグレード、新規Macへの実インストール、アプリのログインは実行していません。
Homebrewが選ぶ版や業務ネットワークでの取得可否は、移行先で最終確認が必要です。

## 仕様の参照元

- [Homebrew Bundle](https://docs.brew.sh/Brew-Bundle-and-Brewfile)
- [Docker Desktopの現行Cask](https://formulae.brew.sh/cask/docker-desktop)
- [PowerShellの現行Formula](https://formulae.brew.sh/formula/powershell)
- [nodenv](https://github.com/nodenv/nodenv)
- [pyenv](https://github.com/pyenv/pyenv)
