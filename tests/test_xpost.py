"""Tests for scripts/xpost.py. No network: the embed endpoint is replaced with a canned response.

    python3 -m unittest discover -s tests
"""
import argparse
import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "xpost.py"

EMBED = {
    "author_name": "Example Dev",
    "html": ('<blockquote class="twitter-tweet" data-dnt="true"><p lang="zh" dir="ltr">第一行没有句号<br>'
             '第二行 &amp; 链接 <a href="https://t.co/abc">https://t.co/abc</a> '
             '<a href="https://t.co/img">pic.twitter.com/img</a></p>&mdash; Example Dev (@example_dev) '
             '<a href="https://twitter.com/example_dev/status/123?ref_src=twsrc%5Etfw">November 24, 2026</a>'
             '</blockquote>'),
}

DRAFT = """---
pillar: demo
type: single             # single | thread | article | quote
status: ready
origin: idea
drafted_by: ai
hook: 第一行有句号
media: assets/posts/demo/fig.png
url:
published:
---

<!--
事实来源：示例
-->

第一行有句号。

第二行 & 链接 https://example.com/a/very/long/path

[图] assets/posts/demo/fig.png（示例图）

<!-- 100/280 -->
"""

ARTICLE = """---
pillar: demo
type: article
status: ready
origin: idea
drafted_by: ai
title: 示例文章的标题
cover_image: assets/articles/2026-11-24-demo/cover.png
hook: 开头第一句
media: assets/articles/2026-11-24-demo/fig1.png, assets/articles/2026-11-24-demo/fig2.png
url:
published:
---

<!--
事实来源：示例
-->

开头第一句。

## 第一节

正文里有 **重点** 和 <尖括号>。

[图] assets/articles/2026-11-24-demo/fig1.png（第一张图）

## 第二节

- 列表一
- 列表二

> 引用里的命令

[图] assets/articles/2026-11-24-demo/fig2.png（第二张图）

结尾一句。

<!-- 开头两段 20/280 -->
"""


