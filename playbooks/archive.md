# 归档：回填链接

输入：草稿路径，和用户发布后的帖子链接。串可以给每一条的链接，按顺序。缺链接就先问，不要猜。

## 1. 跑脚本

```bash
python3 scripts/xpost.py archive content/drafts/<文件>.md <链接> [--published "YYYY-MM-DD HH:MM"]
```

脚本做 5 件事：把草稿移到 `content/published/YYYY-MM/`；回填 `url`、`published`、`status`；从 X 的公开 embed 接口取**线上实发的正文**替换草稿正文；把你的终稿和实发正文的差别存成 `voice/diffs/<文件>.diff`；重建 `content/LEDGER.md`。

脚本先去线上取这条帖子，**取不到就停下，什么都不改**。这一步同时是在核对链接：贴错了、帖子删了，都会在这里被挡住。

三种取不到正文的情况：

- **X 文章**：接口不给正文，脚本按草稿正文归档，每张图的 `[图]` 行留在原来的小节里。发布时改过的话，请用户把终稿存成文件，用 `--text-file` 传，这时图片行列在正文后面。文章的发布时间接口也不给，用 `--published "YYYY-MM-DD HH:MM"` 写上。
  文章的 caption 取得回来：`python3 scripts/xpost.py fetch <链接> --out <临时目录>`。把实发的 caption 记进归档文件的备注，和你交付的那条对一下，用户改过的地方按第 2 步告诉他。
- **长帖**：接口可能截断，脚本会提示并保留草稿正文，同样可以用 `--text-file`。
- **账号不公开或断网**：和用户确认链接无误后，加 `--no-fetch` 按草稿正文归档，文件末尾会标「未与线上核对」。

脚本还会在 frontmatter 里写 `edited_lines`：用户改了你的终稿几行。0 表示原样发出。

脚本提示「线上这条带了图片或视频，草稿的 media 是空的」时，向用户要文件，放进 `assets/posts/<日期-slug>/` 并回填 `media`。配图是这条帖子的一部分，不能只归档文字。

## 2. 读 diff

有 diff 就读一遍，用 1 到 3 行告诉用户他改了什么（删了哪句、标点怎么变、换了哪个词）。同一种改法在以前的 diff 或 `voice/corrections.md` 里出现过，就指出来，建议跑一次 `playbooks/learn.md`。

不要因为一次改动就去改 `voice/profile.md`，那是 learn 的事。

## 3. 收尾

- 题目来自选题池的，在 `content/ideas.md` 里把它移到「已用」。
- 提交 `archive: <slug>`。
- 提醒用户：48 小时后把数据给你，你来回填。

## 4. 回填数据（48 小时后）

用户从 X 的 Analytics 里报数，你跑：

```bash
python3 scripts/xpost.py metrics content/published/YYYY-MM/<文件>.md impressions=1200 replies=3 reposts=1 likes=20 bookmarks=4 follows=2
```

**数据只能来自用户，不要估。** 没给的项留空。

`content/LEDGER.md` 满 5 条新归档还没学过，就提醒用户跑 `playbooks/learn.md`。
