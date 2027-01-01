"""Structural and integrity checks only. Never extract, import or execute a submission."""
from datetime import date
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tomllib
from urllib.parse import urlsplit
import urllib.request
import zipfile

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
INDEX = "registry/index.json"
BOUND = 16 * 1024 * 1024
ORG = 376469449


def check(test, message):
    if not test:
        raise ValueError(message)


def decode(data):
    def unique(pairs):
        check(len(dict(pairs)) == len(pairs), "duplicate JSON key")
        return dict(pairs)
    return json.loads(data, object_pairs_hook=unique)


def schema(kind, value):
    spec = decode((ROOT / "schemas" / (kind + ".schema.json")).read_bytes())
    error = next(Draft202012Validator(spec).iter_errors(value), None)
    if error:
        raise ValueError(f"{kind} schema violation at {list(error.path)!r}")


def semver(text):
    core, _, pre = text.split("+")[0].partition("-")
    parts = []
    for part in pre.split(".") if pre else ():
        check(not part.isdigit() or str(int(part)) == part, "invalid prerelease")
        parts.append((0, int(part)) if part.isdigit() else (1, part))
    return (*map(int, core.split(".")), not pre, tuple(parts))


def accepts(rule, release):
    v = semver(release)
    if rule == "*":
        return v[3]
    result, admits_pre = True, False
    for clause in rule.split(","):
        m = re.fullmatch(r"\s*(<=|>=|==|<|>)?\s*((?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}"
                         r"(?:-[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)*)?(?:\+[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)*)?)\s*", clause)
        check(m, "bad compatibility or dependency constraint")
        t = semver(m[2])
        admits_pre |= not t[3] and t[:3] == v[:3]
        result &= {"<":v<t, "<=":v<=t, ">":v>t, ">=":v>=t,
                   "==":v==t and ("+" not in m[2] or m[2]==release)}[m[1] or "=="]
    return result and (v[3] or admits_pre)


def safe(path):
    check(len(path) <= 150, "overlong path")
    for part in path.split("/"):
        check(re.fullmatch("[A-Za-z0-9_][A-Za-z0-9_.-]{0,89}",part) and not part.endswith(".")
              and not re.fullmatch("CON|PRN|AUX|NUL|LPT[0-9]|COM[0-9]",part.split(".")[0],re.I),
              "invalid portable path")


def inspect(row, raw):
    check(len(raw)==row["size"] and sha256(raw).hexdigest()==row["sha256"], "archive digest or length")
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        entries = archive.infolist()
        check(0 < len(entries) <= 512 and sum(e.file_size for e in entries) <= 2*BOUND, "quota")
        files, prefixes = {}, {}
        for e in sorted(entries, key=lambda i:i.orig_filename):
            path = e.orig_filename
            safe(path)
            check(e.filename==path and e.file_size <= BOUND and not e.flag_bits & 1
                  and not e.external_attr & 0x410 and stat.S_IFMT(e.external_attr >> 16) in (0,stat.S_IFREG)
                  and e.compress_type in (0,8), "unsafe ZIP member")
            pieces = path.split("/")
            for i in range(len(pieces)):
                component = "/".join(pieces[:i+1])
                check(prefixes.setdefault(component.lower(),component)==component and component not in files,
                      "duplicate or conflicting path")
            files[path] = archive.read(e)
    manifest = tomllib.loads(files["mesopackage.toml"].decode("utf-8-sig"))
    schema("package", manifest)
    check(files["README.md"].strip() and files["LICENSE"].strip(), "empty README or license")
    check(manifest["package"]==row["package"] and manifest["compatibility"]==row["compatibility"]
          and manifest.get("dependencies",{})==row["dependencies"] and manifest.get("files",{})==row["files"]
          and manifest.get("exports",{}).get("libraries",[])==row["exports"], "manifest mismatch")
    expected = {"README.md","LICENSE","mesopackage.toml"}
    for group, paths in row["files"].items():
        for path in paths:
            check(path.startswith(group+"/") and path not in expected and
                  (group not in ("examples","tests") or path.endswith(".meso")), "bad file declaration")
            expected.add(path)
    docs = ["README.md"]
    for ns in row["exports"]:
        api = f"api/{ns}.json"
        md = f"docs/{ns}.md"
        html = f"docs/{ns}.html"
        check(decode(files[api])==row["api"][ns] and files[md].strip() and files[html].strip(),
              "missing documentation or inconsistent API")
        docs.append(md)
        expected.update([api,md,html,f"src/{ns}.library"])
    if row["type"]=="dialect":
        check(manifest["dialect"]["definition"]=="dialect.json" and row["dialect"]==decode(files["dialect.json"])
              and row["dialect"]["definition"]["ir"]==1 and "mesoconvert" in row["compatibility"], "bad dialect")
        expected.add("dialect.json")
    else:
        check("dialect" not in manifest and row["dialect"] is None, "unexpected dialect")
    check(row["documentation"]==docs+row["files"].get("docs",[]) and expected==files.keys(), "unexpected MPK contents")


class AssetRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urlsplit(newurl)
        check(req.host=="github.com" and u.scheme=="https" and
              u.netloc in {"release-assets.githubusercontent.com","objects.githubusercontent.com"},
              "unexpected redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def fetch(url, limit):
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}), AssetRedirect())
    with client.open(url,timeout=20) as response:
        data = response.read(limit+1)
        check(len(data)<=limit, "response too large")
        return data


def confirm_source(row):
    meta = decode(fetch("https://api.github.com/repos/"+row["source"], 1024*1024))
    check(meta["id"]==row["sourceId"] and meta["full_name"]==row["source"] and
          meta["owner"]["id"]==row["publisher"]["id"] and not meta["private"], "source ownership mismatch")


