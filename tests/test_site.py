"""Offline tests. Fixtures are derived in memory and never written into the registry."""
from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
from build_site import URL, audit, build, render
from catalog import load
from reference import highlight
from validate import BOUND


def snapshot():
    data = json.loads((ROOT/"registry/index.json").read_bytes())
    originals = {"package-a","package-b","level-assets","sprite-manager","game-utilities","shared-math"}
    data["packages"] = [dict(r, status="published", reason="") for r in data["packages"]
                        if r["name"] in originals and r["version"] == "1.0.0"]
    return data


def fixture(name, rows):
    return next(r for r in rows if r["name"] == name and r["version"] == "1.0.0")


def synthetic(size):
    base = snapshot()
    original = fixture("shared-math", base["packages"])
    base["packages"] = []
    for i in range(size):
        row = deepcopy(original)
        row["package"]["name"] = row["name"] = "fixture-" + str(i)
        ns = "Fixture" + str(i)
        api = row["api"].pop("SharedMath")
        api["namespace"] = ns
        api["symbols"][0]["id"] = ns.upper() + ".TWICE"
        row["api"][ns] = api
        row["exports"] = [ns]
        row["documentation"] = ["README.md", "docs/"+ns+".md"]
        base["packages"].append(row)
    return base


class Portal(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/"index.json"
        self.data = snapshot()
        self.rows = self.data["packages"]
        self.row = fixture("sprite-manager", self.rows)

    def compile(self):
        self.path.write_text(json.dumps(self.data), encoding="utf8")
        with redirect_stdout(StringIO()):
            return render(load(self.path))

    def test_reproducible(self):
        files = self.compile()
        self.assertEqual(files, self.compile())
        self.assertIn(b"GAMEUTILITIES.POSITION", files["packages/game-utilities/index.html"])
        self.assertIn(b"FlightPaths", files["packages/game-utilities/index.html"])
        self.assertIn(b"BYREF", files["packages/game-utilities/index.html"])
        self.assertIn(b"ALIGNMENT", files["packages/level-assets/index.html"])
        self.assertIn(b"$D015", files["packages/sprite-manager/index.html"])
        self.assertIn(b"Official", files["packages/index.html"])
        self.assertIn(b"shared-math",files["publishers/376469449/index.html"])
        self.assertIn(b"GameUtilities",files["packages/game-utilities/1.0.0/index.html"])
        for entry in json.loads(files["api-links.json"])["packages"]:
            for ns in entry["namespaces"].values():
                for url in ns["symbols"].values():
                    route, anchor = url.removeprefix(URL).split("#")
                    self.assertIn(('id="'+anchor+'"').encode(), files[route+"index.html"])

    def test_clean_replacement(self):
        self.compile()
        dest = self.path.parent/"preview"
        with redirect_stdout(StringIO()):
            root = build(self.path,output=dest)
            (root/"extra").touch()
            build(self.path,output=dest)
        self.assertFalse((root/"extra").exists())

    def test_launch_overviews(self):
        files = self.compile()
        self.assertEqual(len(self.rows), 6)
        for row in self.rows:
            for route in ("", "1.0.0/"):
                page = files[f'packages/{row["name"]}/{route}index.html']
                self.assertIn(b'<h2>Overview</h2><p>', page)
                self.assertNotIn(b"REU", page)
        for path in ("index.html", "packages/index.html"):
            self.assertNotIn(b"REU", files[path])
        for record in json.loads(files["search.json"])["packages"]:
            self.assertNotIn("reu", record["text"])

    def test_author_overview(self):
        new = deepcopy(self.row)
        new["package"]["version"] = new["version"] = "1.1.0"
        new["package"]["description"] = "Draw a ship.\r\n \r\nNavigate <rocks> & stars.\n\n\nFire lasers."
        self.rows.append(new)
        files = self.compile()
        for path in ("index.html", "packages/index.html", "publishers/376469449/index.html"):
            self.assertIn(b"Draw a ship.", files[path])
            self.assertNotIn(b"Navigate", files[path])
        for route in ("", "1.1.0/"):
            page = files[f"packages/sprite-manager/{route}index.html"]
            self.assertIn(b'<meta name="description" content="Draw a ship.">', page)
            self.assertIn(b"<p>Navigate &lt;rocks&gt; &amp; stars.</p><p>Fire lasers.</p>", page)
            self.assertNotIn(b"projectile",page)
        self.assertNotIn(b"Navigate", files["packages/sprite-manager/1.0.0/index.html"])
        results = json.loads(files["search.json"])["packages"]
        self.assertEqual([r["version"] for r in results if "lasers" in r["text"]], ["1.1.0"])
        new["package"]["description"] = "A single paragraph."
        page = self.compile()["packages/sprite-manager/index.html"]
        self.assertIn(b"<h2>Overview</h2><p>A single paragraph.</p>", page)
        self.assertNotIn(b"projectile",page)

    def test_reu_labels(self):
        c = self.row["compatibility"]
        self.row["api"]["SpriteManager"]["compatibility"] = c
        del c["reu_kb"]
        c["optional"] = ["SID", "REU"]
        page = self.compile()["packages/sprite-manager/index.html"]
        self.assertNotIn(b"REU", page)
        self.assertIn(b"<dd>SID</dd>", page)
        c["reu_kb"] = 512
        files = self.compile()
        for path in ("index.html", "packages/index.html"):
            self.assertIn("<small>C64 · VIC-II · REU</small>".encode(), files[path])
        self.assertIn(b"512 KiB REU", files["packages/sprite-manager/index.html"])
        results = json.loads(files["search.json"])["packages"]
        self.assertEqual([r["name"] for r in results if r["reu"] == "Required"], ["sprite-manager"])
        c["requires"].append("REU")
        self.assertEqual(self.compile()["packages/sprite-manager/index.html"].count(b"REU"), 1)
        del c["reu_kb"]
        self.assertIn("VIC-II · REU</dd>".encode(), self.compile()["packages/sprite-manager/index.html"])

    def test_empty(self):
        self.rows.clear()
        files = self.compile()
        self.assertEqual(json.loads(files["search.json"])["packages"],[])
        self.assertIn(b"No packages", files["packages/index.html"])

    def test_community_and_optional(self):
        r = self.row
        r.update(publisher=dict(login="Guest",id=555), source="Guest/Tools", classification="community")
        r["download"] = r["download"].replace("MesoBASIC/MesoHub",r["source"])
        r["name"] = r["package"]["name"] = "new-device"
        del r["compatibility"]["reu_kb"]
        r["api"]["SpriteManager"]["compatibility"] = r["compatibility"]
        r["api"]["SpriteManager"]["symbols"][0].pop("location", None)
        r["package"]["maintainer"] = "Self claim"
        files = self.compile()
        self.assertIn(b"Self claim",files["publishers/555/index.html"])
        self.assertIn(b"Community",files["packages/new-device/index.html"])

    def test_versions(self):
        new = deepcopy(self.row)
        new["package"]["version"] = new["version"] = "1.1.0"
        new["api"]["SpriteManager"]["symbols"][1]["description"] = "Different release"
        self.rows.append(new)
        files = self.compile()
        self.assertIn(b"Different release",files["packages/sprite-manager/index.html"])
        self.assertNotIn(b"Different release",files["packages/sprite-manager/1.0.0/index.html"])
        new.update(status="revoked",reason="Affected")
        self.assertNotIn(b"Different release", self.compile()["packages/sprite-manager/index.html"])

    def test_status(self):
        for status in ["revoked","withdrawn","deprecated"]:
            with self.subTest(status=status):
                self.row.update(status=status,reason="Check devices")
                files = self.compile()
                page = files["packages/sprite-manager/1.0.0/index.html"]
                self.assertIn(b"Check devices",page)
                self.assertIn(b"SPRITEMANAGER.MOVESPRITE",page)
                if status != "deprecated":
                    self.assertNotIn(b"mesopack install",page)
                    self.assertNotIn(b"Download MPK",page)
                    self.assertNotIn(b"mesopack install sprite-manager", files["index.html"])
                    self.assertNotIn(b"mesopack install sprite-manager", files["docs/index.html"])

    def test_diamond_and_hardware(self):
        self.row["dependencies"] = {"package-a":"*", "package-b":"*"}
        shared = fixture("shared-math", self.rows)
        shared["compatibility"]["reu_kb"] = 512
        shared["api"]["SharedMath"]["compatibility"] = shared["compatibility"]
        page = self.compile()["packages/sprite-manager/index.html"]
        self.assertIn(b"512 KiB REU", page)
        self.assertIn(b"shared or repeated",page)
        self.assertIn(b"shared-math/1.0.0/",page)

    def test_inert_markup(self):
        data = '<script>alert(1)</script><svg onload="x"><iframe src="//x">[go](javascript:x)'
        self.row["package"]["description"] = data
        self.row["api"]["SpriteManager"]["symbols"][1]["tags"]["example"] = [data]
        for name, body in self.compile().items():
            if name.endswith(".html"):
                for raw in (b"<script>",b"<svg",b"<iframe",b'href="javascript:',b' onload="'):
                    self.assertNotIn(raw,body)
        self.assertIn("&lt;",highlight(data))
        self.assertNotIn("<script>",highlight(data))
        self.assertIn('class="keyword">LDA',highlight("ASM\nLDA #$01\nEND ASM"))

    def test_bad_paths_urls_sizes(self):
        for key, value in [("name","../root"),("version","../1"),("name","aux"),
                           ("download","javascript:x"),("download","https://example.org/"),
                           ("files",{"examples":["../escape.meso"]}),("archive","../a.mpk"),
                           ("documentation",["/root"]),("category","z"*16385)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                prior = deepcopy(self.row)
                self.row[key] = value
                try:
                    self.compile()
                finally:
                    self.row.update(prior)
        self.path.write_bytes(b"x"*(BOUND+1))
        with self.assertRaises(ValueError):
            load(self.path)

    def test_invalid_and_private(self):
        item = self.row["api"]["SpriteManager"]["symbols"][1]
        item["visibility"] = "private"
        with self.assertRaises(ValueError):
            self.compile()
        item["visibility"] = "public"
        del item["parameters"]
        with self.assertRaises(ValueError):
            self.compile()
        self.path.write_bytes(b"{bad")
        with self.assertRaises(ValueError):
            load(self.path)

    def test_collision(self):
        self.rows.append(deepcopy(self.row))
        with self.assertRaises(ValueError):
            self.compile()
        self.row["version"] = self.row["package"]["version"] = "1.0.0-A"
        self.rows[-1]["version"] = self.rows[-1]["package"]["version"] = "1.0.0-a"
        with self.assertRaises(ValueError):
            self.compile()

    def test_link_guard(self):
        for link in ("/wrong/","javascript:alert(1)","//example.org/", "#missing", "http://github.com/"):
            with self.assertRaises(ValueError):
                audit({"index.html":f'<a href="{link}">x</a>'.encode()},"/MesoHub/",URL)

    def test_scale(self):
        self.data = synthetic(100)
        files = self.compile()
        self.assertEqual(100,len(json.loads(files["api-links.json"])["packages"]))


if __name__ == "__main__":
    unittest.main()
