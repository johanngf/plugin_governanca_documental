"""3.8: deterministic declared spacing; not a rendered-layout test."""
import sys, unittest, xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import audit_docx as aud
W=aud.W
class VerticalSpacing(unittest.TestCase):
    def setUp(self):
        self.root=ET.Element(W+'document'); self.body=ET.SubElement(self.root,W+'body'); self.styles_root=ET.Element(W+'styles'); self.styles={};self.issues=[];self.kinds={};self.caps={};self.assoc={}
        for sid,before,after in [('Normal',0,90),('Figure',120,0),('GDCaption',60,120),('GDSource',60,120),('GDCaptionAbove',120,60),('GDAfterTable',120,90)]:self.style(sid,before,after,base='Normal' if sid=='GDAfterTable' else None)
    def style(self,sid,before=None,after=None,base=None,context=False):
        st=ET.SubElement(self.styles_root,W+'style',{W+'styleId':sid,W+'type':'paragraph'});self.styles[sid]=st
        if sid=='Normal':st.set(W+'default','1')
        if base:ET.SubElement(st,W+'basedOn',{W+'val':base})
        pp=ET.SubElement(st,W+'pPr');sp=ET.SubElement(pp,W+'spacing')
        for k,v in [('before',before),('after',after)]:
            if v is not None:sp.set(W+k,str(v))
        if context:ET.SubElement(pp,W+'contextualSpacing')
        return pp
    def p(self,sid='Normal',text='Texto',before=None,after=None):
        p=ET.SubElement(self.body,W+'p');pp=ET.SubElement(p,W+'pPr');ET.SubElement(pp,W+'pStyle',{W+'val':sid});sp=ET.SubElement(pp,W+'spacing')
        for k,v in [('before',before),('after',after)]:
            if v is not None:sp.set(W+k,str(v))
        if text:ET.SubElement(ET.SubElement(p,W+'r'),W+'t').text=text
        return p
    def figure(self,after=None,before=None):
        i=len(self.body);self.kinds[i]='figure';return self.p('Figure','',before=before,after=after)
    def caption(self,component,upper=False,before=None,after=None):
        i=len(self.body);p=self.p('GDCaptionAbove' if upper else 'GDCaption','Tabela 1 — X' if upper else 'Figura 1 — X',before,after);self.caps[i]=(p,[]);self.assoc[component]=[i];return p
    def table(self):
        i=len(self.body);self.kinds[i]='table';return ET.SubElement(self.body,W+'tbl')
    def run_check(self):
        return aud.check_vertical_spacing(self.root,self.styles,self.styles_root,{'kinds':self.kinds,'caps':self.caps,'associations':self.assoc},lambda *x:self.issues.append(x))
    def status(self):return [x['status'] for x in self.run_check()['occurrences']]
    def test_preferred_figure(self):self.p();self.figure();self.caption(1);self.p();self.assertEqual(self.status(),['conform']*3)
    def test_compatible_two_sides(self):self.figure(after=60);self.caption(0);self.assertEqual(self.status(),['conform'])
    def test_excessive_figure(self):self.figure(after=240);self.caption(0);self.assertEqual(self.status(),['error'])
    def test_caption_zero_with_figure_spacing(self):self.figure(after=60);self.caption(0,before=0);self.assertEqual(self.status(),['conform'])
    def test_inherited(self):self.style('Figure',base='Derived');self.style('Derived',120,60);self.figure();self.caption(0);self.assertEqual(self.status(),['conform'])
    def test_auto_unresolved(self):p=self.figure();p.find(W+'pPr/'+W+'spacing').set(W+'afterAutospacing','1');self.caption(0);self.assertEqual(self.status(),['unresolved'])
    def test_line_unresolved(self):p=self.figure();p.find(W+'pPr/'+W+'spacing').set(W+'afterLines','100');self.caption(0);self.assertEqual(self.status(),['unresolved'])
    def test_table_no_source(self):self.p();self.caption(2,True);self.table();self.p('GDAfterTable');self.assertEqual(self.status(),['conform']*3)
    def test_table_no_source_missing_spacing(self):self.caption(1,True);self.table();self.p();self.assertEqual(self.status(),['conform','error'])
    def test_table_source(self):self.caption(1,True);self.table();self.p('GDSource','Fonte: dados fictícios');self.p();self.assertEqual(self.status(),['conform']*3)
    def test_note_then_prose(self):self.figure();self.caption(0,after=60);self.p('GDSource','Fonte: dados fictícios');self.p();self.assertEqual(self.status(),['conform']*3)
    def test_consecutive_tables_unresolved(self):self.table();self.table();self.assertEqual(self.status(),['unresolved'])
    def test_title_precedence(self):pp=self.style('Heading3',160,50);ET.SubElement(pp,W+'outlineLvl',{W+'val':'2'});self.p('Heading3');self.figure(before=0);self.caption(1);self.assertEqual(self.status(),['conform','conform'])
    def test_title_precedence_failure(self):pp=self.style('Heading3',160,50);ET.SubElement(pp,W+'outlineLvl',{W+'val':'2'});self.p('Heading3');self.figure();self.caption(1);self.assertEqual(self.status(),['error','conform'])
    def test_empty_between(self):self.figure();self.p(text='');self.caption(0);self.assertEqual(self.status(),['unresolved','unresolved'])
    def test_same_style_contextual(self):self.style('Figure',120,120,context=True);self.figure();self.figure();self.assertEqual(self.status(),['error'])
    def test_artificial_separator(self):self.figure();self.p(text='',after=240);self.caption(0);self.assertEqual(self.status(),['error','error'])
    def test_repeated_source_not_independent_block(self):self.table();self.p('GDSource','Fonte: A',after=0);self.p('GDSource','Fonte: B',before=0);self.p();self.assertEqual(self.status(),['conform','conform'])
    def test_rendered_never_claimed(self):self.figure();self.caption(0);self.assertIs(self.run_check()['rendered_spacing_verified'],False)
if __name__=='__main__':unittest.main()