def load():
    spec = importlib.util.spec_from_file_location("xpost", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Counting(unittest.TestCase):
    def setUp(self):
        self.x = load()

    def test_weights(self):
        cases = {
            "abc": 3, "中文": 4, "中文abc": 7, "。，": 4, "👍": 2, "v0.5.0 更新": 11,
            "看 https://github.com/a/b/c/d/e/f/g 这里": 31,   # any link counts 23
            "x.com 上": 26,                                    # bare .com is a link
            "跑 install.sh 就行": 18,                          # file names are not links
            "README.md": 9, "x.ai": 4, "docs.x.ai": 23, "foo.io/bar": 23, "a@b.com": 7,
            "用 Next.js 和 node.js": 21,
        }
        for text, want in cases.items():
            self.assertEqual(self.x.weighted_len(text), want, text)

    def test_post_texts_drops_notes_and_media(self):
        _, body = self.x.split_doc(DRAFT)
        posts = self.x.post_texts(body)
        self.assertEqual(len(posts), 1)
        self.assertNotIn("事实来源", posts[0])
        self.assertNotIn("[图]", posts[0])
        self.assertTrue(posts[0].startswith("第一行有句号。"))

    def test_thread_split(self):
        posts = self.x.post_texts("\n第一条\n\n---\n\n第二条\n\n---\n\n第三条\n")
        self.assertEqual(posts, ["第一条", "第二条", "第三条"])

    def test_frontmatter_roundtrip(self):
        fm, body = self.x.split_doc(DRAFT)
        self.assertEqual(self.x.fm_get(fm, "type"), "single")   # inline comment stripped
        self.x.fm_set(fm, "url", "https://x.com/a/status/1")
        self.x.fm_set(fm, "brand_new", "1")
        again, body2 = self.x.split_doc(self.x.join_doc(fm, body))
        self.assertEqual(self.x.fm_get(again, "url"), "https://x.com/a/status/1")
        self.assertEqual(self.x.fm_get(again, "brand_new"), "1")
        self.assertEqual(body, body2)


class Embed(unittest.TestCase):
    def test_parse(self):
        text, date, author, media = load().parse_embed(EMBED)
        self.assertEqual(text, "第一行没有句号\n第二行 & 链接 https://t.co/abc")
        self.assertEqual(date, "2026-11-24")
        self.assertEqual(author, "Example Dev")
        self.assertEqual(media, 1)                       # the pic link is dropped from the text but counted

    def test_no_text(self):
        with self.assertRaises(ValueError):
            load().parse_embed({"html": "<blockquote></blockquote>"})


class Archive(unittest.TestCase):
    def setUp(self):
        self.x = load()
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.x.ROOT = root
        self.x.PUBLISHED = root / "content" / "published"
        self.x.DIFFS = root / "voice" / "diffs"
        self.x.LEDGER = root / "content" / "LEDGER.md"
        (root / "content" / "drafts").mkdir(parents=True)
        self.x.PUBLISHED.mkdir(parents=True)
        self.draft = root / "content" / "drafts" / "2026-11-24-demo.md"
        self.draft.write_text(DRAFT, encoding="utf-8")
        self.x.fetch_posted = lambda url: self.x.parse_embed(EMBED)

    def tearDown(self):
        self.tmp.cleanup()

    def run_archive(self, **kw):
        args = argparse.Namespace(draft=str(self.draft), urls=["https://x.com/example_dev/status/123"],
                                  published=None, text_file=None, no_fetch=False, force=False)
        vars(args).update(kw)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.x.cmd_archive(args)
        return out.getvalue()

    def test_archive_writes_link_text_and_diff(self):
        self.run_archive()
        dest = self.x.PUBLISHED / "2026-11" / "2026-11-24-demo.md"
        self.assertFalse(self.draft.exists())
        fm, body = self.x.split_doc(dest.read_text(encoding="utf-8"))
        self.assertEqual(self.x.fm_get(fm, "status"), "published")
        self.assertEqual(self.x.fm_get(fm, "url"), "https://x.com/example_dev/status/123")
        self.assertEqual(self.x.fm_get(fm, "published"), "2026-11-24")     # date came from the live post
        self.assertEqual(self.x.fm_get(fm, "edited_lines"), "3")
        self.assertIn("第一行没有句号", body)                                # live text replaced the draft
        self.assertNotIn("第一行有句号。", body)
        self.assertIn("事实来源：示例", body)                                # notes kept
        self.assertIn("[图] assets/posts/demo/fig.png", body)                # media line kept
        diff = (self.x.DIFFS / "2026-11-24-demo.diff").read_text(encoding="utf-8")
        self.assertIn("-第一行有句号。", diff)
        self.assertIn("+第一行没有句号", diff)
        self.assertNotIn("example.com", diff)                                # links normalised
        self.assertIn("2026-11-24", self.x.LEDGER.read_text(encoding="utf-8"))

    def test_warns_when_live_post_has_media_the_repo_lacks(self):
        self.draft.write_text(DRAFT.replace("media: assets/posts/demo/fig.png", "media:"), encoding="utf-8")
        self.assertIn("线上这条带了 1 个图片或视频", self.run_archive())

    def test_no_media_warning_when_recorded(self):
        self.assertNotIn("线上这条带了", self.run_archive())

    def test_wrong_link_changes_nothing(self):
        def boom(url):
            raise OSError("HTTP Error 404: Not Found")
        self.x.fetch_posted = boom
        with self.assertRaises(SystemExit):
            self.run_archive()
        self.assertTrue(self.draft.exists())
        self.assertFalse((self.x.PUBLISHED / "2026-11").exists())

    def test_no_fetch_keeps_draft_text(self):
        self.run_archive(no_fetch=True, published="2026-11-25 21:30")
        dest = self.x.PUBLISHED / "2026-11" / "2026-11-24-demo.md"
        text = dest.read_text(encoding="utf-8")
        self.assertIn("第一行有句号。", text)
        self.assertIn("未与线上核对", text)
        self.assertFalse(self.x.DIFFS.exists())

    def test_article_keeps_each_figure_in_its_section(self):
        self.draft.write_text(ARTICLE, encoding="utf-8")
        self.run_archive(published="2026-11-25 21:30")
        text = (self.x.PUBLISHED / "2026-11" / "2026-11-24-demo.md").read_text(encoding="utf-8")
        marks = ["## 第一节", "[图] assets/articles/2026-11-24-demo/fig1.png", "## 第二节",
                 "[图] assets/articles/2026-11-24-demo/fig2.png", "结尾一句。", "未与线上核对"]
        self.assertEqual([text.count(m) for m in marks], [1] * len(marks))
        self.assertEqual(sorted(marks, key=text.index), marks)               # figures stay between sections
        self.assertIn("事实来源：示例", text)
        self.assertNotIn("20/280", text)

    def test_article_with_users_text_lists_figures_after_it(self):
        self.draft.write_text(ARTICLE, encoding="utf-8")
        final = Path(self.tmp.name) / "final.txt"
        final.write_text("用户改过的终稿。", encoding="utf-8")
        self.run_archive(published="2026-11-25", text_file=str(final))
        text = (self.x.PUBLISHED / "2026-11" / "2026-11-24-demo.md").read_text(encoding="utf-8")
        self.assertLess(text.index("用户改过的终稿。"), text.index("[图] assets/articles/2026-11-24-demo/fig1.png"))
        self.assertNotIn("## 第一节", text)

    def test_refuses_second_archive(self):
        self.run_archive()
        self.draft = self.x.PUBLISHED / "2026-11" / "2026-11-24-demo.md"
        with self.assertRaises(SystemExit):
            self.run_archive()

    def test_metrics_keep_history(self):
        self.run_archive()
        dest = self.x.PUBLISHED / "2026-11" / "2026-11-24-demo.md"
        for pairs, day in ((["impressions=800", "replies=2"], "2026-11-26"),
                           (["impressions=1500", "replies=4"], "2026-12-01")):
            with contextlib.redirect_stdout(io.StringIO()):
                self.x.cmd_metrics(argparse.Namespace(file=str(dest), pairs=pairs, measured=day))
        fm, body = self.x.split_doc(dest.read_text(encoding="utf-8"))
        self.assertEqual(self.x.fm_get(fm, "impressions"), "1500")
        self.assertIn("数据 2026-11-26：impressions=800 replies=2", body)
        self.assertIn("数据 2026-12-01：impressions=1500 replies=4", body)
        self.assertIn("| 1500 | 4 |", self.x.LEDGER.read_text(encoding="utf-8"))

    def test_unknown_metric_rejected(self):
        self.run_archive()
        dest = self.x.PUBLISHED / "2026-11" / "2026-11-24-demo.md"
        with self.assertRaises(SystemExit):
            self.x.cmd_metrics(argparse.Namespace(file=str(dest), pairs=["views=3"], measured=None))


class Paste(unittest.TestCase):
    def setUp(self):
        self.x = load()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.x.ROOT = self.root
        self.draft = self.root / "2026-11-24-demo.md"

    def tearDown(self):
        self.tmp.cleanup()

    def run_paste(self, text, out=None):
        self.draft.write_text(text, encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            self.x.cmd_paste(argparse.Namespace(file=str(self.draft), out=out))
        return printed.getvalue()

    def test_page_has_title_formatted_body_and_figure_markers(self):
        printed = self.run_paste(ARTICLE)
        page = (self.root / "assets" / "articles" / "2026-11-24-demo" / "src" / "paste.html").read_text(encoding="utf-8")
        self.assertIn('<div id="title">示例文章的标题</div>', page)
        for piece in ("<h2>第一节</h2>", "<strong>重点</strong>", "&lt;尖括号&gt;", "<li>列表一</li><li>列表二</li>",
                      "<blockquote>引用里的命令</blockquote>", "<p>结尾一句。</p>"):
            self.assertIn(piece, page)
        marks = ["<h2>第一节</h2>", "这里插入图 1：fig1.png", "<h2>第二节</h2>", "这里插入图 2：fig2.png", "结尾一句。"]
        self.assertEqual(sorted(marks, key=page.index), marks)
        self.assertNotIn("事实来源", page)                                    # notes never reach the editor
        self.assertNotIn("20/280", page)
        self.assertIn("封面：assets/articles/2026-11-24-demo/cover.png", page)
        self.assertIn("图 2：assets/articles/2026-11-24-demo/fig2.png", page)
        self.assertIn("图 2 张", printed)
        self.assertNotIn("⚠️", printed)

    def test_markdown_image_and_missing_figure(self):
        text = ARTICLE.replace("[图] assets/articles/2026-11-24-demo/fig1.png（第一张图）",
                               "![](../../assets/articles/2026-11-24-demo/fig1.png)")
        text = text.replace("[图] assets/articles/2026-11-24-demo/fig2.png（第二张图）\n\n", "")
        out = self.root / "custom.html"
        printed = self.run_paste(text, out=str(out))
        page = out.read_text(encoding="utf-8")
        self.assertIn("这里插入图 1：fig1.png", page)
        self.assertNotIn("这里插入图 2", page)
        self.assertIn("media 里有图没出现在正文", printed)
        self.assertIn("fig2.png", printed)

    def test_only_articles_with_a_title(self):
        with self.assertRaises(SystemExit):
            self.run_paste(DRAFT)
        with self.assertRaises(SystemExit):
            self.run_paste(ARTICLE.replace("title: 示例文章的标题\n", "").replace("hook: 开头第一句\n", ""))


if __name__ == "__main__":
    unittest.main()
