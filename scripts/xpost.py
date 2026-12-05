#!/usr/bin/env python3
"""x-agent-kit helper: count, paste, archive, metrics, ledger. Standard library only.

  xpost.py count   <draft.md>                       weighted length of each post in a draft
  xpost.py paste   <article.md> [--out FILE]        an article as a page you copy into X's editor
  xpost.py archive <draft.md> <url> [<url> ...]     after YOU published: write the link back, pull the
                   [--published "YYYY-MM-DD HH:MM"]  text that actually went out, save what changed
                   [--text-file FILE | --no-fetch]
  xpost.py metrics <published.md> impressions=1200 replies=3 ...
  xpost.py ledger                                   rebuild content/LEDGER.md from frontmatter
  xpost.py fetch   <url> --out DIR                  save someone's public post as a reference file

Nothing here publishes anything. `archive` and `fetch` only read X's public embed endpoint.
"""
import argparse
import datetime as dt
import difflib
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLISHED = ROOT / "content" / "published"
DIFFS = ROOT / "voice" / "diffs"
LEDGER = ROOT / "content" / "LEDGER.md"
LIMIT = 280
URL_WEIGHT = 23
METRIC_KEYS = ["impressions", "replies", "reposts", "likes", "bookmarks", "follows"]

URL_RE = re.compile(
    r"https?://[^\s<>\"'）】]+"
    r"|(?<![\w@./-])((?:[a-zA-Z0-9-]+\.)+)(com|org|net|dev|app|xyz|co|tv|io|ai|cn|me)(/[^\s<>\"'）】]*)?(?![\w-])"
)
GTLD = {"com", "org", "net", "dev", "app", "xyz", "co", "tv"}


def links(text):
    """Spans X turns into links. A bare name on a country TLD (x.ai, foo.io) only links with a
    subdomain or a path, so file names like install.sh or README.md stay plain text."""
    for m in URL_RE.finditer(text):
        if m.group(0).startswith("http"):
            yield m
        elif m.group(2) in GTLD or m.group(3) or m.group(1).count(".") > 1:
            yield m


COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
MEDIA_RE = re.compile(r"^\s*\[(?:图|图片|视频|动图|GIF|gif|media)\]")


# ---------- frontmatter ----------

def split_doc(text):
    """-> (frontmatter lines without the --- fences, body). No frontmatter -> ([], text)."""
    lines = text.split("\n")
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return lines[1:i], "\n".join(lines[i + 1:])
    return [], text


def join_doc(fm, body):
    return "---\n" + "\n".join(fm) + "\n---\n" + body


def fm_get(fm, key):
    for line in fm:
        m = re.match(rf"^{re.escape(key)}:\s*(.*)$", line)
        if m:
            value = re.sub(r"\s+#.*$", "", m.group(1)).strip()
            return value.strip("\"'")
    return ""


def fm_set(fm, key, value):
    new = f"{key}: {value}".rstrip()
    for i, line in enumerate(fm):
        if re.match(rf"^{re.escape(key)}:", line):
            fm[i] = new
            return
    fm.append(new)


# ---------- counting ----------

def weight(ch):
    cp = ord(ch)
    light = cp <= 4351 or 8192 <= cp <= 8205 or 8208 <= cp <= 8223 or 8242 <= cp <= 8247
    return 1 if light else 2


def weighted_len(text):
    """X's weighted length: CJK and emoji 2, Latin 1, every link 23."""
    total, pos = 0, 0
    for m in links(text):
        total += sum(weight(c) for c in text[pos:m.start()]) + URL_WEIGHT
        pos = m.end()
    return total + sum(weight(c) for c in text[pos:])


def post_texts(body):
    """The text that goes into X: comments and [图] lines removed, threads split on '---' lines."""
    body = COMMENT_RE.sub("", body)
    posts, cur = [], []
    for line in body.split("\n"):
        if line.strip() == "---":
            posts.append(cur)
            cur = []
        elif not MEDIA_RE.match(line):
            cur.append(line.rstrip())
    posts.append(cur)
    out = ["\n".join(p).strip() for p in posts]
    return [re.sub(r"\n{3,}", "\n\n", p) for p in out if p]


