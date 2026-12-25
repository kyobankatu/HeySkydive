# 実験用の専用モデル

標準 exe は Windows SAPI を使用します。ソース版では [openWakeWord](https://github.com/dscripka/openWakeWord) の特徴抽出器とローカル学習したロジスティック回帰分類器を選べます。モデルは公開物に含めていません。利用時には上流のモデルと音声合成エンジンの利用条件を確認してください。

日本語音声が既定の Windows 上で README の開発環境を準備し、リポジトリ直下で実行します。

```powershell
python -m pip install -e ".[dev,ai]"
python tools/fetch_models.py
python tools/train.py
python -m heyskydive --paused
```

取得処理は v0.5.1 の特徴抽出用 ONNX ファイル2個の SHA-256 を検証します。学習時にはマイクを使用しません。合成音声に音量変化とノイズを加え、16 kHz モノラルを80ミリ秒ずつ処理します。16フレーム分の特徴から学習した係数は `local/hey_skydive.npz` に保存します。

設定で openWakeWord と入力を選び、保存後に再開します。入力機器は16 kHzに対応している必要があります。標準 exe に戻る前に SAPI を選び直してください。

学習に使わない3種類の発話速度で、標準感度での検知数と対象外音声への反応数を出力します。開発機では12件中12件を検知し、対象外36件への反応は0件でした。学習と検証で合成話者、語句が共通で、判定方法の調整にも使用した小規模な回帰試験です。実環境の性能は別途評価してください。
