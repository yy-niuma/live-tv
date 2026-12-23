# 港澳台源补充（2026-12-23）

问题：`hk_merged.m3u` 长期只有 85~90 条，问「为什么港澳台频道这么少」。
先把漏斗量出来，再按「只加能带来**新的、可播的**港澳台链路」的口径找源。

## 1. 漏斗实测（本机 `--skip-validation` 对照线上产物）

```bash
# 关掉验证 + 空健康快照，看「源里到底有多少」这一层
echo '{}' > $HERMES_HOME/cache/scratch/empty_health.json
.venv/bin/python -m src.main --no-cache --skip-validation \
    --health-file $HERMES_HOME/cache/scratch/empty_health.json \
    -o $HERMES_HOME/cache/scratch/ltv_raw_out
```

| 阶段 | 全量 | 港澳台 |
|---|---:|---:|
| 抓取去重后 | 21,125 | — |
| 同名合并后（合并掉 6,873 个重名） | 14,252 | **143** |
| 过可播性门禁 → 线上产物 | 1,502（−20.2%） | **85（−40.6%）** |

结论三条：

1. **源侧就少** —— 港澳台只占同名合并后语料的 1%，其中台湾 67、澳门 21、TVB 18、卫视 9、有线 8、RTHK 7、ViuTV 4、HOY 3、Now 2。
2. **可播性门禁砍得比对全量狠一倍** —— 港澳台 −41% vs 全量 −20%。死因是港台源常见病：
   geo-block（RTHK 官方 `akamaized` 子流 403、`hoytv-live-stream.hoy.tv` 403）、
   SRS `hls_ctx` 会话 token 冻结流、`SSL: UNEXPECTED_EOF`、假 200。
3. **同台多链被合并** —— 线上 85 台背后 79 条 `#EXTBACKUP`（≈164 条 URL 压成 85 台），
   加上抓取阶段的「同名合并 6,873 条（32%）」，台数天然比 URL 少很多。

另外 `hk_merged` 里曾有 **4 条误判**：`MulticableTVLasVegas / Morazan / RioLindo / SanAntonio`
是洪都拉斯的 Multicable TV，被 `有线电视` 规则收进香港组（未在本轮修，见 §6）。

## 2. 候选评估（`scripts/probe_external_m3u.py`，复用生产 Validator）

| 候选 | 解析 | 可播 | 判定 |
|---|---:|---:|---|
| `Titancar98/hk-iptv` `playlist_full.m3u` | 236 | **105（44.5%）** | ✅ 采纳 p3 |
| `Titancar98/hk-iptv` `verified.m3u` | 92 | 未单测（URL 重复 17、可播名单基本是内地台） | ❌ |
| `Titancar98/hk-iptv` `hk_full.m3u` | 21 | — | ❌ 体量太小 |
| `Joker-Cold/HK-IPTV` `COLD_OK.m3u8` | 217 | **179（82.5%）** | ✅ 采纳 p5 |
| `hebijunge/tvbox-config` `deps/feishu-sync/live/xfytw.m3u` | 576 | **102（17.7%）** | ✅ 采纳 p5 |
| `hebijunge/tvbox-config` `HKTV.txt` / `lives/groups/港台.txt` | 0 | — | ❌ 内容解析 0 条 |
| `xiaotian112233/iptv-m3u` `live.m3u` | 613 | 497（81.1%） | ❌ 港澳台 86 条里新台名仅 15，主要是内地地方台 348 条 |
| `iptv-org` `countries/mo.m3u` | 6 | 1（16.7%） | ❌ 是 `index.m3u` 的子集，已启用 |
| `iptv-org` `countries/hk.m3u` / `tw.m3u` | 18 / 32 | — | ❌ 同上（子集） |
| `Guovin/iptv-api` `output/result.m3u` | 1,619 | — | ❌ 名称级港台新增仅 1（翡翠台） |
| `ssili126/tv` `itvlist.m3u` | 3 | — | ❌ |
| `BurningC4/Chinese-IPTV` `TV-IPV4.m3u` | 58 | — | ❌ 港台 0 条 |
| `Kimentanm/aptv` `m3u/iptv.m3u` | 122 | — | ❌ 港台 1 条且已有 |
| TDM 官方 `live3.tdm.com.mo` ch1/2/3/4/6 + `61.244.22.4` | — | SSL 握手超时 / 连接超时 | ❌ 只有 `live5` ch5（澳门资讯）可用，已在用 |

三种可播率（44.5% / 82.5% / 17.7%）说明：**港台源的「可播率」天生分化巨大**，
不能只看「有多少条目」，必须逐个 URL 过生产验证器。

## 3. 采纳的三个源（写进 `config/sources.yaml`，证据都在注释里）

- `titancar98-hk-iptv`（p3）：GitHub Actions 每日聚合。可播 105 条，源自带分组
  香港 5 / 澳门 1 / 台湾 16 / 内地 83；URL 与现产物重复仅 24 条。
