"""Focal tests: declared geometry only, no visual/rendering claim."""
import hashlib, json, subprocess, sys, tempfile, unittest, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from io import BytesIO
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION_START, WD_ORIENT
from docx.shared import Mm
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import audit_docx as aud
from verify_gate_evidence import inspect

class GraphicAlignment(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.p=Path(tmp.name)/'a.docx';self.d=Document()
        s=self.d.sections[0];s.page_width=Mm(210);s.page_height=Mm(297);s.left_margin=Mm(24);s.right_margin=Mm(22)
    def figure(self, p=None, width=100, distances=('0','0'), center=True):
        p=p if p is not None else self.d.add_paragraph()
        if center:p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        f=BytesIO();Image.new('RGB',(200,100),'white').save(f,format='PNG');f.seek(0)
        i=p.add_run().add_picture(f,width=Mm(width))._inline;i.docPr.set('descr','Amostra')
        for k,v in zip(('distL','distR'),distances):
            if v is None:i.attrib.pop(k,None)
            else:i.set(k,v)
        return p,i
    def check(self):
        self.d.save(self.p)
        with zipfile.ZipFile(self.p) as z:
            roots=aud.read_word_parts(z)
        issues=[];r=aud.check_figure_alignment(roots['word/document.xml'],aud.get_style_map(roots['word/styles.xml'],lambda *a:None),roots['word/styles.xml'],roots.get('word/settings.xml'),lambda *a:issues.append(a))
        self.assertFalse(r['rendered_geometry_verified']);return {i[1]:i[0] for i in issues},r
    def test_zero(self):
        self.figure();codes,r=self.check();self.assertEqual(codes,{});self.assertEqual(r['counts']['inline_distances_checked'],1)
    def test_missing(self):
        self.figure(distances=(None,None));self.assertEqual(self.check()[0]['graphic_inline_distance_unspecified'],'warning')
    def test_asymmetric(self):
        self.figure(distances=('0','114300'));codes,_=self.check();self.assertEqual(codes['graphic_inline_distance_asymmetric'],'warning');self.assertIn('graphic_inline_distance_nonzero',codes)
    def test_symmetric_nonzero(self):
        self.figure(distances=('114300','114300'));codes,_=self.check();self.assertIn('graphic_inline_distance_nonzero',codes);self.assertNotIn('graphic_inline_distance_asymmetric',codes)
    def test_direct_and_inherited_indent(self):
        p,_=self.figure();p.paragraph_format.left_indent=Mm(5);self.assertIn('graphic_paragraph_indent_asymmetric',self.check()[0])
        p.paragraph_format.left_indent=None;p.style.paragraph_format.left_indent=Mm(5);self.assertIn('graphic_paragraph_indent_asymmetric',self.check()[0])
    def test_inherited_center(self):
        p,_=self.figure(center=False,distances=(None,None));p.style.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.CENTER;self.assertIn('graphic_inline_distance_unspecified',self.check()[0])
    def test_overflow(self):
        self.figure(width=180);self.assertEqual(self.check()[0]['graphic_available_width_exceeded'],'error')
    def test_nested(self):
        self.figure(p=self.d.add_table(1,1).cell(0,0).paragraphs[0],width=180);codes,_=self.check();self.assertIn('graphic_alignment_unresolved',codes);self.assertNotIn('graphic_available_width_exceeded',codes)
    def test_columns(self):
        self.d.sections[0]._sectPr.find(qn('w:cols')).set(qn('w:num'),'2');self.figure(width=180);codes,_=self.check();self.assertIn('graphic_alignment_unresolved',codes);self.assertNotIn('graphic_available_width_exceeded',codes)
    def test_anchor(self):
        _,i=self.figure();i.tag=qn('wp:anchor');codes,_=self.check();self.assertEqual(set(codes),{'graphic_alignment_unresolved'})
    def test_noncentered(self):
        self.figure(center=False,distances=(None,None));codes,r=self.check();self.assertEqual(codes,{});self.assertIn('não identificado',r['occurrences'][0]['scope'])
    def test_sections(self):
        self.figure(width=180);s=self.d.add_section(WD_SECTION_START.NEW_PAGE);s.orientation=WD_ORIENT.LANDSCAPE;s.page_width=Mm(297);s.page_height=Mm(210);self.figure(width=180);codes,r=self.check();self.assertIn('graphic_available_width_exceeded',codes);self.assertNotIn('graphic_available_width_exceeded',r['occurrences'][1]['diagnostics']);self.assertGreater(r['occurrences'][1]['reference_width_twips'],r['occurrences'][0]['reference_width_twips'])
    def test_effect_extent(self):
        _,i=self.figure();e=OxmlElement('wp:effectExtent');e.set('l','100');i.insert(1,e);self.assertIn('graphic_alignment_unresolved',self.check()[0])
    def test_legacy_profile_unchanged(self):
        self.figure(distances=(None,None));self.d.save(self.p);old=aud.audit(self.p,'institutional-v3.6');new=aud.audit(self.p,'institutional-v3.7');self.assertNotIn('alignment',old['graphics']);self.assertIn('graphic_inline_distance_unspecified',{i['code'] for i in new['issues']})
    def test_false_visual_claim(self):
        # Use the valid bundled standard (no dependency on an external document).
        p=next((ROOT/'references/normativas').glob('*Padronizacao*'));r=aud.audit(p,'institutional-v3.7');self.assertTrue(r['ok'],r['errors']);r.update(artifact_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),auditor_version='1.3.0',gate_limits=['sem inspeção visual']);out=self.p.with_suffix('.json');out.write_text(json.dumps(r));self.assertTrue(inspect(p,out,expected_profile='institutional-v3.7')['ok']);r['graphics']['alignment']['rendered_geometry_verified']=True;out.write_text(json.dumps(r));self.assertFalse(inspect(p,out,expected_profile='institutional-v3.7')['ok'])
if __name__=='__main__':unittest.main()
