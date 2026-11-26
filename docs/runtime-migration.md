# 既存端末からmiseへ移行する

新規端末は `bootstrap.sh` で導入できます。既存端末は使っているバージョンと設定を確認してから移行します。
この手順は自動実行しません。元のランタイムを消す必要はありません。

1. `nodenv versions` / `pyenv versions` と各プロジェクトの `.node-version` / `.python-version` を確認する。
   npmのグローバルツールやPythonのvenvはそのままmiseへ引き継がれないため、必要なものを記録する。
2. `brew install mise` でmiseを導入する。リポジトリの `.mise.toml` を確認したうえで、
   `mise trust .mise.toml`、`mise install`、`mise exec -- node --version`、`mise exec -- python --version` で動作確認する。
   この段階ではログインシェルを切り替えない。
3. `.zshrc` / `.zprofile` / `.zshenv` / fishの `config.fish` / `conf.d` をバックアップし、
   nodenv / pyenvの初期化とshims用PATHを手動で整理する。fishのuniversal PATHも自分で確認する。
4. `~/.nodenv` / `~/.pyenv` を削除せずバックアップ名へ移動し、NODENV_ROOT / PYENV_ROOTの指定も解除する。
   既存venvなどに絶対パス依存があり得るので、作業中プロジェクトを停止してから行う。
   新しいシェルを開き、旧shimsがPATHに残っていないことを確認する。
5. 既存mise設定がある場合はそれもバックアップし、`.mise.toml` の内容と手動で統合する。
   自動セットアップを使う場合は既存設定を設定探索パスの外へ退避する。
   他ツール設定を維持したい場合は、自動セットアップを使わずBrewfileとconfigを個別に適用する。
6. `./bootstrap.sh --dry-run`、問題なければ `./bootstrap.sh` を実行する。
7. 新しいfish / zshで `mise current`、`command -v node`、`node --version`、`python --version` を確認する。
   各プロジェクトにもmise設定を追加し、そのプロジェクトのテストを実行する。

既存設定を読み込んでいる別ファイルやPATHの全パターンまでは自動検出できません。
ガードを通過しただけで移行完了とは判断せず、使用中の実行ファイルとバージョンを確認してください。
戻す場合は管理設定の読み込みを外し、元のランタイムディレクトリとバックアップしたシェル設定を復元します。

参考: [miseのシェル設定](https://mise.jdx.dev/getting-started)、[設定ファイル](https://mise.jdx.dev/configuration.html)。
