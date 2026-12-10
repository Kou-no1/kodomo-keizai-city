"""Synthetic images exercise the same local registration path without real artwork or network."""
import hashlib
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('art_intake',ROOT/'scripts/register_glossary_art.py')
art=importlib.util.module_from_spec(spec)
spec.loader.exec_module(art)

class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base=Path(self.tmp.name)
        self.root=base/'repo';self.root.mkdir()
        self.packs={g:base/g for g in art.GROUPS}
        (self.root/'glossary-art-ready.mjs').write_text(art.manifest_text([], ''),encoding='utf-8')
        (self.root/'sw.js').write_text('const EXTRA_ART_REVISION="";\nconst EXTRA_ART_ASSETS=[];\n',encoding='utf-8')
        for i,(group,pack) in enumerate(self.packs.items()):
            meta={}
            for j,name in enumerate(art.GROUPS[group]):
                path='assets/glossary/'+name+'.webp'
                f=pack/path;f.parent.mkdir(parents=True,exist_ok=True)
                Image.new('RGB',(480,480),(i*80,j*20,100)).save(f,'WEBP')
                data=f.read_bytes()
                meta[name]={'path':path,'width':480,'height':480,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
            (pack/'art-review.json').write_text(json.dumps({'group':group,'files':meta}),encoding='utf-8')
    def snapshot(self):
        return {str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
    def test_dry_run_writes_nothing(self):
        before=self.snapshot();groups,rev=art.register(self.root,self.packs,True)
        self.assertEqual(groups,['supply','world']);self.assertTrue(rev.startswith('-art-'));self.assertEqual(before,self.snapshot())
    def test_all_and_idempotency(self):
        groups,rev=art.register(self.root,self.packs)
        self.assertEqual(groups,['supply','world']);self.assertEqual(len(list((self.root/'assets/glossary').glob('*.webp'))),12)
        self.assertEqual(art.read_manifest(self.root),(groups,rev))
        for path in art.file_names(groups):self.assertIn('./'+path,(self.root/'sw.js').read_text())
        before=self.snapshot();self.assertEqual(art.register(self.root,self.packs),(groups,rev));self.assertEqual(before,self.snapshot())
    def test_sequential_equals_batch(self):
        expect=art.prepare_groups(self.root,self.packs)[-1]
        art.register(self.root,{'supply':self.packs['supply']})
        self.assertEqual(art.register(self.root,{'world':self.packs['world']})[-1],expect)
    def test_corrupt_second_group_leaves_first_unwritten(self):
        before=self.snapshot();(self.packs['world']/'assets/glossary/export.webp').write_bytes(b'broken')
        with self.assertRaises((ValueError,OSError)):art.register(self.root,self.packs)
        self.assertEqual(before,self.snapshot())
    def test_existing_different_file_not_overwritten(self):
        f=self.root/'assets/glossary/production.webp';f.parent.mkdir(parents=True);f.write_bytes(b'existing')
        before=self.snapshot()
        with self.assertRaises(ValueError):art.register(self.root,self.packs)
        self.assertEqual(before,self.snapshot())
    def test_wrong_group_and_tampered_worker_refused(self):
        p=self.packs['world']/'art-review.json';m=json.loads(p.read_text());m['group']='supply';p.write_text(json.dumps(m))
        before=self.snapshot()
        with self.assertRaises(ValueError):art.register(self.root,self.packs)
        self.assertEqual(before,self.snapshot())
        (self.root/'sw.js').write_text('unexpected marker')
        before=self.snapshot()
        with self.assertRaises(ValueError):art.register(self.root,{'supply':self.packs['supply']})
        self.assertEqual(before,self.snapshot())

if __name__=='__main__':
    unittest.main()
