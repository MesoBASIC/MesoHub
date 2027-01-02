"""Generate a static project site from a validated local registry. No network calls."""
import argparse
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from string import Template
import tempfile
from urllib.parse import urlsplit

from catalog import ACTIVE, Catalog, load, paragraphs
from reference import command, code
from validate import ROOT, check

WEB = ROOT / "website"
URL = "https://mesobasic.github.io/MesoHub/"
ASSETS = ("site.css", "site.js", "logo.svg", "machine.svg", "social.png", "ship.svg",
          "pad.svg", "disk.svg", "math.svg", "package-a.svg", "package-b.svg", "box.svg")
PAGES = {
    "docs/": ("Getting started", "Create a project, install libraries and reproduce a build with MesoPack."),
    "publish/": ("Publish a package", "From a library and manifest to a reviewed MesoHub submission."),
    "security/": ("Security and verification", "Understand registry review, integrity, revocation and private reporting."),
    "about/": ("About Meso BASIC", "Meet the compiler, conversion tools and community projects behind Meso BASIC."),
    "404.html": ("Page not found", "Return to the MesoHub package catalog."),
}


class Links(HTMLParser):
    """Fail the build on duplicate anchors, broken links or unexpected active content."""
    def __init__(self):
        super().__init__()
        self.ids, self.links = set(), []

    def handle_starttag(self, tag, attrs):
        check(tag not in ("iframe", "embed", "object", "svg", "base", "style"), "forbidden tag")
        for key, value in attrs:
            check(not key.startswith("on") and key not in ("style", "srcset", "srcdoc"), "active attribute")
            if key == "id":
                check(value not in self.ids, "duplicate HTML id")
                self.ids.add(value)
            if key in ("src", "href", "action"):
                self.links.append((tag, value))


def audit(files, base, url):
    pages = {}
    for name, raw in files.items():
        if name.endswith(".html"):
            doc = Links()
            doc.feed(raw.decode())
            doc.close()
            pages[base + name.removesuffix("index.html")] = doc
    for path, doc in pages.items():
        for tag, target in doc.links:
            if target.startswith(url):
                target = base + target[len(url):]
            if tag == "a" and target.startswith("https://github.com/"):
                continue
            if target.startswith("#"):
                target = path + target
            page, _, anchor = target.partition("#")
            check(page.startswith(base) and (page in pages or page[len(base):] in files),
                  f"broken link from {path} to {target}")
            check(not anchor or page in pages and anchor in pages[page].ids, "missing anchor " + target)
            if tag == "script":
                check(page == base + "assets/site.js", "unexpected script")
    return pages


def content(name, base, *, example=True, **values):
    text = (WEB / (name + ".html")).read_text(encoding="utf8")
    text = re.sub(r"<tutorial>(.*?)</tutorial>", lambda m: m[1] if example else
                  '<p>The pinned tutorial release is unavailable. Check the catalog for current status.</p>',
                  text, flags=re.S)
    def snippet(m):
        body = m[2].strip()
        if m[1] == "cmd":
            return command(body)
        if m[1] == "toml":
            return code(body, "mesopackage.toml", basic=False)
        return code(body)
    text = re.sub(r"<(cmd|basic|toml)>(.*?)</\1>", snippet, text, flags=re.S)
    return Template(text).substitute(base=base, **values)


