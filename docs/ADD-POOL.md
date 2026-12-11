# 如何添加新卡池

> 适用于本插件（Koishi / AstrBot 两版通用）。整个流程只依赖 B 站公开接口，不需要登录后台。

## 一、先拿到 `act_id`

打开任意 B 站收藏集页面，例如：

```
https://www.bilibili.com/h5/mall/digital-card/home?act_id=113552
```

URL 里的 `act_id=113552` 就是这次活动（卡池系列）的编号。同一系列下会有多个**卡池**（lottery），例如「闪耀」「信号」「终冕」，每个卡池有自己的 `lottery_id`。

## 二、拉取活动基本信息

```
GET https://api.bilibili.com/x/vas/dlc_act/act/basic/v2?act_id=<ACT>
```

返回里关注：

| 字段 | 含义 |
| --- | --- |
| `data.act_title` | 活动名（如「洛天依·新像集」） |
| `data.lottery_list[].lottery_id` | 本系列下的所有卡池 |
| `data.lottery_list[].name` | 卡池名（如「闪耀」） |

## 三、拉取卡片列表

```
GET https://api.bilibili.com/x/vas/dlc_act/asset_bag?act_id=<ACT>
```

`data.item_list[]` 每一项是一张卡，关键字段：

| 字段 | 用途 |
| --- | --- |
| `card_item.card_type_id` | 卡片唯一 ID（写进 catalog 的 key 用哈希后即可） |
| `card_item.card_name` | 卡名 |
| `card_item.card_img` | **无水印原图**（推荐用这个） |
| `card_item.card_img_download` | 带水印的下载图（不要用） |
| `item_scarcity` | 稀有度：`40` 大隐藏 / `30` 小隐藏 / `20` 稀有 / `10` 普通 |

`data.collect_list[]` 是达标奖励（表情包、头像框、主题、勋章等），AstrBot 版的奖励系统需要它：

| 字段 | 用途 |
| --- | --- |
| `collect_id` | 奖励 ID |
| `redeem_item_type` | `2` 静态表情包 / `15` 动态 / `5` 主题 / `3` 头像框 / `1001` 勋章 |
| `redeem_item_id` | 表情包用（拼 `PackageDetail` 接口取原图） |
| `redeem_text` | 条件文案（「完成 N 抽」「抽到隐藏款」） |

## 四、写进 `assets/catalog.json`

每张卡一条，key 用卡名或 `card_type_id` 的哈希，值形如：

```json
"a4f08a82984d7df5": {
  "card_name": "终冕",
  "card_img": "https://i0.hdslb.com/bfs/garb/open/xxxx.png",
  "card_type": 2,
  "card_scarcity": 40,
  "act_id": "113552",
  "anchor_id": 1796122261014,
  "pool_list": ["闪耀"],
  "pools": { "0": "全部奖池", "115415": "闪耀" }
}
```

字段说明：

- `card_scarcity`：决定档位（40/30/20/10），抽卡概率与保底都靠它；
- `act_id`：所属系列，**等级与奖励按系列统计**；
- `pool_list`：这张卡真正属于哪些卡池（1~2 个），奖励判定用它；
- `pools`：`{lottery_id: 卡池名}`，渲染「全部奖池」筛选用。

## 五、放好缩略图

把每张卡的原图放到 `assets/thumbs/<key>.jpg`（AstrBot 版同名目录），图鉴与抽卡结果页从这里取图。

- 建议宽度 300~400px，体积小、加载快；
- 文件名必须和 catalog 的 key 一致；
- 新增卡后不需要改代码，加载时自动扫描。

## 六、加卡池名称（可选）

如果想让 `/换池` 显示中文名，在对应代码的 `ACT_NAMES` / `pool` 映射里补一行：

```js
// Koishi: lib/pools.js   AstrBot: main.py 顶部 ACT_NAMES
'113552': '洛天依·新像集'
```

## 七、AstrBot 版额外：达标奖励

```
GET https://api.bilibili.com/x/vas/dlc_act/lottery/home_detail/v2?act_id=<ACT>&lottery_id=<LOT>
```

`data.collect_list[]` 就是该卡池的达标奖励。把素材图存到 `rewards/<act>/<collect_id>_<名字>.png`，并在 `rewards_manifest.json` 里加一条：

```json
"113552:115418": {
  "name": "洛天依·闪耀静态表情包",
  "type": 2,
  "path": "/path/to/115418_洛天依·闪耀静态表情包.png",
  "require": 2,
  "text": "闪耀卡池完成2抽即可领取",
  "cond": "lottery_num",
  "lottery": 115415
}
```

`cond` 取值：

- `lottery_num`：该卡池抽满 `require` 次；
- `scarcity`：抽到隐藏款 / 集齐 `require` 张不同卡；
- 空字符串：无条件发放（勋章类）。

## 八、验证

1. 重启插件；
2. `/换池` 能看到新卡池；
3. 抽一次，确认卡图、档位、概率正常；
4. AstrBot 版抽到达标次数，确认奖励合并转发能收到。

---

### 常见坑

- `card_img` 与 `card_img_download` 弄反 → 卡面全带水印；
- `act_id` 写成 `lottery_id` → 等级统计串系列、奖励不触发；
- 缩略图文件名和 catalog key 不一致 → 结果页显示空白；
- 动态表情包（type 15）的 `redeem_item_id` 需要用 `bapis/.../PackageDetail` 再查一次才是原图。
