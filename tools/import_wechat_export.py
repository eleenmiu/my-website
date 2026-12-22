#!/usr/bin/env python3
"""Import a batch of saved WeChat article HTML files or an HTML ZIP export."""
import argparse
import hashlib
import html
import json
import re
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "wechat-articles.json"
CONTENT_ROOT = ROOT / "content" / "wechat-articles"
LOCAL_ZONE = timezone(timedelta(hours=8))

CATEGORIES = [
    ("医生研修", ("研修", "进修", "课程", "论坛", "学术", "培训", "证书")),
    ("口腔科普", ("科普", "牙齿", "口腔健康", "刷牙", "龋齿", "牙周", "正畸", "儿童")),
    ("公益活动", ("公益", "社区", "义诊", "关爱", "志愿")),
    ("机构资讯", ("通知", "公告", "营业", "门诊", "开诊", "放假")),
    ("品牌活动", ("活动", "优惠", "周年", "庆典", "福利")),
]
KEYWORDS = [
    "种植牙", "种植", "正畸", "隐形矫正", "儿童早矫", "早矫", "儿童口腔", "牙周治疗",
    "牙周", "美学修复", "显微粘接", "根管治疗", "洗牙", "龋齿", "口腔科普", "医生研修",
    "学术论坛", "公益活动", "张敏玲", "时代天使", "东京医科齿科大学", "TMDU", "惠阳",
]
IMAGE_PATTERN = re.compile(r"<img\b[^>]*>", re.I)
ATTR_PATTERN = re.compile(r"(?P<prefix>\s)(?P<name>[\w:-]+)(?P<equals>\s*=\s*)(?P<quote>[\"'])(?P<value>.*?)(?P=quote)", re.S)


def attrs(raw_tag):
    result = {}
    for match in ATTR_PATTERN.finditer(raw_tag):
        result[match.group("name").lower()] = html.unescape(match.group("value"))
    return result


