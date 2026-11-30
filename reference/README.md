# reference：你想学的东西

| 路径 | 放什么 | 入库吗 |
|---|---|---|
| `x-algorithm/` | X 推荐算法的开源代码，git submodule，钉在一个 commit | 只记 commit，不复制代码 |
| `authors/<handle>/` | 你想学的作者：他的帖子和你提炼的风格卡 | 风格卡入库。帖子全文只在私有仓库入库 |
| `reading-list.md` | 值得反复看的长文：链接和你自己的一句话总结 | 入库 |

怎么加、怎么用、版权怎么处理，见 `playbooks/reference.md`。

第一次克隆后拉取算法源码：

```bash
git submodule update --init
```

读懂之后的结论在 `strategy/04-algorithm.md`，agent 平时读的是那一份。
