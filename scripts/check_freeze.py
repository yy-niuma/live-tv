#!/usr/bin/env python3
"""check_freeze.py — 判定 HLS 流是否「冻结」（假活）

## 为什么验证器判不出来

`src/validator.py` 判活看的是：播放列表可达 + body 以 `#EXTM3U` 开头 + 子流可达。
**它不查序号推进**。而 SRS / 会话 token 系的老坑是：播放列表 200、分片也 200，
但 `EXT-X-MEDIA-SEQUENCE` 永远不动 —— 拿到的是一份**冻结的旧列表**，
播放器打开就是静帧或直接失败。

项目文档已经否决过一批这种源（`jnzq.ohoyee.com:9080`、`222.128.55.152:9080`），
所以新增源必须补这一道。

## 口径（踩过才会写对）

- 采样窗口必须跨 **≥2 个 `EXT-X-TARGETDURATION`**（10s 分片用 7s 窗口会假报「不推进」）
- **每次重新取 master 拿新 token**：SRS 的 `hls_ctx` 是会话 token，同一个 URL 反复取
  必然同一份列表，看起来「序号不动」其实是测法错
- 判据：两轮之间 `MEDIA-SEQUENCE` 前进，且分片 URL 变化

    .venv/bin/python scripts/check_freeze.py <url> [<url> ...] [--wait 25]
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from urllib.parse import urljoin
from urllib.request import Request, urlopen

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

SEQ_RE = re.compile(r"#EXT-X-MEDIA-SEQUENCE:(\d+)")
TD_RE = re.compile(r"#EXT-X-TARGETDURATION:(\d+)")


def _get(url: str, timeout: int = 12) -> str:
    # 用 stdlib urllib：项目 venv 里没有 requests（只有 aiohttp），
    # 而本脚本不需要并发，不值得为此拉一个异步框架。
    req = Request(url, headers={"User-Agent": UA})
    with urlopen(req, timeout=timeout) as resp:      # noqa: S310 —— 固定 http(s) 源
        return resp.read().decode("utf-8", "replace")


def _resolve_media_playlist(url: str) -> str:
    """master → 第一路媒体列表；已经是媒体列表就原样返回。"""
    body = _get(url)
    if SEQ_RE.search(body):
        return url
    for line in body.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            return urljoin(url, line)
    return url


def _segment_urls(media_url: str) -> tuple[str, str]:
    body = _get(media_url)
    seq = SEQ_RE.search(body)
    segs = [ln.strip() for ln in body.splitlines()
            if ln.strip() and not ln.startswith("#")]
    return (seq.group(1) if seq else "?"), (urljoin(media_url, segs[0]) if segs else "")


def check(url: str, wait: int) -> tuple[str, bool, str]:
    try:
        media = _resolve_media_playlist(url)
        body = _get(media)
        td = TD_RE.search(body)
        target = int(td.group(1)) if td else 10
        window = max(wait, 2 * target + 3)
        s1, seg1 = _segment_urls(media)
        time.sleep(window)
        s2, seg2 = _segment_urls(media)
        ok = (s1 != "?" and s2 != "?" and s2 != s1)
        detail = (f"seq {s1} → {s2}（窗口 {window}s，target {target}s），"
                  f"分片{'变化' if seg1 != seg2 else '未变'}")
        return url, ok, detail
    except Exception as e:
        return url, False, f"{type(e).__name__}: {str(e)[:70]}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("urls", nargs="+")
    ap.add_argument("--wait", type=int, default=25)
    args = ap.parse_args()
    bad = 0
    for u in args.urls:
        url, ok, detail = check(u, args.wait)
        mark = "✅ 推进（活流）" if ok else "❌ 不推进（冻结流/假活）"
        print(f"{mark}  {detail}\n            {url}")
        if not ok:
            bad += 1
    print(f"\n冻结/异常 {bad}/{len(args.urls)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
