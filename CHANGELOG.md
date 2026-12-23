# 变更记录

本文件按 `git log` 的**真实历史**整理，不编造条目。

> 本文引用的 `audit-c-engineering.md` / `work-plan.md` 是只读审计产出，**不入库**（见 `.gitignore`），只存在于本地磁盘。

## 怎么读这份 CHANGELOG（重要）

- 仓库**没有任何 git tag**（`git tag` → 空），也没有 `pyproject.toml` 的历史版本，唯一的版本号是 `src/__init__.py` 里的 `__version__ = "1.0.0"`，从首次提交起就没变过。所以**无法按版本号切分历史**，只能按提交类型切。
- 全部历史 **197 个提交**（`git log --oneline | wc -l`，截至 `a00e134`）：
  - **183 个（92.9%）**来自 `github-actions[bot]`，标题一律是 `Update IPTV <ISO 时间戳>`，**只改 `output/` 三个文件**。验证：`git log --author=github-actions --name-only --pretty=format:` 的唯一路径集合就是 `output/all_merged.m3u` / `output/hk_merged.m3u` / `output/stats.json`；且 `git rev-list --count --author=github-actions HEAD` = `git rev-list --count HEAD -- output/all_merged.m3u output/hk_merged.m3u output/stats.json` = **183**，两者严格相等。这些是数据产物提交，**不含任何功能变更**。
  - **14 个**提交人是 `yy-niuma`（本地 git 身份，`git shortlog -sn HEAD` → `183 github-actions[bot] / 14 yy-niuma`）。其中 **3 个**是 2026-04-25 的原始代码提交，**11 个**是 2026-10-29 的工程整改与分组重构批次（由 AI 助理在该身份下提交）。
- 结论先行：**代码在 2026-04-25 被整体写入一次，之后半年只有数据在变**，直到 2026-10-29 才有工程整改（1.1.0）与分组逻辑重构（1.2.0）。所以 1.0.0 + 1.1.0 + 1.2.0 三节合起来就是全部代码历史。

---

## [1.3.2] — 2026-12-23（同日第二轮：修 `MulticableTV` 误判 + 再补 2 个港澳台源，`hk_merged` 99 → 174）

| 提交 | 类型 | 内容 |
|---|---|---|
| `16e0b69` | `fix(categorize)` | `cable\s*tv` / `cable_tv` 加 `(?<![a-z])` 前置否定 → 洪都拉斯 `MulticableTV*` 不再被判香港有线电视 |
| `a8553ae` | `feat(sources)` | 加 `inliang-tvbox-hmt`（p5）、`jamsluuuuu-iptv-hk-mo-tw`（p4）；`sammy0101` 补证据注释 |
| `1642b46` | CI 产物 | 误判修复生效：hk 102 → **99**（−4 MulticableTV，+1 有线电视财经信息台 回流） |
| `35985c1` | CI 产物 | 配置源 47 → **49**、启用 45 → **47**；hk 99 → **174**（+75，消失 0） |

### 误判根因与修法

`HK_TW_MO_RULES` 的 `📺 有线电视` 用 `r"cable\s*tv"` **没有前置否定**，`MulticableTVLasVegas`
里的 `cableTV` 子串命中 → `categorize` 与 `is_hk_region` 双真 → 进 hk。照同族惯例改
`(?<![a-z])cable\s*tv`，不加后置断言（中文名由 `有线电视 / 有線電視 / 开电视 / 開電視` 覆盖）。
golden 加 5 行（4 反向 + `有线电视18` 保护），`eval_categorize` 56/56、`pytest` 889 passed。

### 新增 2 源（probe 实测）

| 源 | 解析 | 可播 | 真新台名（normalize+alias 硬比） |
|---|---:|---:|---:|
| `jamsluuuuu/iptv` `china-hk-mo-tw-live.m3u`（p4） | 412 | 245（59.5%） | **214** |
| `Inliang/tvbox` `lib/live-hmt.m3u`（p5） | 119 | 73（61.3%） | 15 |

