#!/usr/bin/env python3
"""Build the public WeChat article archive and article pages from a local manifest."""
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://www.hzshkq.com"
MANIFEST = ROOT / "wechat-articles.json"
DATA = json.loads(MANIFEST.read_text())
ARTICLES = sorted(DATA.get("articles", []), key=lambda item: item["date"], reverse=True)
FEATURED = next(
    (article for article in ARTICLES if article["slug"] == DATA.get("homepageFeature")),
    ARTICLES[0] if ARTICLES else None,
)


def page_url(file):
    return ORIGIN + "/" + file


def write(path, content):
    path.write_text(content)


def set_attribute(tag, name, value):
    escaped = escape(value, quote=True)
    pattern = re.compile(rf'\b{name}=(?:"[^"]*"|\'[^\']*\')', re.I)
    replacement = f'{name}="{escaped}"'
    if pattern.search(tag):
        return pattern.sub(replacement, tag, count=1)
    return tag[:-1] + f' {replacement}>'


def update_homepage_feature():
    if not FEATURED:
        return
    path = ROOT / "index.html"
    source = path.read_text()
    card_pattern = re.compile(r'<a\b[^>]*\bclass="news-card"[^>]*>.*?</a>', re.I | re.S)
    match = card_pattern.search(source)
    if not match:
        raise ValueError("Cannot find the homepage latest-news card")
    card = match.group(0)
    open_end = card.find(">") + 1
    opening = set_attribute(card[:open_end], "href", FEATURED["slug"] + ".html")
    body = card[open_end:-4]
    image_pattern = re.compile(r'<img\b[^>]*>', re.I | re.S)
    image_match = image_pattern.search(body)
    if not image_match:
        raise ValueError("Cannot find an image in the homepage latest-news card")
    image = set_attribute(image_match.group(0), "src", FEATURED["cover"])
    image = set_attribute(image, "alt", FEATURED["title"])
    body = body[:image_match.start()] + image + body[image_match.end():]
    path.write_text(source[:match.start()] + opening + body + "</a>" + source[match.end():])


def metadata(title, description, canonical, image, schema):
    return f'''<title>{escape(title)}</title>
  <meta name="description" content="{escape(description, quote=True)}">
  <link rel="canonical" href="{escape(canonical, quote=True)}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <meta name="theme-color" content="#02a4b8">
  <meta property="og:type" content="article">
  <meta property="og:locale" content="zh_CN">
  <meta property="og:title" content="{escape(title, quote=True)}">
  <meta property="og:description" content="{escape(description, quote=True)}">
  <meta property="og:url" content="{escape(canonical, quote=True)}">
  <meta property="og:image" content="{escape(ORIGIN + '/' + image, quote=True)}">
  <script id="geo-schema" type="application/ld+json">{json.dumps(schema, ensure_ascii=False, indent=2).replace('<', '\\u003c')}</script>'''


def header(active="公众号文章"):
    return '''<header class="geo-header"><div class="container geo-header-inner"><a href="index.html" aria-label="深惠口腔首页"><img class="brand-logo" src="assets/images/shenhui-logo.png" alt="深惠口腔"></a><nav aria-label="主导航"><a href="index.html">首页</a><a href="services.html">诊疗项目</a><a href="doctors.html">医生团队</a><a href="locations.html">院区地址</a><a href="faq.html">常见问题</a><a href="wechat-articles.html" aria-current="page">公众号文章</a></nav><a class="btn btn-primary" href="index.html#reserve">在线咨询</a></div></header>'''


def footer():
    return '''<footer class="site-footer geo-footer"><div class="container footer-grid"><div><a href="index.html"><img class="brand-logo" src="assets/images/shenhui-logo.png" alt="深惠口腔"></a><p>深惠口腔 · 公众号文章归档。</p></div><div><strong>公众号来源</strong><p>惠州深惠口腔</p><a href="wechat-articles.html">返回文章归档</a></div><div><strong>院区地址</strong><address>广东省惠州市惠阳区淡水街道开城大道南138-1号</address><strong>预约热线</strong><p><a href="tel:07523393888">0752-3393888</a></p><a href="index.html#reserve">在线咨询</a></div></div><nav class="container geo-links" aria-label="站点导航"><a href="services.html">诊疗项目</a><a href="doctors.html">医生团队</a><a href="locations.html">院区地址</a><a href="faq.html">常见问题</a><a href="wechat-articles.html">公众号文章</a></nav></footer>'''


