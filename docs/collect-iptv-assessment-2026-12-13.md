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

## 五点六、产物改由 CI 重生成（结论：本地产物一律不提交）

上面那轮本地跑批作废后，重新评估了「产物该由谁生成」：

- 远端 `.github/workflows/update.yml` 每日 00:00 UTC 跑完整流水线，并 `git push`
  把 `output/` 提交回 main（提交信息形如 `Update IPTV 2026-12-12T13:53:57Z`）。
  本地仓库因此在这次开工时已落后 **41 个提交**（其中 40 个是这种自动提交）。
- 本机与 CI 的**网络视角不同**（DNS 在高并发下扛不住、部分 host 从本机不可达），
  同一份配置在两边跑出的产物必然不同。这种差异不是代码缺陷。

⇒ **产物一律不本地提交**，改走 CI：`push` 后手动触发
`POST /repos/yy-niuma/live-tv/actions/workflows/update.yml/dispatches`。

本机只负责证明「新源接线正确」——按 **URL 精确匹配**核对每条源落在
「主链 / `#EXTBACKUP` / 未进产物」，不看产物条数（台名可能因归一化改名）。

另：`tests/test_normalize_dedup.py::test_current_hk_product_has_no_residual_duplicates`
在 rebase 到 origin/main 后变红（产物里同时有 `东森电影` 和 `东森电影台`）。
用干净 worktree 在 `origin/main` 上复现同一失败 ⇒ **既有失败，非本次改动引入**，
CI 重生成产物后应转绿（该守卫的输入就是已发布产物）。

## 五点七、CI 实跑结果：12 条源的真实产出（比预期少得多，如实记录）

CI `update.yml` run 48999170145 跑完（产物提交 `caeef04`）。按 URL 精确核对：

| 落位 | 条数 | 明细 |
|---|---|---|
| 成为**主链** | **1** | 凤凰卫视台 → `凤凰卫视`（清链：php.jdshipin.com 的 §fhzw§ 取代了原主链） |
| 成为 `#EXTBACKUP` | **0** | —— |
| **未进产物** | **11** | 见下面两条原因 |

### 原因一：备用位是**满的**（cap=2）

产物里每个台已经有 2 条 `#EXTBACKUP`，`normalize.merge_duplicate_channels` 最多留 2 条：
实测 `TVB 翡翠台 / 无线新闻 / TVB 星河 / RTHK 31 / RTHK 32 / TVBS 亚洲台 / 凤凰卫视`
全部 **2/2 占满**。所以这批 `priority: 3` 的备用链路**既抢不到主链、也挤不进备用位**，
在当前产物里一条都不出现。

这不是配置错，是「备用规模上限」的既有设计。它们仍是**晋升池** ——
一旦现有主链在某一轮被验证判死，这些链路就会参与主链竞争。

**「把 cap 提到 2 以上」已评估并否决**：`#EXTBACKUP:` 是**刻意设计的非标准注释行**
（`src/generator.py:145` 写明了三点理由：m3u 没有「一条目多 URL」语法；多写 `#EXTINF`
会让所有播放器当成独立频道、产物计数虚高；`#` 开头行按 m3u 约定被解析器跳过）。
⇒ 提高 cap 只会让**注释行变多**（`all_merged` 现在已 626 行），对播放**零收益**；
真正的播放韧性来自「每轮重新挑最健康的主链」，而不是注释里多几行 URL。

结论：cap 保持 2。这批备用源的价值 = **提升未来轮次的主链竞争池**，不是当下可见产出。

### 原因二：「真·新台」其实是 0 个

先前按归一化判定的 5 个「真·新台」，到了活体产物层面全部落在既有台名上：

- `凤凰资讯台` → 归一化后如果是 `凤凰资讯台` 仍会被活体守卫判为与既有 `凤凰资讯` 同台
  （口径：去尾部「台/臺」），已补别名 `凤凰资讯台 -> 凤凰资讯`。
- `TVB News` → `无线新闻`（既有）
- `凤凰香港高清` / `八大戏剧台` / `美亚C+` → 已在前一步因冻结/分片死剔除

⇒ **本次改动对产物的净效果是 1 条主链替换**。价值主要在「源池多了 12 条可晋升链路」，
而不是「新增了多少台」。这一点必须如实写在结论里，不能拿「新增 12 条源」当战果。

### 第二轮 CI 复验（run 49000221804，全绿）

补完别名后再触发一次，**所有作业 success**，包括此前每天红的
`静态检查 → 类型 → 测试` 阻断门禁。产物提交 `622fc62` 实测：

| 指标 | 上一版 `caeef04` | 本次 `622fc62` |
|---|---|---|
| `hk_merged` | 89 条 | **88 条**（`东森电影台` 并入 `东森电影`，少 1 条） |
| `all_merged` | 1,494 条 | **1,495 条** |
| `#EXTBACKUP`（hk / all） | 81 / 626 | 79 / 622 |
| 同台重名残留组（hk / all） | 1 / 5 | **0 / 0** |

12 条源的落位与第一轮一致：**主链 1、备用 0、未进 11** —— 与上面「备用位满 + 真新台 0」
两条原因吻合，不是本轮别名改动造成的。

### 顺带修好一个每天红的产物守卫

`test_current_hk_product_has_no_residual_duplicates` 一直在红（CI 的 pytest 阻断门禁因此
每天失败）。根因不是产物坏了，而是**生成阶段漏合并 6 组「同台不同名」**：

```
hk_merged  1 组：东森电影 / 东森电影台
all_merged 5 组：东森电影 / 浙江教育 / 浙江钱江 / 凤凰资讯 / 唯心电视（各带「台」变体）
```

已在 `config/alias.txt` 补 6 条别名（统一取不带「台」的短名，避免动台标映射），
补完 `tests/test_normalize_dedup.py` 全绿、两个产物按守卫口径残留 **0 组**。

## 六、遗留

1. **`check_freeze.py` 还没进 CI** —— 它现在只有手动跑。进 CI 要对新增源做增量检测
   （全量 19k 条 × 25s 窗口不可行），设计上按「本轮新出现的 URL」抽样
   （现成口径：对比上一版产物的 URL 集合，取差集）。
2. **延迟优选未落地** —— 见第二节第 1 点，属去重核心改动。
3. Collect-IPTV 本身**每 4 小时**更新，链路会漂移。本目录的 12 条是 2026-12-13 的快照，
   半年后大概率大面积失效，届时应重新跑 `probe_external_m3u.py` 而不是逐个手查。
4. **产物待 CI 重生成** —— 已触发 `update.yml` run 48999170145（2026-12-12 16:42Z）。
   跑完要按「12 条新源各自成为主链还是 `#EXTBACKUP`」复核，不能只看条数。
5. **台标只补了 39/138** —— 其余 99 个台名在 CDN 上实测 404（多为景区慢直播机位，
   本就没有台标概念）。若将来想继续补，重跑 `scripts/fill_missing_logos.py` 即可，
   它会自动跳过已在映射表里的名字。
