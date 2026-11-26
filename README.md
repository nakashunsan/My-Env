# My-Env

macOSの開発環境と、実機のfish + Starshipの使い心地を別端末へ移すためのリポジトリ。
Homebrew Bundleでツール、miseでNode / Python、設定ファイルでシェルを管理します。

## 新規端末のセットアップ

1. リポジトリを取得する。Gitがまだ使えない端末ではGitHubの「Code → Download ZIP」で取得して展開する。
2. 展開先で `bash bootstrap.sh` を実行する。
3. Command Line Toolsが未導入なら、`xcode-select --install` でmacOSの導入画面が開く。
   画面で導入を完了してから、同じコマンドを再実行する（この段階では終了コード2で停止）。
4. Homebrewが未導入なら [公式インストーラー](https://docs.brew.sh/Installation) を取得して実行する。
   表示に従って確認・必要な管理者認証を行う。その後は自動でパッケージ導入へ進む。

既存のCommand Line Tools / Homebrewは再導入しません。復旧処理にはPython 3.9以上が必要です。
Command Line Tools導入後もPython要件を満たさない場合は案内して停止します。
`--dry-run`では導入画面を開かず、インストーラーもダウンロードしません。
Command Line Toolsがない端末では、Pythonで行う詳細なプレビューは導入後に再実行してください。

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
| `config/iterm2/` | UDEV Gothic NF・Gruvbox配色・fish起動の専用プロファイル |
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

iTerm2の **Profiles → My-Env (Gruvbox)** を開くと、次の表示設定で新しいセッションが起動します。

- フォント: **UDEV Gothic NF 14pt**。ASCII・日本語・Nerd Fontアイコンを同じフォントで表示。
- 配色: **Gruvbox Dark**。Starshipの配色と統一し、OSのライト／ダーク切り替えに左右されない設定。
- シェル: **fish**。アカウントのログインシェルは変更せず、専用プロファイル内で起動。

プロファイルは `~/Library/Application Support/iTerm2/DynamicProfiles/my-env.json` へ配置します。
既存プロファイル・iTerm2の既定設定は変更しません。既に開いているタブではなく、このプロファイルから新しいタブを開いてください。
毎回使う場合は **Settings → Profiles → My-Env (Gruvbox) → Other Actions → Set as Default** を一度選びます。
プロファイルが見つからない場合はiTerm2を再起動してください。

セットアップ済みの端末へ今回の見た目だけ追加する場合:

```sh
git pull --ff-only
bash scripts/install-config.sh --dry-run
bash scripts/install-config.sh
```

フォントが見つからない場合は `brew install --cask font-udev-gothic-nf` を実行し、iTerm2を再起動してください。
`config/iterm2/profile.json` のフォントサイズや配色を編集して、設定導入を再実行することもできます。
iTerm2全体のウィンドウ装飾やタブバーの見た目は変更しません。
[Dynamic Profilesの仕様](https://iterm2.com/documentation-dynamic-profiles.html)を利用しています。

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

## 途中失敗・中断からの復旧

処理順は **事前確認 → パッケージ・ランタイム・拡張導入 → ランタイム動作確認 → 設定反映**。
Node / Pythonの動作確認はランタイム導入直後、任意Python依存は導入後に `pip check` を実行します。
設定反映は全ての導入処理の後です。通常エラー、Ctrl-C、TERM/HUPを検出すると、今回変更した設定を自動復元します。

Command Line Toolsの導入依頼はPythonが使える前なので実行記録の対象外です。
Homebrew導入以降は実行ごとにIDと記録先を表示します。失敗したら、表示されたIDで次を実行してください。

```sh
# 元のオプションを引き継いで再開する（他のオプションとは併用不可）
./bootstrap.sh --resume RUN_ID

# 今回変更した設定を復元して終了する
./bootstrap.sh --recover RUN_ID
```

- 記録は `~/.local/state/my-env/runs/<RUN_ID>/journal.json` に保存します。
  HOME / XDG / ZDOTDIRを変えずに同じユーザーで復旧してください。
- Homebrew本体、パッケージ、ランタイム、拡張、venv、miseのtrust情報は保持します。自動アンインストールや旧版への戻しは行いません。
  記録の `steps` には完了・失敗した工程とコマンドが残ります。失敗工程の内部でも一部導入済みの場合があります。
- 再開は完了フラグだけを信用せず、各パッケージ管理ツールの導入コマンドを再実行して状態を確認します。
  完了済みのHomebrew更新工程は繰り返さず、完了済みBundleの再確認は `--no-upgrade` にします。
  失敗した更新工程は再実行します。未固定のパッケージは再開時に異なる版になる可能性があります。
- 設定は変更前の内容・権限・シンボリックリンクと変更後の内容を先に記録します。
  既存ファイルを復元し、今回新規作成したファイルは削除します。作成したディレクトリは空の場合だけ削除します。
- 復元時にファイルが期待する状態と異なる場合は、手編集として保持して競合パスを表示します。
  編集内容を別に保存し、元の状態または生成直後の状態に手動で戻してから `--recover` を再実行してください。
  強制上書きオプションは用意していません。
- SIGKILLや再起動後は自動処理を実行できません。記録を使い、次回 `--resume` / `--recover` を明示的に実行します。
  未完了の記録がある間は新規セットアップを停止し、同時実行もロックで防ぎます。
- 再開時にリポジトリの実装・依存定義が変わっていたら停止します。元の記録を `--recover` してから新規実行してください。
- 完了済み実行も `--recover` で設定を復元できます。後の実行がある場合は新しいものから復元してください。

記録には既存設定のバックアップが含まれるため、実行ディレクトリは所有者のみアクセス可能（700）、記録は600で保存します。
**記録ファイルは公開・コミットしないでください。** 復旧を終えるまで削除せず保持してください。
ディスク破損・空き容量不足・権限変更で復元自体ができない場合は、原因を解消して `--recover` を再実行する必要があります。

`XDG_CONFIG_HOME` / `XDG_DATA_HOME` / `XDG_STATE_HOME` / `ZDOTDIR`に対応します。
独自のmise設定パスを指定している端末は手動移行が必要です。

リポジトリには秘密情報・SSH鍵・AWS設定・シェル履歴・Git個人情報・fish universal変数・ログイン状態を収録しません。
ローカル復旧記録には既存のシェル設定が含まれるため、秘密情報を書いている場合はその内容もローカルにバックアップされます。
Claude / Kiro CLIはPATHのみ準備し、導入・認証は個別に行います。
Fisherは追加プラグインがなかったため自動導入しません。
旧iTerm2 plistは資料として保持し、自動適用しません。
実機調査の結果は [差分レポート](docs/environment-diff.md) を参照してください。
