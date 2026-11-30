"""Regressões focais: ordem interna de pPr e afastamento H-08."""
import unittest
import test_audit_docx as helper
from test_audit_docx import document, W, mod
import xml.etree.ElementTree as ET

class TestRC5Formal(unittest.TestCase):
    def test_internal_order_bad(self):
        root=ET.fromstring(document())
        p=root.find(mod.W+'body/'+mod.W+'p')
        pp=p.find(mod.W+'pPr'); pp.insert(0,ET.Element(mod.W+'sectPr'))
        a=helper.TestAuditDocx(); a.setUp()
        try:
            result=a.audit(document_xml=ET.tostring(root,encoding='unicode'))
            self.assertIn('paragraph_properties_internal_order',a.codes(result))
        finally:a.doCleanups()
    def test_order_good(self):
        root=ET.fromstring(document()); pp=root.find(mod.W+'body/'+mod.W+'p/'+mod.W+'pPr')
        pp.append(ET.Element(mod.W+'rPr')); pp.append(ET.Element(mod.W+'sectPr'))
        a=helper.TestAuditDocx();a.setUp()
        try:self.assertNotIn('paragraph_properties_internal_order',a.codes(a.audit(document_xml=ET.tostring(root,encoding='unicode'))))
        finally:a.doCleanups()
    def test_duplicate(self):
        root=ET.fromstring(document()); pp=root.find(mod.W+'body/'+mod.W+'p/'+mod.W+'pPr'); pp.append(ET.Element(mod.W+'pStyle'))
        a=helper.TestAuditDocx();a.setUp()
        try:self.assertIn('paragraph_properties_internal_duplicate',a.codes(a.audit(document_xml=ET.tostring(root,encoding='unicode'))))
        finally:a.doCleanups()
    def cover(self,sep='',before='240',extra=''):
        xml=f'''<w:document xmlns:w="{W}"><w:body><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Finalidade</w:t></w:r></w:p></w:tc></w:tr><w:tr><w:tc><w:p><w:r><w:t>Escopo</w:t></w:r></w:p></w:tc></w:tr></w:tbl>{sep}<w:tbl>{extra}<w:tr><w:tc><w:p><w:pPr><w:spacing w:before="{before}"/></w:pPr><w:r><w:t>Natureza do material</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>'''
        issues=[];mod.check_cover_component_spacing(ET.fromstring(xml),{},lambda *a:issues.append(a));return issues
    def test_inside(self):self.assertEqual(self.cover()[0][1],'cover_spacing_inside_component')
    def test_external(self):self.assertEqual(self.cover(sep='<w:p/>',before='0'),[])
    def test_floating_not_inferred(self):self.assertEqual(self.cover(extra='<w:tblPr><w:tblpPr/></w:tblPr>'),[])

# helper is used directly, not a new test case
