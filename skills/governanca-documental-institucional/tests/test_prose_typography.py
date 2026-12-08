"""Section 8.1: effective prose properties, role exclusions and strict evidence."""
import hashlib, json, sys, tempfile, unittest, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import audit_docx as aud
from verify_gate_evidence import inspect
W=aud.W

class ProseTypography(unittest.TestCase):
    def setUp(self):
        self.root=ET.Element(W+'document'); self.body=ET.SubElement(self.root,W+'body')
        self.sroot=ET.Element(W+'styles'); self.styles={}; self.issues=[]
        self.style('Normal', default=True, jc='both', line='276', lineRule='auto')
    def style(self,sid,default=False,base=None,**props):
        st=ET.SubElement(self.sroot,W+'style',{W+'type':'paragraph',W+'styleId':sid});self.styles[sid]=st
        if default:st.set(W+'default','1')
        if base:ET.SubElement(st,W+'basedOn',{W+'val':base})
        pp=ET.SubElement(st,W+'pPr');self.props(pp,**props);return pp
    def props(self,pp,jc=None,line=None,lineRule=None,indent=None,level=None,num=False,bidi=False):
        if num:ET.SubElement(ET.SubElement(pp,W+'numPr'),W+'numId',{W+'val':'1'})
        if bidi:ET.SubElement(pp,W+'bidi')
        if line is not None or lineRule is not None:
            ET.SubElement(pp,W+'spacing',{W+k:str(v) for k,v in [('line',line),('lineRule',lineRule)] if v is not None})
        if indent is not None:ET.SubElement(pp,W+'ind',{W+k:str(v) for k,v in indent.items()})
        if jc is not None:ET.SubElement(pp,W+'jc',{W+'val':jc})
        if level is not None:ET.SubElement(pp,W+'outlineLvl',{W+'val':str(level)})
    def p(self,sid=None,text='Texto corrido de teste.',**props):
        p=ET.SubElement(self.body,W+'p');pp=ET.SubElement(p,W+'pPr')
        if sid:ET.SubElement(pp,W+'pStyle',{W+'val':sid})
        self.props(pp,**props);ET.SubElement(ET.SubElement(p,W+'r'),W+'t').text=text;return p
    def check(self,cover=False):
        self.issues=[];return aud.check_prose_typography(self.root,self.styles,self.sroot,{},lambda *x:self.issues.append(x),cover)
    def codes(self):return [x[1] for x in self.issues]
    def test_default_style(self):self.p();self.assertEqual(self.check()['conform'],1)
    def test_inherited_body(self):
        self.style('GDBody',base='Normal');self.p('GDBody');x=self.check()['occurrences'][0];self.assertEqual(x['status'],'conform');self.assertEqual(x['properties'][0]['origin'],'style:Normal')
    def test_direct_override(self):self.p(jc='left');self.assertEqual(self.check()['error'],1);self.assertIn('prose_alignment_mismatch',self.codes())
    def test_default_alignment_left(self):
        pp=self.styles['Normal'].find(W+'pPr');pp.remove(pp.find(W+'jc'));self.p();self.assertEqual(self.check()['error'],1);self.assertIn('prose_alignment_mismatch',self.codes())
    def test_doc_defaults(self):
        pp=self.styles['Normal'].find(W+'pPr');pp.clear();defaults=ET.SubElement(ET.SubElement(ET.SubElement(self.sroot,W+'docDefaults'),W+'pPrDefault'),W+'pPr');self.props(defaults,jc='both',line=276,lineRule='auto');self.p();self.assertEqual(self.check()['conform'],1)
    def test_direct_corrects_inherited(self):
        self.styles['Normal'].find(W+'pPr/'+W+'jc').set(W+'val','left');self.p(jc='both');self.assertEqual(self.check()['conform'],1)
    def test_indent(self):self.p(indent={'firstLine':120});self.assertEqual(self.check()['error'],1);self.assertIn('prose_first_line_indent_mismatch',self.codes())
    def test_hanging(self):self.p(indent={'hanging':120});self.assertEqual(self.check()['error'],1);self.assertIn('prose_first_line_indent_mismatch',self.codes())
    def test_char_indent(self):self.p(indent={'firstLineChars':100});self.assertEqual(self.check()['error'],1)
    def test_zero_indent(self):self.p(indent={'firstLine':0});self.assertEqual(self.check()['conform'],1)
    def test_competing_indent_units(self):self.p(indent={'firstLine':0,'hangingChars':100});self.assertEqual(self.check()['unresolved'],1)
    def test_wrong_line(self):self.p(line=240);self.assertEqual(self.check()['error'],1);self.assertIn('prose_line_spacing_mismatch',self.codes())
    def test_wrong_line_rule(self):self.p(line=276,lineRule='exact');self.assertEqual(self.check()['error'],1)
    def test_invalid_line_value(self):self.p(line='foo');self.assertEqual(self.check()['unresolved'],1)
    def test_nonprose_roles(self):
        for sid in ('GDCaption','ListBullet','GDReference','GDComponentLabel','GDCodeBlock','TOCLevel1'):
            self.style(sid,base='Normal');self.p(sid,jc='left')
        self.assertEqual(self.check()['examined'],0)
    def test_inherited_numbering(self):self.style('GDBody',base='Normal',num=True);self.p('GDBody',jc='left');self.assertEqual(self.check()['examined'],0)
    def test_unknown_style(self):self.style('Unknown',base='Normal');self.p('Unknown',jc='left');self.assertEqual(self.check()['unresolved'],1)
    def test_broken_chain(self):self.style('GDBody',base='Missing');self.p('GDBody');self.assertEqual(self.check()['unresolved'],1)
    def test_cycle(self):self.style('GDBody',base='GDBody');self.p('GDBody');self.assertEqual(self.check()['unresolved'],1)
    def test_front_matter_and_reference(self):
        self.p(text='Capa',jc='center');self.style('Heading1',level=0);self.p('Heading1','1 Finalidade');self.p();self.p('Heading1','Referências');self.p(jc='left');self.assertEqual(self.check(True)['conform'],1)
    def test_missing_main_body(self):self.p(jc='center');self.assertEqual(self.check(True)['unresolved'],1);self.assertIn('prose_main_flow_unresolved',self.codes())
    def test_form_field(self):self.p(text='Produto: ____',jc='left');self.assertEqual(self.check()['unresolved'],1)
    def test_manual_list(self):self.p(text='1. Etapa',jc='left');self.assertEqual(self.check()['unresolved'],1)
    def test_rendered_never_claimed(self):self.p();self.assertIs(self.check()['rendered_typography_verified'],False)
    def test_cells_excluded(self):
        t=ET.SubElement(self.body,W+'tbl');p=ET.SubElement(ET.SubElement(ET.SubElement(t,W+'tr'),W+'tc'),W+'p');ET.SubElement(ET.SubElement(p,W+'r'),W+'t').text='célula';self.assertEqual(self.check()['examined'],0)
    def test_default_bidi_unresolved(self):
        pp=self.styles['Normal'].find(W+'pPr');pp.remove(pp.find(W+'jc'));self.p(bidi=True);self.assertEqual(self.check()['unresolved'],1)
    def test_history_and_strict_evidence(self):
        self.p();sect=ET.SubElement(self.body,W+'sectPr');ET.SubElement(sect,W+'pgSz',{W+'w':'11906',W+'h':'16838'});ET.SubElement(sect,W+'pgMar',{W+'left':'1361',W+'right':'1247',W+'top':'1247',W+'bottom':'1134'})
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'a.docx';r=Path(tmp)/'audit.json'
            # Valid role typography so only evidence checks can fail.
            rp=ET.SubElement(self.styles['Normal'],W+'rPr');ET.SubElement(rp,W+'rFonts',{W+'ascii':'Arial'});ET.SubElement(rp,W+'sz',{W+'val':'20'})
            with zipfile.ZipFile(f,'w') as z:z.writestr('word/document.xml',ET.tostring(self.root));z.writestr('word/styles.xml',ET.tostring(self.sroot))
            self.assertNotIn('prose_typography',aud.audit(f,'institutional-v3.7'))
            d=aud.audit(f,'institutional-v3.8');self.assertTrue(d['ok'],d['issues']);d.update(artifact_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),auditor_version='1.5.0',gate_limits=['partial']);r.write_text(json.dumps(d));self.assertTrue(inspect(f,r,expected_profile='institutional-v3.8')['ok'])
            orig=d.pop('prose_typography');r.write_text(json.dumps(d));self.assertFalse(inspect(f,r,expected_profile='institutional-v3.8')['ok'])
            d['prose_typography']=orig;orig['rendered_typography_verified']=True;r.write_text(json.dumps(d));self.assertFalse(inspect(f,r,expected_profile='institutional-v3.8')['ok'])
            orig['rendered_typography_verified']=False;orig['conform']=999;r.write_text(json.dumps(d));self.assertFalse(inspect(f,r,expected_profile='institutional-v3.8')['ok'])
if __name__=='__main__':unittest.main()
