"""Tests for diagram generation and focused auditing. Pillow/font availability required only for renderer tests."""
import unittest,tempfile,sys,json,zipfile,xml.etree.ElementTree as ET,copy
from pathlib import Path
from test_cell_typography import aud,W,URI,para,table,row
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from render_diagram import render, font_paths
from PIL import Image

def nodes(names):return [{'id':str(i),'title':n,'body':'Descrição objetiva'} for i,n in enumerate(names)]
def chain(ns):return [{'from':a['id'],'to':b['id']} for a,b in zip(ns,ns[1:])]
def spec(typ='sequential',names=('Preparar','Validar','Registrar'),width=464.8):
    ns=nodes(names);return {'type':typ,'width_pt':width,'max_height_pt':650,'alt_text':'Descrição acessível do diagrama','groups':[{'nodes':ns}],'edges':[] if typ=='concepts' else chain(ns)}
class Diagrams(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)/'f'
 def generate(self,s):
  r=render(s,self.p);im=Image.open(str(self.p)+'.png');self.assertEqual(im.size,(round(r['width_pt']*4),round(r['height_pt']*4)));self.assertAlmostEqual(im.info['dpi'][0],288,delta=1);im.close();self.assertEqual(len(r['cards']),sum(len(g['nodes']) for g in s['groups']));ET.parse(str(self.p)+'.svg');
  boxes=r['cards'];
  for i,a in enumerate(boxes):
   self.assertGreaterEqual(a['x'],0);self.assertGreaterEqual(a['y'],0);self.assertLessEqual(a['x']+a['width'],r['width_pt']+.01);self.assertLessEqual(a['y']+a['height'],r['height_pt']+.01)
   for b in boxes[i+1:]:self.assertFalse(max(a['x'],b['x'])<min(a['x']+a['width'],b['x']+b['width']) and max(a['y'],b['y'])<min(a['y']+a['height'],b['y']+b['height']))
  return r
 def test_sequence(self):self.generate(spec())
 def test_concepts(self):self.generate(spec('concepts'))
 def test_multiple_rows_centered(self):
  r=self.generate(spec(names=('A','B','C','D','E')));a=r['cards'];self.assertEqual(len(set(v['width'] for v in a)),1);self.assertEqual(len(set(v['height'] for v in a)),1);self.assertAlmostEqual(a[3]['x']+a[4]['x']+a[4]['width'],r['width_pt'])
 def test_four_cards(self):
  s=spec(names=('A','B','C','D'));s['max_per_row']=4;r=self.generate(s);self.assertEqual(len(set(a['y'] for a in r['cards'])),1)
 def test_lifecycle_return(self):
  s=spec('lifecycle',('A','B','C','D'));s['recurring']=True;s['edges'].append({'from':'3','to':'0','label':'Reiniciar'});r=self.generate(s);self.assertIn('D → A',r['note'])
 def test_comparison(self):
  s=spec('comparison');s['groups']=[{'label':'A','nodes':nodes(('A','B'))},{'label':'B','nodes':[{'id':'2','title':'C'},{'id':'3','title':'D'}]}];s['edges']=[{'from':'0','to':'1'},{'from':'2','to':'3'}];self.generate(s)
 def branch(self,typ):
  s=spec(typ);ns=nodes(('Validar?','Corrigir','Prosseguir'));ns[0]['body']='';s['groups']=[{'nodes':ns[:1]},{'nodes':ns[1:]}];s['edges']=[{'from':'0','to':'1','label':'Não' if typ=='decision' else ''},{'from':'0','to':'2','label':'Sim' if typ=='decision' else ''}];return s
 def test_branch(self):self.generate(self.branch('branch'))
 def test_hierarchy(self):self.generate(self.branch('hierarchy'))
 def test_decision(self):self.generate(self.branch('decision'))
 def test_relationship_landscape(self):
  s=spec('relationship',width=711.5);s['edges'][0]['label']='HTTP';s['edges'][1]['label']='SQL';self.generate(s)
 def test_unapproved_edges(self):
  s=spec('concepts');s['edges']=[{'from':'0','to':'1'}];self.assertRaises(ValueError,render,s,self.p)
 def test_missing_edge(self):
  s=spec();s['edges'].pop();self.assertRaises(ValueError,render,s,self.p)
 def test_comparison_cross_edges(self):
  s=spec('comparison');s['groups']=[{'label':'A','nodes':nodes(('A','B'))},{'label':'B','nodes':[{'id':'2','title':'C'}]}];self.assertRaises(ValueError,render,s,self.p)
 def test_invalid_decision(self):
  s=self.branch('decision');s['edges'][0]['label']='';self.assertRaises(ValueError,render,s,self.p)
 def test_height_limit(self):
  s=spec(names=('A','B','C','D','E'));s['max_height_pt']=100;self.assertRaises(ValueError,render,s,self.p)
 def test_unbreakable_text(self):
  s=spec(names=('A'*200,'B'));self.assertRaises(ValueError,render,s,self.p)
 def test_deterministic_and_no_overwrite(self):
  s=spec();r=self.generate(s);r2=render(s,self.p.parent/'g');self.assertEqual(r['outputs_sha256'],r2['outputs_sha256']);self.assertRaises(ValueError,render,s,self.p)