否决：`imDazui/Tvlist-awesome-m3u-m3u8`（仓 2025-11 停更，68/182 可播 37.4%）、
`dmuxue/iptv-cn` `playlists/hmt.m3u`（17 → 8 可播，多别名单）、
`l64142139/iptv-hk-tw`（仓里只有 87B README，无播放列表）；
`sammy0101` 本已启用（p1）复测 34 → 27 可播但 **0 个新台名**（纯备用链），只补注释。

### 结果与副作用

- `🇹🇼 台湾` 43 → **117**；`all_merged` 1,523 → 1,585；`#EXTBACKUP`（hk）93 → 119；缺 logo 47 → 48。
- **`hk_merged` 的台湾 117 条 vs `all_merged` 100 条**：`GROUP_CAP=100` 只截 `all`，
  `hk` 按设计不截断 → 17 条台湾台只在 hk 里（老设计首次被触发，未改）。
- `all_merged` 掉 25 条：`🌐 国际` 满 100 后挤掉旧台（`ANTENNA*` 系列、`A24Paraguay`、
  `Eurosport1Hungary`、`民视新闻`…）。
- 单主机风险：`50.7.38.210` 供 71/245（29%），整组「台湾电视（SMT）」；下轮体检从
  `stream_health.json` 看它们是否还在。

全过程与数字见
[docs/hk-mt-source-topup-2026-12-23.md](docs/hk-mt-source-topup-2026-12-23.md)。

---

## [1.3.1] — 2026-12-23（补 3 个港澳台聚合源：`hk_merged` 85 → 103）

起因：`hk_merged.m3u` 长期 85~90 条 → 先把漏斗量出来，再按「只加能带来新的、可播的港澳台链路」
这个口径逐个 probe 候选源。全过程与数据见
[docs/hk-mt-source-topup-2026-12-23.md](docs/hk-mt-source-topup-2026-12-23.md)。

| 提交 | 类型 | 内容 |
|---|---|---|
| `aa3d1a0` | `feat(sources)` | 加 `titancar98-hk-iptv`（p3）与 `jokercold-hk-iptv`（p5） |
| `d3dc40d` | `feat(sources)` | 加 `hebijunge-feishu-xfytw`（p5，飞书文档镜像） |
| `70f5edf` / `86da6ed` | CI 产物 | 配置源 44 → **47**、启用 42 → **45** |
| （docs 提交） | `docs` | 新增本轮的源补充记录；README 文档表、status 快照同步 |

### 漏斗（本机 `--skip-validation` 对照线上）

抓取去重 21,125 → 同名合并 14,252 → 港澳台 **143** → 过可播性门禁 → 线上 **85**。
即：源侧港澳台只占 1%，而门禁对港台砍 **41%**（对全量只砍 20%）。

### 3 个采纳源（可播率 / 解析 / 重复）

| 源 | 解析 | 可播 | URL 与现产物重复 |
|---|---:|---:|---:|
| `Titancar98/hk-iptv` `playlist_full.m3u` | 236 | 105（44.5%） | 24 |
| `Joker-Cold/HK-IPTV` `COLD_OK.m3u8` | 217 | 179（82.5%） | 31 |
| `hebijunge-tvbox-config` `deps/feishu-sync/live/xfytw.m3u` | 576 | 102（17.7%） | 5 |

否决 11 个候选，理由都在文档里（子集重复 / 港台 0 条 / 解析 0 条 / 只有内地地方台 /
TDM 官方 ch1–ch6 除 live5 ch5 外 SSL 握手超时）。

### 结果（CI run `51385023098` → 产物 `86da6ed`）

| 指标 | 前（`1d20d0b`） | 后（`86da6ed`） |
|---|---:|---:|
| `hk_merged` EXTINF | 85 | **103（+18，消失 0）** |
| `#EXTBACKUP`（hk） | 79 | 95 |
| `all_merged` EXTINF | 1,502 | **1,527** |
| 分组：台湾 / TVB / 澳门 / 有线 / RTHK / HOY / ViuTV | 39/15/8/5/4/3/3 | **43/18/11/7/6/6/4** |

