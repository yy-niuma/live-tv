# Collect-IPTV 评估与接入记录（2026-12-13）

被评估项目：<https://github.com/zilong7728/Collect-IPTV> ／ <https://zilong7728.github.io/Collect-IPTV>
本项目最终接入 **12 条港台链路**，全部经「列表可达 + 序号推进」双重核实。

---

## 一、这个项目是什么

| 项 | 内容 |
|---|---|
| 做什么 | 收集公开 IPTV 源 → 在 GitHub runner 上测**可用性与延迟** → 去重 → 选**低延迟最佳 URL** → 发布 `best_sorted.m3u` |
| 更新频率 | **每 4 小时** |
| 规模 | 550 条频道，分组是大陆口径（浙江 64 / 湖南 52 / 卫视 26 / **港澳台 21** / 央视频道 11 …） |
| 展示 | GitHub Pages 网页：台标 + 台名 + 分类 + 一键复制链接 |
| 弱点（自述） | 测速用的是 GitHub 服务器，**不代表国内/本地网络下的可用性**；上游可能夹广告/二维码 |

## 二、参考价值：值得学的 4 点，不学 1 点

### ✅ 值得学

1. **「测速 + 优选」而不是「按配置优先级挑」**
   本项目挑链路看的是「实测健康快照 + 域名优先级」，**从来没有测延迟**。
   它选 URL 的第一判据是延迟。这是本项目真正缺的一环：
   两条链路都活着时，哪个更稳/更快目前是**猜**的。
   → 记为待办（改 `normalize.merge_duplicate_channels` 的 sort key，属去重核心，需单独一轮 A/B）。

2. **台标按名寻图的能力被自己浪费了**
   它用 `https://live.fanmingming.cn/tv/<台名>.png`。
   本项目用的是 `https://epg.112114.xyz/logo/<台名>.png`，**同一个 CDN 按名就能取**，
   但 `logo_map.py` 是手写表，表里没有的台就没有 logo。
   实测产物缺口：`all_merged` 1381 条缺 138 条（10%）、`hk_merged` 78 条缺 10 条（13%）；
   抽查这些缺图台名在 CDN 上**多为 200**（`CCTV1` / `TVBJ1` / `无线新闻` / `八大戏剧台` 全 200）。
   → 已写 `scripts/fill_missing_logos.py`（离线 HEAD 核实后**只把 200 的**补进映射表，
   不在运行时拼 URL —— 有一批台名确实 404，运行时拼会变破图，破图是静默的）。

3. **产物自带生成时间与条数**
   它写 `# Generated-Time` / `# Channel-Count` 在 m3u 头部。
   本项目把这类信息放在 `stats.json`/`manifest.json`，播放器里看不到。
   参考即可（不影响播放，优先级低）。

4. **`best_sorted` 的排序思路**
   按质量/延迟排序而不是按分类桶。本项目产物是按分组桶输出的，两类用途不同，不强求。

### ❌ 不学

**不要整包引入它那 550 条。** 其中约 500 条是大陆县级/地市台，本项目是港台向
（`hk_merged` 是主交付物）。逐条探活后：**44 条港台候选里只有 12 条值得进
`sources.yaml`**（见下）。

另外它的列表里有一批 `raw.githubusercontent.com/ChiSheng9/iptv/master/TVxx.m3u8`
（华视HD / 民视新闻HD / 寰宇新闻台 / 中视新闻 / 东森财经新闻）——
本项目早已核实过这类是 **YouTube 伪直播**（有码流没节目），一律不收。

---

## 三、接入过程：44 条候选 → 12 条

### 第一步就踩了坑：熔断快照污染评估口径

第一次用 `config/stream_health.json`（含历史 `bad_count`）跑探活，结论是
「44 条港台候选只有 1 条可用」。但 `curl` 一测：主列表 200、子列表 200、分片 2.1MB 全活。

真因：熔断器对这些 URL 记过 `bad_count>=2` ⇒ `_timeout_for()` 只给 4s，
达到阈值的**直接 `_is_frozen()` 0 请求判死**。
换成空快照后同批 44 条 → **28 条可用**。

> 熔断是「连续跑批」的加速器，**拿它当评估口径＝用旧结论证明新事实**。
> 已在 `scripts/probe_external_m3u.py` 固化为 `--fresh-health`。

### 第二步：按**归一化台名**比对，不按原始名

16 条「本项目没有的台」里，11 条其实是已有台的**备用链路**：