class ArticleParser(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.title = ""
        self.description = ""
        self.source_url = ""
        self.account = ""
        self.publish_epoch = ""
        self.meta_title = ""
        self.meta_description = ""
        self._in_title = False
        self._text_target = ""
        self._text_buffer = []
        self._inside_content = False
        self._content_depth = 0
        self._capture_depth = 0
        self._capture = []
        self.fragments = []
        self.feed(source)

    def handle_starttag(self, tag, raw_attrs):
        a = dict(raw_attrs)
        if tag.lower() == "meta":
            key = (a.get("property") or a.get("name") or "").lower()
            if key == "og:title": self.meta_title = a.get("content", "")
            if key == "og:url": self.source_url = a.get("content", "")
            if key == "description": self.meta_description = a.get("content", "")
        if tag.lower() == "title": self._in_title = True
        if a.get("id") == "js_name": self._text_target = "account"
        if a.get("id") == "publish_time": self._text_target = "publish"
        if not self._inside_content and a.get("id") == "js_content":
            self._inside_content = True
            self._content_depth = 0
            return
        if self._inside_content:
            if self._content_depth == 0 and tag.lower() == "section" and any(k.lower() == "data-inspector-id" for k, _ in raw_attrs):
                self._capture = [self.get_starttag_text() or f"<{tag}>"]
                self._capture_depth = 1
            elif self._capture_depth:
                self._capture.append(self.get_starttag_text() or f"<{tag}>")
                if tag.lower() not in {"img", "br", "hr", "input", "meta", "link", "source", "wbr"}:
                    self._capture_depth += 1
            if tag.lower() not in {"img", "br", "hr", "input", "meta", "link", "source", "wbr"}:
                self._content_depth += 1

    def handle_startendtag(self, tag, attrs_list):
        if self._capture_depth:
            self._capture.append(self.get_starttag_text() or f"<{tag}/>")

    def handle_endtag(self, tag):
        if tag.lower() == "title": self._in_title = False
        if tag.lower() in {"a", "span", "em"} and self._text_target:
            value = " ".join("".join(self._text_buffer).split())
            if self._text_target == "account": self.account = value
            if self._text_target == "publish": self.publish_epoch = value
            self._text_target = ""
            self._text_buffer = []
        if self._inside_content:
            if self._capture_depth:
                self._capture.append(f"</{tag}>")
                self._capture_depth -= 1
                if self._capture_depth == 0:
                    self.fragments.append("".join(self._capture))
                    self._capture = []
            if tag.lower() not in {"img", "br", "hr", "input", "meta", "link", "source", "wbr"}:
                self._content_depth = max(0, self._content_depth - 1)
            if self._content_depth == 0 and tag.lower() == "div":
                self._inside_content = False

    def handle_data(self, data):
        if self._in_title: self.title += data
        if self._text_target: self._text_buffer.append(data)
        if self._capture_depth: self._capture.append(data)

    def handle_entityref(self, name):
        token = f"&{name};"
        if self._in_title: self.title += token
        if self._text_target: self._text_buffer.append(token)
        if self._capture_depth: self._capture.append(token)

    def handle_charref(self, name):
        token = f"&#{name};"
        if self._in_title: self.title += token
        if self._text_target: self._text_buffer.append(token)
        if self._capture_depth: self._capture.append(token)

    def finish(self):
        self.title = html.unescape(self.meta_title or self.title).strip()
        self.description = html.unescape(self.meta_description).strip()
        self.account = html.unescape(self.account).strip()
        return self


def image_sources(fragment):
    sources = []
    for tag in IMAGE_PATTERN.findall(fragment):
        a = attrs(tag)
        src = a.get("data-src") or a.get("src")
        if src and src.startswith(("https://", "http://")):
            sources.append((src, a.get("alt", "")))
    return sources


def safe_name(value, limit=40):
    value = re.sub(r"[^a-zA-Z0-9_-]+", "-", value).strip("-").lower()
    return value[:limit] or "image"


def date_and_slug(parser, source_url):
    if parser.publish_epoch and re.fullmatch(r"\d{10}", parser.publish_epoch):
        epoch = parser.publish_epoch
    else:
        raw_source = getattr(parser, "_raw_source", "")
        found = re.search(r"(?:var\s+ct\s*=\s*[\"']|createTimestamp\s*=\s*[\"'])(\d{10})", raw_source)
        epoch = found.group(1) if found else ""
    if epoch:
        date = datetime.fromtimestamp(int(epoch), timezone.utc).astimezone(LOCAL_ZONE).date().isoformat()
    else:
        date = ""
    key = hashlib.sha1((source_url or parser.title).encode()).hexdigest()[:10]
    return date, f"{date or 'undated'}-wechat-{key}"


def classify(title, summary, fragment):
    text = " ".join([title, summary, re.sub(r"<[^>]+>", " ", fragment)])
    category = next((name for name, words in CATEGORIES if any(word in text for word in words)), "机构资讯")
    keywords = [word for word in KEYWORDS if word in text]
    return category, keywords[:12]


def download_image(source, destination):
    request = urllib.request.Request(source, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read()
    if data.startswith(b"\xff\xd8\xff"):
        suffix = ".jpg"
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        suffix = ".png"
    elif data.startswith(b"GIF8"):
        suffix = ".gif"
    elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        suffix = ".webp"
    else:
        raise ValueError(f"Unexpected image format from {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination = destination.with_suffix(suffix)
    destination.write_bytes(data)
    return destination


def localize_images(fragment, slug):
    found = image_sources(fragment)
    image_map = {}
    jobs = []
    image_root = ROOT / "assets" / "images" / "wechat" / (slug[:4] if re.match(r"\d{4}-", slug) else "undated")
    for number, (source, alt) in enumerate(found, 1):
        filename = f"{slug}-{number:02d}-{safe_name(alt or f'image-{number:02d}')}"
        target = image_root / filename
        jobs.append((source, target))
    if jobs:
        with ThreadPoolExecutor(max_workers=5) as executor:
            downloaded = list(executor.map(lambda item: download_image(*item), jobs))
        image_map.update({source: saved.relative_to(ROOT).as_posix() for (source, _), saved in zip(jobs, downloaded)})

    def rewrite(match):
        tag = match.group(0)
        attributes = attrs(tag)
        source = attributes.get("data-src") or attributes.get("src")
        if source not in image_map:
            return tag
        local = image_map[source]
        tag = re.sub(r"\s+data-src\s*=\s*([\"']).*?\1", "", tag, flags=re.I | re.S)
        if re.search(r"\ssrc\s*=", tag, re.I):
            tag = re.sub(r"(\ssrc\s*=\s*)([\"']).*?\2", lambda m: m.group(1) + m.group(2) + local + m.group(2), tag, count=1, flags=re.I | re.S)
        else:
            tag = tag[:-1] + f' src="{local}">'
        return tag

    return IMAGE_PATTERN.sub(rewrite, fragment), image_map


def parse_article(name, raw, existing_urls):
    parser = ArticleParser(raw).finish()
    parser._raw_source = raw
    source_match = re.search(r"<meta\s+property=[\"']og:url[\"']\s+content=[\"']([^\"']+)", raw, re.I)
    source_url = html.unescape(parser.source_url or (source_match.group(1) if source_match else "")).strip()
    if not parser.title:
        return None
    if source_url and source_url in existing_urls:
        return None
    fragment = "".join(parser.fragments)
    if not fragment:
        body_match = re.search(r"<div[^>]+id=[\"']js_content[\"'][^>]*>(.*?)</div>", raw, re.I | re.S)
        fragment = body_match.group(1) if body_match else ""
    if not fragment:
        raise ValueError(f"Cannot find article body in {name}")

    date, slug = date_and_slug(parser, source_url)
    fragment, image_map = localize_images(fragment, slug)
    plain = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())
    summary = parser.description or plain[:180]
    category, keywords = classify(parser.title, summary, fragment)
    cover = next(iter(image_map.values()), "assets/images/shenhui-logo.png")
    CONTENT_ROOT.mkdir(parents=True, exist_ok=True)
    content_file = CONTENT_ROOT / f"{slug}.html"
    content_file.write_text(fragment)
    return {
        "slug": slug,
        "title": parser.title,
        "date": date,
        "dateDisplay": date.replace("-", "年", 1).replace("-", "月", 1) + "日" if date else "发布时间待确认",
        "category": category,
        "keywords": keywords,
        "summary": summary,
        "cover": cover,
        "sourceUrl": source_url,
        "sourceAccount": parser.account or "惠州深惠口腔",
        "contentFile": str(content_file.relative_to(ROOT)),
    }


def inputs(path):
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            for item in sorted((entry for entry in archive.infolist() if entry.filename.lower().endswith(".html") and not entry.is_dir()), key=lambda entry: entry.filename):
                yield item.filename, archive.read(item).decode("utf-8", errors="replace")
    elif path.is_dir():
        for file in sorted(p for p in path.rglob("*.html") if p.is_file()):
            yield str(file), file.read_text(errors="replace")
    else:
        raise SystemExit("输入应是包含文章 HTML 的 ZIP 文件或目录。")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path, help="公众号文章 HTML ZIP 或 HTML 文件目录")
    args = cli.parse_args()
    manifest = json.loads(MANIFEST.read_text())
    existing_urls = {a.get("sourceUrl") for a in manifest.get("articles", []) if a.get("sourceUrl")}
    imported = []
    skipped = 0
    for name, raw in inputs(args.source):
        article = parse_article(name, raw, existing_urls)
        if article is None:
            skipped += 1
            continue
        imported.append(article)
        if article.get("sourceUrl"):
            existing_urls.add(article["sourceUrl"])
    manifest.setdefault("articles", []).extend(imported)
    manifest["articles"].sort(key=lambda a: a.get("date", ""), reverse=True)
    if imported:
        manifest["homepageFeature"] = manifest["articles"][0]["slug"]
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(f"导入 {len(imported)} 篇，跳过 {skipped} 篇重复或无标题文章，归档共 {len(manifest['articles'])} 篇。")
    print("下一步运行 npm run build:geo，然后 npm run test:geo 检查页面与站点地图。")


if __name__ == "__main__":
    main()
