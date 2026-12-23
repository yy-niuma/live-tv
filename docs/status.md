# 项目状态快照

> 本文是**某一天实测出来的数字**，会随时间漂移。
> README 只放结论性的一句话，完整快照在这里 —— 引用前请自己复核。

## 复核命令

```bash
# 启用源数
.venv/bin/python -c "
import yaml; d=yaml.safe_load(open('config/sources.yaml')); s=d.get('sources',d)
print(len(s),'配置 /',len([x for x in s if x.get('enabled',True)]),'启用')"

# 代码规模
find src -name '*.py' | wc -l ; find src -name '*.py' -exec cat {} + | wc -l

# 测试 / 静态检查 / 类型检查
.venv/bin/python -m pytest tests/ -q
.venv/bin/python -m ruff check src scripts
.venv/bin/python -m mypy src/

# 产物三个口径（远端最新提交）
git show origin/main:output/stats.json | python -c "import json,sys; d=json.load(sys.stdin); print(sum(d.values()), d.get('__total__'))"
git show origin/main:output/all_merged.m3u | grep -c '^#EXTINF'
git show origin/main:output/hk_merged.m3u | grep -c '^#EXTINF'

# 分组成员评测
.venv/bin/python scripts/eval_categorize.py
```

## 快照（2026-12-23 复核）

| 项目 | 值 |
|---|---|
| 代码规模 | 4,120 行 / 15 个 `.py`（另有 15 个 `scripts/*.py`、34 个测试文件） |
| 数据源 | 配置 **49** 个，**启用 47** 个（2026-12-23 两轮共补 5 个港澳台源：`titancar98-hk-iptv`、`jokercold-hk-iptv`、`hebijunge-feishu-xfytw`、`inliang-tvbox-hmt`、`jamsluuuuu-iptv-hk-mo-tw`，证据见 [hk-mt-source-topup-2026-12-23.md](hk-mt-source-topup-2026-12-23.md)） |
| 测试 | `pytest tests/` → **889 passed, 5 xfailed**（`-o addopts=""` 才打印汇总行；`pytest.ini` 的 `-q` 会连汇总一起吞掉） |
| 静态检查 | `ruff check src scripts` → All checks passed |
| 类型检查 | `mypy src/` → 20 errors（CI 里 `continue-on-error`，与基线同量） |
| 分组成员评测 | `scripts/eval_categorize.py` → **56/56，退出码 0**（第二轮加了 5 行 golden：4 条 `MulticableTV*` 反向 + `有线电视18` 保护） |
| 产物（远端最新 `35985c1`） | `hk_merged` EXTINF **174**（同日两轮 85 → 103 → 174；`#EXTBACKUP` 119）、`all_merged` **1,585**、`stats.json` 求和 9,694 / 53 组；其中 `🇹🇼 台湾` **117**（`all_merged` 因 `GROUP_CAP=100` 只到 100） |
| 台标覆盖 | `all` 缺 logo **48 条**（第一轮按名核实补了 6 条映射：凤凰美洲 / 华藏卫视 / HOY76 / HOY78 / MOMO亲子台 / 生命电视；第二轮新增台只带 1 条缺口，未再跑） |
| 逐源体检 | `scripts/check_sources.py` → 每个源都有产出，**0 个零产出** |

## 怎么读这些数字

- **`stats.json` 求和 ≠ 文件里的 `#EXTINF` 条数** —— 前者是分组前的计数，
  后者经过「每分组 100 条上限」截断。推导见
  [getting-started.md](getting-started.md) FAQ 1/2/3。
- **文件头 `# Total:` 也不是实际条数** —— 它是截断前的数。
- **仓库里的 `output/` 是上一次 CI 数据提交产的**，每天定时任务会覆盖。
  引用数字前先 `git show origin/main:output/...` 复核。

> ⚠️ 测分类时 **`logo` 参数不能省** —— `LOGO_REGION_PATTERNS` 靠 logo URL 片段判地区
> （`Astro` → 🇲🇾 马来西亚、`gitee.com/suxuang` → 🇨🇳 中国源）。
> 漏传会得出完全错误的结论。生产路径 `src/grouper.py` 传的是
> `categorize(name, group, logo)`。教训见
> [categorize-rework.md](categorize-rework.md) 的「统计口径出过的错」。

## 历史教训（值得保留的一段）

2026-10-29 修掉过一个「整条流水线看起来完全正常」的坑：此前 20 个源里
**11 个产出 0 条**，而总量仍有 18,285 条、`exit=0`、产物正常生成。
原因是 8 个 markdown 表格源被当成 m3u 解析（其中 1 个是重复 fork，已停用）、
2 个指向已死的 GitHub 代理、1 个源站停服。

**只看总量和退出码发现不了这类问题**，所以现在按**内容**嗅探三种格式，
0 条会打 WARNING，并有 `scripts/check_sources.py` 逐源体检。
全过程与证据见 [source-health.md](source-health.md)。

## CI 性能现状

| 配置 | 整条 wall clock | 有效条数 |
|---|---:|---:|
| 单 job 并发 40（历史基线） | 18 分钟 | 11,042 |
| 单 job 并发 80 | 12m55s | 11,042 |
| **8 片（当前默认）** | **4m08s** | 10,990 |

分片方式、耗时构成、瓶颈分析见 [ci.md](ci.md) §7–§8。