新增 18 台：`HOY76/77/78`、`RTHK 33/34`、`ViuTV 6`、`TVB新闻台`、`TVBj1`、`TVB千禧经典`、
`有线电视18`、`有线电视财经信息台`、`澳视葡文`、`澳门Macau`、`澳门综艺`、
`MOMO亲子台`、`生命电视`、`BBCLifestyle`、`SmithsonianChannel`。

台标：`fill_missing_logos` 又按名核实补 6 条（凤凰美洲 / 华藏卫视 / HOY76 / HOY78 /
MOMO亲子台 / 生命电视），其余 47 个台名 CDN 404 不写表。

---

## [1.3.0] — 2026-12-23（分类口径与评测口径修正 + 台标补齐）

对着「分组侧最后几条已知残留」做的一轮小修：**不改任何分组表结构，只修两处口径 bug + 让评测集能传 group**。

| 提交 | 类型 | 内容 |
|---|---|---|
| `99260f3` | `fix(categorize)` | `news_strong` 两条规则由 `\s+` 改 `\s*`：连写形态 `CNNInternational` / `CNNIntl` / `BBCWorldNews` / `BBCNews` 与带空格写法一致归 `📰 新闻财经` |
| `dacb407` | `feat(eval)` | 评测集第 4 列 `group` → `categorize(name, group)`；`DetetivesMedicos` 写入 `group=Documentary`，评测集 50/51 → **51/51，退出码 0** |
| `8ff70eb` | `feat(logo)` | `fill_missing_logos.py --apply` 按名核实 CDN 200 后补 8 条台标映射，产物缺图 53 → 44 条 |
| 本提交 | `docs` | README / architecture / categorize-rework §9 / known-issues / status 全部按本轮实测数字更新（残留 4 条 → 2 条） |

### 两处根因（都不是「以为的」那个）

1. **`CNNInternational` 落 `🌐 国际频道`**，之前文档写「很可能是 `international` 关键词命中、确切分支未定位」——**错的**。
   真因在 `news_strong`：`r"\bcnn\s+(?:international|intl)\b"` 的 `\s+` 要求品牌名后必须有空白，
   连写时匹配不上，于是往下走到含裸 `cnn` / `bbc` 的「🌐 国际频道」宽桶（该桶在新闻块**之前**求值）。
   改成 `(?<![a-z])cnn\s*(?:international|intl)(?![a-z])` 与同形 BBC 规则即可。
   实测 1,945 条语料（`tests/fixtures` + 当时产物）只变 **8 条**，全是连写形态、方向全为 国际→新闻财经；
   `CNN Portugal` / `CNNBrasil` / `BBC Persian` / `CNN Indonesia` 仍留国际频道。golden 表补 4 正 4 负。
2. **`DetetivesMedicos`** 仅凭名字判不出来（源里 `group=Documentary`），`eval_categorize.py` 把 group 写死成 `""`。
   评测集加**可选第 4 列 group**，`load_tsv()` 解析后传给 `categorize(name, group)`；**没有硬编码任何关键词**。
   `eval_pairs()` 兼容 2 元 / 3 元行，空数据集仍是退出码 2（不给「0/0 全过」的假绿）。

### 实测结果（本机，2026-12-23）

| 指标 | 本轮前 | 本轮后 |
|---|---:|---:|
| `scripts/eval_categorize.py` | 50/51（退 1） | **51/51（退 0）** |
| `pytest tests/` | 880 passed / 5 xfailed（collect 885） | **889 passed / 5 xfailed**（collect 894；+9 用例 = 7 条 golden + 2 条 eval） |
| `ruff check src scripts` | pass | pass |
| `mypy src/` | 20 errors | 20 errors（基线，CI 里 `continue-on-error`） |
| 产物缺台标（`all` / `hk`） | 53 条 / 3 条 | **43 条（2.9%） / 2 条（2.4%）**（CI 产物 `293cc99` 实测） |
| 分组侧残留 | 4 条 | **2 条**（`ATV` 港区判定、`CHANNEL_REGION_PATTERNS` 死数据） |

