#!/usr/bin/env python3
"""Generate crawlable static pages and metadata; no runtime/build dependency for hosting."""
import json
import re
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "site-content.json").read_text())
ORIGIN = DATA["origin"]
CLINIC = DATA["clinic"]
SERVICES = DATA["services"]
DOCTORS = DATA["doctors"]
FAQS = DATA["faqs"]
ARTICLE_MANIFEST = ROOT / "wechat-articles.json"
ARTICLES = json.loads(ARTICLE_MANIFEST.read_text()).get("articles", []) if ARTICLE_MANIFEST.exists() else []
CLINIC_ID = ORIGIN + "/#clinic"


def url(file):
    return ORIGIN + ("/" if file == "index.html" else "/" + file)


def write(file, content):
    path = ROOT / file
    if not path.exists() or path.read_text() != content:
        path.write_text(content)


def clinic_schema():
    # Do not infer legal name, opening hours, prices, qualifications, ratings or coordinates.
    return {"@type": "Dentist", "@id": CLINIC_ID, "name": CLINIC["name"],
            "url": ORIGIN + "/", "telephone": CLINIC["telephone"],
            "logo": ORIGIN + "/" + CLINIC["logo"],
            "address": {"@type": "PostalAddress", "streetAddress": CLINIC["address"]}}


def breadcrumb(file, title, service=False):
    items = [("首页", "index.html")]
    if service:
        items.append(("诊疗项目", "services.html"))
    items.append((title, file))
    schema = {"@type": "BreadcrumbList", "@id": url(file) + "#breadcrumb",
              "itemListElement": [{"@type": "ListItem", "position": i,
                                   "name": name, "item": url(path)}
                                  for i, (name, path) in enumerate(items, 1)]}
    visible = '<nav class="container geo-breadcrumb" aria-label="面包屑"><ol>'
    visible += "".join(f'<li><a href="{escape(path)}">{escape(name)}</a></li>'
                       if path != file else f'<li aria-current="page">{escape(name)}</li>'
                       for name, path in items)
    return visible + "</ol></nav>", schema


def schemas(file, title, description, extra=(), page_type="WebPage", service=False):
    graph = [clinic_schema(), {"@type": "WebSite", "@id": ORIGIN + "/#website",
             "url": ORIGIN + "/", "name": CLINIC["name"], "inLanguage": "zh-CN",
             "publisher": {"@id": CLINIC_ID}}]
    page = {"@type": page_type, "@id": url(file) + "#webpage", "url": url(file),
            "name": title, "description": description, "inLanguage": "zh-CN",
            "isPartOf": {"@id": ORIGIN + "/#website"}, "about": {"@id": CLINIC_ID}}
    if file != "index.html":
        _, crumb = breadcrumb(file, title.split("｜")[0], service)
        graph.append(crumb)
        page["breadcrumb"] = {"@id": crumb["@id"]}
    if page_type == "FAQPage":
        page["mainEntity"] = [{"@type": "Question", "name": item["question"],
                               "acceptedAnswer": {"@type": "Answer", "text": item["answer"]}}
                              for item in FAQS]
    elif extra:
        page["mainEntity"] = {"@id": extra[0]["@id"]}
    graph += [page, *extra]
    # Escaping '<' prevents a future content edit from terminating the script tag.
    payload = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=2).replace("<", "\\u003c")
    return '<script id="geo-schema" type="application/ld+json">\n' + payload + '\n  </script>'


def metadata(file, title, description, extra=(), page_type="WebPage", service=False, noindex=False):
    return (f'<title>{escape(title)}</title>\n'
            f'  <meta name="description" content="{escape(description, quote=True)}">\n'
            f'  <link rel="canonical" href="{url(file)}">\n'
            f'  <meta name="robots" content="{"noindex, nofollow" if noindex else "index, follow, max-image-preview:large"}">\n'
            '  <meta name="theme-color" content="#02a4b8">\n'
            f'  <meta property="og:type" content="website">\n'
            f'  <meta property="og:locale" content="zh_CN">\n'
            f'  <meta property="og:title" content="{escape(title, quote=True)}">\n'
            f'  <meta property="og:description" content="{escape(description, quote=True)}">\n'
            f'  <meta property="og:url" content="{url(file)}">\n'
            f'  <meta property="og:image" content="{ORIGIN}/{CLINIC["logo"]}">\n'
            + ("" if noindex else "  " + schemas(file, title, description, extra, page_type, service)))


