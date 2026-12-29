"""フォロワー数を公式APIから取ってきて data.json を更新する。

GitHub Actions（.github/workflows/update-counts.yml）から毎日動く。
キーが設定されていないSNSは何もしない（今の数字のまま）。

  YT_API_KEY : YouTube Data API v3 の APIキー
  IG_TOKEN   : Instagram API（Instagramログイン）の長期アクセストークン
               ※ 60日で切れるので、切れたら作り直して登録し直す

TikTok は誰でも使える公式APIがないため、手動で更新する。
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data.json"


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "my-site-updater"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def youtube(sns, key):
    q = urllib.parse.urlencode({"part": "statistics", "id": sns["channelId"], "key": key})
    j = get_json("https://www.googleapis.com/youtube/v3/channels?" + q)
    return int(j["items"][0]["statistics"]["subscriberCount"])


def instagram(sns, token):
    q = urllib.parse.urlencode({"fields": "followers_count", "access_token": token})
    j = get_json("https://graph.instagram.com/me?" + q)
    return int(j["followers_count"])


FETCHERS = {
    "youtube": ("YT_API_KEY", youtube),
    "instagram": ("IG_TOKEN", instagram),
}


def why(e):
    """失敗の理由を短く返す。URLや鍵は出さない（理由の名前だけ）。"""
    if not isinstance(e, urllib.error.HTTPError):
        return type(e).__name__
    reasons = []
    try:
        err = json.load(e).get("error", {})
        reasons = [x.get("reason") for x in err.get("errors", []) + err.get("details", [])]
        reasons.append(err.get("status"))
    except Exception:
        pass
    names = sorted({r for r in reasons if isinstance(r, str) and r.replace("_", "").isalnum()})
    return " ".join([f"HTTP {e.code}"] + names)


def update(data, env, fetchers=FETCHERS, today=None):
    """取れた分だけ data を書き換える。何か取れたら True。"""
    got_any = False
    for sns in data["sns"]:
        entry = fetchers.get(sns["key"])
        if not entry:
            continue
        env_name, fn = entry
        secret = env.get(env_name)
        if not secret:
            print(f"{sns['name']}: {env_name} が未設定なのでスキップ")
            continue
        try:
            n = fn(sns, secret)
        except Exception as e:  # 失敗しても他のSNSと今の数字は守る
            print(f"{sns['name']}: 取得に失敗しました（{why(e)}）", file=sys.stderr)
            continue
        if n <= 0:
            print(f"{sns['name']}: 0以下が返ってきたので無視します", file=sys.stderr)
            continue
        print(f"{sns['name']}: {sns.get('followers')} → {n}")
        sns["followers"] = n
        got_any = True
    if got_any:
        today = today or datetime.now(timezone(timedelta(hours=9))).date().isoformat()
        data["updated"] = today
    return got_any


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    if update(data, os.environ):
        DATA.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
