# Google Calendar to CSV

Google Calendar から指定月のスケジュールを取得して CSV ファイルに出力するスクリプトです。

## 必要なライブラリ

```bash
pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client
```

## 事前準備

1. [Google Cloud Console](https://console.cloud.google.com/) でプロジェクトを作成
2. Google Calendar API を有効化
3. OAuth 2.0 クライアント ID を作成 (種類: デスクトップアプリ)
4. ダウンロードした JSON ファイルを `credentials.json` という名前でこのフォルダに配置

## 使い方

```bash
# 今月のスケジュールを取得
python google_calendar_to_csv.py

# 年・月を指定して取得
python google_calendar_to_csv.py 2026 3
```

初回実行時はブラウザが開き、Google アカウントでの認証が求められます。認証後は `token.json` が生成され、次回以降は自動的に認証されます。

## 出力

`schedule.csv` が生成されます。列は以下の通りです：

| 列名 | 内容 |
|------|------|
| 日付 | イベントの日付 |
| 開始時刻 | 開始時刻 (終日イベントは空) |
| 終了時刻 | 終了時刻 |
| 終日 | 終日イベントかどうか |
| タイトル | イベントのタイトル |
| 場所 | 場所 |
| 説明 | 説明文 |
| ステータス | confirmed / tentative など |
| 主催者 | 主催者のメールアドレス |

## 注意

`credentials.json` と `token.json` には認証情報が含まれます。**Git にコミットしないよう注意してください**（`.gitignore` で除外済み）。
