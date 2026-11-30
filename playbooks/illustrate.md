# 配图

目标：每条内容配上能独立传播的图。图里的每个数字和说法都算稿子的一部分，同样要有来源，同样过红线。

## 1. 先定配什么

| 类型 | 配图 |
|---|---|
| 单帖 | 1 张。数据卡、对比表、流程图、终端或界面截图，选最能让人停下来的那一种 |
| 串 | 第 1 条必配，其余按需，最多 4 张 |
| 文章 | 1 张封面（5:2），加 3 到 5 张正文图，每个小节最多 1 张 |

## 2. 两条出图路线

**带准确文字的图（命令、参数、数字、表格、流程）用 HTML 画，再截图。** 图像模型会把字画错。

```bash
python3 scripts/render.py assets/posts/<日期-slug>/src/fig1.html assets/posts/<日期-slug>/fig1.png --width 1200 --height 675
```

HTML 源文件留在 `src/`。配色和字体全篇统一。

**封面和氛围图用 Codex 出图。** 走的是用户自己的 Codex 登录，不需要 API key：

```bash
python3 scripts/codex_imagegen.py --image assets/articles/<日期-slug>/cover-bg.png \
  --prompt-file assets/articles/<日期-slug>/prompts/cover-bg.md --aspect 5:2
```

- 提示词写成文件存进 `prompts/`，下次改图能复用。
- **生成图里不放文字**，在提示词里明说「no text」，并给标题留出空白。标题用 HTML 叠上去，再用 `scripts/render.py` 渲染成最终的图。
- 要参考图就加 `--ref <图片>`。
- 没有 Codex 登录：只走 HTML 路线，或者请用户自己提供图。

用户装了 [baoyu-skills](https://github.com/JimLiu/baoyu-skills) 的话，它的封面、文章配图、信息图技能也能用，`codex-cli` 后端可以指到这个脚本（环境变量 `BAOYU_CODEX_IMAGEGEN_BIN`）。这是可选项，不装不影响任何流程。

## 3. 截图的红线

用户给的截图发布前逐张检查：公司名、同事姓名、内网地址、客户信息、聊天对象的头像和昵称。有就打码或重截，拿不准标 `⚠️ 待确认是否可公开`。

## 4. 验收

- 把图打开看一遍。手机宽度下最小的字还看得清吗？
- 图里的数字和正文一致吗？
- 没有别人的 logo 和水印？

通过后更新草稿 frontmatter 的 `media`，并在正文相应位置加一行 `[图] <路径>（一句话说明图里是什么）`。提交 `draft: <slug> 配图`。
