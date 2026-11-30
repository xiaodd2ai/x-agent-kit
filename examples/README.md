# 示例：一条帖子从简报到风格卡

**这里的账号、仓库、数字全部是虚构的**，只为了让你看清每个文件长什么样。文件由仓库里的脚本真实生成，格式和你自己用的时候一致。看完可以整个删掉。

按顺序看：

| 文件 | 它是什么 | 在你的仓库里对应 |
|---|---|---|
| [`0-daily-brief.md`](0-daily-brief.md) | 早上的简报：3 个候选，和当天的决定 | `daily/YYYY-MM-DD.md` |
| [`1-draft.md`](1-draft.md) | AI 交的终稿 | `content/drafts/` |
| [`2-published.md`](2-published.md) | 归档之后：链接、线上实发的正文、48 小时后的数据 | `content/published/YYYY-MM/` |
| [`3-voice-diff.diff`](3-voice-diff.diff) | 终稿和实发正文的差别，脚本自动存 | `voice/diffs/` |
| [`4-corrections.md`](4-corrections.md) | 这位用户明说过的两次纠正 | `voice/corrections.md` |
| [`5-profile.md`](5-profile.md) | 发了 6 条之后，`/learn` 提炼出的风格卡 | `voice/profile.md` |

值得注意的三处：

- `1-draft.md` 到 `2-published.md`，用户删掉了所有句号，把冒号和逗号换成了换行，还删了一句「不是因为……是因为……」。他一个字没说，这些都进了 `3-voice-diff.diff`。
- `2-published.md` 的 `edited_lines: 9` 说明这条被改得很多，所以它算得上风格样本。原样发出的稿子是 0，不算。
- `5-profile.md` 里每条规则后面都有依据。只出现过 1 次的改法在「观察」里，没有写成规则。
