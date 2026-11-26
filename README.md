# My-Env

macOSの開発環境と、実機のfish + Starshipの使い心地を別端末へ移すためのリポジトリ。
Homebrew Bundleでツール、miseでNode / Python、設定ファイルでシェルを管理します。

## 新規端末のセットアップ

1. `xcode-select --install` を実行し、Command Line Toolsの導入完了を待つ。
2. [Homebrew公式手順](https://brew.sh/)でHomebrewを導入する。
3. cloneしたリポジトリで内容を確認して実行する。

```sh
# インストール・設定変更なしで予定を確認
./bootstrap.sh --dry-run

# 基本CLI、fish / zsh、Starship、mise、iTerm2、Nerd Font
./bootstrap.sh

# 追加アプリと、明示的に選んだエディタ・基本拡張
./bootstrap.sh --full --editor=code
# --editor=cursor / --editor=windsurf も選択可能

# 実機由来の追加拡張、Pythonライブラリ、npmツールも必要な場合
./bootstrap.sh --full --editor=code --extra-extensions --with-python --with-npm
```

`--editor`の既定は`none`。CLIを自動選択せず、指定したエディタだけを導入・設定します。
会社配布の既存アプリがある場合は先にBrewfileを調整してください。
既存アプリとHomebrewが衝突する場合は強制上書きしません。

通常は `brew bundle --no-upgrade`、更新するときだけ `--upgrade` を指定します。
ただし依存関係上必要な更新は発生し得ます。Brewfileは厳密なバージョンロックではありません。
[Homebrew Bundleの仕様](https://docs.brew.sh/Brew-Bundle-and-Brewfile)を参照してください。
エディタの導入は選択時に `brew install --cask` を使用します。

旧入口の `sh Run-Light.sh` / `sh Run-Full.sh` も同じセットアップを呼び出します。
実行元ディレクトリに依存せず、Apple Silicon / IntelのHomebrewに対応します。

## ランタイムと既存端末

`.mise.toml`で **Node 24.22.1 / Python 3.12.13** を指定します。
実機にインストール済みと確認できた版であり、最新リリースを意味しません。
新規端末には同じ内容を `~/.config/mise/conf.d/my-env.toml` にコピーし、他のディレクトリでも使えるようにします。
プロジェクト独自のmise設定はプロジェクト側で管理してください。
[グローバル設定の仕様](https://mise.jdx.dev/configuration.html)を参照してください。

**既存nodenv / pyenvのディレクトリ・初期化設定、他のmise設定を検出すると、通常セットアップは変更前に停止します。**
自動削除や同時activateは行いません。コメント内の記載も保守的に検出します。
`--dry-run`は移行前でも実行できますが、通常実行の成功を保証しません。
移行する場合は [既存端末の移行手順](docs/runtime-migration.md) を確認してください。

## 構成

| ファイル | 内容 |
| --- | --- |
| `bootstrap.sh` / `scripts/setup.sh` | 共通のセットアップ入口と実装 |
| `Brewfile` | mise、uv、direnv、ripgrep、fd、fzf、zoxide、シェルなど |
| `Brewfile.full` | Docker、PowerShell、開発CLI、ブラウザなど |
| `Brewfile.optional` | apfel、dump1090-fa、非推奨speedtest-cli。自動導入対象外 |
| `.mise.toml` | Node / Pythonの唯一のバージョン定義 |
| `config/fish/` | ezaエイリアス・Git略語・ayuテーマ・miseなどの初期化 |
| `config/zsh/` | mise・direnv・zoxide・Starship・ezaの初期化 |
| `config/starship.toml` | 実機のGruvbox系プロンプト |
| `editors/extensions.txt` | VS Code / Cursor / Windsurfの共通基本拡張 |
| `editors/extensions-extra.txt` | 実機由来の追加拡張。Veturは基本セットのVue.volarへ置換 |
| `requirements.txt` | 文書・画像処理などの任意Pythonライブラリ7件 |
| `manifests/npm.txt` | 任意のclasp / corepack |
| `manifests/mac-snapshot.json` | 2026-11-27の実機記録。再導入用ロックではない |

Python依存は原則各プロジェクトでuv等を使って管理します。
`--with-python`だけは共通補助ツールとして `~/.local/share/my-env/venv` に分離します。
例: `~/.local/share/my-env/venv/bin/python script.py`。
`--with-npm`はmiseで指定したNode配下に入れます。別バージョンのNodeを選ぶとツールも別管理です。
Renovateのrecommended設定を使用し、固定したPython依存を更新対象にしています。

## 設定と復元

新しいターミナルで `fish` を起動し、iTerm2のフォントに **UDEV Gothic NF** を選びます。
ログインシェル変更とiTerm2設定のインポートは自動実行しません。

```sh
bash scripts/install-config.sh --dry-run
bash scripts/install-config.sh
./install-editor-extensions.sh --editor=cursor --extra --dry-run
python3 scripts/audit.py
python3 -m unittest discover -s tests -v
```

設定はコピー方式。fishは専用の `conf.d/my-env*.fish`、zshは管理ファイルのsource行を追加します。
既存の `config.fish` / `.zshrc` は保持し、zshのsource行を重複追加しません。
既存のfish設定は後から読み込まれるため、管理設定を上書きすることがあります。

変更する既存ファイルは `~/.local/state/my-env/backups/<日時-PID>/` に保存します。
復元はバックアップから元の場所へコピーし、新規作成した管理ファイルとsource行は削除してください。
`XDG_CONFIG_HOME` / `XDG_DATA_HOME` / `XDG_STATE_HOME` / `ZDOTDIR`に対応します。
独自のmise設定パスを指定している端末は手動移行が必要です。

秘密情報・SSH鍵・AWS設定・シェル履歴・Git個人情報・fish universal変数・ログイン状態はコピーしません。
Claude / Kiro CLIはPATHのみ準備し、導入・認証は個別に行います。
Fisherは追加プラグインがなかったため自動導入しません。
旧iTerm2 plistは資料として保持し、自動適用しません。
実機調査の結果は [差分レポート](docs/environment-diff.md) を参照してください。
