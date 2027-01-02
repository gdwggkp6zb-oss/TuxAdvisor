import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import json
from tuxadvisor.export import save, compare, payload
class ExportTests(unittest.TestCase):
    def test_export(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'report.json'
            save(p, {'ram':32,'username':'secret'}, 'Linux','x86-64','report')
            a=json.loads(p.read_text())
            self.assertNotIn('secret',p.read_text())
            self.assertEqual(compare(a,payload({'ram':16},'Linux','x86-64')),{'ram':[32,16]})
            with self.assertRaises(FileExistsError): save(p,{},'Linux','x86-64','')
