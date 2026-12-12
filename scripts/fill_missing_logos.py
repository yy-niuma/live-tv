#!/usr/bin/env python3
"""fill_missing_logos.py — 用 logo CDN 的**按名寻图**能力补齐缺失台标

## 背景

`src/logo_map.py` 是一张手写映射表，命中不了的频道产物里就没有 `tvg-logo`。
实测产物的缺口：

    all_merged.m3u  1381 条 / 缺 logo 138 条（10%）
    hk_merged.m3u     78 条 / 缺 logo  10 条（13%）

而这些缺的台名里，很多在 EPG logo CDN 上**按名直接就能取到**
（`https://epg.112114.xyz/logo/CCTV1.png` → 200），只是映射表里没有它的条目。

## 为什么不在运行时拼 URL 兜底

有一批台名在 CDN 上确实是 404（`RTHK普通话台`、`美亚C+` 实测 404）。
运行时无条件拼 `CDN + name + .png` 会让这些频道显示成**破图**，
比没有 logo 更难看，而且破图是静默的 —— 没人会为此报警。

所以本脚本的做法是：**离线 HEAD 逐个核实**，只把实测 200 的写进映射表。
确定性的、零运行时开销，且不会引入破图。

## 用法

    .venv/bin/python scripts/fill_missing_logos.py            # 只报告
    .venv/bin/python scripts/fill_missing_logos.py --apply    # 追加到 logo_map.py
"""
from __future__ import annotations

import argparse
import concurrent.futures
import sys
from pathlib import Path
from urllib.parse import quote

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from src.logo_map import EPG_LOGO_CDN, LOGO_MAP, get_logo_fuzzy  # noqa: E402

OUTPUT = REPO / "output"
TARGETS = ("all_merged.m3u", "hk_merged.m3u")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")


def missing_names() -> list[str]:
    names: list[str] = []
    seen: set[str] = set()
    for fn in TARGETS:
        p = OUTPUT / fn
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.startswith("#EXTINF") or "tvg-logo=" in line:
                continue
            name = line.split(",")[-1].strip()
            if name and name not in seen:
                seen.add(name)
                names.append(name)
    return names


def probe(name: str) -> tuple[str, int]:
    from urllib.error import HTTPError
    from urllib.request import Request, urlopen

    url = EPG_LOGO_CDN + quote(name) + ".png"
    # 用 stdlib：项目 venv 没有 requests
    for method in ("HEAD", "GET"):
        try:
            req = Request(url, method=method, headers={"User-Agent": UA})
            with urlopen(req, timeout=8) as resp:     # noqa: S310
                return url, resp.status
        except HTTPError as e:
            if e.code == 405 and method == "HEAD":
                continue      # 有些 CDN 拒 HEAD，降级 GET
            return url, e.code
        except Exception:
            return url, 0
    return url, 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--workers", type=int, default=16)
    args = ap.parse_args()

    names = missing_names()
    print(f"产物中缺台标的台名：{len(names)} 个（已去重）")
    # 只在映射表**确实没有**时才算候选 —— get_logo_fuzzy 已能命中的不需要加
    cand = [n for n in names if not get_logo_fuzzy(n) and n not in LOGO_MAP]
    print(f"其中映射表也命中不了的：{len(cand)} 个 → 开始核实 CDN 是否有图\n")

    hits: list[tuple[str, str]] = []
    misses: list[str] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for name, (url, code) in zip(cand, ex.map(probe, cand)):
            if code == 200:
                hits.append((name, url))
            else:
                misses.append(f"{name}({code})")

    print(f"CDN 有图 {len(hits)} 个 / 无图 {len(misses)} 个")
    if misses:
        print("  无图（不写进映射表，避免破图）：", ", ".join(misses[:20]))
    if not hits:
        return 0
    print("\n将要新增的条目：")
    for n, u in hits[:15]:
        print(f'  "{n}": "{u}",')

    if not args.apply:
        print("\ndry-run，未改动。加 --apply 写入 logo_map.py。")
        return 0

    p = REPO / "src" / "logo_map.py"
    text = p.read_text(encoding="utf-8")
    lines = "\n".join(f'    "{n}": "{u}",' for n, u in hits)
    marker = "# ==== 按名核实补齐（scripts/fill_missing_logos.py 生成）===="
    if marker in text:
        print("\n映射表已有补齐段，请先人工删除旧段再重跑（避免重复键）。")
        return 1
    # 追加到 LOGO_MAP 字典末尾：找到字典结束前的最后一个 "}" ——
    # 用 rindex 定位 LOGO_MAP 之后第一个顶格 "}"
    start = text.index("LOGO_MAP")
    end = text.index("\n}", start)
    new_text = (text[:end] + "\n\n    # " + marker + "\n" + lines + text[end:])
    p.write_text(new_text, encoding="utf-8")
    print(f"\n已写入 {len(hits)} 条到 src/logo_map.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
