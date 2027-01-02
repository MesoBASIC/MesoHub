"""The registry adapter and views. Versioned rows are never merged."""
from collections import defaultdict
from html import escape as esc
import re
from urllib.parse import urlsplit

from validate import BOUND, ROOT, accepts, check, decode, safe, semver, validate
from reference import command, code, reference

ACTIVE = ("published", "deprecated")
UNAVAILABLE = {"revoked", "withdrawn"}


def bounded(obj, depth=0):
    check(depth <= 32, "excessive nesting")
    if isinstance(obj, str):
        check(len(obj.encode()) <= 16384, "oversized text")
    if isinstance(obj, (list, dict)):
        for part in obj:
            bounded(part, depth + 1)
            if isinstance(obj, dict):
                bounded(obj[part], depth + 1)


def load(path=ROOT / "registry/index.json"):
    with path.open("rb") as stream:
        raw = stream.read(BOUND + 1)
    check(len(raw) <= BOUND, "oversized index")
    data = decode(raw)
    bounded(data)
    validate(data)
    for row in data["packages"]:
        check(re.fullmatch(r"[0-9a-zA-Z.+-]{1,60}", row["version"]), "invalid version path")
        for group, paths in row["files"].items():
            for name in paths:
                safe(name)
                check(name.startswith(group + "/"), "unexpected file group")
        for name in row["documentation"]:
            safe(name)
        for name, rule in row["dependencies"].items():
            safe(name)
            accepts(rule, "0.0.0")
        for ns in row["exports"]:
            check(re.fullmatch("[A-Za-z_][A-Za-z_0-9]*", ns), "invalid namespace")
            for item in row["api"][ns]["symbols"]:
                check(re.fullmatch("[A-Za-z_][A-Za-z_0-9]*", item["name"]), "invalid member")
                if "location" in item:
                    safe(item["location"]["file"])
        check(row["tag"] not in (".", "..") and urlsplit(row["download"]).hostname == "github.com",
              "invalid archive link")
    return data


def preferred(rows):
    # Favor active stable versions. Keep exact documentation for every tombstone.
    return min(rows, key=lambda r: (r["status"] not in ACTIVE, not semver(r["version"])[3],
                                     r["status"] != "published"))


# Usage examples for the six immutable launch releases, which only shipped a
# summary. New releases supply their own paragraphs in package.description.
LAUNCH_EXAMPLES = {
    "game-utilities": (
        "Keep track of up to four pilots in a game. Each player record holds a callsign, position, "
        "health, score and active flag. Call Reward when a pilot collects a pickup, or use "
        "FlightPaths.Fold to move a formation back and forth."),
    "level-assets": (
        "Give a ship a visible shape while you prototype a space game. Pass LevelAssets.Starship "
        "to SpriteManager.ShowSprite with a sprite number and color. The right-facing ship is "
        "already aligned for the VIC-II in bank zero."),
    "package-a": (
        "Move a ship in from the left of the screen. Pass a rising tick count to PackageA.PortX "
        "to get its horizontal coordinate. Pair it with package-b to see how both flight paths "
        "can use one copy of shared-math."),
    "package-b": (
        "Move a ship in from the right of the screen. Give PackageB.StarboardX the same tick "
        "count as PackageA.PortX to make the ships approach each other. Install both packages "
        "to see how MesoPack resolves their shared dependency."),
    "shared-math": (
        "Use SharedMath.Twice to double a coordinate or calculate a double-points bonus. "
        "Inputs from 0 to 32,767 keep the result within an unsigned 16-bit word."),
    "sprite-manager": (
        "Animate a character, ship or projectile using one of the eight C64 hardware sprites. "
        "Call ShowSprite to select a monochrome image and color, then call MoveSprite each "
        "frame to update its screen coordinates."),
}


def paragraphs(row):
    text = row["package"]["description"].replace("\r\n", "\n").strip()
    parts = [p.strip() for p in re.split(r"\n[ \t]*\n", text) if p.strip()]
    if len(parts) == 1 and row["classification"] == "official" and row["version"] == "1.0.0":
        example = LAUNCH_EXAMPLES.get(row["name"])
        if example:
            parts.append(example)
    return parts


