# 参考作者和文章

`reference/` 放三样东西：想学的作者、想反复看的文章、X 的推荐算法源码。

## 加一个想学的作者

1. 建目录 `reference/authors/<handle>/`，从 `reference/authors/_template/` 复制 `style-card.md`。
2. 收集他的帖子到 `posts/`，至少 10 条，少了看不出规律。三种来源：
   - 短帖：`python3 scripts/xpost.py fetch <链接> --out reference/authors/<handle>/posts`
   - 长帖和 X 文章：接口取不全，请用户复制正文存成文件。
   - 装了 baoyu-skills 的话，`baoyu-danger-x-to-markdown` 能转整篇，但它走的是非官方接口，用之前要用户明确同意。
3. 写风格卡，只回答 4 个问题：他怎么开头、正文怎么搭、怎么收尾、哪一点是他独有的。每条结论带 2 个以上的例子路径。
4. 最后一节写清「能学的」和「不能抄的」。能学的是结构和节奏。不能抄的是他的句子、他的经历、他的数字。

**用的时候**：写稿时如果用户说「这条用某某的结构」，只取风格卡里的骨架，句子全部用用户自己的话，并过一遍 `voice/profile.md`。

## 版权

别人的帖子和文章是别人的作品。**你的仓库如果是公开的，`posts/` 里的全文不要提交**，只留链接和你自己写的风格卡。把下面这行加进 `.gitignore`：

```
reference/authors/*/posts/
```

私有仓库自己留着看没问题。

## 存一篇文章

在 `reference/reading-list.md` 加一行：标题、作者、链接、你自己的一句话总结（它教了什么、没教什么）。全文同样只放私有仓库。

## 更新算法源码

```bash
git submodule update --remote reference/x-algorithm
```

更新后对照 `strategy/04-algorithm.md` 逐项重核数字，改掉变了的，更新文件开头的 commit 和日期，再同步 `AGENTS.md` 的「算法事实」一节。
