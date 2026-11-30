# 定时：每天打开就知道发什么

分两层。雷达是确定性的脚本，适合交给系统定时。简报需要判断，交给 agent。

## 第一层：定时跑雷达

雷达在你自己的机器上跑，免费档大约 1 分钟，不花钱。

**macOS（launchd）**：`scripts/schedule/x-agent-kit.radar.plist` 是现成的模板，每天 08:30 跑一次。把里面的路径换成你的仓库路径，然后：

```bash
cp scripts/schedule/x-agent-kit.radar.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/x-agent-kit.radar.plist
```

`uvx` 不在 `/opt/homebrew/bin` 或 `/usr/local/bin` 的话，把它所在的目录加进 plist 的 `PATH`。

**Linux（cron）**：

```
30 8 * * * /bin/bash /绝对路径/你的仓库/scripts/radar.sh >> /绝对路径/你的仓库/radar/reports/cron.log 2>&1
```

脚本一天只出一份报告，重复触发会直接退出。

这样每天早上 `radar/reports/` 里已经有当天的报告，你坐下来对 agent 说「今天发什么」，它直接用。

## 第二层：让 agent 也定时出简报

想连简报也提前备好，就让 agent 在雷达之后无人值守跑一次 `playbooks/daily.md`：

```bash
# Claude Code。-p 是无人值守模式，没放行的工具会被直接拒绝，所以要点名
claude -p "读 AGENTS.md，按 playbooks/daily.md 执行" \
  --permission-mode acceptEdits \
  --allowedTools "Bash(scripts/radar.sh:*)" "Bash(git add:*)" "Bash(git commit:*)" "Bash(git log:*)" \
                 "Bash(python3 scripts/xpost.py:*)" "Bash(ls:*)" "Bash(grep:*)" \
                 "Read" "Write" "Edit" "Glob" "Grep"
```

这条命令实测过（Claude Code，2026-11-30）：读完当天 65 条线索，写出 4 个候选的简报并提交，没有推送。同样的写法也跑通过 `playbooks/setup.md`、`draft.md`、`archive.md` 和 `learn.md`：写稿停在 3 个钩子等你选，学风格只给提议不写入，归档会核对链接。要用到的脚本按需加进 `--allowedTools`。

上面没有放行联网。agent 打不开候选仓库的页面，会在简报里写明「未核实」，并把「先只读核实」排进你要做的事。想让它自己核实，就在 `--allowedTools` 里加上 `"WebFetch"`。

Codex 的写法：

```bash
codex exec -s workspace-write -c sandbox_workspace_write.network_access=true \
  "读 AGENTS.md，按 playbooks/daily.md 执行"
```

这条也实测过（Codex CLI 0.172.0，2026-11-30），同样的写法跑通了 `daily.md`、`draft.md` 和 `archive.md`。两点要知道：Codex 的沙箱默认不联网，雷达和回填都要联网，所以要打开 `network_access`；沙箱可能不让写 `.git`，提交那一步被拦住时 agent 会告诉你，自己提交一下就行。

把它接在雷达后面，放进同一个定时任务。前提是 `account.yml` 已经填完，否则 agent 会停在初始化。

用自带定时功能的 agent（比如桌面端的定时任务）也一样：让它每天在这个目录里执行同一句话。

## 云端 agent 的限制

雷达要在本机跑，云端的 agent 跑不了 `scripts/radar.sh`。要让云端 agent 出简报，就得先在本机跑完雷达并把报告推上去，它再读仓库里的报告。数据源只有历史帖子和选题池时，它不需要雷达也能给候选，只是少了新词这一路。

## 不要定时的事

发布。任何定时任务都不应该碰发布，这个仓库的脚本里也没有发布的代码。