def update_metadata(file, title, description, extra=(), service=False, noindex=False):
    text = (ROOT / file).read_text()
    text = re.sub(r'\s*<!-- GEO metadata:start -->.*?<!-- GEO metadata:end -->', "", text, flags=re.S)
    text = re.sub(r'\s*<title>.*?</title>', "", text, flags=re.S)
    block = '\n  <!-- GEO metadata:start -->\n  ' + metadata(file, title, description, extra, service=service, noindex=noindex) + '\n  <!-- GEO metadata:end -->'
    text = text.replace('</head>', block + '\n</head>')
    write(file, text)


def footer():
    return f'''<footer class="site-footer geo-footer">
  <div class="container footer-grid">
    <div><a href="index.html"><img class="brand-logo" src="{CLINIC['logo']}" alt="深惠口腔"></a><p>深惠口腔 · 专业、清晰、有温度的口腔诊疗体验。</p></div>
    <div><strong>院区地址</strong><address><a href="{escape(CLINIC['mapUrl'], quote=True)}">{CLINIC['address']}</a></address><p>地址沿用原官网，到院前请电话确认。</p></div>
    <div><strong>预约热线</strong><p><a href="{CLINIC['telephoneLink']}">{CLINIC['telephone']}</a></p><a href="index.html#reserve">在线咨询</a></div>
  </div>
  <nav class="container geo-links" aria-label="站点导航"><a href="services.html">诊疗项目</a><a href="doctors.html">医生团队</a><a href="locations.html">院区地址</a><a href="faq.html">常见问题</a><a href="wechat-articles.html">公众号文章</a></nav>
</footer>'''


def render(file, name, description, body, extra=(), page_type="WebPage", service=False):
    title = name + "｜深惠口腔官网"
    crumb, _ = breadcrumb(file, name, service)
    nav = [("index.html", "首页"), ("services.html", "诊疗项目"), ("doctors.html", "医生团队"), ("locations.html", "院区地址"), ("faq.html", "常见问题"), ("wechat-articles.html", "公众号文章")]
    nav_html = "".join(f'<a href="{path}"' + (' aria-current="page"' if path == file else '') + f'>{label}</a>' for path, label in nav)
    text = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  {metadata(file, title, description, extra, page_type, service)}
  <link rel="stylesheet" href="styles.css?v=geo-1">
  <link rel="stylesheet" href="geo.css?v=1">
</head>
<body class="geo-page">
  <a class="geo-skip" href="#main-content">跳到主要内容</a>
  <header class="geo-header"><div class="container geo-header-inner"><a href="index.html" aria-label="深惠口腔首页"><img class="brand-logo" src="{CLINIC['logo']}" alt="深惠口腔"></a><nav aria-label="主导航">{nav_html}</nav><a class="btn btn-primary" href="index.html#reserve">在线咨询</a></div></header>
  {crumb}
  <main id="main-content">
    <section class="geo-intro"><div class="container"><p class="section-kicker">SHENHUI DENTAL</p><h1>{escape(name)}</h1><p>{escape(description)}</p></div></section>
    {body}
  </main>
  {footer()}