- `jokercold-hk-iptv`（p5，半停更，最后更新 2026-11-14）：可播 179 条，
  🇭🇰香港 95 / 台湾 60 / 澳门 6 / 国际精选 17。已知问题：源里带一条「更新时间」伪频道
  （实测被产物过滤掉，没进 `all_merged.m3u`）、且把 HBO / beIN SPORTS / CGTN / AT-X 标成香港分组。
- `hebijunge-feishu-xfytw`（p5，飞书文档镜像）：可播 102 条，
  香港 25 / 电影剧场 24 / 新闻财经 14 / 宗教人文 12 / 新马 5 / 澳门 4 / 台湾 3。
  最大单点主机 `cdn.metvbox.stream` 25 条。

## 4. 结果（CI run `51385023098` → 产物 `70f5edf` / merge `86da6ed`）

| 指标 | 本轮前（`1d20d0b`） | 本轮后（`86da6ed`） |
|---|---:|---:|
| `hk_merged.m3u` EXTINF | 85 | **103（+18，消失 0）** |
| `#EXTBACKUP`（hk） | 79 | 95 |
| `all_merged.m3u` EXTINF | 1,502 | **1,527** |
| 缺台标（all） | 43 | 53 → 又补了 6 条映射，见 §5 |
| 配置源 / 启用源 | 44 / 42 | **47 / 45** |

分组变化：台湾 39→43、TVB 15→18、澳门 8→11、有线 5→7、RTHK 4→6、HOY TV 3→6、
ViuTV 3→4；卫视 5、Now TV 2、新闻财经 1 不变。

新增的 18 个台名：

```
BBCLifestyle  HOY76  HOY77  HOY78  MOMO亲子台  RTHK 33  RTHK 34  SmithsonianChannel
TVBj1  TVB千禧经典  TVB新闻台  ViuTV 6  有线电视18  有线电视财经信息台
澳视葡文  澳门Macau  澳门综艺  生命电视
```

> 其中 RTHK 33/34、HOY 76/77/78、有线电视 18 / 财经信息台、TVB 新闻台 / TVBj1 / TVB 千禧经典、
> ViuTV 6、澳视葡文 / 澳门 Macau / 澳门综艺 —— 都是此前被门禁砍掉或压根没有的**真港台台**。

## 5. 台标补齐

`scripts/fill_missing_logos.py`（离线 HEAD 核实 CDN 200 才写表）在补齐段新增 6 条：
`凤凰美洲 / 华藏卫视 / HOY76 / HOY78 / MOMO亲子台 / 生命电视`。
其余 47 个缺图台名实测 CDN 404，不写表（运行时拼 URL 会变静默破图）。

## 6. 已知遗留

- `hk_merged` 里的 4 条 `MulticableTV*` 误判（洪都拉斯有线电视）仍在 —— 修它要动
  `有线电视` 规则，会让 hk 少 4 条，留待单独一轮。
- `BBCLifestyle` / `SmithsonianChannel` 被 `titancar98` 源自带的「台湾频道」分组带进 `🇹🇼 台湾`
  组（我们 `categorize(name, group)` 是 name+group 合判，group 给错就会被带偏）。属源标注问题。
- 三个新源里 `jokercold`（2026-11-14 停更）和 `hebijunge 飞书镜像`（上游文档改结构即失效）
  都是**半可靠源**，priority 压到 5；可播率跌破 20% 就该停用。
- 港澳台台数的结构性上限还是源侧少 + geo-block；再想涨只能要能过 geo-block 的出口，
  或继续找新的聚合源（下一批候选见 `docs/hk-tw-source-research-2026-10-31.md`）。


---

# 第二轮（同日）：修 `MulticableTV` 误判 + 再扫 8 个候选 → `hk_merged` 99 → 174

## 1. 修 4 条误判：`cable\s*tv` 缺前置否定

产物里 4 条洪都拉斯台（`tvg-id` 全是 `.hn`）躺在 `hk_merged` 的 📺 有线电视 组：

```
MulticableTVLasVegas / MulticableTVMorazan / MulticableTVRioLindo / MulticableTVSanAntonio
```

根因是 `HK_TW_MO_RULES` 的 `r"cable\s*tv"` **没有前置否定** —— `MulticableTV*` 里的
`cableTV` 子串照样命中 → `categorize` 与 `is_hk_region` 双双为真。

修法照同族惯例（`(?<![a-z])hoy` / `ttv` / `ftv` / `pts` / `cna` 都这么写）：

```python
r"(?<![a-z])cable\s*tv", r"(?<![a-z])cable_tv"
```

不加后置断言 —— 中文台名由 `有线电视 / 有線電視 / 开电视 / 開電視` 四条中文规则覆盖。
逐条跑产物语料核过：只这 4 条改判（→ `🌐 国际`），`有线电视18 / 有线电视新闻` 仍判
`📺 有线电视` 且 `is_hk_region=True`、`Cable TV HK` 仍命中。golden 加 5 行（4 反向 + 1 保护）。

