#!/usr/bin/env python3
"""Build the README figures: HTML drawn here, rendered by scripts/render.py.

  python3 docs/img/src/build.py
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
RENDER = HERE.parents[2] / "scripts" / "render.py"

CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: %(w)dpx; height: %(h)dpx; overflow: hidden; }
body {
  font-family: "PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif;
  color: #1f1d1a; background: #f5f0e6; position: relative;
}
body::before { content: ""; position: absolute; inset: 14px; border: 1px solid #d9d0bf; border-radius: 6px; }
.serif { font-family: "Songti SC", "Noto Serif CJK SC", "STSong", serif; }
.mono { font-family: "SF Mono", "JetBrains Mono", Menlo, Consolas, monospace; }
.wrap { position: absolute; inset: 14px; padding: 34px 44px; }
h1 { font-family: "Songti SC", "Noto Serif CJK SC", "STSong", serif; font-size: 34px; font-weight: 700; letter-spacing: 1px; }
.sub { margin-top: 8px; font-size: 17px; color: #6b6459; }
.tag { display: inline-block; font-size: 13px; padding: 2px 9px; border-radius: 3px; letter-spacing: 1px; }
.tag.you { background: #b8342a; color: #fff; }
.tag.ai { background: #2f5d8a; color: #fff; }
.tag.machine { background: #8a8172; color: #fff; }
.card { background: #fffdf8; border: 1px solid #d9d0bf; border-radius: 6px; padding: 16px 16px 14px; }
.card.you { border-color: #b8342a; box-shadow: inset 0 3px 0 #b8342a; }
.num { font-family: "Songti SC", "STSong", serif; font-size: 30px; font-weight: 700; color: #b9ae99; line-height: 1; }
.t { margin-top: 10px; font-size: 20px; font-weight: 600; }
.d { margin-top: 8px; font-size: 14.5px; line-height: 1.55; color: #4a453d; }
.f { margin-top: 10px; font-size: 12.5px; color: #8a8172; word-break: break-all; }
.red { color: #b8342a; }
"""


def page(w, h, body, extra=""):
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS % {'w': w, 'h': h}}{extra}"
            f"</style></head><body><div class='wrap'>{body}</div></body></html>")


def banner():
    w, h = 1280, 420
    extra = """
    .name { font-family: "Songti SC", "STSong", serif; font-size: 92px; font-weight: 700; letter-spacing: 1px; line-height: 1; }
    .line { margin-top: 26px; font-size: 30px; }
    .small { margin-top: 16px; font-size: 18px; color: #6b6459; }
    .seal { position: absolute; right: 64px; top: 58px; width: 150px; height: 150px; border: 5px solid #b8342a;
            border-radius: 10px; color: #b8342a; font-family: "Songti SC", "STSong", serif; font-size: 54px; font-weight: 700;
            display: grid; grid-template-columns: 1fr 1fr; place-items: center; padding: 8px; transform: rotate(-4deg); line-height: 1; }
    .steps { position: absolute; left: 44px; right: 44px; bottom: 34px; display: flex; gap: 10px; font-size: 16px; color: #4a453d; }
    .steps span { border-top: 2px solid #1f1d1a; padding-top: 10px; flex: 1; }
    .steps span.you { border-top-color: #b8342a; color: #b8342a; }
    """
    body = """
    <div class="name">x-agent-kit</div>
    <div class="line">让 AI 找题和起稿，发出去的还是<span class="red">你自己的话</span></div>
    <div class="small">给 X 账号用的 agent 工具箱 · 一个放在 git 里的内容仓库模板 · Claude Code / Codex 都能用</div>
    <div class="seal"><span>自</span><span>己</span><span>的</span><span>话</span></div>
    <div class="steps">
      <span>本机雷达找新词</span><span>AI 提名 3 到 5 个</span><span class="you">你拍板</span>
      <span>AI 出稿配图</span><span class="you">你手动发布</span><span>回填链接，学你的改动</span>
    </div>
    """
    return w, h, page(w, h, body, extra)


