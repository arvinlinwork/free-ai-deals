#!/usr/bin/env python3
"""从标准化 JSON 生成静态 HTML、聚合页、分类页和 sitemap 清单。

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

STATUS_LABELS = {
    "free_now": "可免费使用",
    "limited": "限免",
    "new": "新收录",
    "expired": "已结束",
    "paid_only": "仅付费",
    "unknown": "以官方为准",
}

RESET_LABELS = {
    "daily": "每日",
    "monthly": "每月",
    "one_time": "一次性",
    "unknown": "以官方为准",
}

UNIT_LABELS = {
    "credits": "积分",
    "requests": "次",
    "tokens": "调用额度",
    "images": "图片",
    "days": "天",
    "seats": "席位",
    "unknown": "以官方为准",
}

CSS = """
:root { color-scheme: light; }
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; max-width: 960px; margin: 0 auto; padding: 24px 18px; line-height: 1.7; color: #1f2328; }
nav { display: flex; flex-wrap: wrap; gap: 14px; margin: 0 0 24px; padding: 12px 0; border-bottom: 1px solid #e6e8eb; }
nav a, footer a { color: #0f62fe; text-decoration: none; }
h1, h2 { line-height: 1.3; }
.card, .offer-card, .slot, .category-card { border: 1px solid #e6e8eb; border-radius: 14px; padding: 18px; margin: 18px 0; }
.slot { background: #fafafa; color: #57606a; }
.meta { color: #57606a; }
.category-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; }
.category-card { margin: 0; }
.rank { display: inline-block; min-width: 28px; color: #57606a; font-weight: 600; }
ul, ol { padding-left: 22px; }
footer { margin-top: 36px; padding-top: 18px; border-top: 1px solid #e6e8eb; color: #57606a; }
"""

NAV_ITEMS = [
    ("/", "首页"),
    ("/free-now/", "当前可免费"),
    ("/categories/", "分类"),
    ("/compare/", "榜单"),
    ("/limited/", "限免"),
    ("/new/", "新收录"),
]


def esc(value: object) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def label(mapping: dict[str, str], value: object) -> str:
    return mapping.get(str(value), "以官方为准")


def status_label(tool: dict) -> str:
    return label(STATUS_LABELS, tool.get("status"))


def site_url(path: str) -> str:
    return f"{BASE_PATH}{path}" if BASE_PATH else path


def absolute_url(path: str) -> str:
    return f"{BASE_URL}{site_url(path)}"


def write_page(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def nav_html() -> str:
    links = "".join(
        f'<a href="{site_url(path)}">{esc(label)}</a>' for path, label in NAV_ITEMS
    )
    return f"<nav>{links}</nav>"


def footer_html() -> str:
    return """
<footer>
  <p>工具额度、价格和许可证以官方页面为准。</p>
</footer>
"""


def subscription_slot() -> str:
    return """
<section class="slot">
  <h2>订阅 AI 工具更新</h2>
  <p>邮件收集入口待接入第三方服务；服务接入前，本站不在页面内保存邮箱地址。</p>
</section>
"""


def disclosure_html(tool: dict) -> str:
    disclosure = str(tool.get("disclosure", "")).strip()
    if not disclosure:
        return ""
    forbidden = ("佣金", "联盟", "引流", "推广", "广告", "合作承诺", "CPS", "affiliate", "sponsored")
    if any(word.lower() in disclosure.lower() for word in forbidden):
        return ""
    return f'<p class="disclosure">{esc(disclosure)}</p>'


def category_map(tools: list[dict]) -> list[dict]:
    grouped: dict[str, dict] = {}
    for tool in tools:
        slug = tool.get("category_slug") or tool["category"].lower()
        grouped.setdefault(slug, {"slug": slug, "name": tool["category"], "tools": []})
        grouped[slug]["tools"].append(tool)
    return sorted(grouped.values(), key=lambda item: item["name"])


def sorted_tools(tools: list[dict]) -> list[dict]:
    return sorted(tools, key=lambda tool: (-float(tool.get("confidence") or 0), tool["slug"]))


def quota_text(tool: dict) -> str:
    offer = tool.get("free_offer", {})
    quota = offer.get("quota_value")
    if quota is None:
        return "额度以官方为准"
    unit = label(UNIT_LABELS, offer.get("quota_unit", "unknown"))
    return f"额度：{quota} {unit}"


def summary_card(tool: dict, rank: int | None = None) -> str:
    description = tool.get("short_description", "")
    summary = description[:100] + "…" if len(description) > 100 else description
    rank_html = f'<span class="rank">#{rank}</span> ' if rank is not None else ""
    return f"""
<article class="card">
  <h2>{rank_html}<a href="{site_url(f'/tools/{esc(tool['slug'])}/')}">{esc(tool['name'])}</a></h2>
  <p class="meta">{esc(tool['category'])} · {esc(status_label(tool))}</p>
  <p>{esc(quota_text(tool))}</p>
  <p>{esc(summary)}</p>
  <a href="{site_url(f'/tools/{esc(tool['slug'])}/')}">查看工具详情</a>
</article>
"""


def category_overview_html(categories: list[dict]) -> str:
    cards = "".join(
        f"""
<div class="category-card">
  <h2><a href="{site_url(f'/category/{esc(category['slug'])}/')}">{esc(category['name'])}</a></h2>
  <p class="meta">共 {len(category['tools'])} 个工具</p>
</div>
"""
        for category in categories
    )
    return f'<section class="category-grid">{cards}</section>'


def tool_card(tool: dict, tools_by_slug: dict[str, dict] | None = None) -> str:
    tools_by_slug = tools_by_slug or {}
    offer = tool.get("free_Offer", tool.get("free_offer", {}))
    quota = offer.get("quota_value")
    quota_text_detail = "以官方为准" if quota is None else f"{quota} {label(UNIT_LABELS, offer.get('quota_unit', 'unknown'))}"
    reset_text = label(RESET_LABELS, offer.get("reset_cycle", "unknown"))
    steps = "".join(f"<li>{esc(step)}</li>" for step in tool.get("claim_steps", []))
    alternatives = "".join(
        f"<li><a href=\"{site_url(f'/tools/{esc(a)}/')}\">{esc(tools_by_slug.get(a, {}).get('name', a))}</a></li>"
        for a in tool.get("alternatives", [])
    )
    pricing = tool.get("pricing", {})
    paid_from = pricing.get("paid_from")
    currency = pricing.get("currency")
    if paid_from is None or not currency or currency == "unknown":
        price_text = "以官方价格为准"
    else:
        price_text = f"{paid_from} {currency}"

    return f"""
<article>
  <h1>{esc(tool['name'])}</h1>
  <p class="status">状态：{esc(status_label(tool))}</p>
  <p class="meta">{esc(tool['category'])}</p>
  <section class="offer-card">
    <p>免费额度：{esc(quota_text_detail)}</p>
    <p>重置周期：{esc(reset_text)}</p>
    <p>适用条件：{esc(offer.get('eligibility', ''))}</p>
    <a href="{esc(offer.get('claim_url', tool['website']))}" rel="nofollow noopener" target="_blank">查看入口</a>
  </section>
  <h2>怎么领取</h2>
  <ol>{steps}</ol>
  <h2>价格与免费计划</h2>
  <p>免费计划：{'是' if tool['pricing']['free_plan'] else '否'}</p>
  <p>付费起价：{esc(price_text)}</p>
  <h2>适合谁</h2>
  <p>{esc(tool.get('short_description', ''))}</p>
  <h2>替代工具</h2>
  <ul>{alternatives}</ul>
  {disclosure_html(tool)}
  <p>最后核验：{esc(tool.get('last_verified_at', ''))}</p>
  <p>来源：<a href="{esc(tool.get('source', {}).get('url', ''))}" rel="nofollow">{esc(tool.get('source', {}).get('url', ''))}</a></p>
</article>
{subscription_slot()}
"""


def base_page(title: str, description: str, canonical: str, body: str, noindex: bool = False, json_ld: dict | None = None) -> str:
    robots = '<meta name="robots" content="noindex, follow">' if noindex else ""
    ld = ""
    if json_ld:
        ld = f'<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>'
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="canonical" href="{absolute_url(canonical)}">
  <style>{CSS}</style>
  {robots}
  {ld}
</head>
<body>{nav_html()}{body}{footer_html()}</body>
</html>"""


def generate_tool_page(tool: dict, tools_by_slug: dict[str, dict]) -> None:
    path = OUTPUT_DIR / "tools" / tool["slug"] / "index.html"
    pricing = tool.get("pricing", {})
    currency = pricing.get("currency")
    offers = {"@type": "Offer", "price": str(pricing.get("paid_from") or "0")}
    if currency and currency != "unknown":
        offers["priceCurrency"] = currency
    json_ld = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": tool["name"],
        "offers": offers,
    }
    write_page(path, base_page(tool["seo"]["title"], tool["seo"]["description"], f"/tools/{tool['slug']}/", tool_card(tool, tools_by_slug), json_ld=json_ld))


def comparison_body(title: str, tools: list[dict]) -> str:
    if len(tools) < MIN_COMPARE_ITEMS:
        return f"<h1>{esc(title)}</h1><p>工具不足 {MIN_COMPARE_ITEMS} 个，暂不生成对比榜单页。</p>{subscription_slot()}"
    ranked = sorted_tools(tools)
    cards = "".join(summary_card(tool, index) for index, tool in enumerate(ranked, start=1))
    return f"<h1>{esc(title)}</h1><p class=\"meta\">排序依据：当前收录顺序与核验置信度，不代表官方排名；额度、价格和许可证以官方页面为准。</p>{cards}{subscription_slot()}"


def aggregate_body(title: str, tools: list[dict], categories: list[dict]) -> str:
    cards = "".join(summary_card(tool) for tool in tools)
    compare = "" if len(tools) >= MIN_COMPARE_ITEMS else "<p>工具不足 5 个，暂不生成对比榜单页。</p>"
    return f"<h1>{esc(title)}</h1>{category_overview_html(categories)}{cards}{compare}{subscription_slot()}"


def main() -> None:
    tools = [json.loads(p.read_text(encoding="utf-8")) for p in DATA_DIR.glob("*.json")]
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    tools_by_slug = {tool["slug"]: tool for tool in tools}
    categories = category_map(tools)
    sitemap: list[dict] = []

    for tool in tools:
        generate_tool_page(tool, tools_by_slug)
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
        write_page(path, base_page(agg["title"], f"{agg['title']}，共 {len(filtered)} 个工具。", f"/{agg['slug']}/", aggregate_body(agg["title"], filtered, categories), noindex=noindex))
        if not noindex:
            path = f"/{agg['slug']}/"
            sitemap.append({"path": path, "url": absolute_url(path), "lastmod": datetime.now(timezone.utc).isoformat(), "index": True})

    for category in categories:
        filtered = category["tools"]
        noindex = len(filtered) < MIN_ITEMS_NOINDEX
        path = OUTPUT_DIR / "category" / category["slug"] / "index.html"
        write_page(path, base_page(category["name"], f"{category['name']} 分类下的 AI 工具。", f"/category/{category['slug']}/", aggregate_body(category["name"], filtered, categories), noindex=noindex))
        if not noindex:
            path = f"/category/{category['slug']}/"
            sitemap.append({"path": path, "url": absolute_url(path), "lastmod": datetime.now(timezone.utc).isoformat(), "index": True})

    write_page(
        OUTPUT_DIR / "categories" / "index.html",
        base_page("AI 工具分类", "按聊天助手、API 与开发者、本地推理和自托管应用查看收录工具。", "/categories/", category_overview_html(categories)),
    )
    sitemap.append({"path": "/categories/", "url": absolute_url("/categories/"), "lastmod": datetime.now(timezone.utc).isoformat(), "index": True})

    compare_tools = [tool for tool in tools if tool["status"] == "free_now"]
    if len(compare_tools) >= MIN_COMPARE_ITEMS:
        write_page(
            OUTPUT_DIR / "compare" / "index.html",
            base_page("AI 工具榜单", "按收录顺序和核验置信度整理的免费 AI 工具清单，供查看与比较。", "/compare/", comparison_body("当前收录 AI 工具榜单", compare_tools)),
        )
        sitemap.append({"path": "/compare/", "url": absolute_url("/compare/"), "lastmod": datetime.now(timezone.utc).isoformat(), "index": True})

    home_cards = "".join(summary_card(tool) for tool in sorted_tools(tools))
    home = f"""
<h1>Free AI Deals：AI 免费额度与开源工具聚合</h1>
<p>本站收录已核验来源的 AI 免费额度、免费计划和自托管工具；额度、价格、链接与许可证以官方页面为准。</p>
<p class="meta">当前收录 {len(tools)} 个工具，覆盖 {len(categories)} 个分类。</p>
{category_overview_html(categories)}
{home_cards}
{subscription_slot()}
"""
    write_page(OUTPUT_DIR / "index.html", base_page("Free AI Deals", "AI 免费额度与开源工具聚合站", "/", home))
    sitemap.append({"path": "/", "url": absolute_url("/"), "lastmod": datetime.now(timezone.utc).isoformat(), "index": True})

    robots = f"User-agent: *\nAllow: /\nSitemap: {absolute_url('/sitemap.json')}\n"
    write_page(OUTPUT_DIR / "robots.txt", robots)
    (OUTPUT_DIR / "sitemap.json").write_text(
        json.dumps({"base_url": BASE_URL, "base_path": BASE_PATH, "pages": sitemap}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"已生成 {len(tools)} 个单工具页、{len(categories)} 个分类页、聚合页和 sitemap 清单。")


if __name__ == "__main__":
    raise SystemExit(main())