CI（run `51391756137`，产物 `1642b46`）：hk 102 → **99**（−4 MulticableTV，+1
`有线电视财经信息台` 上游回流），那 4 条同时从 `all_merged` 消失
（落入 `🌐 国际` 后被 `GROUP_CAP=100` 截断）。

## 2. 再扫候选（GitHub 搜「港澳台 直播源 / tvb m3u」，逐个 probe）

| 候选 | 解析 | 可播 | 真新台名 | 判定 |
|---|---:|---:|---:|---|
| `jamsluuuuu/iptv` `china-hk-mo-tw-live.m3u` | 412 | **245（59.5%）** | **214** | ✅ 采纳 p4 |
| `Inliang/tvbox` `lib/live-hmt.m3u` | 119 | 73（61.3%） | 15 | ✅ 采纳 p5 |
| `imDazui/Tvlist-awesome-m3u-m3u8` `台湾香港澳门202506.m3u` | 182 | 68（37.4%） | — | ❌ 仓 2025-11 停更一年 |
| `dmuxue/iptv-cn` `playlists/hmt.m3u` | 17 | 8（47.1%） | 4（多是别名重复） | ❌ 体量太小 |
| `l64142139/iptv-hk-tw` | 0（仓里只有 87 字节 README） | — | — | ❌ 无播放列表 |
| `sammy0101`（**早已启用**，p1）复测 | 34 | 27（79.4%） | 0 | 不新增源，只补证据注释 |

> 「真新台名」= 用 `normalize_channel_name(name, aliases)` 跟产物台名硬比。
> probe 报的「live-tv 没有的新台」这次是 200 条（jamsluuuuu），硬比后 214 —— **两个数会互相偏离**，
> 不能只看 probe 报的数字下结论。

## 3. 结果（CI run `51393336328`，产物 `35985c1`）

| 指标 | 第一轮后 `1642b46` | 第二轮后 `35985c1` |
|---|---:|---:|
| `hk_merged` EXTINF | 99 | **174（+75，消失 0）** |
| `🇹🇼 台湾` 组 | 43 | **117** |
| `all_merged` EXTINF | 1,523 | 1,585 |
| `#EXTBACKUP`（hk） | 93 | 119 |
| 缺台标（all） | 47 | 48 |
| `stats.json` 求和 | 9,615 | 9,694 |
| 配置源 / 启用源 | 47 / 45 | **49 / 47** |

新增 75 个台名（示例）：`台視HD/台視綜合/華視HD/中視HD/民視HD/民視台灣/公視HD`、
`八大戲劇/第一/綜合`、`三立 台湾/iNEWS/都会`、`東森幼幼/戏剧/财经`、`中天综合`、
`TVBS歡乐/精采`、`靖天卡通/中文台`、`momo综合`、`CN卡通频道`、`ANIMAX动畫`、
`HBO 系列 / CINEMAX / CATCHPLAY电影 / DISCOVERY 系列 / DreamWorks夢工廠`、
`纬来体育台/纬来电影台`、`东森戏剧台`、`TVBSAsia`、`TVB经典台`、`凤凰电影`、`TaiwanPlus`。

## 4. 这轮的副作用（都记在这）

- **`🇹🇼 台湾` hk=117 但 all=100**：`GROUP_CAP=100` 只截 `all_merged`，`hk_merged` 按设计不截断
  （`src/generator.py` 注释「ALL 列表受 GROUP_CAP 截断，HK 列表不截断」）→ 现在有 17 条台湾台
  **只在 hk_merged 里出现**。这是老设计第一次被触发，要不要给 hk 也加 cap 是独立决策，没动。
- **`all_merged` 掉 25 条**：`🌐 国际` 组被新条目挤满 100 上限后淘汰旧台
  （`ANTENNA*` 系列、`A24Paraguay`、`Eurosport1Hungary`、`民视新闻`…），属 cap 的固有行为。
- **单主机风险**：`50.7.38.210` 一家供给 71/245 条（29%），整组「台湾电视（SMT）」全靠它；
  它挂掉台湾组会明显缩水 → `stream_health.json` 会记录，下轮体检能从可播率看出来。
- 缺台标只多 1 条（48），未再跑 `fill_missing_logos`。


## 5. 别名合并生效后的最终数（CI run `51395400026`，产物 `db52936`）

新源带回 5 组「X vs X台」同台不同名（`tests/test_normalize_dedup.py` 的产物断言直接跑红），
在 `config/alias.txt` 补 4 条别名 + 修掉一条写错的目标（`三立台湾台 -> 三立 台湾台`，
目标里还留着「台」，等于没合并）。

| 指标 | `35985c1` | `db52936`（最终） |
|---|---:|---:|
| `hk_merged` EXTINF | 174 | **158**（合并 −5，上游漂移 −16/+7） |
| `🇹🇼 台湾` | 117 | 101 |
| `all_merged` | 1,585 | 1,589 |
| `stats.json` 求和 | 9,694 | 9,660 |
| 缺台标（all） | 48 | 47 |

`pytest tests/` → **889 passed, 5 xfailed**；`ruff` pass；`eval_categorize` 56/56。
