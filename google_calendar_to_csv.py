"""
Google Calendar から1ヶ月分のスケジュールを取得してCSV出力するスクリプト

事前準備:
  pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client

Google Cloud Console での設定:
  1. https://console.cloud.google.com/ でプロジェクト作成
  2. Google Calendar API を有効化
  3. OAuth 2.0 クライアントID を作成 (デスクトップアプリ)
  4. credentials.json をこのスクリプトと同じフォルダに配置
"""

import csv
import os
import sys
from datetime import datetime, timezone, timedelta

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]
CREDENTIALS_FILE = "credentials.json"
TOKEN_FILE = "token.json"

# 取得対象のカレンダーID ("primary" = メインカレンダー)
CALENDAR_ID = "primary"

# 「仕事」と判断するキーワード (空リストにすると全イベントを取得)
WORK_KEYWORDS = []

# 出力CSVのファイル名
OUTPUT_CSV = "schedule.csv"


def get_credentials():
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_FILE):
                print(f"エラー: {CREDENTIALS_FILE} が見つかりません。")
                print("Google Cloud Console から OAuth 2.0 クライアントIDをダウンロードして")
                print(f"このスクリプトと同じフォルダに {CREDENTIALS_FILE} として保存してください。")
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    return creds


def parse_event_time(time_dict):
    """イベントの開始・終了時刻をパース。終日イベントは日付のみ返す"""
    if "dateTime" in time_dict:
        dt = datetime.fromisoformat(time_dict["dateTime"])
        return dt.strftime("%Y-%m-%d %H:%M"), False
    elif "date" in time_dict:
        return time_dict["date"], True
    return "", False


def is_work_event(event):
    """WORKキーワードでフィルタリング (空リストなら全件対象)"""
    if not WORK_KEYWORDS:
        return True
    summary = event.get("summary", "").lower()
    description = event.get("description", "").lower()
    return any(kw.lower() in summary or kw.lower() in description for kw in WORK_KEYWORDS)


def fetch_events(service, year: int, month: int):
    """指定年月のイベントを取得"""
    # 月の開始・終了をUTCのISO形式で生成
    start = datetime(year, month, 1, tzinfo=timezone.utc)
    if month == 12:
        end = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
    else:
        end = datetime(year, month + 1, 1, tzinfo=timezone.utc)

    time_min = start.isoformat()
    time_max = end.isoformat()

    events = []
    page_token = None

    while True:
        result = (
            service.events()
            .list(
                calendarId=CALENDAR_ID,
                timeMin=time_min,
                timeMax=time_max,
                singleEvents=True,
                orderBy="startTime",
                pageToken=page_token,
                maxResults=2500,
            )
            .execute()
        )

        events.extend(result.get("items", []))
        page_token = result.get("nextPageToken")
        if not page_token:
            break

    return events


def events_to_csv(events, output_path: str):
    fieldnames = [
        "日付",
        "開始時刻",
        "終了時刻",
        "終日",
        "タイトル",
        "場所",
        "説明",
        "ステータス",
        "主催者",
    ]

    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for event in events:
            start_str, all_day = parse_event_time(event.get("start", {}))
            end_str, _ = parse_event_time(event.get("end", {}))

            date_part = start_str[:10] if start_str else ""
            time_part = start_str[11:] if not all_day and len(start_str) > 10 else ""
            end_time_part = end_str[11:] if not all_day and len(end_str) > 10 else end_str

            writer.writerow(
                {
                    "日付": date_part,
                    "開始時刻": time_part,
                    "終了時刻": end_time_part,
                    "終日": "はい" if all_day else "いいえ",
                    "タイトル": event.get("summary", "(無題)"),
                    "場所": event.get("location", ""),
                    "説明": event.get("description", "").replace("\n", " "),
                    "ステータス": event.get("status", ""),
                    "主催者": event.get("organizer", {}).get("email", ""),
                }
            )


def main():
    # 取得する年月を指定 (デフォルト: 今月)
    now = datetime.now()
    year = int(sys.argv[1]) if len(sys.argv) > 1 else now.year
    month = int(sys.argv[2]) if len(sys.argv) > 2 else now.month

    if not 1 <= month <= 12:
        print(f"エラー: 月は1〜12の範囲で指定してください (指定値: {month})")
        sys.exit(1)

    print(f"認証中...")
    creds = get_credentials()
    service = build("calendar", "v3", credentials=creds)

    print(f"{year}年{month}月のイベントを取得中...")
    events = fetch_events(service, year, month)

    work_events = [e for e in events if is_work_event(e)]
    print(f"  取得件数: {len(events)} 件 / フィルタ後: {len(work_events)} 件")

    events_to_csv(work_events, OUTPUT_CSV)
    print(f"CSV出力完了: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