def common_start(meta):
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  {meta}
  <link rel="stylesheet" href="styles.css?v=geo-1">
  <link rel="stylesheet" href="geo.css?v=1">
  <link rel="stylesheet" href="wechat-articles.css?v=1">
</head>
<body class="geo-page">
  <a class="geo-skip" href="#main-content">跳到主要内容</a>
  {header()}'''


def article_schema(article):
    canonical = page_url(article["slug"] + ".html")
    article_data = {"@type": "Article", "@id": canonical + "#article", "headline": article["title"], "description": article["summary"]}
    if article.get("dateKind") != "event" and article.get("date"):
        article_data["datePublished"] = article["date"]
    article_data.update({"inLanguage": "zh-CN", "author": {"@type": "Organization", "name": article["sourceAccount"]}, "publisher": {"@id": ORIGIN + "/#clinic"}, "image": page_url(article["cover"]), "mainEntityOfPage": canonical, "keywords": ", ".join(article["keywords"])})
    return {"@context": "https://schema.org", "@graph": [
        {"@type": "Dentist", "@id": ORIGIN + "/#clinic", "name": "深惠口腔", "url": ORIGIN + "/", "telephone": "0752-3393888", "address": {"@type": "PostalAddress", "streetAddress": "广东省惠州市惠阳区淡水街道开城大道南138-1号"}},
        article_data,
        {"@type": "WebPage", "@id": canonical + "#webpage", "url": canonical, "name": article["title"], "isPartOf": {"@id": ORIGIN + "/#website"}},
        {"@type": "WebSite", "@id": ORIGIN + "/#website", "url": ORIGIN + "/", "name": "深惠口腔", "inLanguage": "zh-CN"}
    ]}


def build_article(article):
    canonical = page_url(article["slug"] + ".html")
    description = article["summary"]
    date_label = "大会日期" if article.get("dateKind") == "event" else "发布时间"
    intro_date = f"{date_label}：{article['dateDisplay']}" if article.get("dateKind") == "event" else article["dateDisplay"]
    source = (f'<a class="geo-text-link" href="{escape(article["sourceUrl"], quote=True)}" rel="noopener noreferrer">查看微信公众号原文 →</a>' if article.get("sourceUrl") else '<p class="geo-note">微信公众号原文链接：待核实</p>')
    body = (ROOT / article["contentFile"]).read_text()
    keyword_html = "".join(f'<a href="wechat-articles.html?keyword={escape(keyword, quote=True)}">{escape(keyword)}</a>' for keyword in article["keywords"])
    meta = metadata(article["title"], description, canonical, article["cover"], article_schema(article))
    content = common_start(meta) + f'''
  <nav class="container geo-breadcrumb" aria-label="面包屑"><ol><li><a href="index.html">首页</a></li><li><a href="wechat-articles.html">公众号文章</a></li><li aria-current="page">{escape(article["title"])}</li></ol></nav>
  <main id="main-content" class="wechat-article-page">
    <section class="geo-intro"><div class="container"><p class="section-kicker">微信公众号 · {escape(article["category"])}</p><h1>{escape(article["title"])}</h1><p>{escape(intro_date)} · 来源：{escape(article["sourceAccount"])}</p></div></section>
    <section class="section"><div class="container wechat-article-layout"><article class="wechat-article-body">{body}</article><aside class="wechat-article-aside"><strong>文章信息</strong><p>{escape(date_label)}：{escape(article["dateDisplay"])}</p><p>分类：{escape(article["category"])}</p><p>关键词</p><div class="wechat-keywords">{keyword_html}</div><p class="geo-note">原文版式和图片来自公众号公开文章。内容仅作官网归档，具体医疗信息请以机构审核及医生面诊为准。</p>{source}</aside></div></section>
  </main>
  {footer()}