def flow():
    w, h = 1280, 590
    extra = """
    .row { margin-top: 30px; display: grid; grid-template-columns: repeat(6, 1fr); gap: 14px; }
    .card { height: 250px; position: relative; }
    .card .tag { position: absolute; right: 12px; top: 14px; }
    .back { margin-top: 26px; position: relative; height: 96px; }
    .back .bar { position: absolute; left: 16.5%; right: 8%; top: 0; height: 40px; border: 2px solid #b8342a; border-top: none;
                 border-radius: 0 0 8px 8px; }
    .back .head { position: absolute; left: calc(16.5% - 7px); top: -10px; width: 0; height: 0; border-left: 8px solid transparent;
                  border-right: 8px solid transparent; border-bottom: 12px solid #b8342a; }
    .back .txt { position: absolute; left: 0; right: 0; top: 54px; text-align: center; font-size: 17px; color: #4a453d; }
    .legend { position: absolute; right: 44px; top: 44px; display: flex; gap: 14px; font-size: 14px; color: #6b6459; align-items: center; }
    """
    steps = [
        ("1", "本机跑雷达", "machine", "机器", "Hugging Face 热门、GitHub 爆发仓库、新上架。免费档不用任何 key", "radar/reports/"),
        ("2", "今日简报", "ai", "AI", "从雷达和你发过的帖子里提名 3 到 5 个，各带信号、形式和钩子方向", "daily/"),
        ("3", "拍板，亲手试", "you", "你", "选一个，或者今天不发。没试过的东西不能写成体验", "简报里的「你的决定」"),
        ("4", "出稿 配图 体检", "ai", "AI", "先给 3 个钩子让你选。带字的图用 HTML 画，数字都要有来源", "content/drafts/"),
        ("5", "手动发布", "you", "你", "AI 把终稿和图片顺序备好。粘贴、上传、按发布，都是你来", "帖子链接"),
        ("6", "回填", "ai", "AI", "核对链接，取回线上实发的正文，存下你改了哪几行", "content/published/<br>voice/diffs/"),
    ]
    cards = "".join(
        f"<div class='card {'you' if who == 'you' else ''}'><span class='tag {who}'>{label}</span>"
        f"<div class='num'>{n}</div><div class='t'>{t}</div><div class='d'>{d}</div><div class='f mono'>{f}</div></div>"
        for n, t, who, label, d, f in steps)
    body = f"""
    <h1>每天的流程</h1>
    <div class="sub">机器采集，AI 提名和起稿，你拍板、动手、发布</div>
    <div class="legend"><span class="tag machine">机器</span><span class="tag ai">AI</span><span class="tag you">你</span></div>
    <div class="row">{cards}</div>
    <div class="back"><div class="bar"></div><div class="head"></div>
      <div class="txt">你发过的帖子和你的改动，是明天选题和起稿的依据</div></div>
    """
    return w, h, page(w, h, body, extra)


def voice():
    w, h = 1280, 660
    extra = """
    .grid { margin-top: 28px; display: grid; grid-template-columns: 410px 60px 150px 60px 1fr; align-items: center; height: 470px; }
    .col { display: flex; flex-direction: column; gap: 12px; }
    .in { padding: 13px 16px; }
    .in .t { margin-top: 0; font-size: 18px; }
    .in .d { margin-top: 5px; font-size: 14px; }
    .in .f { margin-top: 6px; }
    .no { background: transparent; border-style: dashed; color: #8a8172; }
    .no .t { color: #8a8172; text-decoration: line-through; text-decoration-color: #b8342a; }
    .arrow { text-align: center; font-size: 30px; color: #8a8172; }
    .learn { text-align: center; }
    .learn .box { display: inline-block; background: #1f1d1a; color: #f5f0e6; font-size: 24px; padding: 16px 20px; border-radius: 6px; }
    .learn .d { font-size: 13.5px; margin-top: 12px; }
    .profile { padding: 20px 22px; }
    .profile .t { margin-top: 0; }
    .profile ul { margin: 12px 0 0 0; list-style: none; font-size: 15.5px; line-height: 1.9; color: #4a453d; }
    .profile li::before { content: "·"; margin-right: 8px; color: #b8342a; font-weight: 700; }
    .profile .f { margin-top: 12px; font-size: 14px; color: #1f1d1a; }
    """
    body = """
    <h1>风格是怎么学出来的</h1>
    <div class="sub">三样东西算证据。AI 写、你没改就发的稿子不算</div>
    <div class="grid">
      <div class="col">
        <div class="card in"><div class="t">你明说的纠正</div><div class="d">改稿前先记一行：日期、你的原话、归纳的规则</div><div class="f mono">voice/corrections.md</div></div>
        <div class="card in"><div class="t">你动手改的地方</div><div class="d">回填时对比 AI 终稿和线上实发的正文</div><div class="f mono">voice/diffs/*.diff</div></div>
        <div class="card in"><div class="t">你自己写的文字</div><div class="d">你给的样本，和你自己起稿的帖子</div><div class="f mono">voice/samples/ · drafted_by: user</div></div>
        <div class="card in no"><div class="t">AI 写、你原样发出的稿子</div><div class="d">只说明你能接受，不说明你会这么写</div></div>
      </div>
      <div class="arrow">→</div>
      <div class="learn"><div class="box mono">/learn</div><div class="d">改法出现 1 次只记录<br>2 次来问你<br>3 次建议成规则<br><span class="red">你同意才写入</span></div></div>
      <div class="arrow">→</div>
      <div class="card profile you">
        <div class="t">风格卡 <span class="mono" style="font-size:15px;color:#8a8172">voice/profile.md</span></div>
        <ul><li>硬规则，每条带日期和依据</li><li>句长、断行、标点怎么用</li><li>怎么开头，怎么收尾</li><li>常用的词，从不用的词</li><li>哪类内容跑得好</li></ul>
        <div class="f">不超过 120 行。AI 每次写稿前先读它，再读你最近的 5 条帖子。</div>
      </div>
    </div>
    """
    return w, h, page(w, h, body, extra)