def graph(rows, roots):
    budget = 10000

    def search(pending, selected):
        nonlocal budget
        budget -= 1
        check(budget>0 and len(selected)<=128, "dependency budget exceeded")
        if not pending:
            return True
        (name, rule, path), *rest = pending
        if name in path:
            return False
        if name in selected:
            return accepts(rule,selected[name]["version"]) and search(rest,selected)
        for row in rows:
            if row["name"]!=name or row["status"] not in ("published","deprecated"):
                continue
            if row["type"]=="standard" or not accepts(rule,row["version"]):
                continue
            children = [(n,r,path+[name]) for n,r in row["dependencies"].items()]
            if search(children+rest, dict(selected,**{name:row})):
                return True
        return False

    for item in roots:
        requirements = [(name,rule,[item["name"]]) for name,rule in item["dependencies"].items()]
        check(search(requirements,{}), "unresolvable dependencies or cycle")


def validate(current, previous=None, author=None, verify_all=False):
    policy = decode((ROOT/"registry/policy.json").read_bytes())
    schema("registry",current)
    old = {(r["name"],r["version"]):r for r in previous["packages"]} if previous else {}
    if previous:
        check(current["revision"]==previous["revision"]+1, "advance revision by one")
    seen, owners, exports, added = set(), {}, {}, []
    for r in current["packages"]:
        name, version = key = r["name"],r["version"]
        safe(name)
        semver(version)
        check(len(name)<=48 and len(version)<=60 and key not in seen, "duplicate or invalid identity")
        seen.add(key)
        p, pub, src = r["package"],r["publisher"],r["source"]
        check(all(p[k]==r[k] for k in ("name","version","type")) and p["description"].strip()
              and re.fullmatch(r"[A-Za-z0-9.+-]{2,60}",p["license"]), "identity or SPDX identifier")
        check(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}",src)
              and src.split("/")[0]==pub["login"] and p.get("repository","https://github.com/"+src)=="https://github.com/"+src
              and re.fullmatch("[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,99}",r["tag"]), "invalid GitHub source or tag")
        check(r["archive"]==r["sha256"]+".mpk" and
              r["download"]==f"https://github.com/{src}/releases/download/{r['tag']}/{r['archive']}", "bad release URL")
        date.fromisoformat(r["published"])
        check(r["status"]=="published" or r["reason"].strip(), "status requires reason")
        owner = (pub["id"],src,r["sourceId"])
        check(owners.setdefault(name,owner)==owner and (r["classification"]=="official")==(pub["id"]==ORG)
              and (pub["id"]==ORG or name not in policy["official"] and not name.startswith("meso")),
              "reserved identity or ownership change")
        for tool in ("meso","mesoconvert"):
            accepts(r["compatibility"].get(tool,"*"),"0.0.0")
        check(set(r["exports"])==r["api"].keys() and len(set(map(str.upper,r["exports"])))==len(r["exports"])
              and (r["exports"] or r["type"] not in ("hardware","library","standard")), "bad exports")
        for ns,api in r["api"].items():
            check(ns.upper() not in policy["reserved"] and exports.setdefault(ns.upper(),name)==name
                  and api["namespace"]==ns and api["compatibility"]==r["compatibility"], "namespace conflict")
            ids = set()
            for symbol in api["symbols"]:
                check(symbol["id"]==(ns+"."+symbol["name"]).upper() and symbol["id"] not in ids,
                      "invalid API member")
                ids.add(symbol["id"])
        if key in old:
            prior = old[key]
            if prior!=r:
                check(author in policy["maintainers"] and prior["status"]!="revoked"
                      and dict(prior,status=r["status"],reason=r["reason"])==r, "immutable version")
        elif previous:
            check(author==pub["id"] or author in policy["organizations"].get(str(pub["id"]),[]),
                  "PR author is not a verified publisher")
            check(r["status"]=="published" and not r["reason"], "invalid new version status")
            added.append(r)
    check(old.keys()<=seen and len(added)<=10, "deleted version or too many additions")
    graph(current["packages"],added)
    checked = set()
    for r in (current["packages"] if verify_all else added):
        if r["status"] in ("revoked","withdrawn"):
            continue
        if r["source"] not in checked:
            confirm_source(r)
            checked.add(r["source"])
        inspect(r,fetch(r["download"],r["size"]))
    print("Registry structure valid.",len(added),"additions,",len(checked),"remote sources checked.")


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)


def run():
    base = decode((ROOT/INDEX).read_bytes())
    if "--pr" not in sys.argv:
        validate(base,verify_all="--all" in sys.argv)
        return
    event = decode(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
    author = event["pull_request"]["user"]["id"]
    head = os.environ["GITHUB_SHA"]
    check(re.fullmatch("[a-f0-9]{40}",head), "invalid merge commit")
    changes = set(git("diff","--no-renames","--name-only","-z","HEAD",head).split(b"\0"))-{b""}
    if INDEX.encode() not in changes:
        check(author in decode((ROOT/"registry/policy.json").read_bytes())["maintainers"],
              "separate maintainer infrastructure PR required")
        validate(base)
        return
    check(changes=={INDEX.encode()} and git("ls-tree",head,INDEX).startswith(b"100644 blob "),
          "registration may change only the regular registry/index.json file")
    check(int(git("cat-file","-s",head+":"+INDEX))<=BOUND, "registry too large")
    validate(decode(git("show",head+":"+INDEX)),base,author)


if __name__=="__main__":
    try:
        run()
    except Exception as error:
        print("Validation failed",type(error).__name__,ascii(str(error))[:320])
        sys.exit(1)
