"""Regressão da Padronização 3.6: perfil novo e legado, por seção."""
import tempfile,unittest,zipfile,sys,json,subprocess
from pathlib import Path
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import audit_docx as aud
from test_cover_gate_evidence import make_docx
W=aud.W
BASE=Path(__file__).resolve().parents[1]
class A4Layout(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name);self.path=self.root/'doc.docx'
 def fixture(self, dims, width=None):
  make_docx(self.path,[('Finalidade','Nota'),('Versão','0.1'),('Responsável pelo documento','Não informado'),('Autoria','Não atribuída')])
  with zipfile.ZipFile(self.path) as z: parts={n:z.read(n) for n in z.namelist()}
  doc=ET.fromstring(parts['word/document.xml']);body=doc.find(W+'body'); old=body.find(W+'sectPr');body.remove(old)
  for i,(w,h,orientation) in enumerate(dims):
   sect=ET.Element(W+'sectPr');pg=ET.SubElement(sect,W+'pgSz',{W+'w':str(w),W+'h':str(h)})
   if orientation is not None:pg.set(W+'orient',orientation)
   ET.SubElement(sect,W+'pgMar',{W+'left':'1361',W+'right':'1247',W+'top':'1247',W+'bottom':'1134'})
   if width is not None and i==len(dims)-1:
    tbl=ET.SubElement(body,W+'tbl');pr=ET.SubElement(tbl,W+'tblPr');ET.SubElement(pr,W+'tblW',{W+'type':'dxa',W+'w':str(width)});ET.SubElement(pr,W+'tblLayout',{W+'type':'fixed'});grid=ET.SubElement(tbl,W+'tblGrid');ET.SubElement(grid,W+'gridCol',{W+'w':str(width)})
   if i==len(dims)-1:body.append(sect)
   else:ET.SubElement(ET.SubElement(body,W+'p'),W+'pPr').append(sect)
  parts['word/document.xml']=ET.tostring(doc,encoding='utf-8')
  with zipfile.ZipFile(self.path,'w') as z:
   for n,b in parts.items():z.writestr(n,b)
 def codes(self,profile='institutional-v3.6'):
  return [i['code'] for i in aud.audit(self.path,profile=profile)['issues'] if i['severity']=='error']
 def test_portrait(self):
  self.fixture([(11906,16838,None)]);self.assertFalse(self.codes())
 def test_landscape(self):
  self.fixture([(16838,11906,'landscape')]);self.assertFalse(self.codes())
 def test_mixed(self):
  self.fixture([(11906,16838,'portrait'),(16838,11906,'landscape'),(11906,16838,None)]);self.assertFalse(self.codes())
 def test_letter_rejected_current_accepted_legacy(self):
  self.fixture([(12240,15840,None)]);self.assertIn('page_size_not_a4',self.codes());self.assertNotIn('page_size_not_letter',self.codes('institutional-v3.5'))
 def test_a4_rejected_legacy(self):
  self.fixture([(11906,16838,None)]);self.assertIn('page_size_not_letter',self.codes('institutional-v3.5'))
 def test_bad_orientation(self):
  for dim in [(16838,11906,None),(11906,16838,'landscape'),(16838,11906,'portrait')]:
   with self.subTest(dim=dim):self.fixture([dim]);self.assertIn('page_orientation_mismatch',self.codes())
 def test_invalid_section(self):
  self.fixture([(11906,16838,None),(12240,15840,None)]);self.assertIn('page_size_not_a4',self.codes())
 def test_table_width_by_section(self):
  self.fixture([(16838,11906,'landscape'),(11906,16838,None)],width=11000);self.assertIn('table_width_exceeds_section',self.codes())
  self.fixture([(11906,16838,None),(16838,11906,'landscape')],width=11000);self.assertNotIn('table_width_exceeds_section',self.codes())
 def test_missing_pgSz(self):
  self.fixture([(11906,16838,None)])
  with zipfile.ZipFile(self.path) as z:parts={n:z.read(n) for n in z.namelist()}
  d=ET.fromstring(parts['word/document.xml']);s=d.find(W+'body/'+W+'sectPr');s.remove(s.find(W+'pgSz'));parts['word/document.xml']=ET.tostring(d)
  with zipfile.ZipFile(self.path,'w') as z:
   for n,b in parts.items():z.writestr(n,b)
  self.assertIn('page_size_unknown',self.codes())
 def test_rounding_tolerance(self):
  self.fixture([(11907,16840,None)]);self.assertNotIn('page_size_not_a4',self.codes())
 def test_gate_default_current_and_portable(self):
  self.fixture([(11906,16838,None),(16838,11906,'landscape')]);out=self.root/'gate'
  p=subprocess.run([sys.executable,str(BASE/'scripts/portable_gate.py'),str(self.path),'--output-dir',str(out),'--profile','institutional-r5'],capture_output=True,text=True)
  self.assertEqual(p.returncode,0,p.stdout+p.stderr)
  a=json.loads((out/'audit.json').read_text());self.assertEqual(a['profile'],'institutional-r5');self.assertTrue(a['ok']);self.assertTrue((out/'bootstrap.json').exists())
if __name__=='__main__':unittest.main()
