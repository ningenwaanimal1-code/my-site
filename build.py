"""src/page.html から公開用の index.html を作る。使い方: python3 build.py"""
import json, re
from pathlib import Path

SITE = "https://ningenwaanimal1-code.github.io/my-site/"
TITLE = "人間スペシャル"
DESC = "人間スペシャルのSNS・人間T（限定1,000枚）・お仕事やコラボのご依頼はこちら。"

root = Path(__file__).parent
data = json.loads((root / "data.json").read_text(encoding="utf-8"))

# data.json の中身を src/page.html の /*DATA*/…/*END*/ に埋め込む（プレビューも同じ数字になる）
src_path = root / "src" / "page.html"
src = src_path.read_text(encoding="utf-8")
blob = json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")
src, n = re.subn(r"/\*DATA\*/.*?/\*END\*/", lambda m: "/*DATA*/" + blob + "/*END*/", src, flags=re.S)
assert n == 1, "src/page.html に /*DATA*/ が見つかりません"
src_path.write_text(src, encoding="utf-8")

# <title> と claude 用の meta は head 側で書き直すので外す
lines = [l for l in src.splitlines() if not l.startswith("<title>") and "claude:viewport-fit-sides" not in l]
src = "\n".join(lines)

# 検索エンジン向けの情報（誰のページか・公式SNSはどれか）
ld = {
    "@context": "https://schema.org",
    "@type": "Person",
    "name": TITLE,
    "url": SITE,
    "image": SITE + "assets/avatar.jpg",
    "sameAs": [s["url"] for s in data["sns"]],
}
ld_json = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
verify = data.get("googleVerification", "")
verify_tag = f'<meta name="google-site-verification" content="{verify}">\n' if verify else ""

# 最初の </style> までを head に、残りを body に
cut = src.index("</style>") + len("</style>")
head, body = src[:cut], src[cut:]

page = f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{TITLE}</title>
<meta name="description" content="{DESC}">
<link rel="canonical" href="{SITE}">
{verify_tag}<meta name="theme-color" content="#E3E6EB" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0C0D11" media="(prefers-color-scheme: dark)">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="assets/avatar.jpg">
<link rel="apple-touch-icon" href="assets/avatar.jpg">
<meta property="og:type" content="website">
<meta property="og:title" content="{TITLE}">
<meta property="og:description" content="{DESC}">
<meta property="og:url" content="{SITE}">
<meta property="og:image" content="{SITE}assets/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{ld_json}</script>
<style>:root {{ padding-top: env(safe-area-inset-top, 0px); padding-bottom: env(safe-area-inset-bottom, 0px); }} body {{ margin: 0; }} img {{ max-width: 100%; }}</style>
{head.strip()}
</head>
<body>
{body.strip()}
</body>
</html>
"""
(root / "index.html").write_text(page, encoding="utf-8")
# サイトマップ（Search Console に登録する用）
(root / "sitemap.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{SITE}</loc><lastmod>{data["updated"]}</lastmod></url>
</urlset>
""", encoding="utf-8")
print("index.html と sitemap.xml を作りました")
