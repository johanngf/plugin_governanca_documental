"""Regressão de tipografia efetiva, sem incorporar dados institucionais reais."""
import tempfile, unittest, zipfile, sys
from pathlib import Path
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import audit_docx as aud
W=aud.W
URI=W[1:-1]

def rpr(size=None,font=None):
    return ('<w:rPr>'+('' if font is None else f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}"/>')+('' if size is None else f'<w:sz w:val="{size}"/>')+'</w:rPr>')
def style(sid,size=None,font=None,base=None,kind='paragraph',default=False,extra=''):
    return f'<w:style w:type="{kind}" w:styleId="{sid}"'+(' w:default="1"' if default else '')+'>'+f'<w:name w:val="{sid}"/>'+('' if base is None else f'<w:basedOn w:val="{base}"/>')+rpr(size,font)+extra+'</w:style>'
def para(text,sid=None,runprops='',paragraphprops=''):
    return '<w:p><w:pPr>'+('' if sid is None else f'<w:pStyle w:val="{sid}"/>')+paragraphprops+'</w:pPr><w:r>'+runprops+f'<w:t>{text}</w:t></w:r></w:p>'
def row(cells,header=False):
    return '<w:tr>'+('<w:trPr><w:tblHeader/></w:trPr>' if header else '')+''.join('<w:tc>'+p+'</w:tc>' for p in cells)+'</w:tr>'
def table(rows,styleid=None):
    return '<w:tbl><w:tblPr>'+('' if styleid is None else f'<w:tblStyle w:val="{styleid}"/>')+'</w:tblPr>'+''.join(rows)+'</w:tbl>'
class CellTypography(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'sample.docx'
    def fixture(self, value=None, body=None, styles='', table_style=None, extra_table='', label=None):
        val=para('0.5','ConteudoComponente') if value is None else value
        cover=table([row([para('Finalidade','RotuloComponente'),para('Nota','ConteudoComponente')]),row([label or para('Versão','RotuloComponente'),val]),row([para('Data de referência','RotuloComponente'),para('24/11','ConteudoComponente')])],table_style)
        data=table([row([para('Item','TabelaCabecalho'),para('Valor','TabelaCabecalho')],True),row([para('A','TabelaCorpo'),body if body is not None else para('B','TabelaCorpo')])])
        s=style('Normal',20,'Arial',default=True)+style('Heading1',31,'Calibri')+style('Heading2',24,'Calibri')+style('Heading3',21,'Calibri')+style('RotuloComponente',18,'Arial')+style('ConteudoComponente',17,'Arial')+style('TabelaCabecalho',18,'Arial')+style('TabelaCorpo',16,'Arial')+styles
        with zipfile.ZipFile(self.path,'w') as z:
            z.writestr('word/styles.xml',f'<w:styles xmlns:w="{URI}">{s}</w:styles>')
            z.writestr('word/document.xml',f'<w:document xmlns:w="{URI}"><w:body>{cover}{data}{extra_table}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr></w:body></w:document>')
        return aud.audit(self.path,'institutional-v3.6')
    def errors(self,r): return [i for i in r['issues'] if i['severity']=='error' and i['code'].startswith('cell_')]
    def test_correct_roles(self):
        r=self.fixture();self.assertEqual(self.errors(r),[]);self.assertEqual(r['cell_typography']['runs_checked_by_role'],{'label':3,'value':3,'header':2,'body':2})
    def test_lost_formatting_inherits_normal(self):
        r=self.fixture(value=para('0.5'));self.assertEqual(len(self.errors(r)),1);self.assertIn('10 pt; esperado 8.5 pt',self.errors(r)[0]['message'])
    def test_local_override(self):
        r=self.fixture(value=para('0.5','ConteudoComponente',rpr(24)));self.assertIn('12 pt',self.errors(r)[0]['message'])
    def test_body_wrong_size(self):
        r=self.fixture(body=para('B','TabelaCorpo',rpr(20)));self.assertIn('esperado 8 pt',self.errors(r)[0]['message'])
    def test_character_style(self):
        r=self.fixture(value=para('0.5','ConteudoComponente','<w:rPr><w:rStyle w:val="Large"/></w:rPr>'),styles=style('Large',24,kind='character'));self.assertIn('12 pt',self.errors(r)[0]['message'])
    def test_style_inheritance(self):
        r=self.fixture(value=para('0.5','Child'),styles=style('Child',base='ConteudoComponente'));self.assertEqual(self.errors(r),[])
    def test_partial_font_override(self):
        r=self.fixture(value=para('abc','ConteudoComponente','<w:rPr><w:rFonts w:ascii="Calibri"/></w:rPr>'));self.assertEqual(self.errors(r)[0]['code'],'cell_effective_font_name')
    def test_paragraph_mark_not_run_format(self):
        r=self.fixture(value=para('0.5',paragraphprops=rpr(17,'Arial')));self.assertIn('10 pt',self.errors(r)[0]['message'])
    def test_conditional_table_unknown(self):
        r=self.fixture(value=para('0.5'),table_style='Conditional',styles=style('Conditional',kind='table',extra='<w:tblStylePr w:type="firstRow">'+rpr(17)+'</w:tblStylePr>'));self.assertEqual(self.errors(r),[]);self.assertGreater(r['cell_typography']['unresolved_runs'],0)
    def test_unknown_component_does_not_guess_body(self):
        r=self.fixture(extra_table=table([row([para('Example',runprops=rpr(17,'Arial'))])]))
        self.assertEqual(self.errors(r),[]);self.assertEqual(r['cell_typography']['tables_with_unclassified_content'],1)
    def test_role_context_beats_wrong_style(self):
        r=self.fixture(value=para('0.5','TabelaCorpo'));self.assertIn('cell_style_role_mismatch',[i['code'] for i in self.errors(r)])
    def test_unresolved_character_style(self):
        r=self.fixture(value=para('0.5','ConteudoComponente','<w:rPr><w:rStyle w:val="Missing"/></w:rPr>'));self.assertEqual(self.errors(r),[]);self.assertGreater(r['cell_typography']['unresolved_runs'],0)
    def test_direct_values_valid_even_without_named_style(self):
        r=self.fixture(value=para('0.5',runprops=rpr(17,'Arial')));self.assertEqual(self.errors(r),[])