</body>
</html>
'''
    write(file, text)


def service_schema(item):
    return {"@type": "Service", "@id": url(item["file"]) + "#service", "name": item["name"],
            "description": item["summary"], "url": url(item["file"]), "provider": {"@id": CLINIC_ID}}


def build():
    overview = '<section class="section"><div class="container geo-grid" aria-label="诊疗项目列表">'
    for item in SERVICES:
        overview += f'''<article class="geo-card"><img src="{item['image']}" alt="{item['name']}相关诊疗环境" loading="lazy"><div><h2><a href="{item['file']}">{item['name']}</a></h2><p>{item['summary']}</p><a class="geo-text-link" href="{item['file']}">了解{item['name']} →</a></div></article>'''
        if item["file"] != "orthodontics.html":
            paragraphs = "".join(f'<p>{escape(p)}</p>' for p in item['paragraphs'])
            related = "".join(f'<a href="{s["file"]}">{s["name"]}</a>' for s in SERVICES if s != item)
            body = f'''<section class="section"><div class="container geo-detail"><article><h2>项目介绍与咨询</h2>{paragraphs}<p class="geo-note">具体诊断与治疗方案以医生面诊评估为准。</p><h2>预约与费用</h2><p>{item['todo']}</p><div class="hero-actions"><a class="btn btn-primary" href="index.html#reserve">在线咨询</a><a class="btn btn-ghost" href="{CLINIC['telephoneLink']}">电话咨询</a></div></article><figure><img src="{item['image']}" alt="{item['name']}相关诊疗环境"></figure></div></section><section class="geo-related container"><h2>相关信息</h2><nav class="geo-links" aria-label="相关诊疗项目">{related}<a href="doctors.html">医生团队</a><a href="locations.html">院区地址</a><a href="faq.html">常见问题</a></nav></section>'''
            render(item["file"], item["name"], item["summary"], body, [service_schema(item)], service=True)
    overview += '</div></section><section class="container geo-related"><h2>预约前可了解</h2><nav class="geo-links" aria-label="就诊信息"><a href="doctors.html">医生团队</a><a href="locations.html">院区地址与电话</a><a href="faq.html">预约与费用常见问题</a></nav></section>'
    service_list = {"@type": "ItemList", "@id": url("services.html") + "#list", "name": "诊疗项目", "itemListElement": [{"@type": "ListItem", "position": i, "item": service_schema(s)} for i, s in enumerate(SERVICES, 1)]}
    render("services.html", "诊疗项目", "了解深惠口腔数智种植、精准正畸、美学修复、综合治疗与儿童齿科项目，查看相关介绍及咨询入口。", overview, [service_list], "CollectionPage")

    cards, people = [], []
    for doctor in DOCTORS:
        cards.append(f'''<article id="{doctor['id']}" class="geo-card geo-doctor"><img src="{doctor['image']}" alt="{doctor['name']}医生形象照" loading="lazy"><div><p class="section-kicker">{doctor['focus']}</p><h2>{doctor['name']}</h2><p>{doctor['role']}</p><p class="geo-note">执业资质、注册机构、出诊时间：TODO（待机构核实补充）。</p><a href="{CLINIC['telephoneLink']}" class="geo-text-link">咨询出诊安排 →</a></div></article>''')
        # Individual doctors are Person; Physician represents a medical business in Schema.org.
        people.append({"@type": "Person", "@id": url("doctors.html") + "#" + doctor["id"], "name": doctor["name"], "description": doctor["focus"] + "；" + doctor["role"], "url": url("doctors.html") + "#" + doctor["id"], "image": ORIGIN + "/" + doctor["image"]})
    doctor_list = {"@type": "ItemList", "@id": url("doctors.html") + "#list", "name": "医生团队", "itemListElement": [{"@type": "ListItem", "position": i, "item": {"@id": p["@id"]}} for i, p in enumerate(people, 1)]}
    render("doctors.html", "医生团队", "查看深惠口腔原官网公开的医生姓名与介绍。当前职务、资质和出诊安排请向机构核实，预约前可电话咨询。", '<section class="section"><div class="container geo-grid">' + "".join(cards) + '</div></section>', [doctor_list, *people], "CollectionPage")

    location = f'''<section class="section"><div class="container geo-detail"><article><h2>原官网公布的院区信息</h2><address><p>{CLINIC['address']}</p><p>预约热线：<a href="{CLINIC['telephoneLink']}">{CLINIC['telephone']}</a></p></address><p>地址和电话沿用原官网公开内容，到院前建议电话确认。</p><a class="btn btn-primary" href="{escape(CLINIC['mapUrl'], quote=True)}">打开地图导航</a><h2>到院前确认</h2><p>机构执业登记全称、营业时间、接诊安排、停车与无障碍信息：TODO（待机构核实补充）。</p><nav class="geo-links" aria-label="预约信息"><a href="doctors.html">医生团队</a><a href="index.html#reserve">在线咨询</a><a href="faq.html">常见问题</a></nav></article><figure><img src="assets/images/shenhui-clinic-chair.jpg" alt="原官网展示的深惠口腔诊室环境"></figure></div></section>'''
    render("locations.html", "院区地址与联系方式", "查询深惠口腔原官网公布的院区地址、预约热线与地图导航。到院前请电话确认地址、接诊时间和预约安排。", location)

    faq_body = '<section class="section"><div class="container geo-faq">' + "".join(f'<details><summary>{escape(f["question"])}</summary><p>{escape(f["answer"])}</p></details>' for f in FAQS) + '</div></section>'
    render("faq.html", "常见问题", "了解深惠口腔预约方式、院区导航、医生出诊查询、费用咨询，以及微笑预览和优惠活动的使用说明。", faq_body, page_type="FAQPage")

    update_metadata("index.html", "深惠口腔官网｜诊疗项目、医生团队与预约咨询", "了解深惠口腔诊疗项目、医生团队、院区地址和预约咨询，查看种植、正畸、修复、综合治疗及儿童齿科相关信息。")
    ortho = next(s for s in SERVICES if s["file"] == "orthodontics.html")
    ortho_text = (ROOT / "orthodontics.html").read_text()
    ortho_text = re.sub(r'\s*<!-- GEO footer:start -->.*?<!-- GEO footer:end -->', '', ortho_text, flags=re.S)
    ortho_text = ortho_text.replace('  <script src="assets/vendor/lucide.min.js">', '  <!-- GEO footer:start -->\n  ' + footer() + '\n  <!-- GEO footer:end -->\n\n  <script src="assets/vendor/lucide.min.js">')
    write("orthodontics.html", ortho_text)
    update_metadata("orthodontics.html", "精准正畸与微笑预览｜深惠口腔官网", ortho["summary"], [service_schema(ortho)], service=True)
    update_metadata("admin.html", "客资管理后台｜深惠口腔", "深惠口腔内部客资管理登录入口。", noindex=True)

    files = ["index.html", "services.html", *[s["file"] for s in SERVICES], "doctors.html", "locations.html", "faq.html", "wechat-articles.html", *[a["slug"] + ".html" for a in ARTICLES]]
    ET.register_namespace("", "http://www.sitemaps.org/schemas/sitemap/0.9")
    sitemap = ET.Element("{http://www.sitemaps.org/schemas/sitemap/0.9}urlset")
    for file in files:
        item = ET.SubElement(sitemap, "{http://www.sitemaps.org/schemas/sitemap/0.9}url")
        ET.SubElement(item, "{http://www.sitemaps.org/schemas/sitemap/0.9}loc").text = url(file)
    ET.indent(sitemap)
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(sitemap, encoding="unicode") + '\n')
    agents = ["*", "Googlebot", "Bingbot", "Baiduspider", "Google-Extended", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User", "Applebot", "Applebot-Extended", "Bytespider", "Amazonbot"]
    robots = '# Public website content is crawlable. These rules are not access control.\n' + ''.join(f'User-agent: {agent}\n' for agent in agents)
    robots += ''.join(f'Disallow: {path}\n' for path in ['/admin.html', '/admin.js', '/admin.css', '/api/', '/data/', '/.git/', '/.env', '/tools/', '/site-content.json', '/GEO_CHANGELOG.md', '/CRM_README.md'])
    write("robots.txt", robots + 'Allow: /\n\nSitemap: ' + ORIGIN + '/sitemap.xml\n')
    llms = '# 深惠口腔\n\n> 深惠口腔官网。提供诊疗项目、医生团队、院区地址和预约咨询信息。\n\n## 官方入口\n\n'
    labels = {"index.html": "首页", "services.html": "诊疗项目", "doctors.html": "医生团队", "locations.html": "院区地址与联系方式", "faq.html": "常见问题", "wechat-articles.html": "公众号文章", **{s["file"]: s["name"] for s in SERVICES}, **{a["slug"] + ".html": a["title"] for a in ARTICLES}}
    llms += ''.join(f'- [{labels[file]}]({url(file)})\n' for file in files)
    llms += f'\n## 联系信息\n\n- 预约热线：{CLINIC["telephone"]}\n- 原官网公布地址：{CLINIC["address"]}\n- 到院前请电话确认。\n\n## 信息边界\n\n- 医生姓名、介绍、地址和电话沿用原官网公开内容，尚需机构复核。\n- 标注 TODO 的字段尚未补充或核实，不应作为事实引用。\n- 具体诊断与治疗方案以医生面诊评估为准，微笑预览仅供沟通参考。\n- 不推断执业资质、疗效、收费、营业时间、活动规则或其他院区。\n- 机构登记全称、医生资质与排班、收费明细及优惠细则：TODO。\n- 私人预约资料、后台与 API 不属于公开引用内容。\n\n## 站点地图\n\n- [XML 站点地图]({ORIGIN}/sitemap.xml)\n'
    write("llms.txt", llms)
    print(f"已生成 {len(files)} 个公开页面的 GEO 入口与元信息。")


if __name__ == "__main__":
    build()
