import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from tuxadvisor.__main__ import report
from tuxadvisor.hardware import arch
from tuxadvisor.detection import linux, windows


class WindowsTests(unittest.TestCase):
    def setUp(self):
        self.raw = dict(cpu=[], gpu=[], disks=[], board=[], memory=[], firmware='UEFI')

    @patch('tuxadvisor.__main__.runtime', return_value='x86-64')
    @patch.object(windows, 'native_arch', return_value='ARM64')
    def test_snapdragon(self, *_):
        self.raw.update(cpu=[dict(Name='Snapdragon(R) X X126100')], memory=[dict(Capacity=16<<30)],
                        system=[dict(Model='ASUS X1607QA')], gpu=[dict(Name='Qualcomm Adreno X1-45')],
                        disks=[dict(Model='WD PC SN5000S', Size=512100000000)])
        out = report(windows.normalize(self.raw), 'fr')
        for field in ('ARM64', 'Émulation', 'iGPU', 'X1607QA', '16.0 GiB', '512.1 GB', 'Snapdragon X'):
            self.assertIn(field, out)

    @patch.object(windows, 'native_arch', return_value='x86-64')
    def test_ryzen(self, _):
        gpu = 'NVIDIA GeForce RTX 3080'
        names = ['Samsung 970', '870 QVO', 'Samsung 980', 'CT1000MX500SSD1']
        self.raw.update(cpu=[dict(Name='Ryzen 7 7800X3D', NumberOfCores=8, NumberOfLogicalProcessors=16)],
                        gpu=[dict(Name=gpu), dict(Name='AMD Radeon(TM) Graphics')],
                        video=[{'DriverDesc': gpu, 'HardwareInformation.qwMemorySize': 10<<30}],
                        disks=[dict(Model=n, Index=i, Size=10**12 if i else 500100000000)
                               for i,n in enumerate(names)],
                        storage=[dict(DeviceId='0', Size=500100000000, BusType='NVMe', MediaType='SSD')],
                        memory=[dict(Capacity=32<<30)], secure=1)
        out = report(windows.normalize(self.raw), 'en')
        self.assertEqual(len([s for s in out.splitlines() if ' GB)' in s]), 4)
        for field in ('iGPU','dGPU','10.0 GiB VRAM','32.0 GiB','Enabled','NVMe','SSD',*names):
            self.assertIn(field, out)

    def test_unmatched_storage(self):
        self.assertEqual(windows.disk(dict(Index=0, Size=100, Model='X'),
                                      [dict(DeviceId=0, Size=200, MediaType='SSD')]), ('X',100))

    def test_arch(self):
        for key, name in [('i686','x86'), ('AMD64','x86-64'), ('armv7l','ARM32'),
                          ('aarch64','ARM64'), ('ppc64le','PowerPC64 LE'),
                          ('riscv64','RISC-V 64'), ('loongarch64','LoongArch64')]:
            self.assertEqual(arch(key),name)


class LinuxTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def put(self, path, value):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(value)

    def test_threads(self):
        for i in range(4):
            self.put(f'cpu{i}/topology/thread_siblings_list', ('0,2','1,3')[i%2])
        self.assertEqual(linux.topology(self.root), (2,4))

    @patch.object(linux,'command', return_value='sda sata')
    def test_disk(self, _):
        self.put('sda/size','1000')
        self.put('sda/queue/rotational','0')
        self.put('loop0/size','100')
        self.assertEqual(linux.drives(self.root), [('sda · SATA · SSD',512000)])

    @patch.object(linux,'command', return_value='')
    def test_no_lspci(self, _):
        for key, value in [('class','0x030000'),('vendor','0x10de'),('device','0x2206')]:
            self.put('pci/'+key,value)
        self.assertEqual(linux.graphics(self.root), ['PCI 10de:2206'])

    @patch.object(Path,'read_bytes')
    def test_boot(self, read):
        for raw, state in [(bytes(5),0),(bytes(4)+b'\x01',1),(b'',None)]:
            read.return_value = raw
            self.assertEqual(linux.secure_boot(),state)
