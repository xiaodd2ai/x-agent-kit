![x-agent-kit](docs/img/banner.png)

# x-agent-kit

一个放在 git 里的 X（Twitter）内容仓库模板。AI 每天替你找题、起稿、配图，**发布键永远是你自己按**，发完把链接回填进仓库。帖子攒得越多，AI 写出来的东西越像你本人。

规则写在 `AGENTS.md`，Claude Code 和 Codex 都读得到。复制这个模板，填一个 `account.yml`，就能开始用。

## 它管三件事

| 你的问题 | 这个仓库怎么做 |
|---|---|
| 每天不知道发什么 | 本机跑[新词雷达](https://github.com/zhuyansen/new-term-radar)，AI 结合雷达和你发过的帖子，每天提名 3 到 5 个候选，你拍板 |
| AI 写的东西一股 AI 味 | 你的每次纠正、你对稿子的每处改动、你实际发出去的正文，都留在仓库里，定期提炼成你的风格卡 |
| 发完就散了，没有积累 | 每条帖子回填链接、实发正文和数据，生成一张台账。git 历史就是你的写作记录 |

## 每天的流程

![每天的流程](docs/img/flow.png)

| # | 步骤 | 谁做 | 你说一句 |
|---|---|---|---|
| 1 | 本机跑雷达 | 脚本 | 可以交给定时任务 |
| 2 | 今日简报：3 到 5 个候选，各带信号、形式、钩子方向 | AI | 「今天发什么」或 `/daily` |
| 3 | 拍板，亲手试一下选中的东西 | **你** | 「写第 2 个」 |
| 4 | 先给 3 个钩子，选定后成稿、配图、体检 | AI | `/draft` `/illustrate` `/polish` |
| 5 | 发布 | **你** | AI 最多把稿子填进编辑器停在草稿 |
| 6 | 回填链接，取回线上实发的正文，存下你的改动 | AI | 「发了，链接是 …」或 `/archive` |

两条不会变的规则：

- **AI 不发布。** 仓库里没有任何发布的代码，规则里写明不点 `Post`。
- **没试过的东西不写成体验。** 雷达报出一个新词，你没亲手用过，稿子就只能写它是什么、信号数字和你的判断。

## 开始用

需要：`git`、`python3`、[`uv`](https://docs.astral.sh/uv/)（跑雷达）、Chrome（出图），以及 Claude Code 或 Codex。

```bash
# 1. 点 GitHub 上的「Use this template」建你自己的仓库（建议私有），然后克隆
git clone --recurse-submodules <你的仓库地址>
cd <你的仓库>

# 2. 填 account.yml。只有这一个文件必须手填，留空的 agent 会问你
$EDITOR account.yml

# 3. 打开 agent，初始化
claude          # 然后输入 /setup
# 或者 codex，然后说：按 playbooks/setup.md 初始化
```

`/setup` 会把没填的问完，生成你的定位、内容支柱和风格卡第一版，检查工具，并跑第一次雷达。第二天起对它说「今天发什么」。

想先看看每个文件最后长什么样，[`examples/`](examples/) 里有一条虚构帖子从简报到风格卡的全过程。

`reference/x-algorithm` 是空目录的话，补一句 `git submodule update --init`。还是空的，就用 `git submodule add --depth 1 https://github.com/xai-org/x-algorithm.git reference/x-algorithm` 重新登记。

## 风格是怎么学出来的

![风格是怎么学出来的](docs/img/voice.png)

三样东西算证据：

1. **你明说的纠正。** 你让 AI 改稿，它在改之前先往 `voice/corrections.md` 记一行：日期、你的原话、归纳出的规则。说过一次的话不用说第二次。
2. **你动手改的地方。** 回填时脚本从线上取回你实际发出的正文，和 AI 的终稿逐行对比，差别存进 `voice/diffs/`。
3. **你自己写的文字。** 你给的样本，和你自己起稿的帖子。

AI 写、你原样发出去的稿子不算样本。拿它当范例学，只会越学越像 AI。

![回填时存下的差别](docs/img/diff.png)

攒够 5 条，说一句「学一下我的风格」（`/learn`）。它把上面三样提炼成 `voice/profile.md`：同一种改法出现 1 次只记录，2 次来问你，3 次才建议写成规则，而且你同意了才写入。之后每次写稿，AI 先读这张卡，再读你最近的 5 条帖子。

还有一个现实的理由。X 开源的推荐算法里有一条规则：账号被判成 AI 水文，对非粉丝的推荐隐藏 7 天。出处见 [`strategy/04-algorithm.md`](strategy/04-algorithm.md)。

## 目录

```
account.yml              唯一必填：handle、bio、Premium、支柱、读者、红线
AGENTS.md                给 agent 的规则。CLAUDE.md 只有一行，指向它
playbooks/               11 个流程说明，每个对应一个斜杠命令
radar/                   雷达的配置和每天的报告
daily/                   每天的简报，和你当天的决定
content/drafts/          草稿
content/published/       已发布：链接、线上实发的正文、数据
content/LEDGER.md        发布台账，由脚本生成
voice/                   风格卡、纠正记录、改动 diff、你的样本
reference/               想学的作者、阅读清单、X 算法源码（子模块）
strategy/                定位、支柱、增长节奏、算法事实清单
templates/               钩子库，单帖、串、文章、简报的结构
scripts/                 雷达、字数、回填、出图
examples/                一条虚构帖子的全过程，看完可以删
tests/                   脚本的离线测试
```

## 脚本

全部只用 Python 标准库和 bash。

| 命令 | 做什么 |
|---|---|
| `scripts/radar.sh` | 在本机跑一次雷达，报告写进 `radar/reports/` |
| `python3 scripts/xpost.py count <草稿>` | 按 X 的权重规则数字数：中文 2，英文 1，链接 23 |
| `python3 scripts/xpost.py archive <草稿> <链接>` | 核对链接，回填发布信息和线上正文，存 diff，重建台账 |
| `python3 scripts/xpost.py metrics <文件> impressions=… replies=…` | 回填数据，每次留一条历史记录 |
| `python3 scripts/xpost.py fetch <链接> --out <目录>` | 把一条公开帖子存成参考文件 |
| `python3 scripts/render.py <html> <png>` | 用本机 Chrome 把 HTML 渲染成图。这页的 4 张图就是这么出的 |

脚本有离线测试：`python3 -m unittest discover -s tests`。

`archive` 和 `fetch` 读的是 X 的公开 embed 接口，不需要登录，不需要 API key。普通帖子能取回正文。X 文章不走这个接口，超长帖可能被截断，这两种要你自己提供终稿。

## 本机雷达

雷达是 [zhuyansen/new-term-radar](https://github.com/zhuyansen/new-term-radar)，版本钉在 `radar/VERSION`。

- **免费档**（默认）：Hugging Face 热门榜、GitHub 爆发仓库、公开的上架列表。不需要任何 key，一次大约 1 分钟。
- **付费档**：`RADAR_TIER=paid scripts/radar.sh`。加上 X 账号里第一次出现的名字、名字评分和关键词表，需要雷达文档里说的数据 key，花费以它的 README 为准。

两件要知道的事：第一次运行只是建立快照，第二天起才有完整的变化；GitHub 爆发榜里混着刷星的钓鱼仓库，`playbooks/daily.md` 要求 agent 把它们筛掉，你自己也别去下载来历不明的安装包。

定时怎么配见 [`docs/schedule.md`](docs/schedule.md)。

## 配图

- **带准确文字的图**（命令、数字、表格、流程）：写成 HTML，用 `scripts/render.py` 渲染。图像模型会把字画错。
- **封面和氛围图**：仓库的 `.claude/settings.json` 启用了 [baoyu-skills](https://github.com/JimLiu/baoyu-skills)，里面有封面、文章配图、信息图和结构图的技能。Claude Code 里第一次用先装一下：`claude plugin install baoyu-skills@baoyu-skills --scope project`。有 Codex 登录的话，`scripts/codex_imagegen.py` 不需要 API key 也能出图。
- 都不想装也行，只走 HTML 这一条路。

## 算法事实

[`strategy/04-algorithm.md`](strategy/04-algorithm.md) 是从 [xai-org/x-algorithm](https://github.com/xai-org/x-algorithm) 源码里逐项核出来的清单，每条带文件出处：各个动作的权重、同作者衰减、新帖扶持位的条件、48 小时门槛、AI 水文规则。源码作为子模块钉在 `reference/x-algorithm`。

上游的参数一直在变。清单开头写着核对时的 commit 和日期，子模块超过两个月没更新，agent 会先提醒你更新再引用。

## 它不做的事

- 不发布，不定时发布，不代你互动。
- 不抓取 X。数据（曝光、回复、涨粉）由你从 Analytics 里报给它。
- 不替你编经历和数字。没有来源的地方它写 `<待填>`。

## 别人的内容

`reference/authors/` 用来放你想学的作者的帖子。别人的全文只适合留在私有仓库，公开仓库只留链接和你自己写的风格卡，做法见 [`playbooks/reference.md`](playbooks/reference.md)。

## 致谢

- [zhuyansen/new-term-radar](https://github.com/zhuyansen/new-term-radar)（MIT）：新词雷达
- [JimLiu/baoyu-skills](https://github.com/JimLiu/baoyu-skills)（MIT）：配图和填草稿的技能
- [xai-org/x-algorithm](https://github.com/xai-org/x-algorithm)（Apache-2.0）：推荐算法源码

## License

[MIT](LICENSE)