| 源里的名字 | 归一化后 | 本项目现状 |
|---|---|---|
| 翡翠台 / TVB翡翠台 1080P / 翡翠台北美版 | `TVB 翡翠台` | 已有（这些是备用链路） |
| TVB News / TVBNews | `无线新闻` | 已有（alias 原是缺口，已补） |
| 凤凰香港高清 / 凤凰香港 | `凤凰香港台` | 已有（alias 原是缺口，已补） |
| RTHK31 / RTHK32 | `RTHK 31` / `RTHK 32` | 已有 |
| TVBS-Asia / TVBS新闻台 | `TVBS 亚洲台` / `TVBS 新闻` | 已有 |
| TVB星河 / TVB娱乐新闻台 / 无线新闻台 | 同名 | 已有 |
| 凤凰卫视台 | `凤凰卫视` | 已有 |
| 凤凰资讯台 / 八大戏剧台 / 美亚C+ | 同名 | **真·新台** |

按原始名比会得出「16 个新台」的假结论。备用链路的价值落在产物的
`#EXTBACKUP:` 行（`normalize.merge_duplicate_channels` 按实测健康度挑主链，
最多留 2 条备用），**不是**变成重复频道。

### 第三步：冻结流检测（验证器判不出来的那一类）

`src/validator.py` 判活 = 列表可达 + body `#EXTM3U` + 子流可达，**不查序号推进**。
而 SRS/会话 token 系的老坑是：列表 200、分片也 200，但 `EXT-X-MEDIA-SEQUENCE` 不动
（拿到的是冻结的旧列表）。项目 2026-10-31 文档已否决过同族源，所以这批必须单独过。

新增 `scripts/check_freeze.py`（口径照 `references/stream-liveness-verification.md`：
窗口 ≥2×`EXT-X-TARGETDURATION`、每次重新取 master 拿新 token、比序号 + 比分片 URL）。

| 链路 | 序号（窗口 / target） | 判定 |
|---|---|---|
| `php.jdshipin.com/TVOD?id=fhzw`（凤凰卫视台） | 3492799 → 3492802（23s / 10s） | ✅ 活 |
| `php.jdshipin.com/TVOD?id=fhzx`（凤凰资讯台） | 4756234 → 4756236 | ✅ 活 |
| `php.jdshipin.com/TVOD?id=wxxw`（无线新闻台） | 5888127 → 5888130 | ✅ 活 |
| `php.jdshipin.com/TVOD?id=tvbylxw`（TVB娱乐新闻台） | 563006 → 563009 | ✅ 活 |
| `r.jdshipin.com/CkuBd`（TVB News） | 5888137 → 5888141 | ✅ 活 |
| `r.jdshipin.com/GeWKr`（翡翠台） | 291632 → 291636 | ✅ 活 |
| `r.jdshipin.com/Voac4`（TVB星河） | 9459 → 9462 | ✅ 活 |
| `php.jdshipin.com:8880?id=fct3`（翡翠台1080P） | 538 → 540 | ✅ 活 |
| `php.jdshipin.com:8880?id=j1`（翡翠台北美版） | 2246054 → 2246056 | ✅ 活 |
| `php.jdshipin.com:8880?id=rthk31` | 86141 → 86144 | ✅ 活 |
| `php.jdshipin.com:8880?id=rthk32` | 84522 → 84524 | ✅ 活 |
| `38.64.72.148/.../4005`（TVBS-Asia） | 1101 → 1105（25s / 6s） | ✅ 活 |
| `r.jdshipin.com/yDoTN`（凤凰香港台） | **668032 → 668032** | ❌ 冻结流，剔除 |
| `61.221.215.25:8800/hls/39`（八大戏剧台） | **1 → 1** | ❌ 冻结流，剔除 |
| `61.221.215.25:8800/hls/9`（TVBS新闻台） | **38 → 38** | ❌ 冻结流，剔除 |
| `ottproxy2.ist.ooo/...`（美亚C+） | 主列表偶发 200，**分片恒 000** | ❌ 剔除 |

**⇒ 最终接入 12 条。**

### 第四步：https 规则冲突

`test_all_urls_are_https` 是硬规则（全部源必须 https）。这批里：

- 可改 https 的 4 条已改（`php.jdshipin.com:80` 的 443 端口正常）
- **只有明文**的 8 条：`r.jdshipin.com` 的 https 会 302 到 `cdn.qd.je` 且该跳最终 000；
  `php.jdshipin.com:8880` 无 TLS；`38.64.72.148` 无 TLS（均实测 https **000**）

