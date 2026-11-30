"""Caption association and fields: synthetic isolated OOXML fixtures."""
import unittest,xml.etree.ElementTree as ET
from test_cell_typography import aud,W,URI,para,table,row,style

class Captions(unittest.TestCase):
 def check(self,content):
  root=ET.fromstring(f'<w:document xmlns:w="{URI}"><w:body>{content}</w:body></w:document>')
  sr=ET.fromstring(f'<w:styles xmlns:w="{URI}">{style("GDTableHeader",18,"Arial")}{style("GDTableBody",16,"Arial")}{style("GDComponentLabel",18,"Arial")}{style("GDComponentContent",17,"Arial")}{style("GDCodeBlock",17,"Courier New")}{style("GDTextDiagram",17,"Courier New")}{style("GDCaption",16,"Arial")}</w:styles>')
  styles={x.get(W+'styleId'):x for x in sr};issues=[];bm={x.get(W+'name'):[] for x in root.iter(W+'bookmarkStart')};result=aud.check_captions(root,styles,lambda *a:issues.append(a),bm)
  return {i[1] for i in issues if i[0]=='error'},result,{i[1] for i in issues if i[0]=='warning'}
 def tbl(self):return table([row([para('Item','GDTableHeader'),para('Valor','GDTableHeader')],True),row([para('A','GDTableBody'),para('B','GDTableBody')])])
 def cap(self,n=1,k='Tabela',field=True,title='Componentes',seq=None,align=None,space='60'):
  align=align or ('left' if k=='Tabela' else 'center'); pos='after' if k=='Tabela' else 'before';num=f'<w:fldSimple w:instr="SEQ {seq or k}"><w:r><w:t>{n}</w:t></w:r></w:fldSimple>' if field else f'<w:r><w:t>{n}</w:t></w:r>'
  return f'<w:p><w:pPr><w:pStyle w:val="GDCaption"/><w:spacing w:{pos}="{space}"/><w:jc w:val="{align}"/></w:pPr><w:r><w:t xml:space="preserve">{k} </w:t></w:r>{num}<w:r><w:t xml:space="preserve"> — {title}</w:t></w:r></w:p>'
 def fig(self):return para('A → B','GDTextDiagram')
 def test_valid_table(self):self.assertEqual(self.check(self.cap()+self.tbl())[0],set())
 def test_missing(self):self.assertIn('caption_required_missing',self.check(self.tbl())[0])
 def test_duplicate(self):self.assertIn('caption_number_duplicate',self.check(self.cap()+self.tbl()+self.cap()+self.tbl())[0])
 def test_out_of_sequence(self):self.assertIn('caption_number_out_of_sequence',self.check(self.cap(3)+self.tbl())[0])
 def test_independent_sequences(self):self.assertEqual(self.check(self.cap()+self.tbl()+self.fig()+self.cap(k='Figura'))[0],set())
 def test_orphan(self):self.assertIn('caption_orphan_or_wrong_position',self.check(self.cap())[0])
 def test_wrong_position(self):self.assertIn('caption_orphan_or_wrong_position',self.check(self.tbl()+self.cap())[0])
 def test_static_number(self):self.assertIn('caption_seq_invalid',self.check(self.cap(field=False)+self.tbl())[0])
 def test_wrong_sequence(self):self.assertIn('caption_seq_invalid',self.check(self.cap(seq='Figura')+self.tbl())[0])
 def test_title_missing(self):self.assertIn('caption_title_invalid',self.check(self.cap(title='')+self.tbl())[0])
 def test_ref_missing(self):self.assertIn('ref_missing_bookmark',self.check('<w:p><w:fldSimple w:instr="REF absent"><w:r><w:t>1</w:t></w:r></w:fldSimple></w:p>')[0])
 def test_exempt(self):
  t=table([row([para('Natureza','GDComponentLabel')+para('Texto','GDComponentContent')])]);self.assertEqual(self.check(t)[0],set())
 def test_unknown(self):self.assertIn('caption_component_unresolved',self.check(table([row([para('Texto')])]))[2])
 def test_wrong_alignment_spacing(self):self.assertTrue({'caption_alignment','caption_spacing'}<=self.check(self.cap(align='center',space='0')+self.tbl())[0])
 def test_figure_required(self):self.assertIn('caption_required_missing',self.check('<w:p><w:r><w:drawing/></w:r></w:p>')[0])