class Glossary(unittest.TestCase):
 def check(self,head):
  content=para('Glossário','Heading1')+table([row([para(head[0],'GDTableHeader'),para(head[1],'GDTableHeader')],True),row([para('A','GDTableBody'),para('B','GDTableBody')])]);
  # Use source Heading1 definition to ensure semantic section is resolved.
  from test_cell_typography import style
  x=ET.fromstring(f'<w:document xmlns:w="{URI}"><w:body>{content}</w:body></w:document>');sr=ET.fromstring(f'<w:styles xmlns:w="{URI}"><w:style w:type="paragraph" w:styleId="Heading1"><w:pPr><w:outlineLvl w:val="0"/></w:pPr></w:style>{style("GDTableHeader",18,"Arial")}{style("GDTableBody",16,"Arial")}</w:styles>');issues=[];aud.check_captions(x,{e.get(W+'styleId'):e for e in sr},lambda *a:issues.append(a),{});return {i[1] for i in issues}
 def test_canonical(self):self.assertNotIn('caption_required_missing',self.check(('Termo','Definição')))
 def test_qualified(self):
  r=self.check(('Termo','Definição no contexto da diretriz'));self.assertNotIn('caption_required_missing',r);self.assertIn('glossary_header_noncanonical',r)
 def test_other_table_not_exempt(self):self.assertIn('caption_required_missing',self.check(('Termo','Indicador')))

class Graphics(unittest.TestCase):
 def check(self,ratio=2,alt='Descrição',fmt='PNG'):
  from docx import Document
  from docx.shared import Inches
  from io import BytesIO
  with tempfile.TemporaryDirectory() as t:
   img=BytesIO();Image.new('RGB',(200,100),'white').save(img,format=fmt);img.seek(0);d=Document();shape=d.add_picture(img,width=Inches(2),height=Inches(2/ratio));shape._inline.docPr.set('descr',alt);p=Path(t)/'a.docx';d.save(p)
   with zipfile.ZipFile(p) as z:x=ET.fromstring(z.read('word/document.xml'))
   issues=[];r=aud.check_graphic_figures(p,x,lambda *a:issues.append(a));return {i[1] for i in issues},r
 def test_valid(self):self.assertEqual(self.check()[0],set())
 def test_deformed(self):self.assertIn('graphic_aspect_ratio',self.check(ratio=1)[0])
 def test_alt_missing(self):self.assertIn('graphic_alt_missing',self.check(alt='')[0])
 def test_jpeg(self):self.assertEqual(self.check(fmt='JPEG')[1]['ratios_checked'],1)
if __name__=='__main__':unittest.main()
