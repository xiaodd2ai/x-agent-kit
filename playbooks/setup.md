# 初始化

目标：把 `account.yml` 填完，生成定位、支柱和风格卡的第一版，确认工具能跑。全程不替用户编任何账号事实。

## 1. 读现状

读 `account.yml`，列出还空着的字段。

## 2. 一轮问清

把空着的字段合成一轮问题（不要一个一个问）：handle、是否开了 Premium、bio 原文、一句话定位、写给谁、2 到 4 个支柱（各自占比和作用）、红线、每周节奏、领域关键词。

用户说不清支柱时，根据他说的「做过什么」给 2 套划分让他选。不要替他假设他做过什么。

## 3. 写文件

- `account.yml`：填入回答。
- `strategy/01-positioning.md`：把 `<待填>` 换成回答。
- `strategy/02-pillars.md`：每个支柱写「为什么写、6 到 10 个可写的角度、容易踩的红线、标题范式」。角度只能来自用户说他做过的事。
- `radar/config.json`：`topics` 换成用户的领域关键词（正则），`known_terms` 填他已经写过的词。

## 4. 风格卡第一版

向用户要 5 到 10 段他自己写的、自己满意的文字（旧帖、博客段落、群里的长消息都行），存进 `voice/samples/`，一段一个文件。按 `playbooks/learn.md` 的方法写 `voice/profile.md` 第一版。

没有样本就保留模板自带的默认风格卡，并告诉用户：归档满 5 条之后再学。

## 5. 检查工具

逐项跑，缺什么告诉用户怎么装，不要自己装：

```bash
git submodule update --init          # 算法源码 reference/x-algorithm
uvx --version                        # 跑雷达要 uv
python3 scripts/xpost.py ledger      # 脚本只用标准库
python3 scripts/render.py --help     # 出图要本机有 Chrome
```

`git submodule update --init` 之后 `reference/x-algorithm` 还是空的，说明子模块没登记上，告诉用户补一条：`git submodule add --depth 1 https://github.com/xai-org/x-algorithm.git reference/x-algorithm`。没有它不影响日常使用，agent 平时读的是 `strategy/04-algorithm.md`。

可选：`codex`（用 ChatGPT 登录出图）、`bun` 或 `npx`（baoyu-skills 的出图和填草稿）。Claude Code 提示 baoyu-skills 没装时，告诉用户运行 `claude plugin install baoyu-skills@baoyu-skills --scope project`，不装也不影响找题和写稿。

## 6. 第一次跑雷达

```bash
scripts/radar.sh
```

第一次只是建立快照，基本只会报出 GitHub 爆发仓库。**如实告诉用户，不要说成「今天没什么新东西」。** 第二天起才有完整的变化。

## 7. 收尾

提交 `setup: 初始化 <handle>`。用 5 行以内告诉用户：填了什么、还缺什么、明天怎么开始（说「今天发什么」）。