def requires_reu(c):
    return bool(c.get("reu_kb")) or "REU" in c.get("requires", [])


def machine(row, *, compact=False):
    c = row["compatibility"]
    kb = c.get("reu_kb", 0)
    parts = [*c["platform"], *(item for item in c.get("requires", []) if item != "REU")]
    if requires_reu(c):
        parts.append(f"{kb} KiB REU" if kb and not compact else "REU")
    return " · ".join(parts)


def note(row):
    status = row["status"]
    if status == "published":
        return ""
    message = {"deprecated":"Consider migrating before new use.",
               "revoked":"Stop using this version. Review affected locks and rebuild.",
               "withdrawn":"Unavailable for new installs. Review any existing locks."}
    return (f'<p class="notice"><b>{status.title()} · {esc(row["version"])}</b> '
            f'{esc(row["reason"])} {message[status]}</p>')


def artwork(row, base):
    name = row["name"]
    family = {"sprites":"ship", "games":"pad", "graphics":"disk", "math":"math"}.get(row["category"], "box")
    if name in ("package-a", "package-b"):
        family = name
    return f'<img alt="" class="tile" width="50" height="50" src="{base}assets/{family}.svg">'


def education(row):
    return row["classification"] == "official" and row["name"] in ("package-a", "package-b")


def badge(row):
    kind = row["classification"]
    prefix = '<span aria-hidden="true">✓ </span>' if kind == "official" else ""
    return f'<span class="badge">{prefix}{kind.capitalize()}</span>'


def search_record(row, versions, path, primary):
    api = row["api"]
    words = [row["category"], row["type"], row["publisher"]["login"], row["classification"],
             *paragraphs(row), row["package"]["license"], machine(row), *row["dependencies"]]
    symbols = list(row["exports"])
    for ns in api.values():
        for item in ns["symbols"]:
            symbols.extend([item["id"], item["name"]])
            words.extend([item["kind"], item["description"], *item["tags"].get("hardware", [])])
            words.extend(f["name"] for f in item.get("fields", []))
    c = row["compatibility"]
    return dict(name=row["name"], version=row["version"], url=path, primary=primary,
                symbols=" ".join(symbols).lower(), text=" ".join(words).lower(),
                classification=row["classification"], category=row["category"], type=row["type"],
                status=row["status"], platform=c["platform"], meso=c["meso"],
                reu="Required" if requires_reu(c) else "Not required", published=row["published"],
                updated=max(v["published"] for v in versions))


