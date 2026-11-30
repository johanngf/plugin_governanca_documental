"""rc.4: explicit roles, independent of measured typography."""
import unittest
from test_cell_typography import CellTypography as _CellTypography,para,style,table,row,rpr

class SemanticComponentTests(unittest.TestCase):
    setUp=_CellTypography.setUp
    fixture=_CellTypography.fixture
    errors=_CellTypography.errors
    def explicit(self,content,styles='',standalone=False):
        extra=content if standalone else table([row([content])])
        return self.fixture(extra_table=extra,styles=styles)
    def test_label_and_value_same_cell(self):
        s=style('GDComponentLabel',18,'Arial')+style('GDComponentContent',17,'Arial')
        r=self.explicit(para('Regra','GDComponentLabel', '<w:rPr><w:b/></w:rPr>')+para('Texto','GDComponentContent'),s)
        self.assertEqual(self.errors(r),[]); self.assertEqual(r['cell_typography']['tables_with_unclassified_content'],0)
    def test_bad_highlight_size(self):
        s=style('GDComponentLabel',18,'Arial')+style('GDComponentContent',17,'Arial')
        r=self.explicit(para('Regra','GDComponentLabel')+para('Texto','GDComponentContent',rpr(18,'Arial')),s)
        self.assertIn('cell_effective_font_size',[i['code'] for i in self.errors(r)])
    def test_highlight_label_wrong_weight(self):
        s=style('GDComponentLabel',18,'Arial')+style('GDComponentContent',17,'Arial')
        r=self.explicit(para('Regra','GDComponentLabel','<w:rPr><w:b w:val="0"/></w:rPr>')+para('Texto','GDComponentContent'),s)
        self.assertIn('cell_effective_font_weight',[i['code'] for i in self.errors(r)])
    def test_unknown_content_not_inferred(self):
        r=self.explicit(para('Regra','GDComponentLabel')+para('Texto',runprops=rpr(17,'Arial')),style('GDComponentLabel',18,'Arial'))
        self.assertEqual(r['cell_typography']['tables_with_unclassified_content'],1)
    def test_diagram_wrong_font(self):
        r=self.explicit(para('A → B','GDTextDiagram',rpr(17,'Arial')),style('GDTextDiagram',17,'Courier New'))
        self.assertIn('cell_effective_font_name',[i['code'] for i in self.errors(r)])
    def test_code_correct_standalone(self):
        r=self.explicit(para('git status','GDCodeBlock'),style('GDCodeBlock',17,'Courier New'),True)
        self.assertEqual(self.errors(r),[]);self.assertEqual(r['cell_typography']['runs_checked_by_role']['code'],1)
    def test_code_wrong_standalone(self):
        r=self.explicit(para('git status','GDCodeBlock',rpr(20,'Arial')),style('GDCodeBlock',17,'Courier New'),True)
        self.assertIn('cell_effective_font_size',[i['code'] for i in self.errors(r)])
    def test_monospace_without_role_not_classified(self):
        r=self.explicit(para('A → B',runprops=rpr(17,'Courier New')))
        self.assertEqual(r['cell_typography']['tables_with_unclassified_content'],1)
    def test_diagram_bold(self):
        r=self.explicit(para('A → B','GDTextDiagram','<w:rPr><w:b/></w:rPr>'),style('GDTextDiagram',17,'Courier New'))
        self.assertIn('cell_effective_font_weight',[i['code'] for i in self.errors(r)])
    def test_caption(self):
        r=self.explicit(para('Figura 1','GDCaption',rpr(20,'Arial')),style('GDCaption',16,'Arial'),True)
        self.assertIn('cell_effective_font_size',[i['code'] for i in self.errors(r)])

del _CellTypography
