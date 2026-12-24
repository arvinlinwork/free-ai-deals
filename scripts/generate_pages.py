#!/usr/bin/env python3
"""从标准化 JSON 生成静态 HTML、聚合页和 sitemap 清单。

聚合页少于 3 个工具时 noindex 且不进入 sitemap；少于 5 个工具不生成对比榜单页。
"""

from __future__ import annotations

import html
import json
import os
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path("data/tools")
OUTPUT_DIR = Path("dist")
BASE_URL = os.environ.get("FREE_AI_DEALS_BASE_URL", "https://example.com").rstrip("/")
BASE_PATH = os.environ.get("FREE_AI_DEALS_BASE_PATH", "").rstrip("/")

AGGREGATES = [
    {"slug": "free-now", "status": "free_now", "title": "当前可免费领取的 AI 工具"},
    {"slug": "limited", "status": "limited", "title": "限时免费或限免 AI 工具"},
    {"slug": "new", "status": "new", "title": "新收录 AI 工具"},
]

MIN_ITEMS_NOINDEX = 3
MIN_COMPARE_ITEMS = 5


def esc(value: object) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def site_url(path: str) -> str:
    return f"{BASE_PATH}{path}" if BASE_PATH else path


def absolute_url(path: str) -> str:
    return f"{BASE_URL}{site_url(path)}"


def write_page(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-")


def tool_card(tool: dict) -> str:
    offer = tool.get("free_Offer", tool.get("free_offer", {}))
    quota = offer.get("quota_value")
    quota_text = "以官网为准" if quota is None else f"{quota} {offer.get('quota_unit', '')}"
    steps = "".join(f"<li>{esc(step)}</li>" for step in tool.get("claim_steps", []))
    alternatives = "".join(
        f"<li><a href=\"{site_url(f'/tools/{esc(a)}/')}\">{esc(a)}</a></li>"
        for a in tool.get("alternatives", [])
    )
    return f"""
<article>
  <h1>{esc(tool['name'])}</h1>
  <p class="status">状态：{esc(tool['status'])}</p>
  <section class="offer-card">
    <p>免费额度：{esc(quota_text)}</p>
    <p>重置周期：{esc(offer.get('reset_cycle', 'unknown'))}</p>
    <p>适用条件：{esc(offer.get('eligibility', ''))}</p>
    <a href="{esc(offer.get('claim_url', tool['website']))}" rel="sponsored nofollow noopener" target="_blank">查看入口</a>
  </section>
  <h2>怎么领取</h2>
  <ol>{steps}</ol>
  <h2>价格与免费计划</h2>
  <p>免费计划：{'是' if tool['pricing']['free_plan'] else '否'}</p>
  <p>付费起价：{esc(tool['pricing'].get('paid_from') or '未知')} {esc(tool['pricing'].get('currency', 'unknown'))}</p>
  <h2>适合谁</h2>
  <p>{esc(tool.get('short_description', ''))}</p>
  <h2>替代工具</h2>
  <ul>{alternatives}</ul>
  <p class="disclosure">{esc(tool.get('disclosure', ''))}</p>
  <p>最后核验：{esc(tool.get('last_verified_at', ''))}</p>
</article>
"""


def base_page(title: str, description: str, canonical: str, body: str, noindex: bool = False, json_ld: dict | None = None) -> str:
    robots = '<meta name="robots" content="noindex, follow">' if noindex else ""
    ld = ""
    if json_ld:
        ld = f'<script type="application/ld+json">{html.escape(json.dumps(json_ld, ensure_ascii=False))}</script>'
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="canonical" href="{absolute_url(canonical)}">
  {robots}
  {ld}
</head>
<body>{body}</body>
</html>"""


def generate_tool_page(tool: dict) -> None:
    path = OUTPUT_DIR / "tools" / tool["slug"] / "index.html"
    offer = tool.get("free_offer", {})
    json_ld = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": tool["name"],
        "offers": {"@type": "Offer", "price": str(tool["pricing"].get("paid_from") or "0"), "priceCurrency": tool["pricing"].get("currency", "unknown")},
    }
    write_page(path, base_page(tool["seo"]["title"], tool["seo"]["description"], f"/tools/{tool['slug']}/", tool_card(tool), json_ld=json_ld))


def aggregate_body(title: str, tools: list[dict]) -> str:
    items = "".join(
        f"<li><a href=\"{site_url(f'/tools/{esc(t['slug'])}/')}\">{esc(t['name'])}</a><span> · {esc(t['category'])} · {esc(t['status'])}</span></li>"
        for t in tools
    )
    compare_note = "" if len(tools) >= MIN_COMPARE_ITEMS else "<p>工具不足 5 个，暂不生成对比榜单页。</p>"
    return f"<h1>{esc(title)}</h1><ul>{items}</ul>{compare_note}"


def main() -> None:
    tools = [json.loads(p.read_text(encoding="utf-8")) for p in DATA_DIR.glob("*.json")]
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    sitemap: list[dict] = []
    for tool in tools:
        generate_tool_page(tool)
        path = f"/tools/{tool['slug']}/"
        sitemap.append({
            "path": path,
            "url": absolute_url(path),
            "lastmod": tool.get("last_verified_at"),
            "index": True,
        })

    for agg in AGGREGATES:
        filtered = [t for t in tools if t["status"] == agg["status"]]
        noindex = len(filtered) < MIN_ITEMS_NOINDEX
        path = OUTPUT_DIR / agg["slug"] / "index.html"
        write_page(path, base_page(agg["title"], f"{agg['title']}，共 {len(filtered)} 个工具。", f"/{agg['slug']}/", aggregate_body(agg["title"], filtered), noindex=noindex))
        if not noindex:
            path = f"/{agg['slug']}/"
            sitemap.append({"path": path, "url": absolute_url(path), "lastmod": datetime.now(timezone.utc).isoformat(), "index": True})

    categories = {(t.get("category_slug") or t["category"].lower(), t["category"]) for t in tools}
    for slug, category in sorted(categories):
        filtered = [t for t in tools if (t.get("category_slug") or t["category"].lower()) == slug]
        noindex = len(filtered) < MIN_ITEMS_NOINDEX
        path = OUTPUT_DIR / "category" / slug / "index.html"
        write_page(path, base_page(category, f"{category} 分类下的 AI 工具。", f"/category/{slug}/", aggregate_body(category, filtered), noindex=noindex))
        if not noindex:
            path = f"/category/{slug}/"
            sitemap.append({"path": path, "url": absolute_url(path), "lastmod": datetime.now(timezone.utc).isoformat(), "index": True})

    home = "<h1>Free AI Deals</h1><p>本地静态站构建示例。</p>"
    write_page(OUTPUT_DIR / "index.html", base_page("Free AI Deals", "AI 免费额度与开源工具聚合站", "/", home))
    sitemap.append({"path": "/", "url": absolute_url("/"), "lastmod": datetime.now(timezone.utc).isoformat(), "index": True})
    (OUTPUT_DIR / "sitemap.json").write_text(
        json.dumps({"base_url": BASE_URL, "base_path": BASE_PATH, "pages": sitemap}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"已生成 {len(tools)} 个单工具页、聚合页和 sitemap 清单。")


if __name__ == "__main__":
    main()