class Catalog:
    def __init__(self, data, url):
        self.data = data
        self.base = urlsplit(url).path
        self.url = url
        self.groups = defaultdict(list)
        self.publishers = defaultdict(list)
        for row in data["packages"]:
            self.groups[row["name"]].append(row)
            self.publishers[row["publisher"]["id"]].append(row)
        for rows in self.groups.values():
            rows.sort(key=lambda r: (semver(r["version"]), r["version"]), reverse=True)
        self.current = {n:preferred(rows) for n, rows in sorted(self.groups.items())}
        self.index, self.links = [], []

    def path(self, row, exact=True):
        return self.base + "packages/" + row["name"] + "/" + (row["version"] + "/" if exact else "")

    def publisher(self, row):
        pub = row["publisher"]
        return f'<a href="{self.base}publishers/{pub["id"]}/">{esc(pub["login"])}</a>'

    def card(self, row, *, catalog=False):
        name = row["name"]
        primary = row is self.current[name]
        path = self.path(row, not primary)
        if catalog:
            self.index.append(search_record(row, self.groups[name], path, primary))
        count = len(row["dependencies"])
        deps = f'{count} {"dependency" if count == 1 else "dependencies"}'
        info = "Dependency tutorial · " if education(row) else ""
        status = "" if row["status"] == "published" else '<strong class="warning">' + row["status"].title() + '</strong>'
        return f"""<article class="card"{'' if primary else ' hidden'}>
        <div class="row">{artwork(row,self.base)}<div><h3><a href="{path}">{esc(name)}</a></h3>
        <small>v{esc(row["version"])} · {self.publisher(row)}</small></div>{badge(row)}</div>
        <p>{info}{esc(paragraphs(row)[0])} {status}</p>
        <small>{esc(machine(row, compact=True))}</small>
        <div class="meta"><span>{esc(row["type"].title())} / {esc(row["category"])}</span>
        <span>{esc(row["package"]["license"])}</span><span>{deps}</span></div></article>"""

    def cards(self, home=False):
        rows = [r for n in self.current for r in self.groups[n]]
        if home:
            priority = ["sprite-manager", "game-utilities", "level-assets", "shared-math"]
            rows = sorted((r for r in self.current.values() if r["status"] in ACTIVE),
                          key=lambda r: priority.index(r["name"]) if r["name"] in priority else len(priority))[:6]
        return ('<div class="cards">' + "".join(self.card(r, catalog=not home) for r in rows) + '</div>'
                if rows else "<p>No packages available.</p>")

    def versions(self, name):
        rows = self.groups[name]
        return '<ul class="versions">' + "".join(
            f'<li><a href="{self.path(r)}">{esc(r["version"])}</a> · {r["published"]} · '
            f'{r["status"]}{(" — " + esc(r["reason"])) if r["reason"] else ""}</li>' for r in rows) + "</ul>"

    def profile(self, pub_id):
        rows = self.publishers[pub_id]
        login = esc(max(rows, key=lambda r:r["published"])["publisher"]["login"])
        section = (f'<p class="eyebrow">Registry publisher · GitHub ID {pub_id}</p><h1>{login}</h1>'
                   f'<p><a href="https://github.com/{login}">GitHub profile ↗</a> · '
                   f'<a href="{self.base}security/">How identity is checked</a></p>')
        for name in sorted({r["name"] for r in rows}):
            row = self.current[name]
            section += f'<h2><a href="{self.path(row,False)}">{esc(name)}</a></h2>'
            section += f'<p>{esc(paragraphs(row)[0])}</p>' + self.versions(name)
            if "maintainer" in row["package"]:
                section += '<p>Listed maintainer (self-reported) ' + esc(row["package"]["maintainer"]) + '</p>'
        return login, section

    def tree(self, row):
        seen = {row["name"]}
        budget = 128

        def walk(parent, depth):
            nonlocal budget
            items = []
            for name, rule in sorted(parent["dependencies"].items()):
                if not budget or depth > 12:
                    items.append("<li>Further edges omitted. Check mesopack tree.</li>")
                    break
                budget -= 1
                match = [r for r in self.groups.get(name, []) if r["status"] in ACTIVE and accepts(rule, r["version"])]
                title = esc(name)
                if name in self.current:
                    dest = self.path(match[0]) if len(match) == 1 else self.path(self.current[name], False)
                    title = f'<a href="{dest}">{title}</a>'
                item = title + ' <code>' + esc(rule) + "</code>"
                if len(match) != 1:
                    item += " · multiple candidates, check your lock" if match else " · no active match"
                else:
                    child = match[0]
                    item += f'<small>Candidate {esc(child["version"])} · {esc(machine(child))}</small>'
                    if name in seen:
                        item += " (shared or repeated)"
                    else:
                        seen.add(name)
                        item += walk(child, depth + 1)
                items.append("<li>" + item + "</li>")
            return '<ul class="tree">' + "".join(items) + "</ul>" if items else ""

        if not row["dependencies"]:
            return "<p>No package dependencies.</p>"
        return (f'<b>{esc(row["name"])}</b>' + walk(row, 0) +
                '<p>Edges show declared constraints and hardware for unique candidates in this snapshot. '
                'Your target and other dependencies affect resolution. Check <code>mesopack tree</code> after installation.</p>')

    def map_version(self, row):
        url = self.url + self.path(row)[len(self.base):]
        namespaces = {}
        for ns, api in row["api"].items():
            namespaces[ns] = dict(url=url+"#ns-"+ns,
                                  symbols={s["id"]:url+"#"+s["id"] for s in api["symbols"]})
        self.links.append(dict(name=row["name"], version=row["version"], sha256=row["sha256"],
                               status=row["status"], apiSchema=row["apiSchema"], url=url, namespaces=namespaces))

    def detail(self, r, exact):
        name, ver, package = r["name"], r["version"], r["package"]
        if exact:
            self.map_version(r)
        current = self.current[name]
        summary, *body = paragraphs(r)
        lead = f'<p class="lead">{esc(summary)}</p>' if body else ""
        overview = "".join(f"<p>{esc(p)}</p>" for p in body or [summary])
        header = (f'<a href="{self.base}packages/">← All packages</a>'
                  f'<div class="row title">{artwork(r,self.base)}<h1>{esc(name)}</h1>{badge(r)}</div>'
                  f'{lead}<p>v{esc(ver)} · {self.publisher(r)} · '
                  f'{r["published"]} · {esc(package["license"])} · {esc(r["type"])} / {esc(r["category"])}</p>')
        if exact:
            header += f'<p>Version-specific documentation · <a href="{self.path(current,False)}">Package overview</a></p>'
        if education(r):
            header += f'<p>Educational example for the <a href="{self.base}docs/#diamond">shared dependency tutorial</a>.</p>'
        header += note(r)
        actions = ""
        if r["status"] in ACTIVE:
            if not exact and r is current and r["status"] == "published" and all(
                    v["status"] == "published" and semver(v["version"])[3] for v in self.groups[name]):
                actions += command("mesopack install " + name)
            actions += command(f"mesopack install {name}=={ver}")
        if r["exports"]:
            actions += code("\n".join("IMPORT " + n for n in r["exports"]), "Exported namespaces")
        c = r["compatibility"]
        requirements = [("Meso BASIC", c["meso"]), ("Target", machine(r))]
        optional = [item for item in c.get("optional", []) if item != "REU"]
        if optional:
            requirements.append(("Optional", ", ".join(optional)))
        if c.get("mesoconvert"):
            requirements.append(("MesoConvert", c["mesoconvert"]))
        requirements.append(("Archive", f'MPK {r["format"]} · {r["size"]:,} bytes'))
        facts = "".join(f'<dt>{title}</dt><dd>{esc(value)}</dd>' for title,value in requirements)
        source = f'https://github.com/{esc(r["source"])}'
        archive = f'<a href="{esc(r["download"])}">Download MPK ↓</a>' if r["status"] in ACTIVE else 'Download suppressed'
        files = [*r["files"].get("examples", []), *r["files"].get("docs", [])]
        extra = '<p>Inside the archive · ' + esc(", ".join(files)) + '</p>' if files else ""
        label = "Install &amp; import" if r["status"] in ACTIVE else "Historical reference"
        return header + f"""
        <div class="jumps"><a href="#api">API reference</a><a href="#dependencies">Dependencies</a>
        <a href="#versions">Versions</a><a href="#archive">Archive</a></div>
        <div class="layout"><div><section id="overview"><h2>Overview</h2>{overview}</section>
        <section><h2>{label}</h2>{actions}</section>
        <section id="dependencies"><h2>Dependencies</h2>{self.tree(r)}</section>
        {reference(r,self.path(r))}</div>
        <aside><section><h2>Compatibility</h2><dl>{facts}</dl></section>
        <section id="versions"><h2>Versions</h2>{self.versions(name)}</section>
        <section id="archive"><h2>Archive integrity</h2>
        <p>{archive} · <a href="{source}">Source repository ↗</a></p>
        <p><a href="{source}/releases/tag/{esc(r["tag"])}">Release and notes ↗</a></p>{extra}
        <small>Recorded SHA-256</small><code class="digest">{r["sha256"]}</code>
        <p>Registry status · {r["status"]}. Compare the downloaded bytes with this digest before use.</p>
        <a href="{self.base}security/">What the checks cover →</a></section></aside></div>"""
