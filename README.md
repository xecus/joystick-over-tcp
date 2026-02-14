# PS4コントローラー TCP/IP通信システム

PS4コントローラーの操作情報をTCP/IP経由で送受信するPythonプログラムです。クライアント・サーバー構成で、複数のコントローラーを同時に監視できます。

## 概要

このシステムは2つのプログラムで構成されています：

- **クライアント (`joystick_client.py`)**: PS4コントローラーの入力を読み取り、TCP経由でサーバーに送信
- **サーバー (`joystick_server.py`)**: クライアントからの入力データを受信し、リアルタイムで表示

## 機能

### クライアント機能
- PS4コントローラーの全入力を監視（ボタン、アナログスティック、トリガー、十字キー）
- TCP/IP経由でのリアルタイム送信（約60FPS）
- 自動再接続機能
- 送信頻度制限とノイズ除去
- 複数クライアント対応

### サーバー機能
- 複数クライアントの同時接続対応
- リアルタイム表示（10FPS更新）
- ネットワーク遅延計測
- 視覚的なアナログ値表示（プログレスバー）
- 接続状況の監視

## 必要環境

- Python 3.6以上
- Linux環境（ジョイスティックデバイス `/dev/input/js*` へのアクセス）
- PS4コントローラー（USB接続またはBluetooth接続）

## セットアップ

### 1. ファイルをダウンロード
```bash
git clone <このリポジトリのURL>
cd joystick-over-tcp
```

### 2. PS4コントローラーの接続確認
```bash
# ジョイスティックデバイスを確認
ls /dev/input/js*

# 権限設定（必要に応じて）
sudo chmod 666 /dev/input/js0
# または
sudo usermod -a -G input $USER  # 再ログインが必要
```

## 使用方法

### サーバーの起動（表示側）
```bash
python3 joystick_server.py
```

オプション：
- `--port PORT`: サーバーポート番号（デフォルト: 8888）

### クライアントの起動（コントローラー側）
```bash
python3 joystick_client.py
```

オプション：
- `--device DEVICE`: ジョイスティックデバイス（デフォルト: `/dev/input/js0`）
- `--host HOST`: サーバーのホスト名/IPアドレス（デフォルト: localhost）
- `--port PORT`: サーバーのポート番号（デフォルト: 8888）

### 使用例

#### ローカル環境での使用
```bash
# 端末1: サーバー起動
python3 joystick_server.py

# 端末2: クライアント起動
python3 joystick_client.py
```

#### ネットワーク経由での使用
```bash
# サーバー側（IPアドレス: 192.168.1.100）
python3 joystick_server.py --port 9999

# クライアント側
python3 joystick_client.py --host 192.168.1.100 --port 9999
```

#### 複数のコントローラー
```bash
# クライアント1 (js0)
python3 joystick_client.py --device /dev/input/js0

# クライアント2 (js1)
python3 joystick_client.py --device /dev/input/js1
```

## 表示内容

サーバーには以下の情報がリアルタイムで表示されます：

### 接続情報
- 接続中のクライアント数
- 各クライアントのIPアドレスとポート
- ネットワーク遅延
- 最終更新時刻

### コントローラー入力
- **アナログスティック**: 左右スティックのX/Y軸（-1.0〜1.0）
- **アナログトリガー**: L2/R2トリガーの押し込み度（-1.0〜1.0）
- **十字キー**: 横方向/縦方向の入力（-1.0〜1.0）
- **ボタン**: 押下中のボタン一覧

### ボタンマッピング
- **X, O, □, △**: メインボタン
- **L1, R1**: ショルダーボタン
- **L2, R2**: トリガーボタン（デジタル）
- **L3, R3**: スティック押し込み
- **SHARE, OPTIONS**: システムボタン
- **PS**: PSボタン
- **TouchPad**: タッチパッドクリック

## トラブルシューティング

### コントローラーが認識されない
```bash
# デバイス確認
ls /dev/input/js*

# 権限確認
ls -l /dev/input/js0

# 接続テスト
cat /dev/input/js0  # 何かしらのバイナリデータが表示されればOK
```

### 権限エラー
```bash
# 一時的な解決
sudo chmod 666 /dev/input/js0

# 恒久的な解決
sudo usermod -a -G input $USER
# その後、ログアウト・ログインまたは再起動
```

### ネットワーク接続エラー
- ファイアウォールの設定を確認
- ポート番号が使用可能か確認: `netstat -an | grep 8888`
- ホスト名/IPアドレスが正しいか確認

## 技術仕様

### プロトコル
- **通信**: TCP/IP
- **データ形式**: JSON
- **メッセージ形式**: 4バイト長フィールド + JSONペイロード

### データ構造
```json
{
  "left_stick_x": 0.0,
  "left_stick_y": 0.0,
  "right_stick_x": 0.0,
  "right_stick_y": 0.0,
  "left_trigger": 0.0,
  "right_trigger": 0.0,
  "buttons": 0,
  "dpad_x": 0.0,
  "dpad_y": 0.0,
  "timestamp": 1234567890.123
}
```

### パフォーマンス
- **送信頻度**: 約60FPS（16ms間隔）
- **表示更新**: 10FPS（100ms間隔）
- **ノイズ除去**: 0.01未満の変化を無視
- **接続監視**: 5秒間隔

## ライセンス

このプロジェクトは [MITライセンス](LICENSE) の下で公開されています。

```text
MIT License

Copyright (c) 2026 Hiroyuki Ootaguro

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 作者

Hiroyuki Ootaguro

## 貢献

プルリクエストやIssueは歓迎します。バグ報告や機能要望がありましたら、GitHubのIssueトラッカーまでお知らせください。