> 注：产物数字取自远端数据提交 —— 本轮已用 `workflow_dispatch` 触发 CI（run `51342485892`，
> 全绿：8 个分片 3m18s 内完成、合并与门禁通过），产物提交 `293cc99`：
> `all` 1,517 → **1,502**、`hk` 85 → 85、`stats.json` 求和 9,580 → **9,613**、
> 缺台标 `all` 53 → **43** / `hk` 3 → **2**。`all` 少 15 条属源站波动（本轮两处改动都不做频道过滤）。
> `CNNInternational` 这一轮没进产物（链路挂掉），其分类修复的验证证据是 golden 用例 + 1,945 条语料 diff。

---

## [1.2.0] — 2026-10-29（分组逻辑重构）

对着「分组准确度低、有缺失、区分混乱」做的一次重构。**这是本项目第一次改动分类规则本身**，1.0.0 的规则表原样沿用了半年。

| 提交 | 类型 | 内容 |
|---|---|---|
| `a00e134` | `refactor(分组)` | 统一港澳台判定、给关键词加词边界、补兜底链、`CATEGORY_ORDER` 62→65、测试去 xfail、新增评测器 |
| 本提交 | `docs` | README 补「分组逻辑」章节与残留清单；`docs/architecture.md` §3.6 按 AST 实测重写；`docs/getting-started.md` 修正行号与港台量级；新增 `docs/categorize-bug-analysis.md`、`docs/categorize-improvement-proposal.md` |

### 修掉的三类根因

1. **裸子串误伤**：`📡 卫视频道` 里有条没有词边界的 `r"atv"`，把 `AricaTV` / `BarazaTV` / `AndorraTV` / `AgriculturaTV` 这类西语葡语频道全吸进来（实测 98/1,164 = 8.4% 的产物条目受影响）。同类还有 `tv5`（`XinjiangTV5` 被抢进国际频道）、`tbs`、`dw`、`nick`、`amc`。
2. **港澳台判定两套表打架**：`is_hk_region()` 的 `hk_exact`/`tw_exact`/`mo_exact` 里有若干正则写成双反斜杠（`r"\\bmacau\\b"` 实际匹配字面反斜杠 + b），永不命中 → `Macau TV` / `TTV` / `PTS` / `CNA 中央社` / `非凡商业台` / `东森财经新闻` / `港台电视31` 被判成港澳台却进不了 `hk_merged.m3u`。
3. **兜底链太弱**：`recategorize_others()` 末尾 `return "🌐 国际"` 把没命中的频道全倒进国际桶（实测该桶 100 条里 100 条是大陆地市台）；未知 group 还一律暂归「📺 TVB」。

### 量化结果

| 指标 | 重构前 | 重构后 |
|---|---:|---:|
| 评测集 `known_bugs` 通过 | 5/24 | **23/24** |
| 评测集 `known_good` 不退化 | 27/27 | 27/27 |
| `is_hk_region()` 判为港澳台（13,470 条语料） | 92 | **145**（丢失 0，新增 53；第一版 141，第二遍修 `\b` 边界再 +4） |
| `📡 卫视频道` 桶大小 | 603 | **37** |
| `🇨🇳 中国源` 桶大小 | 116 | **327**（入境 236 − 出境 25） |
| `all_merged.m3u` #EXTINF（同日全新运行） | 1,378 | **1,706**（第一版 1,702，第二遍修 `\b` 边界 +4） |
| `hk_merged.m3u` #EXTINF（同日全新运行） | 58 | **107**（第一版 103，+4 = `HOY78`/`HOYInfotainment`/`HOY资讯台`/`PTS3`，消失 0） |
| `categorize()` 产出的分组数 | 52 | 52（集合完全相同） |
| `python -m pytest` | 283 passed / 23 xfailed | **323 passed / 7 xfailed** |