def diff():
    w, h = 1280, 500
    extra = """
    .cols { margin-top: 26px; display: grid; grid-template-columns: 1fr 1fr 330px; gap: 16px; }
    .panel { padding: 18px 20px; height: 270px; }
    .panel .h { font-size: 15px; color: #6b6459; margin-bottom: 12px; display: flex; justify-content: space-between; }
    .panel p { font-size: 19px; line-height: 1.75; }
    del { background: #f3d6d1; color: #8f2a22; text-decoration-color: #8f2a22; }
    ins { background: #d9ead3; color: #2d5a27; text-decoration: none; }
    .note .t { margin-top: 0; font-size: 18px; }
    .note li { margin-top: 10px; font-size: 15px; line-height: 1.55; color: #4a453d; list-style: none; }
    .ex { position: absolute; right: 44px; top: 48px; font-size: 14px; color: #8a8172; border: 1px solid #d9d0bf; padding: 3px 10px; border-radius: 3px; }
    """
    body = """
    <h1>回填时存下的，是你和 AI 的差别</h1>
    <div class="sub">脚本从线上取回实发的正文，和 AI 的终稿逐行对比</div>
    <div class="ex">示例</div>
    <div class="cols">
      <div class="card panel"><div class="h"><span>AI 终稿</span><span class="mono">content/drafts/</span></div>
        <p>AI 写的代码，我加了一条硬规则<del>：</del>单次改动超过 200 行直接退回<del>，让它拆。</del></p>
        <p style="margin-top:14px"><del>不是因为它写得差。是因为</del>超过这个量<del>，</del>我就不再逐行看了<del>。</del></p></div>
      <div class="card panel you"><div class="h"><span>你实际发出的</span><span class="mono">content/published/</span></div>
        <p>AI 写的代码，我加了一条硬规则</p><p>单次改动超过 200 行直接退回</p>
        <p style="margin-top:14px">超过这个量 我就不再逐行看了</p></div>
      <div class="card panel note"><div class="t">进了 <span class="mono" style="font-size:14px">voice/diffs/</span></div>
        <ul><li>句末的句号被删掉</li><li>冒号和逗号换成了换行和空格</li><li>「不是因为…是因为…」整句被删</li>
        <li class="red">同一种改法第 3 次出现时，建议写进风格卡</li></ul></div>
    </div>
    """
    return w, h, page(w, h, body, extra)


FIGURES = {"banner": banner, "flow": flow, "voice": voice, "diff": diff}


def main():
    only = set(sys.argv[1:])
    with tempfile.TemporaryDirectory(prefix="x-agent-kit-figs-") as tmp:
        for name, build in FIGURES.items():
            if only and name not in only:
                continue
            w, h, doc = build()
            src = Path(tmp) / f"{name}.html"
            src.write_text(doc, encoding="utf-8")
            subprocess.run([sys.executable, str(RENDER), str(src), str(OUT / f"{name}.png"),
                            "--width", str(w), "--height", str(h)], check=True)


if __name__ == "__main__":
    main()
