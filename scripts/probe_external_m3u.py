#!/usr/bin/env python3
"""probe_external_m3u.py — 评估一个外部 m3u 源的「真实可用产出」

## 为什么用这个脚本而不是自己 curl

`live-tv` 的验证口径踩过很多坑才定下来（见 skill `live-tv-iptv-debugging`）：
浏览器 UA（默认 aiohttp UA 在某些源站 306 条全判死）、播放列表要看 body 的
`#EXTM3U` 签名而不看 Content-Type、master 还要往下探一跳子流、DNS 失败保守放行、
per-host 并发限流。**任何在脚本里另写一套探测都会得到与主流程不同的结论**，
而口径漂移的报错长得和真故障一模一样。

所以这里直接复用 `Fetcher.parse_source_text()` + `Validator.validate()`，
只负责「把结果算成有用的报表」：

- 这个源能产出多少条真可用频道（不是「HTTP 200」多少条）
- 其中有多少是 live-tv **现在没有**的台（按归一化后的台名比，不按 URL 比）
- 新台里有多少是 live-tv 已有台但**链路更好**的备选

## 用法

    .venv/bin/python scripts/probe_external_m3u.py <m3u-url> \
        [--fresh-health] [--filter 港澳台,TVB] [--limit N] [--concurrency 40]

⚠️ 必须先跑过一次 `python -m src.main`（或该源已在 sources.yaml 里）让
`config/stream_health.json` 有内容 —— 否则熔断器对全新 URL 全部是 `bad_count=0`，
这是正常的，不影响判定。
"""
from __future__ import annotations

import argparse
import asyncio
import collections
import sys
from pathlib import Path
from urllib.parse import urlsplit

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from src.fetcher import Channel, Fetcher  # noqa: E402
from src.validator import Validator  # noqa: E402

OUTPUT_DIR = REPO / "output"


def load_output_channels() -> tuple[set[str], set[str]]:
    """live-tv 当前产物里的台名集合与 URL 集合（两个产物合并）。"""
    names: set[str] = set()
    urls: set[str] = set()
    for fn in ("all_merged.m3u", "hk_merged.m3u"):
        p = OUTPUT_DIR / fn
        if not p.exists():
            continue
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        for i, line in enumerate(lines):
            if not line.startswith("#EXTINF"):
                continue
            names.add(line.split(",")[-1].strip())
            if i + 1 < len(lines) and not lines[i + 1].startswith("#"):
                urls.add(lines[i + 1].strip())
    return names, urls


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("url", help="外部 m3u 地址")
    ap.add_argument("--limit", type=int, default=0, help="只测前 N 条（0=全部）")
    ap.add_argument("--concurrency", type=int, default=40)
    ap.add_argument("--timeout", type=int, default=10)
    ap.add_argument("--fresh-health", action="store_true",
                    help="用空的熔断快照（不读 config/stream_health.json）")
    ap.add_argument("--filter", default="",
                    help="只测台名/分组命中这些关键词的条目（逗号分隔，"
                         "如 港澳台,凤凰,TVB）")
    args = ap.parse_args()

    fetcher = Fetcher()
    source = {"name": "external-probe", "url": args.url, "priority": 3}
    result = fetcher.parse_source_text(await _fetch_text(args.url), args.url, source)
    channels: list[Channel] = result.channels
    print(f"解析：{len(channels)} 条（format={result.format}）")
    if args.filter:
        kws = [k.strip().lower() for k in args.filter.split(",") if k.strip()]
        channels = [c for c in channels
                    if any(k in f"{c.name} {c.group}".lower() for k in kws)]
        print(f"按关键词过滤后 {len(channels)} 条")
    if args.limit:
        channels = channels[: args.limit]
        print(f"限测前 {len(channels)} 条")

    # ⚠️ 必须能绕开历史熔断状态。
    # 踩过（2026-12-13）：第一次探 Collect-IPTV 时用了默认 `config/stream_health.json`，
    # 里面这些 URL 已经有 `bad_count>=2`（以前的跑批判过死），于是 `_timeout_for()`
    # 给 4s、达到阈值的直接 `_is_frozen()` **0 请求判死**。
    # 结果：44 条港台候选只报 1 条可用，而 curl 实测主链/子链/分片全活。
    # 熔断是给「连续跑批」用的加速器，**拿它当评估口径等于用旧结论证明新事实**。
    health_file = None
    if args.fresh_health:
        import tempfile
        probe_dir = Path(tempfile.mkdtemp(prefix="probe_health_"))
        health_file = probe_dir / "empty_health.json"
        health_file.write_text("{}", encoding="utf-8")
        print("熔断快照：空（--fresh-health）")
    validator = Validator(max_concurrent=args.concurrency, timeout=args.timeout,
                          health_file=health_file)
    valid = await validator.validate(channels)
    print(f"\n验证：{len(valid)}/{len(channels)} 条可用"
          f"（{len(valid) / max(len(channels), 1) * 100:.1f}%）")

    lt_names, lt_urls = load_output_channels()
    print(f"live-tv 当前产物：{len(lt_names)} 个台名 / {len(lt_urls)} 条 URL")

    by_group = collections.defaultdict(int)
    for c in valid:
        by_group[c.group or "(空)"] += 1
    print("\n可用频道按分组：")
    for g, n in sorted(by_group.items(), key=lambda x: -x[1])[:15]:
        print(f"  {g:<14} {n}")

    new_name = [c for c in valid if c.name not in lt_names]
    print(f"\n=== live-tv 没有的新台：{len(new_name)} 条 ===")
    for c in new_name[:60]:
        host = urlsplit(c.url).hostname or "?"
        print(f"  [{c.group or '-':<10}] {c.name:<18} {host}")

    dup_url = [c for c in valid if c.url in lt_urls]
    print(f"\n与现有产物的 URL 完全重复：{len(dup_url)} 条（这些引入不会有任何变化）")

    print("\n=== 候选主机分布（引入前先看 host 集中度）===")
    hosts = collections.Counter(urlsplit(c.url).hostname for c in valid if c.url)
    for h, n in hosts.most_common(12):
        print(f"  {h:<34} {n}")
    return 0


async def _fetch_text(url: str) -> str:
    import aiohttp
    from src.validator import BROWSER_USER_AGENT

    async with aiohttp.ClientSession() as s:
        async with s.get(url, timeout=aiohttp.ClientTimeout(total=40),
                         headers={"User-Agent": BROWSER_USER_AGENT}) as r:
            r.raise_for_status()
            return await r.text(errors="replace")


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
