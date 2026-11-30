# For You 算法事实清单

> 来源：`reference/x-algorithm`（[xai-org/x-algorithm](https://github.com/xai-org/x-algorithm)，commit `52d4598`，2026-11-25，2026-11-30 逐项核对）。
> **这份文件只记代码里写了什么，不记猜测。** 每条带文件出处，可以自己去核。
> 上游的说明是：定时脚本把仓库里的默认值同步成主要的线上值（README「Experiments and Configuration」）。
> 数字会变。仓库自带的例子是互关加成：2026-07-13 上线时是 20，07-24 改成 15（`docs/BIDIRECTIONAL_BOOST_CHANGE.md`）。
> **子模块超过两个月没更新，就不要拿这里的数字下结论**，先按 `playbooks/reference.md` 更新并重核。

---

## 一、排序分怎么算

```
最终分 = Σ ( 权重 × 模型预测「这个读者会做这个动作」的概率 )
```

权重乘的是**预测概率**，不是互动计数。`home-mixer/params/param.rs` 的注释专门写了：把权重比例读成「1 次举报抵 468 个赞」是错的。举报的系数大，是因为举报本身极少见，系数不够大预测值就影响不了排序。

### 正权重

出处：`home-mixer/params/param.rs`

| 动作 | 权重 | 对写稿的含义 |
|---|---|---|
| 复制链接分享 `share_via_copy_link` | **20.0** | 单项最高。值得被复制链接丢进工作群的内容最赚 |
| 回复 `reply` | **5.0** | 约是点赞的 7 倍 |
| ↳ 互关作者加成 `bidirectional_follow_reply_weight_boost` | **+15.0** | 互关的人，回复这一项合计 20.0。演变见 `docs/BIDIRECTIONAL_BOOST_CHANGE.md` |
| 引用 `quote` | 5.0 | 留一个能被引用、能被反驳的明确立场 |
| 私信分享 `share_via_dm` | 5.0 | 值得转给同事 |
| 关注作者 `follow_author` | 4.0 | 一条帖子能不能让人顺手点关注 |
| 分享 `share` | 2.118 | |
| 转发 `retweet` | 1.0 | |
| **点赞 `favorite`** | **0.708** | 比想象中低 |
| 点进详情后的停留时长 `cont_click_dwell_time` | 0.385 | 连续值，单位代码里没写 |
| 点进帖子 `click` | 0.274 | |
| 点外链 `open_link` | 0.2 | 正数，外链不扣分 |
| 停留 `dwell` | 0.05 | |
| 展开图片 `photo_expand` | 0.05 | |
| 点引用帖 `quoted_click` | 0.05 | |
| 未探索帖 `post_unexplored` | 0.015 | 只对关注者生效（`PostUnexploredIncludeOutOfNetwork` = false） |
| 停留时长 `cont_dwell_time` | 0.0075 | 连续值 |
| 点头像进主页 `profile_click` | 0.0 | 目前不计分 |
| 打开视频 `video_open`、有效观看 `vqv` | 0.0 | 目前不计分 |

### 负权重

| 动作 | 权重 |
|---|---|
| 举报 `report` | -234.0 |
| 静音作者 `mute_author` | -58.8 |
| 不感兴趣 `not_interested` | -53.07 |
| 拉黑作者 `block_author` | -31.2 |
| 划过不停留 `not_dwelled` | -0.02 |

> `vm-ranker/params.rs` 里还有一套同名参数，个别默认值不一样（点赞 0.5、点进 0.3、分享 2.0）。README 指明线上默认值看 `home-mixer/params/param.rs`，本表以它为准。

---

## 二、打完分之后的调整

出处：`vm-ranker/params.rs`，计算在 `xai-value-model/scoring.rs`

1. **同作者衰减**（`AuthorDiversityDecay` 0.5，`AuthorDiversityFloor` 0.25）
   同一次 feed 里，一个作者的第二条起乘 0.5 递减，最低 0.25。一天猛发多条是自己打自己。
2. **站外折扣**（`OonWeightFactor` 0.75，话题类 `TopicOonWeightFactor` 0.5）
   不关注你的人看到你的帖子，分数先打 0.75 折。你关注的人的转发和回复也吃这个折扣（`EnableOonRescoreForInNetworkRepliesRetweets` = true）。想出圈，要靠回复、引用、复制链接这些高权重动作把折扣补回来。

---

## 三、新帖扶持位

出处：`home-mixer/scorers/author_cold_start.rs`，参数在 `home-mixer/params/param.rs`

一条帖子同时满足下面几条，才有资格被抬：

| 条件 | 参数 | 值 |
|---|---|---|
| 是原创帖，不是回复也不是转发 | `cold_start_base_eligible` | |
| 作者粉丝数不超过 | `ColdStartFollowerCap` | 50000 |
| 帖龄不超过 | `ColdStartMaxPostAgeSecs` | 7200 秒，即 2 小时 |
| 在首页的曝光少于 | `ColdStartImpressionThreshold` | 200 |
| 原本排位不在候选的最后 3% | `LowImpressionsMaxPositionRatio` | 0.97 |

满足条件的帖子里，每次请求最多挑 1 条，抬到大约第 16 位的分数（`ColdStartSlotMin` 15，`ColdStartSlotMax` 16）。挑法不是直接取预测分最高的，而是带随机性的 Thompson sampling（`EnableColdStartThompsonSampling` = true）：先按每条的首页曝光和点赞数抽样（点赞率高的更容易被抽中），再在抽中的前 2 条里取预测分高的。读者还被分成 holdout、control、treatment 三组，不是对所有人生效。

**含义：这是入场资格，不是保底曝光。窗口是发布后的 2 小时和前 200 次首页曝光。** 这段时间里有没有人回复，决定了它能不能接着往外走。

---

## 四、进不了 For You 的硬门槛

出处：`home-mixer/filters/`，装配在 `home-mixer/candidate_pipeline/phoenix_candidate_pipeline.rs`

- `AgeFilter`：超过 48 小时的帖子出局（`MAX_POST_AGE`，`home-mixer/params/config.rs`）。
- `OONRetweetReplyFilter`：不关注你的人，看不到你的转发；回复默认也看不到（`EnablePhoenixOonReplies` = false）。靠转发别人刷存在感，对出圈没用。
- `DedupConversationFilter`：同一会话只留一支。
- `PreviouslySeenPostsFilter`：看过的不再出现。
- `SelfTweetFilter`、`AuthorSocialgraphFilter`、`ViewerMutedKeywordFilter`：自己的帖子、拉黑静音的作者、静音词。

---

## 五、AI 水文规则

出处：`abuse-enforcement-service/service-lib/rules/`

| 规则 | 条件 | 动作 |
|---|---|---|
| `act_add_llm_slop_label`（`enforcement_user.yaml`） | 账号的评分标签里有 `llm_slop_user` | 给账号加 `SpamHighRecall`，有效期 604800000 毫秒，即 7 天 |
| `act_add_llm_slop_post_label`（`enforcement_post.yaml`） | 帖子的评分标签里有 `llm_slop_post` | 给帖子加 `RiskyHighVizReply`，有效期 30 天 |

`SpamHighRecall` 的效果写在 `under-the-hood/strato/lib/underTheHoodLabels.strato`：「The account's posts are hidden from recommendations to non-followers.」也就是对非粉丝的推荐里不出现。

两点限制：规则文件只说明规则这么写，命中率和判定模型不在仓库里；规则前面有按粉丝数和信誉分跳过的条款，阈值是占位值（文件里注明是 mock value）。

**含义：稿子读起来像不像本人写的，在这套系统里是有后果的。** 这是 `voice/` 目录存在的原因之一。

---

## 六、被代码证伪的几条流行说法

| 说法 | 代码里的事实 |
|---|---|
| 带外链会被降权 | `open_link` 是 +0.2。没有通用的外链惩罚规则 |
| 点赞是最重要的信号 | `favorite` 0.708，是 `reply` 的七分之一 |
| 一次举报能毁掉一条帖子 | 权重乘的是预测概率，不是计数，注释里明确澄清过 |
| 点头像进主页是强信号 | `profile_click` 是 0.0 |
| 某个时段发帖有加成 | `home-mixer`、`vm-ranker`、`xai-value-model` 里没有任何按时段计算的权重 |

---

## 七、写稿时用哪几条

按权重从高到低：

1. **值得被复制链接转出去**（20.0）：能直接抄的配置、清单、数字对比。
2. **能引出真实回复**（5.0，互关 20.0）：一个可争论的判断，一个具体到能被补充的坑。空问句不算。
3. **能被引用反驳**（5.0）：立场明确。
4. **第一行让人停下**（划过不停留 -0.02）。
5. **一天最多一条**（同作者衰减 0.5）。
6. **发布后前 2 小时守评论区**（新帖扶持位的窗口）。
7. **读起来像人写的**（AI 水文规则）。
