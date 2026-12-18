import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import free_pilot as p
class CacheTests(unittest.TestCase):
    def test_immutable(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"x"
            p.save(f,b"a")
            p.save(f,b"a")
            with self.assertRaises(RuntimeError): p.save(f,b"b")
    def test_reuse(self):
        with tempfile.TemporaryDirectory() as d, patch.object(p,"ROOT",Path(d)), patch.object(p.urllib.request,"urlopen") as request:
            request.return_value.__enter__.return_value.read.return_value=b"raw"
            self.assertEqual(p.fetch("https://example.org"),p.fetch("https://example.org"))
            self.assertEqual(request.call_count,1)
if __name__=="__main__": unittest.main()