</body>
</html>
'''
    write(ROOT / (article["slug"] + ".html"), content)


def build_archive():
    cards = []
    for article in ARTICLES:
        cards.append(f'''<article class="wechat-article-card" data-title="{escape(article["title"] + ' ' + article["summary"], quote=True)}" data-category="{escape(article["category"], quote=True)}" data-date="{article["date"]}" data-keywords="{escape(' '.join(article["keywords"]), quote=True)}"><a href="{article["slug"]}.html"><img src="{escape(article["cover"], quote=True)}" alt="{escape(article["title"], quote=True)}" loading="lazy"><div><p class="wechat-card-meta">{escape(article["dateDisplay"])} · {escape(article["category"])}</p><h2>{escape(article["title"])}</h2><p>{escape(article["summary"])}</p><div class="wechat-keywords">{''.join(f'<span>{escape(keyword)}</span>' for keyword in article["keywords"])}</div></div></a></article>''')
    item_list = [{"@type": "ListItem", "position": i, "url": page_url(a["slug"] + ".html"), "name": a["title"]} for i, a in enumerate(ARTICLES, 1)]
    archive_description = "深惠口腔微信公众号文章归档，按文章日期、分类和关键词查找原文。"
    schema = {"@context": "https://schema.org", "@graph": [{"@type": "CollectionPage", "@id": page_url("wechat-articles.html") + "#webpage", "url": page_url("wechat-articles.html"), "name": "微信公众号文章｜深惠口腔官网", "description": archive_description, "mainEntity": {"@type": "ItemList", "itemListElement": item_list}}, {"@type": "Dentist", "@id": ORIGIN + "/#clinic", "name": "深惠口腔", "url": ORIGIN + "/", "telephone": "0752-3393888", "address": {"@type": "PostalAddress", "streetAddress": "广东省惠州市惠阳区淡水街道开城大道南138-1号"}}]}
    meta = metadata("微信公众号文章｜深惠口腔官网", archive_description, page_url("wechat-articles.html"), ARTICLES[0]["cover"] if ARTICLES else "assets/images/shenhui-logo.png", schema)
    content = common_start(meta) + f'''
  <nav class="container geo-breadcrumb" aria-label="面包屑"><ol><li><a href="index.html">首页</a></li><li aria-current="page">公众号文章</li></ol></nav>
  <main id="main-content"><section class="geo-intro"><div class="container"><p class="section-kicker">WECHAT ARTICLES</p><h1>微信公众号文章</h1><p>归档“惠州深惠口腔”微信公众号公开文章，按文章日期、栏目和关键词查找内容。</p></div></section>
  <section class="section"><div class="container"><form class="wechat-search" role="search" aria-label="搜索公众号文章"><label for="wechatSearch">搜索标题、正文摘要或关键词</label><input id="wechatSearch" type="search" placeholder="例如：正畸、儿童、时代天使"><label for="wechatCategory">分类</label><select id="wechatCategory"><option value="">全部分类</option>{''.join(f'<option>{escape(category)}</option>' for category in sorted({a["category"] for a in ARTICLES}))}</select><label for="wechatYear">年份</label><select id="wechatYear"><option value="">全部年份</option>{''.join(f'<option>{year}</option>' for year in sorted({a["date"][:4] for a in ARTICLES}, reverse=True))}</select></form><p id="wechatResultCount" class="geo-note" aria-live="polite"></p><div id="wechatArticleList" class="wechat-article-list">{''.join(cards)}</div><p id="wechatNoResults" class="wechat-no-results" hidden>暂未找到匹配文章，请换一个关键词。</p></div></section></main>
  {footer()}<script src="wechat-articles.js?v=1"></script>
</body></html>
'''
    write(ROOT / "wechat-articles.html", content)


def main():
    build_archive()
    for article in ARTICLES:
        build_article(article)
    update_homepage_feature()
    print(f"已生成公众号文章归档和 {len(ARTICLES)} 篇文章页面。")


if __name__ == "__main__":
    main()