### 统计口径更正

本版所有语料级统计最初是用 `categorize(name, group)` **两参数**跑的 —— 漏了 `logo`。
生产路径 `src/grouper.py:92` 是 `categorize(name, group, logo)`，`LOGO_REGION_PATTERNS`
靠 logo URL 片段判地区（`Astro` → 🇲🇾 马来西亚、`gitee.com/suxuang` → 🇨🇳 中国源）。

用 `corpus.tsv` 第四列 logo 重跑后的更正：

| 指标 | 无 logo（原记录，错） | 带 logo（更正后） |
|---|---:|---:|
| `categorize()` 产出分组数（前→后） | 50 → 51 | **52 → 52**（集合相同，零新增零消失） |
| `🇨🇳 中国源` 桶（前→后） | 0 → 272 | **116 → 327**（入境 236 − 出境 25） |
| `CATEGORY_ORDER` 死分类 | 14 | **13** |
| 旧表「产出但不在表内」 | 2 个 | **3 个**（+ `🇲🇾 马来西亚`） |

`is_hk_region()` 92 → 145、`📡 卫视频道` 603 → 37 两个数字**不受影响**（重测结果完全一致）。
全景：13,470 条语料里 **1,891 条（14.0%）** 分类变化，11,579 条不变。

### 文档结构重整

README 从 468 行压到约 210 行，只留「是什么 / 怎么用 / 现状 / 限制 / 索引」；
细节拆进两份新文档：

| 新文档 | 承接的 README 内容 |
|---|---|
| [`docs/categorize-rework.md`](docs/categorize-rework.md) | 分组重构全过程：基线问题、机制隔离贡献、第二遍 `\b` 修正、统计口径错误自查、流可用性实测（原 README 148–421 行） |
| [`docs/known-issues.md`](docs/known-issues.md) | 12 条限制的完整证据 + 数字核实命令（原 README 423–468 行） |

同时修掉三处因文档搬迁而失效的交叉引用（`architecture.md` 两处「README 频道数」、
`categorize-bug-analysis.md` 一处「README 第二遍修正」），以及两处过期的测试数（305 → 323）。

### 已知残留（未修，如实登记）

- `DetetivesMedicos` 仍判 `🌐 国际`，期望 `📺 纪录片`（评测集唯一不达标项，故 `eval_categorize.py` 退出码 1）。
- `ATV`（亚洲电视，香港）分类 `📡 卫视频道`、`is_hk_region('ATV')=False` → 不进 `hk_merged.m3u`。
- ~~`HOY资讯台` 被判 `🌐 国际`~~ —— 已修。**更正：这是本版重构自己引入的回归，不是既有缺陷。**
  原 `r"\bhoy\b"` 在 CJK / 数字边界不成立（`\w` 含 CJK），连 `HOY78`、`HOYInfotainment` 一起击落；
  改 `r"(?<![a-z])hoy"` 后三条全恢复，`iHOY爱历史` 仍排除。同步把原来的错误 xfail 说明
  （「类型词判定先于品牌判定」）删掉，换成 7 条正向回归护栏。
- `CNN` 归 `🌐 国际频道` 但 `BBC World News` 归 `📰 新闻财经` —— 国际新闻品牌规则目前只覆盖 BBC。
- `CATEGORY_ORDER` 里仍有 12 个「预留但 `categorize()` 从不产出」的分类（`🇯🇵 日本` / `🇰🇷 韩国` / `🌏 亚洲（东南亚）` / `🇮🇳 印度` / `🌏 亚洲（其他）` / `🌍 欧洲` / `🇺🇸 北美` / `🌎 拉丁美洲` / `🌍 中东` / `🌍 非洲` / `🌏 大洋洲` / `📺 其他`），保留是为不破坏 `sort_key` 断言，见 `tests/test_generator.py`；现由 `tests/test_category_order_contract.py` 的 `RESERVED_CATEGORIES` 钉住。

