#!/usr/bin/env python3
"""Check crawlable output, metadata, schema/content parity and local links."""
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "site-content.json").read_text())
ARTICLE_DATA = json.loads((ROOT / "wechat-articles.json").read_text()) if (ROOT / "wechat-articles.json").exists() else {"articles": []}
ORIGIN = DATA["origin"]
errors = []


def check(ok, message):
    if not ok:
        errors.append(message)


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids, self.links, self.meta, self.canonicals, self.schemas = [], [], {}, [], []
        self.titles, self.visible, self.heading_count = [], [], 0
        self.script = None
        self.script_text = []
        self.in_title = False
        self.in_head = False
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "head":
            self.in_head = True
        if tag == "meta":
            self.meta.setdefault(a.get("name") or a.get("property"), []).append(a.get("content", ""))
        if tag == "link" and a.get("rel") == "canonical":
            self.canonicals.append(a.get("href"))
        if tag == "title":
            self.in_title = True
        if tag == "script":
            self.script = a.get("type", "script")
            self.script_text = []
        if tag == "h1":
            self.heading_count += 1
        for attr in ("href", "src"):
            if a.get(attr):
                self.links.append(a[attr])
        if tag == "img":
            check("alt" in a, "图片缺少 alt: " + a.get("src", ""))

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False
        if tag == "title":
            self.in_title = False
        if tag == "script":
            if self.script == "application/ld+json":
                self.schemas.append(json.loads("".join(self.script_text)))
            self.script = None

    def handle_data(self, data):
        if self.in_title:
            self.titles.append(data)
        if self.script:
            self.script_text.append(data)
        elif not self.in_head:
            self.visible.append(data)


namespace = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
sitemap_urls = [n.text for n in ET.parse(ROOT / "sitemap.xml").findall("s:url/s:loc", namespace)]
expected_files = {"index.html", "services.html", "doctors.html", "locations.html", "faq.html", "wechat-articles.html", *[s["file"] for s in DATA["services"]], *[a["slug"] + ".html" for a in ARTICLE_DATA.get("articles", [])]}
expected_urls = {ORIGIN + ("/" if f == "index.html" else "/" + f) for f in expected_files}
check(set(sitemap_urls) == expected_urls and len(sitemap_urls) == len(expected_urls), "sitemap 覆盖与公开页面不一致")
pages = {p.name: Page(p.read_text()) for p in ROOT.glob("*.html")}
titles, descriptions = [], []
for name, page in pages.items():
    text = (ROOT / name).read_text()
    check(len(page.titles) == 1 and bool(page.titles[0].strip()), f"{name}: title 缺失或重复")
    check(len(page.meta.get("description", [])) == 1 and bool(page.meta["description"][0]), f"{name}: description 缺失或重复")
    check(page.canonicals == [ORIGIN + ("/" if name == "index.html" else "/" + name)], f"{name}: canonical 不正确")
    check(len(page.ids) == len(set(page.ids)), f"{name}: 重复 id")
    check('lang="zh-CN"' in text, f"{name}: 缺少语言")
    check(not re.search(r'UI\s*首页原型|延续参考站|http://', text), f"{name}: 原型文案或 HTTP 链接未清理")
    if name in expected_files:
        check(page.heading_count == 1, f"{name}: 需要恰好一个 h1")
        check(len(page.schemas) == 1, f"{name}: 缺少或重复 JSON-LD")
        graph = page.schemas[0]["@graph"]
        clinic = next(x for x in graph if x["@type"] == "Dentist")
        visible = " ".join(page.visible)
        check(clinic["name"] in visible and clinic["telephone"] in visible and clinic["address"]["streetAddress"] in visible, f"{name}: 机构 schema 与可见文本不一致")
        for node in graph:
            check(not any(k in node for k in ["aggregateRating", "review", "priceRange", "openingHours", "hasCredential"]), f"{name}: 出现未经核实的字段")
            if node["@type"] == "Person":
                check(node["name"] in visible, f"{name}: 医生姓名与可见内容不一致")
            if node["@type"] == "FAQPage":
                for q in node["mainEntity"]:
                    check(q["name"] in visible and q["acceptedAnswer"]["text"] in visible, f"{name}: FAQ 与页面不一致")
        titles += page.titles
        descriptions += page.meta["description"]
    else:
        check(name == "admin.html" and "noindex" in page.meta.get("robots", [""])[0], f"{name}: 未明确索引策略")
    for link in page.links:
        parsed = urlsplit(link)
        if parsed.scheme in {"https", "tel", "mailto", "data"} or parsed.netloc:
            continue
        check(not parsed.scheme, f"{name}: 非安全链接 {link}")
        target_name = unquote(parsed.path).lstrip("/") or name
        target = ROOT / target_name
        check(target.exists(), f"{name}: 链接不存在 {link}")
        if parsed.fragment and target.suffix == ".html" and target.exists():
            check(unquote(parsed.fragment) in pages[target.name].ids, f"{name}: 锚点不存在 {link}")
check(len(titles) == len(set(titles)), "公开页面 title 不唯一")
check(len(descriptions) == len(set(descriptions)), "公开页面 description 不唯一")
featured_slug = ARTICLE_DATA.get("homepageFeature")
featured_article = next((a for a in ARTICLE_DATA.get("articles", []) if a.get("slug") == featured_slug), None)
if featured_article:
    home_html = (ROOT / "index.html").read_text()
    first_news_card = re.search(r'<a\b[^>]*\bclass="news-card"[^>]*>.*?</a>', home_html, re.I | re.S)
    check(first_news_card is not None, "首页缺少最新资讯卡片")
    if first_news_card:
        check(f'href="{featured_slug}.html"' in first_news_card.group(0), "首页最新资讯卡片未链接到精选文章")
        check(f'src="{featured_article["cover"]}"' in first_news_card.group(0), "首页最新资讯封面与精选文章封面不一致")
robots = RobotFileParser()
robots.parse((ROOT / "robots.txt").read_text().splitlines())
for agent in ["Googlebot", "Bingbot", "Baiduspider", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "PerplexityBot", "SomeOtherBot"]:
    for public in sitemap_urls:
        check(robots.can_fetch(agent, public), f"{agent} 无法抓取 {public}")
    for private in ["/admin.html", "/api/leads", "/data/leads.json", "/.env", "/.git/config"]:
        check(not robots.can_fetch(agent, ORIGIN + private), f"{agent} 未被限制抓取 {private}")
llms = (ROOT / "llms.txt").read_text()
check(all(u in llms for u in sitemap_urls), "llms.txt 缺少公开页面")
# The Node server uses a local HTTP base only to parse incoming requests and
# print its development address. GEO checks here target browser-loaded assets.
for file in ["script.js", "admin.js", "styles.css", "geo.css"]:
    check("http://" not in (ROOT / file).read_text(), f"{file}: 遗留写死的 HTTP URL")
if errors:
    raise SystemExit("\n".join(errors))
print(f"通过：{len(expected_files)} 个公开页面的元信息、JSON-LD、FAQ 文本、站内链接、锚点、robots 与 sitemap；后台 noindex。")