def cmd_count(args):
    fm, body = split_doc(Path(args.file).read_text(encoding="utf-8"))
    kind = fm_get(fm, "type") or "single"
    posts = post_texts(body)
    if not posts:
        sys.exit("没有正文")
    if kind == "article":
        text = posts[0]
        print(f"文章：{len(text)} 字符。开头 2 行：")
        for line in [l for l in text.split("\n") if l.strip()][:2]:
            print(f"  {line}")
        return
    over = False
    for i, text in enumerate(posts, 1):
        n = weighted_len(text)
        flag = "" if n <= LIMIT else "  ← 超过 280，普通账号发不出去；Premium 账号会被折叠"
        over = over or n > LIMIT
        first = text.split("\n")[0][:40]
        print(f"第 {i} 条  {n}/{LIMIT}{flag}  {first}")
    if over and not args.allow_long:
        sys.exit(1)


# ---------- paste page for articles ----------

def inline_text(body):
    """An article's text with every [图] line left where it is. Only the comments go."""
    lines = [line.rstrip() for line in COMMENT_RE.sub("", body).split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


FILE_RE = re.compile(r"[\w./-]+\.(?:png|jpe?g|gif|webp|mp4|mov)", re.I)
IMAGE_RE = re.compile(r"^!\[[^\]]*\]\(([^)\s]+)\)\s*$")


def inline_html(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', text)


def article_html(text):
    """The Markdown an X article can hold (headings, lists, quotes, bold, links) as HTML blocks.
    A [图] line or a Markdown image becomes a visible marker, because images are uploaded by hand.
    -> (html blocks, file name of each figure in order)."""
    blocks, figures = [], []
    for block in re.split(r"\n\s*\n", text):
        lines = [line.strip() for line in block.strip().split("\n") if line.strip()]
        if not lines:
            continue
        image = IMAGE_RE.match(lines[0])
        if MEDIA_RE.match(lines[0]) or image:
            found = FILE_RE.search(image.group(1) if image else lines[0])
            figures.append(Path(found.group(0)).name if found else f"第 {len(figures) + 1} 张")
            blocks.append(f'<p class="fig">【这里插入图 {len(figures)}：{html.escape(figures[-1])}。'
                          "传完图删掉这一行】</p>")
        elif re.match(r"#{1,6}\s", lines[0]) and len(lines) == 1:
            level, title = re.match(r"(#+)\s+(.*)", lines[0]).groups()
            tag = "h2" if len(level) <= 2 else "h3"
            blocks.append(f"<{tag}>{inline_html(title)}</{tag}>")
        elif all(re.match(r"[-*]\s", l) for l in lines):
            blocks.append("<ul>" + "".join(f"<li>{inline_html(l[1:].strip())}</li>" for l in lines) + "</ul>")
        elif all(re.match(r"\d+[.)]\s", l) for l in lines):
            items = [re.sub(r"^\d+[.)]\s+", "", l) for l in lines]
            blocks.append("<ol>" + "".join(f"<li>{inline_html(i)}</li>" for i in items) + "</ol>")
        elif all(l.startswith(">") for l in lines):
            quote = "<br>".join(inline_html(l[1:].strip()) for l in lines)
            blocks.append(f"<blockquote>{quote}</blockquote>")
        else:
            blocks.append("<p>" + "<br>".join(inline_html(l) for l in lines) + "</p>")
    return blocks, figures


PASTE_PAGE = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>发布粘贴页</title>
<style>
body{font:17px/1.75 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif;color:#141b2d;background:#f6f7fa;margin:0}
.wrap{max-width:680px;margin:0 auto;padding:0 16px 64px}
.bar{position:sticky;top:0;background:#f6f7fa;padding:12px 0;display:flex;gap:10px;flex-wrap:wrap;align-items:center;border-bottom:1px solid #dce0ea}
button{font:inherit;font-size:15px;padding:8px 14px;border:1.5px solid #141b2d;background:#fff;color:#141b2d;cursor:pointer}
button:focus-visible{outline:3px solid #2f5fd0;outline-offset:2px}
#msg,.lab,.note{font-size:14px;color:#5c6478}
.lab{margin-top:22px}
.box{background:#fff;border:1px solid #dce0ea;padding:18px 22px;margin-top:8px}
#title{font-size:22px;font-weight:700;line-height:1.4}
h2{font-size:21px;margin:26px 0 8px}h3{font-size:18px;margin:20px 0 6px}
p{margin:12px 0}blockquote{margin:12px 0;padding-left:14px;border-left:3px solid #dce0ea}
.fig{color:#c0470f}ol,ul{padding-left:1.3em}li{margin:6px 0}
</style></head><body><div class="wrap">
<div class="bar"><button id="ct">复制标题</button><button id="cb">复制正文</button>
<span id="msg">正文带小标题和列表的格式。图片要在 X 的编辑器里手动上传。</span></div>
<div class="lab">标题</div>
<div class="box"><div id="title">__TITLE__</div></div>
<div class="lab">正文</div>
<div class="box" id="body">
__BODY__
</div>
<div class="lab">图片，按这个顺序上传</div>
<div class="box"><ol>
__IMAGES__
</ol><div class="note">正文里每个橙色的「这里插入图」就是一张图的位置。</div></div>
</div>
<script>
function copyNode(id, label) {
  var el = document.getElementById(id), range = document.createRange(), sel = getSelection(), ok = false;
  range.selectNodeContents(el); sel.removeAllRanges(); sel.addRange(range);
  try { ok = document.execCommand('copy'); } catch (e) {}
  document.getElementById('msg').textContent = ok ? '已复制' + label : label + '已选中，按 Cmd+C 或 Ctrl+C 复制';
  if (ok) sel.removeAllRanges();
}
document.getElementById('ct').onclick = function () { copyNode('title', '标题'); };
document.getElementById('cb').onclick = function () { copyNode('body', '正文'); };
</script></body></html>
"""


def cmd_paste(args):
    draft = Path(args.file).resolve()
    fm, body = split_doc(draft.read_text(encoding="utf-8"))
    if (fm_get(fm, "type") or "single") != "article":
        sys.exit("paste 只用于 X 文章（type: article）。帖子和串直接复制正文就行。")
    title = fm_get(fm, "title") or fm_get(fm, "hook")
    if not title:
        sys.exit("frontmatter 里没有 title，先把标题填上。")
    blocks, figures = article_html(inline_text(body))
    if not blocks:
        sys.exit("没有正文")
    paths = [m.strip() for m in fm_get(fm, "media").split(",") if m.strip()]
    images = [f"封面：{fm_get(fm, 'cover_image') or '还没有封面'}"]
    for i, name in enumerate(figures):
        images.append(f"图 {i + 1}：{next((p for p in paths if Path(p).name == name), name)}")
    page = (PASTE_PAGE.replace("__TITLE__", html.escape(title, quote=False))
            .replace("__BODY__", "\n".join(blocks))
            .replace("__IMAGES__", "\n".join(f"<li>{html.escape(i, quote=False)}</li>" for i in images)))
    out = Path(args.out).resolve() if args.out else ROOT / "assets" / "articles" / draft.stem / "src" / "paste.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    missing = [p for p in paths if Path(p).name not in figures]
    if missing:
        print("⚠️ media 里有图没出现在正文的 [图] 行里：" + "、".join(missing))
    print(f"粘贴页：{out}")
    print(f"标题 1 个，正文 {len(blocks)} 段，图 {len(figures)} 张。用浏览器打开，点「复制标题」「复制正文」。")


# ---------- archive ----------

def parse_embed(data):
    """Pull the post out of an oEmbed response.
    -> (text, 'YYYY-MM-DD' or '', author name, number of attached images or videos)."""
    block = data.get("html", "")
    m = re.search(r"<p[^>]*>(.*?)</p>", block, re.S)
    if not m:
        raise ValueError("embed 里没有正文")
    text = re.sub(r"<br\s*/?>", "\n", m.group(1))
    text, media = re.subn(r"<a [^>]*>\s*pic\.(?:twitter|x)\.com/[^<]*</a>", "", text)
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    text = "\n".join(line.rstrip() for line in text.split("\n")).strip()
    date = ""
    d = re.search(r"<a href=\"[^\"]*/status/\d+[^\"]*\">([^<]+)</a>\s*</blockquote>", block)
    if d:
        try:
            date = dt.datetime.strptime(html.unescape(d.group(1)).strip(), "%B %d, %Y").strftime("%Y-%m-%d")
        except ValueError:
            pass
    return text, date, data.get("author_name", ""), media


def fetch_posted(url):
    """A public post via X's embed endpoint. Same return value as parse_embed."""
    api = "https://publish.x.com/oembed?" + urllib.parse.urlencode(
        {"url": url, "omit_script": "1", "dnt": "1"})
    req = urllib.request.Request(api, headers={"User-Agent": "x-agent-kit/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return parse_embed(json.loads(resp.read().decode("utf-8")))


def leading_notes(body):
    """Comment blocks that sit above the first line of post text: the draft's notes and sources."""
    notes, pos = [], 0
    while True:
        m = re.match(r"\s*(<!--.*?-->)", body[pos:], re.S)
        if not m:
            return notes
        notes.append(m.group(1))
        pos += m.end()


def normalize(text):
    out = []
    for line in text.strip().split("\n"):
        for m in reversed(list(links(line))):
            line = line[:m.start()] + "<链接>" + line[m.end():]
        out.append(line.rstrip())
    return out


def cmd_archive(args):
    draft = Path(args.draft).resolve()
    fm, body = split_doc(draft.read_text(encoding="utf-8"))
    if fm_get(fm, "status") == "published" and not args.force:
        sys.exit("这篇已经归档过了。要重新归档加 --force。")
    kind = fm_get(fm, "type") or "single"
    ai_posts = post_texts(body)
    ai_text = "\n\n---\n\n".join(ai_posts)

    posted, date, source, live_media = None, "", "", 0
    if args.text_file:
        posted = Path(args.text_file).read_text(encoding="utf-8").strip()
        source = f"用户提供的 {Path(args.text_file).name}"
    elif not args.no_fetch and kind != "article":
        parts = []
        try:
            for url in args.urls:
                text, d, _, attached = fetch_posted(url)
                parts.append(text)
                date = date or d
                live_media += attached
            posted = "\n\n---\n\n".join(parts)
            source = "线上（X 的公开 embed 接口）"
        except Exception as e:  # wrong link, deleted post, protected account, no network
            sys.exit(f"没取到这条帖子（{e}）。先确认链接对不对；什么都没改动。\n"
                     "链接确认无误但取不到（账号不公开、断网）时，加 --no-fetch 按草稿正文归档。")
        if posted and posted.rstrip().endswith("…") and weighted_len(ai_text) > LIMIT:
            print("⚠️ 线上正文像是被截断了（长帖），正文保留草稿的版本。可以用 --text-file 传实发正文。")
            posted = None
    if kind == "article" and not args.text_file:
        print("ℹ️ X 文章取不到线上正文，正文保留草稿的版本。发布时改过的话，用 --text-file 传终稿。")

    final = posted if posted is not None else ai_text
    published = args.published or date or dt.date.today().isoformat()
    if not re.match(r"^\d{4}-\d{2}-\d{2}", published):
        sys.exit("--published 要写成 YYYY-MM-DD 或 YYYY-MM-DD HH:MM")

    changed, diff = None, []
    if posted is not None:
        diff = list(difflib.unified_diff(normalize(ai_text), normalize(posted), "AI 终稿", "实发",
                                         lineterm="", n=2))
        changed = sum(1 for l in diff if l[:1] in "+-" and l[:3] not in ("+++", "---"))

    fm_set(fm, "status", "published")
    fm_set(fm, "url", args.urls[0])
    fm_set(fm, "published", published)
    fm_set(fm, "edited_lines", "" if changed is None else changed)
    for key in METRIC_KEYS + ["measured"]:
        if not any(re.match(rf"^{key}:", line) for line in fm):
            fm.append(f"{key}:")

    media = [l.rstrip() for l in COMMENT_RE.sub("", body).split("\n") if MEDIA_RE.match(l)]
    if kind == "article" and posted is None:
        # An article's figures sit between its sections: keep each [图] line where it is.
        final, media = inline_text(body), []
    today = dt.date.today().isoformat()
    parts = leading_notes(body) + [final] + media
    if len(args.urls) > 1:
        parts.append("<!-- 串内各条链接：\n" + "\n".join(args.urls) + "\n-->")
    if posted is not None:
        tail = f"<!-- 正文取自{source}，{today} 归档"
        if kind != "article":
            tail += "；" + "、".join(f"{weighted_len(p)}/{LIMIT}" for p in final.split("\n\n---\n\n"))
        parts.append(tail + " -->")
    else:
        parts.append(f"<!-- 正文是草稿版本，未与线上核对，{today} 归档 -->")
    new_text = join_doc(fm, "\n" + "\n\n".join(parts) + "\n")

    dest_dir = PUBLISHED / published[:7]
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / draft.name
    if dest.exists() and dest != draft:
        sys.exit(f"已存在：{dest}")
    # A plain move, not `git mv`: sandboxed agents cannot write to .git. The move is recorded
    # when the change is committed.
    draft.rename(dest)
    dest.write_text(new_text, encoding="utf-8")

    if changed:
        DIFFS.mkdir(parents=True, exist_ok=True)
        out = DIFFS / (draft.stem + ".diff")
        out.write_text(f"# {draft.stem}：终稿和实发正文的差别（链接已统一成 <链接>）\n"
                       + "\n".join(diff) + "\n", encoding="utf-8")
        print(f"改动 {changed} 行，已存 {out.relative_to(ROOT)}")
    elif changed == 0:
        print("实发正文和终稿一致，没有 diff。")
    if live_media and not fm_get(fm, "media"):
        print(f"⚠️ 线上这条带了 {live_media} 个图片或视频，草稿的 media 是空的。把文件放进 assets/ 并回填 media。")
    rebuild_ledger()
    print(f"已归档：{dest.relative_to(ROOT)}")
    print("发布 48 小时后回填数据：python3 scripts/xpost.py metrics <文件> impressions=… replies=…")


# ---------- metrics and ledger ----------

def cmd_metrics(args):
    path = Path(args.file)
    fm, body = split_doc(path.read_text(encoding="utf-8"))
    if not fm:
        sys.exit("这个文件没有 frontmatter")
    for pair in args.pairs:
        key, sep, value = pair.partition("=")
        if not sep or key not in METRIC_KEYS:
            sys.exit(f"不认识 {pair!r}。可用：" + "、".join(METRIC_KEYS))
        if not value.isdigit():
            sys.exit(f"{key} 要填整数")
        fm_set(fm, key, value)
    measured = args.measured or dt.date.today().isoformat()
    fm_set(fm, "measured", measured)
    body = body.rstrip("\n") + f"\n\n<!-- 数据 {measured}：{' '.join(args.pairs)} -->\n"
    path.write_text(join_doc(fm, body), encoding="utf-8")
    rebuild_ledger()
    print(f"已更新 {path}")


def cmd_fetch(args):
    text, date, author, _ = fetch_posted(args.url)
    m = re.search(r"(?:x|twitter)\.com/([^/]+)/status/(\d+)", args.url)
    handle, post_id = (m.group(1), m.group(2)) if m else ("unknown", "post")
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{date or 'undated'}-{post_id}.md"
    fm = ["author: " + author, "handle: " + handle, "url: " + args.url, "posted: " + date,
          "saved: " + dt.date.today().isoformat()]
    out.write_text(join_doc(fm, "\n" + text + "\n"), encoding="utf-8")
    note = "（结尾有省略号，长帖可能被截断，请手动补全）" if text.endswith("…") else ""
    print(f"已保存 {out}{note}")


def rebuild_ledger():
    rows = []
    for path in sorted(PUBLISHED.glob("*/*.md")):
        fm, _ = split_doc(path.read_text(encoding="utf-8"))
        if not fm:
            continue
        get = lambda k: fm_get(fm, k)
        hook = (get("hook") or get("title")).replace("|", "｜")
        link = f"[链接]({get('url')})" if get("url") else ""
        rows.append((get("published"), [
            get("published")[:10], get("type"), get("pillar"), get("origin"), get("edited_lines"),
            f"[{hook or path.stem}]({path.relative_to(LEDGER.parent).as_posix()})",
            *[get(k) for k in METRIC_KEYS], link]))
    rows.sort(key=lambda r: r[0], reverse=True)
    head = ["发布", "类型", "支柱", "来源", "你改了几行", "钩子", "曝光", "回复", "转发", "赞", "收藏", "新增关注", "线上"]
    lines = ["# 发布台账", "",
             "> 由 `scripts/xpost.py ledger` 从每篇的 frontmatter 生成，不要手改。", "",
             "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(cells) + " |" for _, cells in rows]
    lines += ["", f"共 {len(rows)} 条。"]
    LEDGER.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("count")
    c.add_argument("file")
    c.add_argument("--allow-long", action="store_true", help="Premium 长帖：超过 280 不报错")
    pa = sub.add_parser("paste")
    pa.add_argument("file")
    pa.add_argument("--out", help="默认写到 assets/articles/<草稿名>/src/paste.html")
    a = sub.add_parser("archive")
    a.add_argument("draft")
    a.add_argument("urls", nargs="+", metavar="url")
    a.add_argument("--published")
    a.add_argument("--text-file")
    a.add_argument("--no-fetch", action="store_true")
    a.add_argument("--force", action="store_true")
    m = sub.add_parser("metrics")
    m.add_argument("file")
    m.add_argument("pairs", nargs="+", metavar="key=value")
    m.add_argument("--measured")
    sub.add_parser("ledger")
    f = sub.add_parser("fetch")
    f.add_argument("url")
    f.add_argument("--out", required=True)
    args = p.parse_args()
    if args.cmd == "count":
        cmd_count(args)
    elif args.cmd == "paste":
        cmd_paste(args)
    elif args.cmd == "archive":
        cmd_archive(args)
    elif args.cmd == "metrics":
        cmd_metrics(args)
    elif args.cmd == "fetch":
        cmd_fetch(args)
    else:
        print(f"台账已重建，{rebuild_ledger()} 条。")


if __name__ == "__main__":
    main()
