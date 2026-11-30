"""Verificação focal das matrizes das quatro fontes candidatas; não substitui gate semântico."""
import re, unittest, zipfile, xml.etree.ElementTree as ET
from pathlib import Path
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
ROOT=Path(__file__).resolve().parents[1]
def text(e):return ''.join(t.text or '' for t in e.iter(W+'t'))
def style(e):
 p=e.find(W+'pPr/'+W+'pStyle');return p.get(W+'val') if p is not None else None
class MatrixSources(unittest.TestCase):
 def test_four_sources(self):
  self.assertEqual(len(list((ROOT/'references/normativas').glob('*.docx'))),4)
 def test_each_matrix(self):
  for p in sorted((ROOT/'references/normativas').glob('*.docx')):
   with self.subTest(source=p.name):
    with zipfile.ZipFile(p) as z: x=ET.fromstring(z.read('word/document.xml'))
    b=list(x.find(W+'body')); indices=[i for i,e in enumerate(b) if e.tag==W+'p' and style(e)=='Heading1' and re.fullmatch(r'\d+ Matriz de consolidação',text(e))]
    self.assertEqual(len(indices),1);i=indices[0];h,explanation,caption,table,following=b[i:i+5];n=int(text(h).split()[0]);self.assertIn('seções de origem',text(explanation));self.assertEqual(style(caption),'GDCaption');self.assertTrue(any('SEQ Tabela' in f.get(W+'instr','') for f in caption.iter(W+'fldSimple')));self.assertEqual(table.tag,W+'tbl');self.assertEqual(style(following),'Heading1');self.assertEqual(text(following),f'{n+1} Controle de Revisão')
    rows=table.findall(W+'tr');self.assertEqual([text(c) for c in rows[0].findall(W+'tc')],['Dimensão','Síntese','Referência']);self.assertGreaterEqual(len(rows),3)
    for row in rows[1:]:
     cells=row.findall(W+'tc');self.assertEqual(len(cells),3);self.assertTrue(all(text(c).strip() for c in cells));self.assertTrue(text(cells[-1]).startswith('§'))
    anchor=h.find(W+'bookmarkStart').get(W+'name');self.assertEqual(sum(1 for e in x.iter(W+'hyperlink') if e.get(W+'anchor')==anchor),1)
if __name__=='__main__':unittest.main()