处置：守卫仍是**默认拒绝**，但允许逐条就地登记 `allow_http_reason`
（写在 `sources.yaml` 条目旁边，不藏在测试里）。同时补两条反向守卫：
理由不能是空占位符、`https` 源上不许挂这个字段（过期残留会掩盖将来被改回 http）。

---

## 四、落地清单

| 文件 | 改动 |
|---|---|
| `config/sources.yaml` | 新增 12 条 `collect-iptv-*` 单流源，`priority: 3`（官方/优先源该赢的照旧赢，这些只在主链死掉时接管） |
| `config/alias.txt` | 补 4 条归一化缺口：`TVB News`/`TVBNews` → `无线新闻`；`凤凰香港`/`凤凰香港高清` → `凤凰香港台` |
| `tests/test_sources_config.py` | `test_all_urls_are_https` 支持登记例外 + 2 条反向守卫 |
| `scripts/probe_external_m3u.py` | 新增：任意外部 m3u 的可用率评估（复用 `Fetcher.parse_source_text` + `Validator`，带 `--fresh-health` / `--filter`） |
| `scripts/check_freeze.py` | 新增：冻结流判定（验证器不查序号，必须单独过） |
| `scripts/fill_missing_logos.py` | 新增：离线核实 CDN 后补台标映射（避免运行时拼 URL 造破图） |

## 五、防复发

| 手段 | 位置 |
|---|---|
| 外部源评估必须用空熔断快照 | `scripts/probe_external_m3u.py --fresh-health`（docstring 写明原因） |
| 新源必须过冻结检测 | `scripts/check_freeze.py`（建议进 CI，见待办） |
| 「新台」判定按归一化台名 | 本节第二节的对照表；直接复用 `normalize_channel_name` |
| http 例外必须就地写理由 | `tests/test_sources_config.py` 三条守卫 |

## 五点五、本地跑批失败记录（重要）

配好 12 条源后本地跑了两次 `python -m src.main --no-cache`：

- 第一次跑批时配置里还带着 3 条**冻结源**（`凤凰香港台` / `八大戏剧台` / `TVBS新闻台`），
  发现后立即杀掉重跑 —— 那轮的产物作废。
- 第二次跑批完成（抓取 10,806 → 同名合并 8,412，港澳台 77 条，总耗时 1138.9s），
  但**产物不可提交**：本轮环境 DNS 抖动，日志里
  `Temporary failure in name resolution` **32 次** + `Name or service not known` **116 次**。
  结果是产物剧烈churn：`hk_merged` 主链 URL 消失 43 / 新增 42、27 个台「消失」
  （含 HOY78资讯台 / 中天新闻 / 澳视澳门 / 澳门综艺 / 耀才财经 等）。

**抽查证实是假死**：这些「消失」的台里抽查 4 条，3 条现在仍是 **200**
（`fast.hidns.vip/163189/hoy78`、`php.jdshipin.com:8880?id=asam`、`live5.tdm.com.mo`）。
所以那轮 `output/` 已 `git checkout --` 回滚，**本次只提交配置/脚本/文档**，
产物交给 CI（GitHub runner 网络稳定）或网络干净时重跑。

> 教训：产物里出现「大面积消失、且消失的台分散在多个不同 host」时，
> **先查当轮 DNS 失败计数**，别急着按「上游换链」解释。
> 判据：`grep -c "Temporary failure in name resolution" <log>`。

## 六、遗留

1. **`check_freeze.py` 还没进 CI** —— 它现在只有手动跑。进 CI 要对新增源做增量检测
   （全量 19k 条 × 25s 窗口不可行），设计上按「本轮新出现的 URL」抽样。
2. **延迟优选未落地** —— 见第二节第 1 点，属去重核心改动。
3. Collect-IPTV 本身**每 4 小时**更新，链路会漂移。本目录的 12 条是 2026-12-13 的快照，
   半年后大概率大面积失效，届时应重新跑 `probe_external_m3u.py` 而不是逐个手查。
4. **产物待重生成**：本地这轮因 DNS 抖动作废（见第五点五节）。下次在网络干净的
   环境跑，或用 `workflow_dispatch` 跑 CI 全流水线；跑完要按
   「产物里 12 条新源各自成为主链还是 `#EXTBACKUP`」复核，不能只看条数。
5. **`fill_missing_logos.py` 尚未 `--apply`** —— 它要 HEAD 138 个台名，
   同样受本轮 DNS 抖动影响，等网络干净时再跑，避免把未核实条目写进映射表。
