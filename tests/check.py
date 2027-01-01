"""Local fixtures. No network or compiler required."""
from pathlib import Path
import runpy
import unittest

v = runpy.run_path(str(Path(__file__).resolve().parents[1]/"scripts/validate.py"))


class Contract(unittest.TestCase):
    def test_paths(self):
        for path in ("../input","aux.txt",r"bad\path","libs//a","/tmp/file"):
            with self.assertRaises(ValueError):
                v["safe"](path)

    def test_unique(self):
        with self.assertRaises(ValueError):
            v["decode"]('{"schema":1,"schema":1}')

    def test_release(self):
        self.assertTrue(v["accepts"](">=1.0.0,<2.0.0","1.3.0"))
        self.assertFalse(v["accepts"]("*","2.0.0-alpha"))
        self.assertFalse(v["accepts"]("==1.0.0","1.0.1"))

    def test_cycle(self):
        r = dict(name="a",version="1.0.0",type="library",status="published",dependencies={"a":"*"})
        with self.assertRaises(ValueError):
            v["graph"]([r],[r])

    def test_schema(self):
        with self.assertRaises(ValueError):
            v["schema"]("registry",dict(schema=1,packages=[]))

    def test_digest(self):
        with self.assertRaises(ValueError):
            v["inspect"](dict(size=1,sha256="a"*64),b"x")


if __name__=="__main__":
    unittest.main()