def render(data, url=URL):
    check(re.fullmatch(r"https://[a-zA-Z0-9.-]+/(?:[a-zA-Z0-9_-]+/)*", url), "invalid site URL")
    catalog = Catalog(data, url)
    base = catalog.base
    files, names = {}, set()
    size = 0

    def put(name, body):
        nonlocal size
        key = name.casefold()
        check(key not in names and not name.startswith("/") and
              all(re.fullmatch("[A-Za-z0-9_][A-Za-z0-9._+-]*", p) for p in name.split("/")),
              "invalid or conflicting output path")
        names.add(key)
        files[name] = body if isinstance(body, bytes) else body.encode()
        size += len(files[name])
        check(len(files[name]) <= 16*1024*1024 and size <= 256*1024*1024, "site budget exceeded")

    template = Template((WEB / "page.html").read_text(encoding="utf8"))
    def page(route, title, description, body, style=""):
        nav = ""
        for link, label in (("packages/","Packages"), ("docs/","Documentation"), ("publish/","Publish"),
                            ("about/","About"), ("security/","Security")):
            current = ' aria-current="page"' if route == link else ""
            nav += f'<a href="{base}{link}"{current}>{label}</a>'
        document = template.substitute(base=base, url=url, path=url+route, title=escape(title),
                                       description=escape(description[:240]), nav=nav, body=body, style=style)
        put(route if route.endswith(".html") else route+"index.html", document)

    for name in ASSETS:
        put("assets/"+name, (WEB/"assets"/name).read_bytes())
    active = [r for r in catalog.current.values() if r["status"] in ACTIVE]
    symbols = sum(len(a["symbols"]) for r in active for a in r["api"].values())
    stats = [(len(active),"Packages"), (len(data["packages"]),"Versions"),
             (symbols,"Public symbols"), (len({r["category"] for r in active}),"Categories")]
    stats = "".join(f'<li><strong>{count}</strong> {label}</li>' for count,label in stats)
    search = content("search", base)
    def tutorial(*packages):
        return all(any(r["version"] == "1.0.0" and r["status"] == "published"
                       and r["classification"] == "official" for r in catalog.groups.get(name, []))
                   for name in packages)
    sprite = tutorial("sprite-manager")
    page("", "Commodore package registry", "Explore libraries, hardware tools and assets for Meso BASIC on the Commodore 64.",
         content("home", base, stats=stats, cards=catalog.cards(True), search=search, example=sprite), "home")
    page("packages/", "Packages", "Find Meso BASIC packages by name, hardware, publisher or API symbol.",
         content("packages", base, cards=catalog.cards(), search=search), "catalog")
    for name, rows in sorted(catalog.groups.items()):
        for exact, row in [(False,catalog.current[name]), *((True,r) for r in rows)]:
            title = name + (" " + row["version"] if exact else "")
            page(catalog.path(row,exact)[len(base):], title, paragraphs(row)[0],
                 catalog.detail(row,exact), "detail")
    for pub_id in sorted(catalog.publishers):
        login, body = catalog.profile(pub_id)
        page(f"publishers/{pub_id}/", login+" packages", "Registry releases published by "+login, body, "guide")
    for route, (title, description) in PAGES.items():
        page(route, title, description, content(route.split("/")[0].split(".")[0], base,
             example=sprite and tutorial("package-a", "package-b", "shared-math")), "guide")
    for name, rows in (("search",catalog.index), ("api-links",catalog.links)):
        document = dict(schema=1, registry=data["id"], revision=data["revision"], packages=rows)
        put(name+".json", json.dumps(document, sort_keys=True, separators=(",", ":"), allow_nan=False))
    pages = audit(files,base,url)
    entries = "".join(f'<url><loc>{url}{path[len(base):]}</loc></url>' for path in sorted(pages)
                      if not path.endswith("404.html"))
    put("sitemap.xml", '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+entries+'</urlset>')
    put("robots.txt", f"User-agent: *\nAllow: {base}\nSitemap: {url}sitemap.xml\n")
    return files


def build(index, url=URL, output=ROOT/"_preview"):
    files = render(load(index), url)
    # Replace only our own marked preview. Never delete an arbitrary CLI path.
    target = output / urlsplit(url).path.strip("/")
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        check(not output.is_symlink() and (output/".mesohub-preview").is_file(), "unmanaged directory")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"next"
        root = stage/target.relative_to(output)
        for name, raw in files.items():
            dest = root/name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
        (stage/".mesohub-preview").touch()
        if output.exists():
            output.rename(Path(tmp)/"old")
        stage.rename(output)
    print(f"Built {len(files)} files, {sum(map(len, files.values())):,} bytes in {target}")
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, default=ROOT/"registry/index.json")
    parser.add_argument("--url", default=URL)
    args = parser.parse_args()
    build(args.index, args.url)
