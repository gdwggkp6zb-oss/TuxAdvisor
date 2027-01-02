import unittest
from tuxadvisor.catalog import load_catalog
from tuxadvisor.recommend import recommend
class Ranking(unittest.TestCase):
    def setUp(self): self.data=load_catalog()
    def rank(self,hw,**kw): return {r['entry']['id']:r for r in recommend(self.data,hw,**kw)}
    def test_arm(self): self.assertIsNone(self.rank({'native':'ARM64'})['bazzite']['score'])
    def test_minimum(self): self.assertIsNone(self.rank({'native':'x86-64','ram':2e9})['bazzite']['score'])
    def test_unknown(self): self.assertIn('architecture_unknown',self.rank({})['bazzite']['warnings'])
    def test_disk(self): self.assertIsNone(self.rank({'native':'x86-64','disks':[('SSD',1e12)]},free_gb=20)['bazzite']['score'])
    def test_gaming(self):
        hw={'native':'x86-64','ram':32e9,'cores':8}; self.assertGreater(self.rank(hw,usage='gaming')['bazzite']['score'],self.rank(hw)['bazzite']['score'])
    def test_desktop(self):
        hw={'native':'x86-64'}; self.assertGreater(self.rank(hw,desktop='KDE Plasma')['kubuntu-26.04']['score'],self.rank(hw,desktop='GNOME')['kubuntu-26.04']['score'])
    def test_unverified(self): self.assertEqual(self.rank({'native':'x86-64'})['kubuntu-26.04']['status'],'unverified')