详细缺陷分析与方案见 [`docs/categorize-bug-analysis.md`](docs/categorize-bug-analysis.md)、[`docs/categorize-improvement-proposal.md`](docs/categorize-improvement-proposal.md)。

⚠️ 版本号仍是 `src/__init__.py` 的 `1.0.0`，仓库仍无 tag —— `1.2.0` 这个标题只是给这批提交一个可引用的名字。

---

## [1.1.0] — 2026-10-29（工程整改批次）

5 个提交，全部落在数据提交 `074c677` 之上。这一批**不动分类规则、不改产物口径**（`src/` 只有退出码那一处改动，100 条/组上限原样保留）；分类规则本身在随后的 1.2.0 里才改。

| 提交 | 类型 | 内容 |
|---|---|---|
| `871e32d` | `fix(主流程)` | 失败写 stderr + `raise SystemExit(1)`，退出码由 0 变 1（CI 终于能感知失败） |
| `5221621` | `ci` | 拆 `check`（ruff + mypy + pytest，10 min）/ `update`（抓取→生成→产物体检→推送，45 min）；显式 `permissions` 与 `concurrency`；变更检测从 `git diff --stat \| grep "0 files changed"`（永假）改为 `git status --porcelain`；接入 dependabot；新增 `scripts/check_output.py` 产物保险丝 |
| `7ff4be1` | `build(依赖)` | `requirements.txt` 从 4 条下界改为 11 个精确 pin 的传递闭包，删掉 2 个零引用依赖；新增 dev 依赖与 `pyproject.toml`（`requires-python = ">=3.11"`、ruff/mypy 配置）、`pytest.ini`；`.gitignore` 补缓存目录 |
| `3020583` | `test` | 306 例回归基线（当时 `283 passed, 23 xfailed`，1.4s；分组重构后经过多轮补齐现为 `323 passed, 7 xfailed`，330 例），含 golden 分类表与「已知缺陷契约」xfail |
| 本文所在提交 | `docs` | 重写 README；新增 `CHANGELOG.md`、`LICENSE`(MIT)、`docs/architecture.md`、`docs/getting-started.md` |

设计与依据见 `docs/ci.md` 与审计报告 `audit-c-engineering.md`。

⚠️ 版本号仍是 `src/__init__.py` 的 `1.0.0`，仓库仍无 tag —— `1.1.0` 这个标题只是给这批提交一个可引用的名字，不代表已打 tag。

---

## [1.0.0] — 2026-04-25

一个 commit 就是全部代码：`feat: IPTV M3U 播放列表聚合工具 — 全面重构版`（`1f7265f`）。当天随后两个 commit 是修复与 CI。

### 新增（`1f7265f`）

- 四阶段流水线：抓取 → 验证 → 分组 → 生成（`src/main.py` 的 `run()`）。
- 多源抓取：`config/sources.yaml` 配置源，支持 M3U 与 YAML（Free-IPTV 格式）两种输入，按 URL 去重，单源失败重试 3 次（`src/fetcher.py`）。
- URL 验证：代理域名拒绝 + CDN 白名单放行 + HEAD/GET 探测（`src/validator.py`）。
- 频道名归一：词表级繁简转换（106 条替换规则）、噪声清理、`config/alias.txt` 别名映射、同名合并（主用 + 最多 2 个备用 URL）（`src/group/normalize.py`）。
- 分类：32 组省级关键词表 + 港澳台/国际/题材分类规则，`CATEGORY_ORDER` 固定 62 个分类的输出顺序（2026-10-29 重构后为 65 个）（`src/group/categorizer.py`、`src/generator.py`）。
- 输出：`all_merged.m3u`（全球，**每分组上限 100 条**）、`hk_merged.m3u`（港澳台，无上限）、`stats.json`（分组计数）。100 条上限从首个提交起就存在（`git show 1f7265f:src/generator.py | grep -n 'channels\[:100\]'` → `180:`）。
- EPG：两个 m3u 首行都写 `x-tvg-url="https://epg.pw/xmltv/epg_HK.xml?lang=zh-hant"`。
- 依赖：`requirements.txt` 4 条（`pyyaml`、`aiohttp`、`aiofiles`、`charset-normalizer`，只有下界）。

