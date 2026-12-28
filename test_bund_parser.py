import json, subprocess, sys, tempfile
import os,struct,unittest,pathlib,uuid
from bund_parser import parse, node, macho, ParseError

def prop(name,value):
    return name.encode().ljust(32,b'\0')+struct.pack('<I',len(value))+value+b'\0'*((-len(value))%4)
def tree(props,children=()):return struct.pack('<II',len(props),len(children))+b''.join(prop(k,v) for k,v in props)+b''.join(children)
def num(x):return struct.pack('<Q',x)
def sample():
    b=bytearray(4096);b[8:12]=b'DNUB'; struct.pack_into('<I',b,0x14,1); struct.pack_into('<QQI4s',b,0x270,0x500,0xb00,0,b'ldbu'); off=0x300; uid=uuid.UUID('12345678-1234-5678-1234-567812345678'); header=struct.pack('<8I',0xfeedfacf,0x100000c,0,5,1,24,0,0)+struct.pack('<II',0x1b,24)+uid.bytes;b[off:off+len(header)]=header
    p=[('name',b'metadata\0'),('$__COMPONENTNAME',b'dcp\0'),('$__COMPONENTTYPE',b'APP\0'),('%__MACHOHEADEROFF',num(off)),('%__MACHOHEADERSZ',num(len(header))),('%__MACHO__TEXTOFF',num(0x300)),('%__MACHO__TEXTSZ',num(len(header)))]
    t=tree([('name',b'Yggdrasill\0')],[tree(p)]); b[0x500:0x500+len(t)]=t;return b
class Tests(unittest.TestCase):
    def test_sample(self):
        d=parse(sample());self.assertEqual(d['tree_offset'],0x500);self.assertEqual(d['components'][0]['name'],'dcp');self.assertEqual(d['components'][0]['macho']['uuid'],'12345678-1234-5678-1234-567812345678'.upper())
    def test_bad_magic(self):
        b=sample();b[8:12]=b'xxxx'
        with self.assertRaises(ParseError):parse(b)
    def test_truncated(self):
        for n in (0,8,100,0x27f):
            with self.subTest(n=n),self.assertRaises(ParseError):parse(sample()[:n])
    def test_invalid_component_range(self):
        b=sample();k=b.find(b'%__MACHO__TEXTSZ');struct.pack_into('<Q',b,k+36,0xffffffffff)
        with self.assertRaises(ParseError):parse(b)
    def test_invalid_macho_command(self):
        b=sample();struct.pack_into('<I',b,0x300+36,0xffffffff)
        with self.assertRaises(ParseError):parse(b)
    def test_excessive_properties(self):
        with self.assertRaises(ParseError):node(struct.pack('<II',0xffffffff,0),0)
    def test_duplicate_properties(self):
        with self.assertRaises(ParseError):node(tree([('name',b'a'),('name',b'b')]),0)
    def test_bad_alignment(self):
        with self.assertRaises(ParseError):node(struct.pack('<II',1,0)+b'name'.ljust(32,b'\0')+struct.pack('<I',4)+b'a',0)
    def test_outside_region_marker_is_ignored(self):
        b=sample()
        b[0xa00:0xa00+0x500]=b[0x500:0xa00]
        struct.pack_into('<Q', b, 0x278, 0x500)
        self.assertEqual(parse(b)['tree_offset'], 0x500)

    def test_tree_cannot_cross_region_end(self):
        b=sample()
        struct.pack_into('<Q', b, 0x278, 0x100)
        with self.assertRaises(ParseError):
            parse(b)

    def test_truncated_table(self):
        b=sample()
        struct.pack_into('<I', b, 0x14, 5)
        with self.assertRaisesRegex(ParseError, 'table size'):
            parse(b[:0x290])

    def test_ambiguous_trees(self):
        b=sample()
        b.extend(bytes(0x1000))
        b[0x1500:0x1a00]=b[0x500:0xa00]
        struct.pack_into('<Q', b, 0x278, 0x1b00)
        with self.assertRaisesRegex(ParseError, 'found 2'):
            parse(b)

    def test_overlapping_regions(self):
        b = sample()
        struct.pack_into('<I', b, 0x14, 2)
        struct.pack_into('<QQI4s', b, 0x288, 0x600, 0x100, 0, b'test')
        with self.assertRaisesRegex(ParseError, 'Overlapping regions'):
            parse(b)

    def test_cli_output_and_failure(self):
        script = pathlib.Path(__file__).with_name('bund_parser.py')
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / 'input.bin'
            path.write_bytes(sample())
            command = [sys.executable, str(script), str(path)]
            result = subprocess.run(command, capture_output=True, text=True, check=True)
            report = json.loads(result.stdout)
            self.assertEqual(report['configuration_region']['offset'], 0x500)
            self.assertEqual(report['components'][0]['name'], 'dcp')
            path.write_bytes(b'invalid')
            failure = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(failure.returncode, 1)
            self.assertIn('DNUB', failure.stderr)
            self.assertEqual(failure.stdout, '')

    def test_actual_sample_if_available(self):
        sample_path = os.environ.get('DCP_BUND_SAMPLE')
        if not sample_path: self.skipTest('set DCP_BUND_SAMPLE to run the real sample test')
        p=pathlib.Path(sample_path)
        if not p.exists():self.skipTest('sample not provided')
        d=parse(p.read_bytes());self.assertEqual(len(d['components']),12)
        self.assertEqual((d['tree_offset'], d['tree_end']), (0x1028000, 0x1050cb4))
        self.assertEqual(d['configuration_region']['entry_offset'], 0x348)
        self.assertEqual(len(d['version_strings']), 5)
        self.assertEqual({x['name'] for x in d['components']},{'kernel','roottask','dcp_legacy','dcp_trusted'})
        self.assertEqual({x['macho']['uuid'] for x in d['components'] if x['name']=='dcp_legacy'},{'B6C23CA3-D2BC-3A75-9014-297ED0310E39'})
if __name__=='__main__':unittest.main()
