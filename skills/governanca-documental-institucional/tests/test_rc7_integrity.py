"""Regressões focais de cobertura: linha mesclada e destino REF de legenda."""
import unittest
import xml.etree.ElementTree as ET
import test_captions
from test_cell_typography import aud, W, URI, para, row, table

class TestRC7Integrity(unittest.TestCase):
    def merged(self,before='240',span='2',label='Natureza do material'):
        metadata=row([para('Finalidade'),para('Nota')])+row([para('Escopo'),para('Teste')])
        label_para=para(label,'GDComponentLabel',paragraphprops=f'<w:spacing w:before="{before}"/>')
        content_para=para('Conteúdo','GDComponentContent')
        merged=f'<w:tr><w:tc><w:tcPr><w:gridSpan w:val="{span}"/></w:tcPr>{label_para}{content_para}</w:tc></w:tr>'
        root=ET.fromstring(f'<w:document xmlns:w="{URI}"><w:body>{table([metadata,merged])}</w:body></w:document>')
        issues=[];aud.check_cover_component_spacing(root,{},lambda *a:issues.append(a));return {(i[0],i[1]) for i in issues}
    def test_merged_internal_spacing(self):
        self.assertIn(('error','cover_spacing_inside_component'),self.merged())
    def test_merged_no_internal_spacing_unresolved(self):
        self.assertEqual(self.merged(before='0'),{('warning','cover_spacing_merged_unresolved')})
    def test_unrelated_row(self):
        self.assertEqual(self.merged(label='Observação'),set())
    def test_partial_span_not_full_width(self):
        self.assertEqual(self.merged(span='1'),set())
    def refs(self,mode):
        helper=test_captions.Captions();cap=helper.cap();prefix='<w:r><w:t xml:space="preserve">Tabela </w:t></w:r>';num='<w:fldSimple w:instr="SEQ Tabela"><w:r><w:t>1</w:t></w:r></w:fldSimple>';title='<w:r><w:t xml:space="preserve"> — Componentes</w:t></w:r>'
        start='<w:bookmarkStart w:id="7" w:name="dest"/>';end='<w:bookmarkEnd w:id="7"/>'
        if mode=='label': cap=cap.replace(prefix,start+prefix+end)
        elif mode=='number':cap=cap.replace(num,start+num+end)
        elif mode=='whole':cap=cap.replace(prefix+num+title,start+prefix+num+title+end)
        elif mode=='label_number':cap=cap.replace(prefix+num,start+prefix+num+end)
        elif mode=='title':cap=cap.replace(title,'<w:r><w:t xml:space="preserve"> — </w:t></w:r>'+start+'<w:r><w:t>Componentes</w:t></w:r>'+end)
        elif mode=='general':cap+=f'<w:p>{start}<w:r><w:t>Outro destino</w:t></w:r>{end}</w:p>'
        ref='<w:p><w:fldSimple w:instr="REF dest \\h"><w:r><w:t>Resultado</w:t></w:r></w:fldSimple></w:p>'
        if mode=='general':
            # avoid introducing text between table and caption
            cap,other=cap.split('</w:p>',1);content=cap+'</w:p>'+helper.tbl()+other+ref
        else: content=cap+helper.tbl()+ref
        return helper.check(content)[0]
    def test_label_only(self):self.assertIn('caption_ref_incomplete_target',self.refs('label'))
    def test_number_only(self):self.assertEqual(self.refs('number'),set())
    def test_whole_caption(self):self.assertEqual(self.refs('whole'),set())
    def test_label_number(self):self.assertEqual(self.refs('label_number'),set())
    def test_title_only(self):self.assertEqual(self.refs('title'),set())
    def test_general_bookmark(self):self.assertEqual(self.refs('general'),set())