### 修复（`e0625e6`）

- `fix: 全面修复HK/TW/MO频道过滤逻辑（162→86频道）` —— 提交信息自己记了这次修复把港澳台列表从 162 条降到 86 条。这是历史上唯一一次与业务判定相关的修复；此后半年没有任何代码改动。

### 工程 / CI（`d7c6d6b`）

- `ci: 重写 GitHub Actions workflow` —— 建立每日定时任务（`cron: "0 0 * * *"`，从该提交起就是这个表达式），Python 3.11，流程为抓取 → 生成 → 检测变化 → 提交推送 → 上传 artifact。

### 已知遗留（1.0.0 起就有，1.1.0 只修了「零测试 / 无 pyproject / 依赖无 lock」三项）

- 每分组 100 条上限导致交付量与 `stats.json` 永久不一致（详见 `docs/getting-started.md` FAQ 1/2/3）—— **仍未修，属于设计**。
- `validate()` 把异常当「有效」（`validator.py:27`）—— **仍未修**。
- `strip_noise()` 删除所有内部空格（`normalize.py:84`）—— **仍未修**。
- 缓存落在 `src/.cache/`（`lib/cache.py:13`）—— **仍未修**（只补了 `.gitignore`）。
- 零测试、无 `pyproject.toml`、依赖只有下界 —— **1.1.0 已修**（`3020583`、`7ff4be1`）。
- 双反斜杠正则永不匹配（`categorizer.py` 内 3 行）—— **仍未修**，`tests/test_known_defects.py` 里以 xfail 固化。

（以上均有本轮实测证据，见 `docs/architecture.md` §5 的问题索引表。）

---

## [数据快照] — 2026-04-25 → 2026-10-29

这半年**只有机器人每日提交产物**，共 183 次。按提交次数分月（`git log --format='%ad' --date=format:'%Y-%m' | sort | uniq -c`）：

| 月份 | 提交数 | 说明 |
|---|---:|---|
| 2026-04 | 9 | 3 个人类提交 + 6 次产物更新（首次产物提交 `73c672d`，2026-04-25 15:24 UTC） |
| 2026-05 | 27 | 仅产物 |
| 2026-06 | 30 | 仅产物 |
| 2026-07 | 31 | 仅产物 |
| 2026-08 | 31 | 仅产物 |
| 2026-09 | 29 | 仅产物 |
| 2026-10 | 29 | 仅产物（最后一次 `074c677`，2026-10-29 05:38 UTC） |

日均约 1 次，但**不是每天成功**：一个月有 27~31 次产物提交，说明个别日子没有产出（源全挂、CI 失败、或产物与前一天逐字节相同因而没提交）。这些日子没有任何记录留下——没有 issue、没有日志、没有告警。

期间产物量的波动（据 审计报告 `audit-c-engineering.md` §1.2 的全历史扫描，本条未复测）：`hk_merged.m3u` 的频道数在整个历史里最小 18、最大 39、最后一次 33，**从未接近提交信息里提到的 162**。

---

## 版本号说明

`src/__init__.py` 的 `__version__ = "1.0.0"` 从首个提交起未变，仓库也没有 tag 指向它，因此它只是一个字符串常量，不代表可引用的发布点；本文件里的 `1.1.0` 标题同理，只是给 2026-10-29 那批提交一个名字。要让版本号真正可用，需要给提交打 tag（如 `v1.1.0`）并同步 `pyproject.toml` 的 `version`。
