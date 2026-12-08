#!/usr/bin/env python3
"""Auditoria determinística e PARCIAL de DOCX/OOXML.

Não substitui gate semântico, inspeção visual, validação integral XSD,
interpretação de templates nem testes no ambiente consumidor (Word/Word Web).
Não modifica o arquivo de entrada.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import posixpath
import struct
import sys
import zipfile
import xml.etree.ElementTree as ET

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'

# Identidades técnicas estáveis; aliases são compatibilidade de entrada/evidência histórica.
TECHNICAL_PROFILES = ('none', 'institutional-r1', 'institutional-r2', 'institutional-r3', 'institutional-r4', 'institutional-r5')
PROFILE_ALIASES = dict(zip(('institutional-v3.4', 'institutional-v3.5', 'institutional-v3.6', 'institutional-v3.7', 'institutional-v3.8'), TECHNICAL_PROFILES[1:]))
SUPPORTED_PROFILES = TECHNICAL_PROFILES + tuple(PROFILE_ALIASES)


def resolve_profile(profile):
    if not isinstance(profile, str) or profile not in SUPPORTED_PROFILES:
        raise ValueError('Perfil técnico ausente ou não suportado: ' + repr(profile))
    return PROFILE_ALIASES.get(profile, profile)


# CT_TblPrBase (ECMA-376/ISO 29500): ver fontes em docs/NOTAS_TECNICAS.md.
TBLPR_SEQUENCE = ('tblStyle', 'tblpPr', 'tblOverlap', 'bidiVisual',
    'tblStyleRowBandSize', 'tblStyleColBandSize', 'tblW', 'jc',
    'tblCellSpacing', 'tblInd', 'tblBorders', 'shd', 'tblLayout',
    'tblCellMar', 'tblLook', 'tblPrChange')
TBLPR_RANK = {name: index for index, name in enumerate(TBLPR_SEQUENCE)}
# Ordem relativa de CT_PPr, conforme CT_PPr de python-docx; não é validação XSD.
PPR_RANK = {name: i for i, name in enumerate('pStyle keepNext keepLines pageBreakBefore framePr widowControl numPr suppressLineNumbers pBdr shd tabs suppressAutoHyphens kinsoku wordWrap overflowPunct topLinePunct autoSpaceDE autoSpaceDN bidi adjustRightInd snapToGrid spacing ind contextualSpacing mirrorIndents suppressOverlap jc textDirection textAlignment textboxTightWrap outlineLvl divId cnfStyle rPr sectPr pPrChange'.split())}
# Papel -> fonte e tamanho em pontos, parâmetros dos perfis técnicos institucionais.
ROLE_STYLES = {'Normal': ('Arial', 10), 'Heading1': ('Calibri', 15.5),
               'Heading2': ('Calibri', 12), 'Heading3': ('Calibri', 10.5)}


def local(tag):
    return tag.rsplit('}', 1)[-1]


def text_of(node):
    return ''.join(el.text or '' for el in node.iter(W+'t')).strip()


def read_word_parts(z):
    roots = {}
    for name in z.namelist():
        if name.endswith('.xml') and name.startswith('word/'):
            roots[name] = ET.fromstring(z.read(name))
    if 'word/document.xml' not in roots:
        raise ValueError('word/document.xml ausente')
    return roots


def get_style_map(root, report):
    by_id = collections.defaultdict(list)
    if root is None:
        report('error', 'styles_missing', 'word/styles.xml ausente', 'word/styles.xml')
        return {}
    for s in root.findall(W+'style'):
        sid = s.get(W+'styleId')
        if sid:
            by_id[sid].append(s)
    for sid, arr in sorted(by_id.items()):
        if len(arr) > 1:
            report('error', 'duplicate_style_id',
                   f'Identificador de estilo {sid!r} definido {len(arr)} vezes', 'word/styles.xml')
    return {sid: arr[0] for sid, arr in by_id.items()}


def style_outline(styles, sid, seen=None):
    seen = seen or set()
    if sid in seen or sid not in styles:
        return None
    s = styles[sid]
    ppr = s.find(W+'pPr')
    if ppr is not None:
        el = ppr.find(W+'outlineLvl')
        if el is not None and el.get(W+'val') is not None:
            return int(el.get(W+'val'))
    b = s.find(W+'basedOn')
    if b is not None and b.get(W+'val'):
        return style_outline(styles, b.get(W+'val'), seen | {sid})
    return None


def font_theme(roots):
    root = roots.get('word/theme/theme1.xml')
    if root is None:
        return {}
    result = {}
    for tag, key in [('majorFont', 'major'), ('minorFont', 'minor')]:
        node = next(root.iter(A+tag), None)
        latin = node.find(A+'latin') if node is not None else None
        if latin is not None:
            result[key] = latin.get('typeface')
    return result


def effective_prop(styles, sid, prop):
    seen = set()
    while sid and sid not in seen and sid in styles:
        seen.add(sid)
        s = styles[sid]
        rpr = s.find(W+'rPr')
        if rpr is not None and rpr.find(W+prop) is not None:
            return rpr.find(W+prop)
        base = s.find(W+'basedOn')
        sid = base.get(W+'val') if base is not None else None
    return None


def check_typography(styles, roots, report):
    theme = font_theme(roots)
    for sid, (font, pt) in ROLE_STYLES.items():
        if sid not in styles:
            report('warning', 'role_style_absent', f'Estilo {sid} ausente; verificar template', 'word/styles.xml')
            continue
        rfonts = effective_prop(styles, sid, 'rFonts')
        sz = effective_prop(styles, sid, 'sz')
        if sz is None or sz.get(W+'val') is None:
            report('warning', 'font_size_unresolved', f'{sid}: tamanho não resolvido', 'word/styles.xml')
        else:
            actual = float(sz.get(W+'val')) / 2
            if abs(actual-pt) > .01:
                report('error', 'role_font_size', f'{sid}: {actual:g} pt; esperado {pt:g} pt', 'word/styles.xml')
        if rfonts is None:
            report('warning', 'font_unresolved', f'{sid}: fonte não resolvida', 'word/styles.xml')
            continue
        ascii_name = rfonts.get(W+'ascii') or rfonts.get(W+'hAnsi')
        themed = rfonts.get(W+'asciiTheme') or rfonts.get(W+'hAnsiTheme')
        theme_key = 'major' if themed and themed.startswith('major') else 'minor' if themed and themed.startswith('minor') else None
        theme_name = theme.get(theme_key) if theme_key else None
        if theme_name and theme_name.casefold() != font.casefold():
            report('error', 'role_font_theme', f'{sid}: tema resolve {theme_name!r}; esperado {font!r}', 'word/theme/theme1.xml')
        if ascii_name and ascii_name.casefold() != font.casefold():
            # Quando existem duas fontes conflitantes, não inventar qual será exibida.
            severity = 'warning' if theme_name and theme_name.casefold() == font.casefold() else 'error'
            report(severity, 'role_font_name', f'{sid}: fonte direta {ascii_name!r}; esperado {font!r}', 'word/styles.xml')
        if not ascii_name and not theme_name:
            report('warning', 'font_unresolved', f'{sid}: fonte não resolvida (tema não encontrado)', 'word/styles.xml')


# Section 7: roles in cells; classification does not depend on actual font size.
CELL_ROLES = {'label': ('Arial', 9), 'value': ('Arial', 8.5),
              'header': ('Arial', 9), 'body': ('Arial', 8),
              'code': ('Courier New', 8.5), 'diagram': ('Courier New', 8.5),
              'caption': ('Arial', 8)}


def cell_style_role(styles, sid):
    import unicodedata
    aliases = {'rotulocomponente':'label', 'componentlabel':'label',
               'conteudocomponente':'value', 'componentcontent':'value',
               'cabecalhotabela':'header', 'tabelacabecalho':'header', 'tableheader':'header',
               'corpotabela':'body', 'tabelacorpo':'body', 'tablebody':'body',
               'gdcomponentlabel':'label', 'gdcomponentcontent':'value',
               'gdtableheader':'header', 'gdtablebody':'body',
               'gdcodeblock':'code', 'gdtextdiagram':'diagram', 'gdcaption':'caption', 'caption':'caption',
               'blocotecnico':'code', 'blocotecnicopreformatado':'code', 'diagramatextual':'diagram', 'legenda':'caption'}
    seen=set()
    while sid and sid not in seen and sid in styles:
        seen.add(sid); style=styles[sid]
        name=style.find(W+'name')
        for value in (sid, name.get(W+'val','') if name is not None else ''):
            key=''.join(c for c in unicodedata.normalize('NFKD',value.casefold()) if c.isascii() and c.isalnum())
            if key in aliases: return aliases[key]
        base=style.find(W+'basedOn'); sid=base.get(W+'val') if base is not None else None
    return None


def check_cell_typography(styles, roots, report):
    """Conservative Latin-script resolution; not a complete Word cascade.

    Cover context and explicitly marked header rows take precedence over style names.
    Unknown table/numbering/complex-script properties remain warnings, not guessed errors.
    Paragraph-mark rPr does not format ordinary existing text runs.
    """
    import unicodedata
    root=roots['word/document.xml']; sr=roots.get('word/styles.xml')
    defaults=sr.find(W+'docDefaults/'+W+'rPrDefault/'+W+'rPr') if sr is not None else None
    theme=font_theme(roots)
    default_p=next((k for k,v in styles.items() if v.get(W+'type')=='paragraph' and v.get(W+'default') in ('1','true','on')),None)
    default_t=next((k for k,v in styles.items() if v.get(W+'type')=='table' and v.get(W+'default') in ('1','true','on')),None)
    def child_val(node,path):
        x=node.find(path) if node is not None else None
        return x.get(W+'val') if x is not None else None
    def chain(sid):
        nodes=[]; seen=set()
        while sid:
            if sid in seen or sid not in styles: return nodes,False
            seen.add(sid); s=styles[sid]; nodes.append(s)
            sid=child_val(s,W+'basedOn')
        return nodes,True
    def font_slot(rpr,slot):
        f=rpr.find(W+'rFonts') if rpr is not None else None
        if f is None: return None,False
        t=f.get(W+slot+'Theme')
        if t is not None:
            k='major' if t.startswith('major') else 'minor' if t.startswith('minor') else None
            return theme.get(k),True
        v=f.get(W+slot)
        return v,v is not None
    def resolve(layers, prop, slot=None):
        for rpr in layers:
            if rpr is None: continue
            if prop=='font':
                value,found=font_slot(rpr,slot)
                if found: return value
            else:
                e=rpr.find(W+prop)
                if e is not None: return e.get(W+'val')
        return None
    def on(e): return e is not None and e.get(W+'val','1').lower() not in ('0','false','off')
    body=root.find(W+'body'); cover=None
    for t in (body.findall(W+'tbl') if body is not None else [])[:3]:
        labs=[' '.join(text_of(c[0]).casefold().split()) for r in t.findall(W+'tr') if (c:=r.findall(W+'tc'))]
        if sum(x in labs for x in ('finalidade','escopo','versão','situação','responsável pelo documento','autoria'))>=2 and all(len(r.findall(W+'tc'))==2 for r in t.findall(W+'tr')):
            cover=t;break
    checked=collections.Counter(); unresolved=0; unknown_tables=0
    used_paragraph_styles={child_val(p,W+'pPr/'+W+'pStyle') for p in root.iter(W+'p')}
    for sid,style in styles.items():
        # The stock Word Caption style may exist unused in the template; only assess it if applied.
        if sid=='Caption' and sid not in used_paragraph_styles: continue
        role=cell_style_role(styles,sid)
        if not role or style.get(W+'type')!='paragraph': continue
        layers,complete=chain(sid)
        if not complete: continue
        props=[x.find(W+'rPr') for x in layers]+[defaults]
        expected_font,expected_pt=CELL_ROLES[role]
        declared_size=resolve(props,'sz')
        try: actual_pt=int(declared_size)/2
        except (TypeError,ValueError): actual_pt=None
        fonts=[resolve(props,'font',slot) for slot in ('ascii','hAnsi')]
        if (actual_pt is not None and actual_pt!=expected_pt) or any(f and f.casefold()!=expected_font.casefold() for f in fonts):
            report('warning','cell_role_style_definition',f'Estilo {sid}: definição diverge do papel {role}; conferir aplicação efetiva e corrigir na origem','word/styles.xml')
    tables=list(root.iter(W+'tbl'))
    actual_tables=len(tables)
    # Direct paragraphs outside tables: only explicit semantic roles are classified.
    # Keep an independent list of paragraphs; do not modify the source document.
    for p in (body.findall(W+'p') if body is not None else []):
        if text_of(p) and cell_style_role(styles,child_val(p,W+'pPr/'+W+'pStyle')):
            virtual=ET.Element(W+'tbl'); row=ET.SubElement(virtual,W+'tr'); cell=ET.SubElement(row,W+'tc');cell.append(p);tables.append(virtual)
    for ti,t in enumerate(tables,1):
        rows=t.findall(W+'tr'); hdr=[on(r.find(W+'trPr/'+W+'tblHeader')) for r in rows]
        table_style=child_val(t,W+'tblPr/'+W+'tblStyle') or default_t
        tchain,tcomplete=chain(table_style)
        # Do not guess conditional formatting from banding, table look, merged cells, etc.
        table_props=[rp for st in tchain for rp in st.iter(W+'rPr')]
        # Conditional styles affect only the properties they actually declare.
        uncertain_size=not tcomplete or any(rp.find(W+'sz') is not None for rp in table_props)
        uncertain_font=not tcomplete or any(rp.find(W+'rFonts') is not None for rp in table_props)
        header_paragraphs=[p for c in rows[0].findall(W+'tc') for p in c.findall(W+'p') if text_of(p)] if rows else []
        named_header=bool(header_paragraphs and all(cell_style_role(styles,child_val(p,W+'pPr/'+W+'pStyle'))=='header' for p in header_paragraphs))
        ordinary=any(hdr) or named_header
        any_unknown=False; groups=collections.defaultdict(set)
        # In a one-column explicitly labeled highlight, require identifiable roles;
        # missing/ambiguous style remains unresolved (not inferred from typography).
        component_paragraphs=[p for row in rows for c in row.findall(W+'tc') for p in c.findall(W+'p') if text_of(p)]
        component_roles=[cell_style_role(styles,child_val(p,W+'pPr/'+W+'pStyle')) for p in component_paragraphs]
        # An explicit label alone with no classified content is a real coverage gap.
        if ti<=actual_tables and not ordinary and t is not cover and component_roles and component_roles[0]=='label' and len(component_roles)>1 and any(x is None for x in component_roles[1:]):
            any_unknown=True
        for ri,r in enumerate(rows,1):
            cells=r.findall(W+'tc')
            for ci,c in enumerate(cells,1):
                context=('label' if ci==1 else 'value') if t is cover else ('header' if hdr[ri-1] or (ri==1 and named_header) else 'body') if ordinary else None
                if any(text_of(ch) for ch in c if ch.tag not in (W+'p',W+'tcPr',W+'tbl')):
                    any_unknown=True
                for pi,p in enumerate(c.findall(W+'p'),1):
                    if not text_of(p): continue
                    ps=child_val(p,W+'pPr/'+W+'pStyle') or default_p
                    named=cell_style_role(styles,ps); role=context or named
                    loc=f'Tabela {ti}, linha {ri}, célula {ci}, parágrafo {pi}' if ti<=actual_tables else f'Componente autônomo {ti-actual_tables}'
                    if t is cover: loc+=f' ({text_of(cells[0])[:60]})'
                    if not role:
                        any_unknown=True; continue
                    if named and context and named!=context:
                        report('error','cell_style_role_mismatch',f'{loc}: estilo de papel {named}, esperado {context}','word/document.xml')
                    groups[role].add(ps or '(padrão não resolvido)')
                    pcl,pcok=chain(ps)
                    for runi,run in enumerate(p.iter(W+'r'),1):
                        tx=text_of(run)
                        if not tx: continue
                        checked[role]+=1
                        rp=run.find(W+'rPr'); cs=child_val(rp,W+'rStyle'); ccl,ccok=chain(cs)
                        # Resolve direct run > character style > paragraph style > document defaults.
                        char_layers=[s.find(W+'rPr') for s in ccl]
                        para_layers=[s.find(W+'rPr') for s in pcl]
                        high=[rp]+char_layers+para_layers
                        numbered=p.find(W+'pPr/'+W+'numPr') is not None or any(s.find(W+'pPr/'+W+'numPr') is not None for s in pcl)
                        complex_text=any(unicodedata.bidirectional(ch) in ('R','AL','AN') or '\u2e80'<=ch<='\ud7ff' for ch in tx)
                        force_complex=any(on(x.find(W+'cs')) or on(x.find(W+'rtl')) for x in high if x is not None)
                        font,pt=CELL_ROLES[role]; issues=[]
                        def effective(prop,slot=None):
                            def declares(layer):
                                return font_slot(layer,slot)[1] if prop=='font' else layer is not None and layer.find(W+prop) is not None
                            if complex_text or force_complex: return None
                            if declares(rp): return resolve([rp],prop,slot)
                            if not ccok: return None
                            if any(declares(x) for x in char_layers): return resolve(char_layers,prop,slot)
                            if not pcok or numbered: return None
                            uncertain=uncertain_font if prop=='font' else uncertain_size
                            # Explicit, resolved paragraph styles are higher precedence than table styles.
                            # For default paragraph style with table conditional properties, defer to visual review.
                            if uncertain and (not ps or ps==default_p): return None
                            if any(declares(x) for x in para_layers): return resolve(para_layers,prop,slot)
                            if uncertain: return None
                            return resolve([defaults],prop,slot)
                        size=effective('sz')
                        try: actual=int(size)/2
                        except (ValueError,TypeError): actual=None
                        if actual is None: issues.append('tamanho')
                        elif actual!=pt: report('error','cell_effective_font_size',f'{loc}, trecho {runi}, papel {role}: {actual:g} pt; esperado {pt:g} pt','word/document.xml')
                        slots=set('ascii' if ord(ch)<128 else 'hAnsi' for ch in tx if ch.strip())
                        for slot in sorted(slots):
                            actual_font=effective('font',slot)
                            if not actual_font: issues.append('fonte '+slot)
                            elif actual_font.casefold()!=font.casefold(): report('error','cell_effective_font_name',f'{loc}, trecho {runi}, papel {role}: fonte {actual_font}; esperado {font} ({slot})','word/document.xml')
                        # Weight: explicit direct formatting is authoritative. Style toggles can be
                        # ambiguous in inherited/conditional chains, so do not guess.
                        if named and role in ('label','header','code','diagram','caption'):
                            bold_direct=rp.find(W+'b') if rp is not None else None
                            expected_bold=role in ('label','header')
                            if bold_direct is not None:
                                actual_bold=on(bold_direct)
                            else:
                                b_layers=[x.find(W+'b') for x in char_layers+para_layers+[defaults] if x is not None and x.find(W+'b') is not None]
                                conditional_bold=not tcomplete or any(x.find(W+'b') is not None for x in table_props)
                                actual_bold=on(b_layers[0]) if ccok and pcok and not conditional_bold and len(b_layers)==1 else None
                            if actual_bold is not None and actual_bold!=expected_bold:
                                report('error','cell_effective_font_weight',f'{loc}, trecho {runi}, papel {role}: peso divergente do papel explícito','word/document.xml')
                        if issues:
                            unresolved+=1;report('warning','cell_typography_unresolved',f'{loc}, trecho {runi}: verificar '+', '.join(issues)+'; resolução parcial','word/document.xml')
        for role,ids in groups.items():
            if len(ids)>1:report('warning','cell_role_styles_inconsistent',f'Tabela {ti}, papel {role}: estilos distintos {", ".join(sorted(ids))}; verificar equivalência/justificativa','word/document.xml')
        if any_unknown:
            unknown_tables+=1;report('warning','cell_role_unresolved',f'Tabela {ti}: há conteúdo sem papel visual reconhecido (p.ex. caixa de destaque, código ou tabela sem cabeçalho identificado); verificar manualmente','word/document.xml')
    return {'runs_checked_by_role':dict(checked),'unresolved_runs':unresolved,'tables_with_unclassified_content':unknown_tables,'limits':'Fonte e tamanho de texto latino em células e componentes autônomos explicitamente classificados; peso apenas quando resolvido sem ambiguidade para rótulo, cabeçalho, código, diagrama e legenda. Não resolve integralmente estilos condicionais, numeração, scripts complexos, conteúdo aninhado, peso, cor ou layout. Advertências exigem inspeção; não implicam aprovação integral.'}


def inspect_fields(root, report, bookmarks, page_map):
    # Cada campo complexo é um bloco begin...separator...end; caches são texto visível
    # entre separator e end. Campos simples são inspecionados separadamente.
    fields=[]
    # Campos complexos podem atravessar vários parágrafos (ex.: TOC com PAGEREF
    # aninhados). A pilha, portanto, cobre a parte inteira, não cada parágrafo.
    stack=[]
    for el in root.iter():
        if el.tag == W+'fldChar':
            typ = el.get(W+'fldCharType')
            if typ == 'begin':
                stack.append({'instr':'', 'cache':'', 'sep':False})
            elif typ == 'separate':
                if not stack:
                    report('error', 'field_unbalanced', 'Separador de campo sem início', 'word/document.xml')
                else:
                    stack[-1]['sep'] = True
            elif typ == 'end':
                if not stack:
                    report('error', 'field_unbalanced', 'Fim de campo sem início', 'word/document.xml')
                else:
                    fields.append(stack.pop())
        elif el.tag == W+'instrText' and stack and el.text:
            stack[-1]['instr'] += el.text
        elif el.tag == W+'t' and stack and stack[-1]['sep'] and el.text:
            stack[-1]['cache'] += el.text
    if stack:
        report('error', 'field_unbalanced', f'{len(stack)} campo(s) sem encerramento em word/document.xml', 'word/document.xml')
    for el in root.iter(W+'fldSimple'):
        fields.append({'instr':el.get(W+'instr') or '', 'cache': text_of(el), 'sep': True})
    n_pageref=0
    n_toc=0
    checked=0
    for f in fields:
        instr=f['instr'].strip()
        if re.search(r'\bTOC\b', instr, re.I):
            n_toc+=1
        m=re.search(r'\bPAGEREF\s+([^\s\\]+)', instr, re.I)
        if not m:
            continue
        n_pageref+=1
        bookmark=m.group(1).strip('"')
        if bookmark not in bookmarks:
            report('error', 'pageref_missing_bookmark', f'PAGEREF aponta para {bookmark!r} inexistente', 'word/document.xml')
            continue
        cache=f['cache'].strip()
        if bookmark in page_map:
            expected=str(page_map[bookmark])
            checked+=1
            if cache != expected:
                report('error', 'pageref_cache_mismatch',
                       f'PAGEREF {bookmark!r}: cache={cache!r}, página conferida={expected!r}', 'word/document.xml')
        elif not cache:
            report('warning', 'pageref_cache_empty', f'PAGEREF {bookmark!r} sem resultado armazenado', 'word/document.xml')
    if n_pageref and not page_map:
        report('warning', 'pageref_cache_not_verified',
               f'{n_pageref} PAGEREF(s) encontrados; caches não comparados com páginas renderizadas (forneça --bookmark-pages)', 'word/document.xml')
    elif n_pageref and checked < n_pageref:
        report('warning', 'pageref_cache_partially_verified',
               f'{checked}/{n_pageref} PAGEREF(s) comparados com mapa externo de páginas', 'word/document.xml')
    if n_pageref and not n_toc:
        report('warning', 'toc_not_detected',
               'Sumário possivelmente manual: ausência de campo TOC não comprova desconformidade; validar atualização e navegação', 'word/document.xml')
    if n_toc:
        report('warning', 'toc_update_not_tested',
               'Campo TOC presente; atualização real e navegação no editor não verificadas pelo auditor', 'word/document.xml')
    return {'pageref': n_pageref, 'toc': n_toc, 'cache_checked': checked}


def check_cover_roles(root, report):
    """Verificação limitada à tabela de metadados da capa padronizada.

    Não tenta inferir identidade humana, autenticar autoria ou reconhecer
    templates alternativos. Para outros modelos, revisar o gate manualmente.
    """
    body = root.find(W + 'body')
    tables = body.findall(W + 'tbl') if body is not None else []
    # A primeira tabela de metadados costuma conter Finalidade/Escopo/Versão.
    # Excluímos tabelas do corpo para reduzir falsos positivos.
    chosen = None
    for table in tables[:3]:
        labels = []
        for tr in table.findall(W + 'tr'):
            cells = tr.findall(W + 'tc')
            if cells:
                labels.append(' '.join(text_of(cells[0]).casefold().split()))
        if any(x in labels for x in ('finalidade', 'escopo', 'versão', 'situação')):
            chosen = table
            break
    found = {}
    if chosen is not None:
        for index, tr in enumerate(chosen.findall(W + 'tr')):
            cells = tr.findall(W + 'tc')
            if len(cells) < 2:
                continue
            label = ' '.join(text_of(cells[0]).casefold().split())
            for key, expected in [('responsavel', 'responsável pelo documento'),
                                  ('autoria', 'autoria')]:
                if label == expected:
                    found.setdefault(key, []).append((index, bool(''.join(text_of(c) for c in cells[1:]).strip())))
    present = {key: len(found.get(key, [])) == 1 for key in ('responsavel','autoria')}
    separate = (all(present.values()) and
                found['responsavel'][0][0] != found['autoria'][0][0])
    values_present = all(present.values()) and all(found[k][0][1] for k in ('responsavel','autoria'))
    if chosen is None:
        report('error','cover_metadata_table_not_found',
               'Não foi identificada a tabela de metadados da capa padronizada; revisar manualmente o template aplicável',
               'word/document.xml')
    for key, title in [('responsavel','Responsável pelo documento'),('autoria','Autoria')]:
        if not present[key]:
            report('error','cover_role_missing',
                   f'Capa padronizada: campo separado {title!r} ausente ou duplicado',
                   'word/document.xml')
        elif not found[key][0][1]:
            report('error','cover_role_value_blank',
                   f'Capa padronizada: campo {title!r} sem valor; explicitar não informado quando for o caso',
                   'word/document.xml')
    if all(present.values()) and not separate:
        report('error','cover_roles_not_separate',
               'Responsável pelo documento e Autoria precisam ser campos separados na capa',
               'word/document.xml')
    return {'checked':True, 'method':'cover_metadata_table_first_three',
            'metadata_table_found':chosen is not None,
            'responsavel_present':present['responsavel'],
            'autoria_present':present['autoria'],
            'separate_fields':separate,
            'values_present':bool(values_present),
            'limits':'Confere presença e separação de rótulos na tabela padronizada; não verifica atribuição intelectual real, aprovação ou templates excepcionais.'}


def check_cover_component_spacing(root, styles, report):
    """Detecta os padrões específicos H-08/H-09; não mede distâncias renderizadas.

    Tabelas de capa reconhecidas, adjacentes ou com linha mesclada de
    largura total, com Natureza do material e espaço interno de 12 pt.
    Outras composições requerem inspeção manual da distância efetiva.
    """
    body=root.find(W+'body')
    if body is None: return
    children=list(body)
    for i,t in enumerate(children[:12]):
        if t.tag!=W+'tbl': continue
        labels=[' '.join(text_of(c[0]).casefold().split()) for r in t.findall(W+'tr') if (c:=r.findall(W+'tc'))]
        if sum(x in labels for x in ('finalidade','escopo','versão','situação','responsável pelo documento','autoria'))<2: continue
        # H-09: editor pode fundir os componentes em uma tabela única.
        # Detectar somente linha de largura total com rótulo inequívoco e
        # afastamento de 12 pt aplicado internamente, não uma célula ordinária.
        rows=t.findall(W+'tr')
        grid=t.find(W+'tblGrid')
        columns=len(grid.findall(W+'gridCol')) if grid is not None else max((len(r.findall(W+'tc')) for r in rows),default=0)
        for ri,row in enumerate(rows[1:],start=2):
            cells=row.findall(W+'tc')
            if len(cells)!=1 or columns<2: continue
            cell=cells[0]; span=cell.find(W+'tcPr/'+W+'gridSpan')
            if span is None or span.get(W+'val')!=str(columns): continue
            first=cell.find(W+'p')
            if first is None or text_of(first).casefold().strip()!='natureza do material': continue
            sp=first.find(W+'pPr/'+W+'spacing')
            if sp is not None and sp.get(W+'before')=='240' and sp.get(W+'beforeAutospacing','0') in ('0','false','off') and sp.get(W+'beforeLines') is None:
                report('error','cover_spacing_inside_component',f'Capa: linha mesclada {ri} da tabela de metadados contém Natureza do material com 12 pt antes do rótulo internamente; não constitui afastamento externo entre componentes. Conferir layout renderizado.','word/document.xml')
            else:
                report('warning','cover_spacing_merged_unresolved',f'Capa: linha mesclada {ri} contém Natureza do material; conferir afastamento efetivo de 12 pt entre componentes.','word/document.xml')
        if i+1>=len(children): return
        nxt=children[i+1]
        if nxt.tag!=W+'tbl': return
        if any(x.find(W+'tblPr/'+W+'tblpPr') is not None or x.find(W+'tblPr/'+W+'tblCellSpacing') is not None for x in (t,nxt)): return
        # A estrutura de duas tabelas adjacentes é o caso verificável;
        # estilos de tabela não resolvidos podem fornecer layout adicional.
        if any(x.find(W+'tblPr/'+W+'tblStyle') is not None for x in (t,nxt)): return
        first=next(nxt.iter(W+'p'),None)
        if first is None or text_of(first).casefold().strip()!='natureza do material': return
        sp=first.find(W+'pPr/'+W+'spacing')
        if sp is not None and sp.get(W+'before')=='240' and sp.get(W+'beforeAutospacing','0') in ('0','false','off') and sp.get(W+'beforeLines') is None:
            report('error','cover_spacing_inside_component', 'Capa: 12 pt antes do rótulo dentro da tabela Natureza do material, adjacente à tabela de metadados; não constitui afastamento externo entre componentes. Conferir layout renderizado.', 'word/document.xml')
        return


def check_a4_sections(root, report):
    """A4 por seção efetiva; 2 twips de tolerância apenas para arredondamento.
    Não infere aprovação da orientação a partir dos bytes. Tabelas: somente
    grades/medidas fixas de primeiro nível, sem posicionamento flutuante.
    """
    part='word/document.xml'
    body=root.find(W+'body')
    if body is None:
        report('error','page_section_missing','Corpo/ seção ausente',part); return
    section_blocks=[]; pending=[]
    for child in body:
        if child.tag==W+'sectPr':
            section_blocks.append((child,pending)); pending=[]
        else:
            pending.append(child)
            if child.tag==W+'p':
                sect=child.find(W+'pPr/'+W+'sectPr')
                if sect is not None:
                    section_blocks.append((sect,pending)); pending=[]
    if not section_blocks or body[-1].tag!=W+'sectPr':
        report('error','page_section_missing','Propriedades da seção final ausentes',part)
    for i,(sect,blocks) in enumerate(section_blocks,1):
        pg=sect.find(W+'pgSz')
        if pg is None:
            report('error','page_size_unknown',f'Seção {i}: pgSz ausente',part); continue
        try:
            w=int(pg.get(W+'w','0')); h=int(pg.get(W+'h','0'))
        except ValueError:
            report('error','page_size_not_a4',f'Seção {i}: dimensões inválidas',part); continue
        orient=pg.get(W+'orient','portrait')
        portrait=abs(w-11906)<=2 and abs(h-16838)<=2
        landscape=abs(w-16838)<=2 and abs(h-11906)<=2
        if not (portrait or landscape):
            report('error','page_size_not_a4',f'Seção {i}: {w} × {h} twips; esperado A4 (11906 × 16838 ou inverso)',part)
        elif (portrait and orient!='portrait') or (landscape and orient!='landscape'):
            report('error','page_orientation_mismatch',f'Seção {i}: dimensões {w} × {h} incompatíveis com orientação {orient!r}',part)
        mar=sect.find(W+'pgMar')
        if mar is None: continue
        try:
            usable=w-int(mar.get(W+'left'))-int(mar.get(W+'right'))-int(mar.get(W+'gutter','0'))
        except (ValueError,TypeError): continue
        if usable<=0: continue
        # Não extrapola para tabelas aninhadas, autofit, multicolunas ou flutuantes.
        cols=sect.find(W+'cols')
        if cols is not None and (cols.get(W+'num','1')!='1' or len(cols)>0): continue
        for table in (x for x in blocks if x.tag==W+'tbl'):
            pr=table.find(W+'tblPr')
            if pr is None or pr.find(W+'tblpPr') is not None: continue
            layout=pr.find(W+'tblLayout')
            if layout is None or layout.get(W+'type')!='fixed': continue
            widths=[]
            tw=pr.find(W+'tblW')
            try:
                if tw is not None and tw.get(W+'type')=='dxa': widths.append(int(tw.get(W+'w')))
                grid=table.findall(W+'tblGrid/'+W+'gridCol')
                if grid: widths.append(sum(int(c.get(W+'w')) for c in grid))
                ind=pr.find(W+'tblInd')
                offset=int(ind.get(W+'w','0')) if ind is not None and ind.get(W+'type')=='dxa' else 0
            except (ValueError,TypeError): continue
            # Conclusão conservadora: todas as medidas disponíveis excedem a largura.
            if widths and min(widths)+max(offset,0)>usable+2:
                report('error','table_width_exceeds_section',f'Seção {i}: tabela fixa {min(widths)} twips excede área útil {usable} twips (recuo {offset})',part)



def check_captions(root, styles, report, bookmarks, vertical_context=None):
    """Body-level component association and supported SEQ/REF fields; no Word field update.

    Classify from explicit semantic roles, header markers, or recognized front/end matter.
    Unknown or nested composition is not guessed. Figure diagrams are optional but checked if captioned.
    """
    body=root.find(W+'body')
    if body is None: return {}
    part='word/document.xml'
    def val(node, path):
        e=node.find(path); return e.get(W+'val','') if e is not None else ''
    def role(p): return cell_style_role(styles,val(p,W+'pPr/'+W+'pStyle'))
    def fields(node):
        stack=[]; out=[]
        for e in node.iter():
            if e.tag==W+'fldSimple': out.append((e.get(W+'instr','').strip(),text_of(e).strip()))
            elif e.tag==W+'fldChar':
                k=e.get(W+'fldCharType')
                if k=='begin': stack.append(['','',False])
                elif stack and k=='separate': stack[-1][2]=True
                elif stack and k=='end':
                    f=stack.pop();out.append((f[0].strip(),f[1].strip()))
            elif stack and e.tag==W+'instrText': stack[-1][0]+=e.text or ''
            elif stack and e.tag==W+'t' and stack[-1][2]: stack[-1][1]+=e.text or ''
        return out
    def table_kind(t, heading):
        rows=t.findall(W+'tr')
        if not rows:return 'unknown'
        head=[text_of(c).strip().casefold() for c in rows[0].findall(W+'tc')]
        allp=[p for r in rows for c in r.findall(W+'tc') for p in c.findall(W+'p') if text_of(p).strip()]
        roles=[role(p) for p in allp]
        labels=[text_of(r.find(W+'tc')).strip().casefold() for r in rows if r.find(W+'tc') is not None]
        if len(head)==2 and head[0] in ('finalidade','escopo','versão','situação','responsável pelo documento','autoria') and sum(x in labels for x in ('finalidade','escopo','versão','situação','responsável pelo documento','autoria'))>=2 and all(len(r.findall(W+'tc'))==2 for r in rows):return 'exempt'
        # Recognize the semantic glossary, not every table under its heading.
        # A qualified definition header is still a glossary; report the literal
        # header variance separately rather than requiring a spurious caption.
        if (heading=='glossário' and len(head)==2 and head[0]=='termo'
            and re.fullmatch(r'definição(?: (?:no|na|do|da|de|para|em) .+)?',head[1])
            and len(rows)>=2 and all(len(r.findall(W+'tc'))==2 for r in rows)):
            if head[1]!='definição':
                report('warning','glossary_header_noncanonical','Glossário reconhecido; cabeçalho qualificado difere do rótulo padronizado Definição (seção 12). Conferir a nomenclatura.',part)
            return 'exempt' 
        if head==['versão','data','descrição'] and heading=='controle de revisão':return 'exempt'
        if 'diagram' in roles and all(r in ('diagram','label') for r in roles):return 'optional_figure'
        if roles and all(r in ('label','value','code','diagram') for r in roles):return 'exempt'
        hp=[p for c in rows[0].findall(W+'tc') for p in c.findall(W+'p') if text_of(p).strip()]
        if hp and (all(role(p)=='header' for p in hp) or rows[0].find(W+'trPr/'+W+'tblHeader') is not None or 'body' in roles):return 'table'
        return 'unknown'
    nodes=list(body); kinds={}; caps={}; heading=''; stats=collections.Counter()
    for i,n in enumerate(nodes):
        if n.tag==W+'p':
            sid=val(n,W+'pPr/'+W+'pStyle')
            level=style_outline(styles,sid)
            if level is not None and level<=8: heading=re.sub(r'^\d+(?:\.\d+)*\s+','',text_of(n).strip()).casefold()
            fs=fields(n); seq=[(x,y) for x,y in fs if re.match(r'^SEQ\s+',x,re.I)]
            if role(n)=='caption' or seq or (vertical_context is not None and vertical_role(styles,sid)=='caption'):
                # GDCaption can also be used for non-numbered source/notes, not treated as captions.
                if seq or re.match(r'^\s*(Tabela|Figura)\b',text_of(n),re.I): caps[i]=(n,seq)
            if n.find('.//'+W+'drawing') is not None or n.find('.//'+W+'pict') is not None:kinds[i]='figure'
            elif role(n)=='diagram':kinds[i]='optional_figure'
        elif n.tag==W+'tbl':kinds[i]=table_kind(n,heading)
    def neighbor(i,step):
        j=i+step
        while 0<=j<len(nodes) and nodes[j].tag==W+'p' and not text_of(nodes[j]).strip() and j not in kinds and nodes[j].find(W+'pPr/'+W+'sectPr') is None and nodes[j].find('.//'+W+'br') is None:j+=step
        return j
    associations=collections.defaultdict(list); counts=collections.Counter(); seen=set()
    for i,(p,seq) in caps.items():
        tx=text_of(p).strip(); m=re.fullmatch(r'(Tabela|Figura)\s+(\d+)\s+[—–-]\s+(.+)',tx,re.I|re.S)
        if not m:
            report('error','caption_title_invalid',f'Legenda sem identificação e título válidos: {tx[:90]}',part);continue
        kind=m.group(1).casefold(); num=int(m.group(2));counts[kind]+=1;stats[kind]+=1
        if role(p)!='caption' and not (vertical_context is not None and vertical_role(styles,val(p,W+'pPr/'+W+'pStyle'))=='caption'):report('error','caption_role_missing',f'{tx[:80]}: estilo semântico de legenda não identificado',part)
        if len(seq)!=1 or not re.fullmatch(r'SEQ\s+'+kind+r'(?:\s+\\\*\s+ARABIC)?',seq[0][0],re.I):
            report('error','caption_seq_invalid',f'{tx[:80]}: esperado um campo SEQ {m.group(1)} em sequência contínua',part)
        elif seq[0][1]!=str(num):report('error','caption_seq_cache_mismatch',f'{tx[:80]}: resultado armazenado do SEQ diverge da identificação',part)
        if (kind,num) in seen:report('error','caption_number_duplicate',f'Número duplicado em {kind}: {num}',part)
        seen.add((kind,num))
        if num!=counts[kind]:report('error','caption_number_out_of_sequence',f'{tx[:80]}: esperado número {counts[kind]} na sequência {kind}',part)
        # Inspect resolved paragraph properties from direct formatting then the style chain.
        layers=[p.find(W+'pPr')]; sid=val(p,W+'pPr/'+W+'pStyle'); visited=set()
        while sid and sid in styles and sid not in visited:
            visited.add(sid); st=styles[sid];layers.append(st.find(W+'pPr'));sid=val(st,W+'basedOn')
        def pp_prop(tag, attr):
            for layer in layers:
                e=layer.find(W+tag) if layer is not None else None
                if e is not None and e.get(W+attr) is not None:return e.get(W+attr)
            return None
        alignment=pp_prop('jc','val'); wanted='left' if kind=='tabela' else 'center'
        if alignment is not None and alignment!=wanted:report('error','caption_alignment',f'{tx[:80]}: alinhamento {alignment}; esperado {wanted}',part)
        elif alignment is None:report('warning','caption_alignment_unresolved',f'{tx[:80]}: alinhamento não resolvido',part)
        distance=pp_prop('spacing','after' if kind=='tabela' else 'before')
        if vertical_context is None and distance is not None and distance!='60':report('error','caption_spacing',f'{tx[:80]}: afastamento declarado {distance} twips; esperado 60 (3 pt)',part)
        elif vertical_context is None and distance is None:report('warning','caption_spacing_unresolved',f'{tx[:80]}: afastamento não resolvido',part)
        j=neighbor(i,1 if kind=='tabela' else -1); expected=('table',) if kind=='tabela' else ('figure','optional_figure')
        if kinds.get(j) not in expected:report('error','caption_orphan_or_wrong_position',f'{tx[:80]}: componente correspondente não identificado na posição esperada',part)
        else:associations[j].append(i)
    for i,k in kinds.items():
        if k in ('table','figure') and not associations[i]:report('error','caption_required_missing',f'Componente {i+1} ({k}) sem legenda numerada associada',part)
        if len(associations[i])>1:report('error','caption_multiple',f'Componente {i+1} tem mais de uma legenda associada',part)
        if k=='unknown':report('warning','caption_component_unresolved',f'Tabela em posição {i+1}: aplicabilidade de legenda não determinada; verificar classe semântica',part)
    if vertical_context is not None:
        vertical_context.update(kinds=kinds, caps=caps, associations=dict(associations))
    # Index offsets of bookmark boundaries in caption paragraphs; use semantic
    # caption identity, not a bookmark naming convention or REF cache alone.
    # A number-only bookmark is legitimate if it covers the entire number.
    caption_targets={}
    for i,(p,seq) in caps.items():
        offset=0; starts_local={}; ends_local={}; raw=''
        for e in p.iter():
            if e.tag==W+'bookmarkStart':
                starts_local[e.get(W+'id')]=(e.get(W+'name'),offset)
            elif e.tag==W+'bookmarkEnd': ends_local[e.get(W+'id')]=offset
            elif e.tag==W+'t':
                raw+=e.text or '';offset+=len(e.text or '')
        identification=re.match(r'^\s*(Tabela|Figura)\s+(\d+)(?=\s|$)',raw,re.I)
        for bid,(name,start) in starts_local.items():
            if not name: continue
            end=ends_local.get(bid)
            if end is None:
                caption_targets[name]=('unresolved','')
            elif identification is None:
                caption_targets[name]=('unresolved','')
            else:
                label_start=identification.start(1); number_start=identification.start(2); number_end=identification.end(2)
                # Both identification and number-only spans must actually cover
                # the complete numeral, not merely text with a coincident digit.
                complete=start<=label_start and end>=number_end
                number_only=start==number_start and end==number_end
                title=re.match(r'\s+[—–-]\s+(.+)',raw[number_end:],re.S)
                title_only=bool(title and start==number_end+title.start(1) and end>=number_end+title.end(1))
                caption_targets[name]=('valid' if complete or number_only or title_only else 'incomplete',raw[start:end].strip())
    # REF may point to general bookmarks too; do not assume every REF is a caption reference.
    for p in body.iter(W+'p'):
        for instr,cache in fields(p):
            m=re.match(r'^REF\s+(?:"([^"]+)"|([^\s\\]+))',instr,re.I)
            if m:
                target=m.group(1) or m.group(2);stats['ref']+=1
                if target not in bookmarks:report('error','ref_missing_bookmark',f'REF aponta para bookmark inexistente: {target}',part)
                elif target in caption_targets:
                    status,selected=caption_targets[target]
                    if status=='incomplete':
                        report('error','caption_ref_incomplete_target',f'REF {target!r}: bookmark de legenda não abrange identificação ou número completo (texto={selected!r})',part)
                    elif status=='unresolved':
                        report('warning','caption_ref_target_unresolved',f'REF {target!r}: alcance do bookmark de legenda não resolvido; conferir manualmente',part)
    if caps:report('warning','caption_fields_update_not_tested','Campos SEQ/REF: estrutura e sequência armazenada examinadas; atualização efetiva no editor não testada',part)
    return {'table_captions':stats['tabela'],'figure_captions':stats['figura'],'ref_fields':stats['ref'],'limits':'Associação de componentes no corpo principal e caches SEQ simples/complexos em parágrafo; listas de legendas, disposição visual, campos em outros contextos e atualização no editor exigem inspeção.'}

def vertical_role(styles, sid):
    """Explicit role aliases for r5; legacy caption classification stays unchanged."""
    import unicodedata
    roles={'legendainferior':'caption','legendasuperior':'caption','gdcaptionabove':'caption','gdcaptionbelow':'caption',
           'fonteassociada':'source','notaassociada':'note','gdsource':'source','gdnote':'note',
           'gdassociatedsource':'source','gdassociatednote':'note','textopequeno':'small','gdsmalltext':'small'}
    seen=set()
    while sid and sid not in seen and sid in styles:
        seen.add(sid); st=styles[sid]; name=st.find(W+'name')
        for v in (sid,name.get(W+'val','') if name is not None else ''):
            key=''.join(c for c in unicodedata.normalize('NFKD',v.casefold()) if c.isascii() and c.isalnum())
            if key in roles:return roles[key]
        base=st.find(W+'basedOn');sid=base.get(W+'val') if base is not None else None
    return None


def check_vertical_spacing(root, styles, styles_root, context, report, standard_cover=False):
    """r5: declared spacing of supported main-flow boundaries, never rendered geometry.

    Resolve direct/style/default property groups conservatively. Automatic/line-based,
    contextual, list inheritance, floating, section/page boundaries and uncertain roles
    stay unresolved rather than being silently approved or misclassified as errors.
    """
    body=root.find(W+'body'); nodes=list(body) if body is not None else []
    wp='{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}'
    part='word/document.xml'; findings=[]; kinds=context.get('kinds',{}); caps=context.get('caps',{}); assoc=context.get('associations',{})
    def val(node,path,attr='val'):
        e=node.find(path);return e.get(W+attr) if e is not None else None
    default=next((sid for sid,st in styles.items() if st.get(W+'type')=='paragraph' and st.get(W+'default') in ('1','true','on')),None)
    defaults=styles_root.find(W+'docDefaults/'+W+'pPrDefault/'+W+'pPr') if styles_root is not None else None
    def sid(p):return val(p,W+'pPr/'+W+'pStyle') or default
    def chain(p):
        layers=[('direct',p.find(W+'pPr'))];seen=set();s=sid(p)
        while s:
            if s in seen or s not in styles:return layers,False
            seen.add(s);st=styles[s];layers.append(('style:'+s,st.find(W+'pPr')));s=val(st,W+'basedOn')
        layers.append(('docDefaults',defaults));return layers,True
    def attr(layers,tag,key):
        for origin,layer in layers:
            e=layer.find(W+tag) if layer is not None else None
            if e is not None and e.get(W+key) is not None:return e.get(W+key),origin
        return None,'default'
    def flag(layers,tag):
        for origin,layer in layers:
            e=layer.find(W+tag) if layer is not None else None
            if e is not None:return e.get(W+'val','1') not in ('0','false','off')
        return False
    def spacing(p,side):
        layers,valid=chain(p); result={'side':side,'style':sid(p),'twips':None,'origin':None}
        if not valid:result['reason']='unresolved_style_chain';return result
        if any(layer is not None and layer.find(W+'numPr') is not None for _,layer in layers):result['reason']='numbering_spacing_not_resolved';return result
        if flag(layers,'pageBreakBefore') or p.find(W+'pPr/'+W+'sectPr') is not None or p.find('.//'+W+'br') is not None:
            result['reason']='break_or_section';return result
        auto,_=attr(layers,'spacing',side+'Autospacing');lines,_=attr(layers,'spacing',side+'Lines')
        if auto not in (None,'0','false','off') or lines is not None:
            result['reason']='automatic_or_line_based';return result
        raw,origin=attr(layers,'spacing',side)
        try: result.update(twips=int(raw) if raw is not None else 0,origin=origin)
        except (ValueError,TypeError):result['reason']='invalid_spacing'
        return result
    def role(i,n):
        if n.tag==W+'tbl':
            if n.find(W+'tblPr/'+W+'tblpPr') is not None:return 'unknown'
            k=kinds.get(i,'unknown')
            if k in ('table','optional_figure'):return 'block'
            if k=='exempt':
                # Only explicit component roles; cover metadata / glossary / revision table excluded separately.
                roles=[cell_style_role(styles,sid(p)) for p in n.iter(W+'p') if text_of(p)]
                first=[text_of(c).casefold() for c in n.findall(W+'tr/'+W+'tc')[:2]]
                if first and first[0] in ('finalidade','escopo','versão','termo','responsável pelo documento','autoria'):return 'excluded'
                if roles and all(r in ('label','value','code','diagram') for r in roles):return 'block'
                return 'excluded'
            return 'unknown'
        if n.tag!=W+'p':return 'excluded'
        if n.find(W+'pPr/'+W+'sectPr') is not None:return 'excluded'
        if i in kinds:
            if n.find('.//'+wp+'anchor') is not None or n.find('.//'+W+'pict') is not None or (n.find('.//'+wp+'inline') is not None and text_of(n)):return 'unknown'
            return 'block'
        if i in caps:return 'caption'
        r=vertical_role(styles,sid(n));cr=cell_style_role(styles,sid(n))
        if r in ('source','note'):return r
        if (r=='small' or cr=='caption') and re.match(r'^(Fonte|Nota)(?:s)?\s*:',text_of(n),re.I):return 'source' if text_of(n).casefold().startswith('fonte') else 'note'
        ol=val(n,W+'pPr/'+W+'outlineLvl')
        try:level=int(ol) if ol is not None else style_outline(styles,sid(n))
        except ValueError:level=None
        if level in (0,1,2):return 'heading'+str(level+1)
        if not text_of(n):return 'empty'
        if cr in ('code','diagram'):return 'block'
        if r=='small' or cr=='caption':return 'unknown'
        if n.find(W+'pPr/'+W+'numPr') is not None or (sid(n) or '').casefold().startswith('list'):return 'list'
        # Only explicit body styles or the document default. Unknown roles stay unresolved.
        if sid(n) in (None,default,'Normal','GDBody','CorpodoTexto','CorpoTexto'):return 'prose'
        layers,valid=chain(n)
        if valid and any(o in ('style:Normal','style:GDBody','style:CorpodoTexto') for o,_ in layers) and (sid(n) or '').casefold().startswith(('gdprose','gdafter','corpo')):return 'prose'
        return 'unknown'
    roles=[role(i,n) for i,n in enumerate(nodes)]
    # Standard cover and pre-textual matter have their own composition rules.
    start=0
    if standard_cover:
        start=next((i for i,n in enumerate(nodes) if roles[i]=='heading1' and re.match(r'^1\s',text_of(n))),0)
        if start==0:report('warning','vertical_main_flow_unresolved','Início do corpo principal não identificado por título numerado; conferir escopo de capa e elementos pré-textuais',part)
    units={}; relationships={}; explicit_separators=set()
    for i,indices in assoc.items():
        if roles[i]!='block' or len(indices)!=1:continue
        j=indices[0];roles[j]='caption';units[i]=units[j]=i
        if abs(i-j)==1:relationships[min(i,j)]=60
        else:
            # A truly empty paragraph containing only explicit positive spacing and no structural markers
            # between an associated component and its caption is a provable artificial separator.
            for k in range(min(i,j)+1,max(i,j)):
                n=nodes[k]; pp=n.find(W+'pPr'); sp=pp.find(W+'spacing') if pp is not None else None
                if n.tag==W+'p' and sp is not None and list(n)==[pp] and all(x.tag in (W+'spacing',W+'pStyle') for x in pp):
                    try: positive=any(int(sp.get(W+side,'0'))>0 for side in ('before','after'))
                    except ValueError:positive=False
                    if positive:explicit_separators.add(k)
            if not any(k in explicit_separators for k in range(min(i,j)+1,max(i,j))):
                report('warning','vertical_association_intervening','Componente e legenda separados por elementos intermediários; verificar afastamento artificial e paginação',part)
    for i,r in enumerate(roles):
        if r=='block' or (r=='unknown' and i in kinds):units.setdefault(i,i)
        if r in ('source','note') and i-1 in units:
            units[i]=units[i-1]
            if roles[i-1]!=r:relationships[i-1]=60
    def record(i,expected,status,values=None,reason=None):
        entry={'left_index':i+1,'right_index':i+2,'left_role':roles[i],'right_role':roles[i+1],'expected_twips':expected,'status':status}
        if values is not None:entry['properties']=values
        if reason:entry['reason']=reason
        findings.append(entry)
        if status=='error':
            if reason=='explicit_artificial_separator':report('error','vertical_artificial_separator',f'Transição {i+1}→{i+2}: parágrafo vazio com afastamento positivo explícito entre componente e legenda',part)
            else:report('error','vertical_spacing_mismatch',f'Transição {i+1}→{i+2}: {entry.get("properties")} incompatível com {expected} twips',part)
        elif status=='unresolved':report('warning','vertical_spacing_unresolved',f'Transição {i+1}→{i+2}: {reason}; conferir composição',part)
    for i in range(start,max(start,len(nodes)-1)):
        a,b=roles[i:i+2];left,right=nodes[i:i+2]
        if a=='excluded' or b=='excluded':continue
        if i not in units and i+1 not in units:continue
        if 'empty' in (a,b):
            if i in explicit_separators or i+1 in explicit_separators:record(i,60,'error',reason='explicit_artificial_separator')
            else:record(i,None,'unresolved',reason='empty_paragraph_or_layout_separator')
            continue
        if 'unknown' in (a,b) or (any(r in ('source','note') for r in (a,b)) and (i not in units or i+1 not in units) and a=='block'):
            record(i,None,'unresolved',reason='semantic_or_floating_boundary');continue
        if i in relationships:expected=relationships[i]
        elif units.get(i) is not None and units.get(i)==units.get(i+1):continue  # same-role associated text, no new transverse parameter
        elif a.startswith('heading'):expected={'heading1':120,'heading2':80,'heading3':50}[a]
        elif b.startswith('heading'):expected={'heading1':300,'heading2':220,'heading3':160}[b]
        else:expected=120
        # A table has no paragraph spacing on its outer boundary. When both sides are tables,
        # or floating/complex geometry is present, only visual/contextual verification can decide.
        values=[]
        if left.tag==W+'p':values.append(spacing(left,'after'))
        if right.tag==W+'p':values.append(spacing(right,'before'))
        if not values or any(v['twips'] is None for v in values):record(i,expected,'unresolved',values,'no_resolvable_spacing');continue
        if left.tag==right.tag==W+'p' and sid(left)==sid(right):
            if flag(chain(left)[0],'contextualSpacing'):values[0]['twips']=0;values[0]['origin']+='; contextual suppression'
            if flag(chain(right)[0],'contextualSpacing'):values[1]['twips']=0;values[1]['origin']+='; contextual suppression'
        actual=max(v['twips'] for v in values)
        record(i,expected,'conform' if actual==expected else 'error',values)
    return {'schema':'gd-vertical-spacing-1.0','rendered_spacing_verified':False,
            'counts':dict(collections.Counter(x['status'] for x in findings)),'occurrences':findings,
            'main_flow_start_index':start+1 if nodes else None,
            'limits':'Main flow, identified roles and resolvable declared paragraph spacing only; excludes actual line boxes, table internals, page layout, unsupported style/numbering and floating objects.'}


def check_prose_typography(root, styles, styles_root, context, report, standard_cover=False):
    """Section 8.1, main-flow prose only; declared OOXML, not layout.

    Conservative role classification and paragraph property cascade. Unknown roles,
    unsupported inheritance or ambiguous competing units remain explicit limitations.
    """
    import unicodedata
    part='word/document.xml'
    body=root.find(W+'body'); nodes=list(body) if body is not None else []
    findings=[]; excluded=collections.Counter()
    defaults=styles_root.find(W+'docDefaults/'+W+'pPrDefault/'+W+'pPr') if styles_root is not None else None
    default_ids=[sid for sid,st in styles.items() if st.get(W+'type')=='paragraph' and st.get(W+'default') in ('1','true','on')]
    default=default_ids[0] if len(default_ids)==1 else None
    def val(node,path,attr='val'):
        el=node.find(path) if node is not None else None
        return el.get(W+attr) if el is not None else None
    def key(v):
        return ''.join(c for c in unicodedata.normalize('NFKD',v.casefold()) if c.isascii() and c.isalnum())
    def layers_for(p):
        sid=val(p,W+'pPr/'+W+'pStyle') or default
        layers=[('direct',p.find(W+'pPr'))]; ids=[]; names=[]; seen=set(); stid=sid
        valid=bool(sid) and len(default_ids)<=1
        while stid:
            if stid in seen or stid not in styles or styles[stid].get(W+'type')!='paragraph':
                valid=False;break
            seen.add(stid);st=styles[stid];ids.append(stid);names.extend([key(stid),key(val(st,W+'name') or '')]);layers.append(('style:'+stid,st.find(W+'pPr')))
            stid=val(st,W+'basedOn')
        layers.append(('docDefaults',defaults))
        return sid,layers,ids,names,valid
    def attr(layers,tag,k='val'):
        for origin,pp in layers:
            el=pp.find(W+tag) if pp is not None else None
            if el is not None and el.get(W+k) is not None:return el.get(W+k),origin
        return None,'default'
    def has(layers,tag):return any(pp is not None and pp.find(W+tag) is not None for _,pp in layers)
    def outline(p):
        _,layers,_,_,_=layers_for(p);v,_=attr(layers,'outlineLvl')
        try:return int(v) if v is not None else None
        except ValueError:return None
    start=0
    if standard_cover:
        start=next((i for i,n in enumerate(nodes) if n.tag==W+'p' and outline(n)==0 and re.match(r'^1\s',text_of(n))),None)
        if start is None:
            report('warning','prose_main_flow_unresolved','Início do corpo principal não identificado; conferir prosa e limites da capa/Sumário',part)
    references=False
    body_aliases={'normal','gdbody','gdprose','bodytext','corpodotexto','corpotexto','gdbodytext'}
    nonprose_prefixes=('heading','titulo','toc','sumario','gdcaption','caption','legenda','gdcover','cover','list','lista','reference','gdreference','referencia','gdsource','gdnote','fonteassociada','notaassociada','gdsmall','textopequeno','gdcomponent','gdtable','gdcode','gdtextdiagram','blocotecnico','diagramatextual','footnote','endnote','header','footer','gdfigure')
    def emit(i,sid,status,reason=None,props=None):
        entry={'paragraph_index':i+1,'style':sid,'text':text_of(nodes[i])[:120],'status':status}
        if reason:entry['reason']=reason
        if props is not None:entry['properties']=props
        findings.append(entry)
        if status=='unresolved':report('warning','prose_typography_unresolved',f'Parágrafo {i+1}: {reason}; verificar papel e propriedades efetivas',part)
    def prop(name,value,origin,expected,status):return {'property':name,'value':value,'origin':origin,'expected':expected,'status':status}
    def integer(value):
        try:return int(value)
        except (ValueError,TypeError):return None
    for i,n in enumerate(nodes):
        if n.tag!=W+'p':
            if n.tag in (W+'sdt',W+'customXml') and text_of(n):
                emit(i,None,'unresolved','nested_main_flow_not_resolved')
            continue
        tx=text_of(n)
        if not tx:excluded['empty']+=1;continue
        sid,layers,ids,names,valid=layers_for(n)
        lev=outline(n)
        if lev is not None and 0<=lev<=8:
            if lev==0:references=bool(re.match(r'^(?:\d+\s+)?referências(?:\s|$)',tx,re.I))
            excluded['heading']+=1;continue
        if start is None:
            emit(i,sid,'unresolved','main_flow_boundary_unresolved');continue
        if i<start:excluded['front_matter']+=1;continue
        if references:excluded['references_section']+=1;continue
        if i in context.get('caps',{}) or i in context.get('kinds',{}) or n.find('.//'+W+'drawing') is not None or n.find('.//'+W+'pict') is not None:
            excluded['component']+=1;continue
        if not valid:emit(i,sid,'unresolved','unresolved_style_chain');continue
        if any(k.startswith(nonprose_prefixes) for k in names) or cell_style_role(styles,sid) or vertical_role(styles,sid):excluded['nonprose_role']+=1;continue
        if has(layers,'numPr'):excluded['numbering']+=1;continue
        instructions=' '.join([e.text or '' for e in n.iter(W+'instrText')]+[e.get(W+'instr','') for e in n.iter(W+'fldSimple')])
        if re.search(r'\b(?:TOC|PAGEREF)\b',instructions,re.I):excluded['navigation_field']+=1;continue
        # Explicit body roles, Normal/default only in the main flow; arbitrary descendants
        # are not presumed prose simply because they inherit Normal.
        own=names[:2]
        if not (sid==default or any(k in body_aliases or k.startswith(('gdprose','gdafter','corpodotexto','corpotexto')) for k in own)):
            emit(i,sid,'unresolved','semantic_role_not_resolved');continue
        if has(layers,'framePr') or n.find('.//'+W+'txbxContent') is not None or re.search(r'_{3,}',tx) or re.match(r'^\s*(?:\d+[.)]|[•▪◦])\s+',tx):
            emit(i,sid,'unresolved','special_composition_or_form_field');continue
        props=[]
        jc,origin=attr(layers,'jc')
        bidi=next((pp.find(W+'bidi').get(W+'val','1') for _,pp in layers if pp is not None and pp.find(W+'bidi') is not None),'0')
        if jc is None and bidi not in ('0','false','off'):props.append(prop('alignment',None,origin,'both','unresolved'))
        else:
            jc=jc or 'left';props.append(prop('alignment',jc,origin,'both','conform' if jc=='both' else 'error' if jc in ('left','right','center','start','end','distribute','mediumKashida','highKashida','lowKashida','thaiDistribute','numTab') else 'unresolved'))
        # Attribute inheritance is independent. Competing first-line/hanging/character
        # units across layers are not reduced to an invented effective twip value.
        inds={k:attr(layers,'ind',k) for k in ('firstLine','hanging','firstLineChars','hangingChars')}
        present={k:v for k,v in inds.items() if v[0] is not None}
        values=[integer(v[0]) for v in present.values()]
        if any(v is None for v in values) or (len(present)>1 and any(v!=0 for v in values)):
            props.append(prop('first_line_indent',present,'cascade',0,'unresolved'))
        elif not present or all(v==0 for v in values):props.append(prop('first_line_indent',0,'; '.join(k+':'+v[1] for k,v in present.items()) or 'default',0,'conform'))
        else:
            k,(v,o)=next(iter(present.items()));props.append(prop('first_line_indent',{k:integer(v)},o,0,'error'))
        line,lo=attr(layers,'spacing','line');rule,ro=attr(layers,'spacing','lineRule');rule=rule or 'auto'
        line_value=integer(line) if line is not None else (240 if rule=='auto' else None)
        status='unresolved' if line_value is None or line_value<=0 or rule not in ('auto','exact','atLeast') else 'conform' if rule=='auto' and line_value==276 else 'error'
        props.append(prop('line_spacing',{'line':line_value,'lineRule':rule},{'line':lo,'lineRule':ro},{'line':276,'lineRule':'auto'},status))
        status='error' if any(p['status']=='error' for p in props) else 'unresolved' if any(p['status']=='unresolved' for p in props) else 'conform'
        emit(i,sid,status,'property_resolution_incomplete' if status=='unresolved' else None,props)
        for pp in props:
            if pp['status']=='error':report('error','prose_'+pp['property']+'_mismatch',f'Parágrafo {i+1}: {pp["property"]}={pp["value"]!r}; esperado {pp["expected"]!r}; origem {pp["origin"]}',part)
            elif pp['status']=='unresolved' and status=='error':report('warning','prose_typography_unresolved',f'Parágrafo {i+1}: {pp["property"]} não resolvido',part)
    counts=collections.Counter(x['status'] for x in findings)
    return {'scope':'prosa identificável no fluxo principal; não inclui componentes, textos em células, cabeçalhos/rodapés nem geometria renderizada',
            'rendered_typography_verified':False,'main_flow_start_index':start+1 if start is not None else None,
            'examined':len(findings),'conform':counts['conform'],'error':counts['error'],'unresolved':counts['unresolved'],
            'excluded':dict(sorted(excluded.items())),'occurrences':findings}


def check_figure_alignment(root, styles, styles_root, settings, report):
    """Conservative declared geometry, not a layout/rendering engine (3.7 only)."""
    wp='{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}'
    pic='{http://schemas.openxmlformats.org/drawingml/2006/picture}'
    part='word/document.xml'; body=root.find(W+'body')
    parents={c:p for p in root.iter() for c in p}
    sections={}; sect=body.find(W+'sectPr') if body is not None else None
    for child in reversed(list(body) if body is not None else []):
        if child.tag==W+'p':
            local_sect=child.find(W+'pPr/'+W+'sectPr')
            if local_sect is not None:sect=local_sect
            sections[child]=sect
    defaults=styles_root.find(W+'docDefaults/'+W+'pPrDefault/'+W+'pPr') if styles_root is not None else None
    default_sid=next((sid for sid,s in styles.items() if s.get(W+'type')=='paragraph' and s.get(W+'default') in ('1','true')),None)
    def properties(p):
        pp=p.find(W+'pPr'); ps=pp.find(W+'pStyle') if pp is not None else None
        sid=ps.get(W+'val') if ps is not None else default_sid
        chain=[];seen=set()
        while sid:
            if sid in seen or sid not in styles:return None
            seen.add(sid);s=styles[sid];chain.append(s.find(W+'pPr'))
            base=s.find(W+'basedOn');sid=base.get(W+'val') if base is not None else None
        result={}
        for x in [defaults,*reversed(chain),pp]:
            if x is not None:
                for e in x:result.setdefault(local(e.tag),{}).update(e.attrib)
        return result
    def attr_int(attrs,k,default=None):
        return int(attrs.get(W+k,default))
    entries=[];counts=collections.Counter()
    for c in root.iter():
        if c.tag not in (wp+'inline',wp+'anchor') or not list(c.iter(pic+'pic')):continue
        pr=c.find(wp+'docPr'); n=len(entries)+1
        e={'occurrence':n,'docPr_id':pr.get('id') if pr is not None else None,'name':pr.get('name') if pr is not None else None,'part':part,'kind':local(c.tag),'diagnostics':[]}
        entries.append(e)
        def issue(code,message,severity='warning'):
            e['diagnostics'].append(code);counts[code]+=1
            report(severity,code,f'Figura gráfica {n} ({e["name"] or "sem nome"}): {message}',part)
        p=parents.get(c)
        while p is not None and p.tag!=W+'p':p=parents.get(p)
        if p is None or parents.get(p) is not body or c.tag!=wp+'inline' or len(list(p.iter(wp+'inline')))+len(list(p.iter(wp+'anchor')))!=1 or len(list(c.iter(pic+'pic')))!=1 or text_of(p):
            issue('graphic_alignment_unresolved','contêiner local, objeto flutuante ou composição não resolvida; inspecionar posicionamento.');continue
        props=properties(p)
        if props is None:
            issue('graphic_alignment_unresolved','cadeia de estilos não resolvida.');continue
        jc=props.get('jc',{}).get(W+'val');e['paragraph_alignment']=jc
        if jc!='center':
            e['scope']='não identificado como centralizado; conferir intenção na inspeção';continue
        e['scope']='parágrafo próprio centralizado no corpo principal';counts['inline_distances_checked']+=1
        left,right=c.get('distL'),c.get('distR');e['distL_emu']=left;e['distR_emu']=right
        if left is None or right is None:issue('graphic_inline_distance_unspecified','distL/distR não explicitados; risco de materialização.')
        try:
            dl=int(left) if left is not None else None;dr=int(right) if right is not None else None
        except ValueError:
            issue('graphic_alignment_unresolved','distâncias laterais não interpretáveis.');continue
        if any(v is not None and v!=0 for v in (dl,dr)):issue('graphic_inline_distance_nonzero','distância lateral não nula; conferir intenção.')
        if dl is not None and dr is not None and dl!=dr:issue('graphic_inline_distance_asymmetric','distâncias laterais assimétricas; conferir posição efetiva.')
        ind=props.get('ind',{});sec=sections.get(p);eff=c.find(wp+'effectExtent');e['effect_extent_emu']=dict(eff.attrib) if eff is not None else None
        try:
            if any(local(k) not in ('left','right','start','end','firstLine','hanging') for k in ind) or ('start' in [local(k) for k in ind] and W+'left' in ind) or (W+'end' in ind and W+'right' in ind) or any(k in props for k in ('numPr','framePr','bidi','mirrorIndents')):raise ValueError('recuos ou direção complexos')
            il=attr_int(ind,'start',ind.get(W+'left',0));ir=attr_int(ind,'end',ind.get(W+'right',0));fl=attr_int(ind,'firstLine',0);hang=attr_int(ind,'hanging',0)
            e['indent_twips']={'left':il,'right':ir,'first_line':fl,'hanging':hang}
            if il!=ir or fl or hang:issue('graphic_paragraph_indent_asymmetric','recuos efetivos potencialmente assimétricos; conferir contexto.')
            if sec is None or (settings is not None and settings.find(W+'mirrorMargins') is not None):raise ValueError('seção ou margens espelhadas')
            cols=sec.find(W+'cols');pg=sec.find(W+'pgSz');mar=sec.find(W+'pgMar')
            if cols is not None and (int(cols.get(W+'num','1'))!=1 or len(cols)):raise ValueError('colunas')
            if pg is None or mar is None or attr_int(mar.attrib,'gutter',0)!=0 or sec.find(W+'bidi') is not None:raise ValueError('página ou medianiz/direção')
            width=attr_int(pg.attrib,'w')-attr_int(mar.attrib,'left')-attr_int(mar.attrib,'right')
            ext=c.find(wp+'extent');cx=int(ext.get('cx')) if ext is not None else 0
            e['reference_width_twips']=width;e['extent_width_emu']=cx
            # No assertion of physical overflow for complex layout or negative indents.
            if min(il,ir,fl,hang)<0 or fl or hang or width-il-ir<=0 or cx<=0:raise ValueError('recuos/dimensões não resolvidos')
            available=(width-il-ir)*635
            e['available_width_emu']=available;counts['widths_checked']+=1
            if cx>available:issue('graphic_available_width_exceeded','largura declarada da figura excede a largura disponível calculada no parágrafo simples.','error')
            if eff is not None and any(int(eff.get(k,'0'))!=0 for k in ('l','r')):issue('graphic_alignment_unresolved','extensão gráfica lateral adicional; medir apresentação.')
        except (ValueError,TypeError,AttributeError):
            issue('graphic_alignment_unresolved','referência geométrica/recuos não resolvidos com segurança; inspecionar.')
    return {'occurrences':entries,'counts':dict(counts),'rendered_geometry_verified':False,'scope':'Geometria declarada no corpo principal; contextos complexos requerem inspeção. Não mede posição renderizada.'}


def check_graphic_figures(path, root, report):
    """Partial picture geometry/accessibility audit. No OCR, no semantic alt validation."""
    WP='{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}'
    R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
    P='{http://schemas.openxmlformats.org/package/2006/relationships}'
    PIC='{http://schemas.openxmlformats.org/drawingml/2006/picture}'
    part='word/document.xml'
    def raster_dimensions(raw):
        if raw[:8]==b'\x89PNG\r\n\x1a\n' and len(raw)>=24 and raw[12:16]==b'IHDR':
            return struct.unpack('>II',raw[16:24])
        if raw[:2]==b'\xff\xd8':
            i=2
            while i+4<=len(raw):
                if raw[i]!=255:return None
                while i<len(raw) and raw[i]==255:i+=1
                if i>=len(raw):return None
                marker=raw[i];i+=1
                if marker in (0xd9,0xda):break
                if marker in (0x01,0xd8,*range(0xd0,0xd8)):continue
                if i+2>len(raw):return None
                n=int.from_bytes(raw[i:i+2],'big')
                if n<2 or i+n>len(raw):return None
                if marker in (0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf) and n>=7:
                    return int.from_bytes(raw[i+5:i+7],'big'),int.from_bytes(raw[i+3:i+5],'big')
                i+=n
        return None
    count=checked=0
    with zipfile.ZipFile(path) as z:
        rels={}
        if 'word/_rels/document.xml.rels' in z.namelist():
            rels={r.get('Id'):r for r in ET.fromstring(z.read('word/_rels/document.xml.rels')).findall(P+'Relationship')}
        for container in root.iter():
            if container.tag not in (WP+'inline',WP+'anchor'):continue
            pics=list(container.iter(PIC+'pic'))
            if not pics:continue
            count+=1
            pr=container.find(WP+'docPr')
            decorative=pr is not None and any(e.tag.endswith('}decorative') and e.get('val','1') in ('1','true') for e in pr.iter())
            if not decorative and (pr is None or not (pr.get('descr') or '').strip()):
                report('error','graphic_alt_missing',f'Figura gráfica {count}: descrição alternativa ausente.',part)
            if len(pics)!=1:
                report('warning','graphic_ratio_unresolved',f'Figura gráfica {count}: composição com múltiplas imagens; verificar proporções.',part);continue
            pic=pics[0];blip=pic.find('.//'+A+'blip');ext=container.find(WP+'extent');crop=pic.find('.//'+A+'srcRect');transform=pic.find('.//'+A+'xfrm')
            if crop is not None and any(crop.get(k,'0')!='0' for k in ('l','t','r','b')) or transform is not None and transform.get('rot','0')!='0':
                report('warning','graphic_ratio_unresolved',f'Figura gráfica {count}: recorte/rotação; verificar proporção manualmente.',part);continue
            rel=rels.get(blip.get(R+'embed')) if blip is not None else None
            target=rel.get('Target','') if rel is not None and rel.get('TargetMode')!='External' else ''
            media=posixpath.normpath(target.lstrip('/') if target.startswith('/') else posixpath.join('word',target))
            dims=raster_dimensions(z.read(media)) if target and media.startswith('word/') and media in z.namelist() else None
            try:cx,cy=int(ext.get('cx')),int(ext.get('cy'))
            except (AttributeError,TypeError,ValueError):cx=cy=0
            if not dims or min(dims)<=0 or min(cx,cy)<=0:
                report('warning','graphic_ratio_unresolved',f'Figura gráfica {count}: proporção intrínseca/extent não resolvido (inclui vetores).',part);continue
            checked+=1
            # Allow pixel rounding and 1% tolerance, do not compare dpi metadata alone.
            if abs(cx*dims[1]/(cy*dims[0])-1)>0.01:
                report('error','graphic_aspect_ratio',f'Figura gráfica {count}: proporção exibida diverge da imagem original (>1%).',part)
    return {'pictures':count,'ratios_checked':checked,'scope':'PNG/JPEG simples, texto alternativo presente; sem validação semântica, tipografia interna ou vetores.'}


def audit(path, profile='none', page_map=None, check_cover_identification=False):
    requested_profile = profile
    profile = resolve_profile(profile)
    issues=[]
    def report(severity, code, message, part=None):
        issues.append({'severity':severity, 'code':code, 'message':message, 'part':part})
    page_map=page_map or {}
    headings=[]
    starts=[]
    ends=[]
    bookmark_names=collections.defaultdict(list)
    anchors=[]
    with zipfile.ZipFile(path) as z:
        bad=z.testzip()
        if bad:
            report('error', 'zip_crc', f'Falha CRC no componente {bad!r}', bad)
        roots=read_word_parts(z)
    styles=get_style_map(roots.get('word/styles.xml'), report)
    root=roots['word/document.xml']
    for part, part_root in roots.items():
        # Atributo obrigatório de CT_Shd, independente da aparência no renderizador.
        shade_count=0
        for el in part_root.iter(W+'shd'):
            if el.get(W+'val') is None:
                shade_count+=1
        if shade_count:
            report('error', 'shading_missing_val', f'{shade_count} w:shd sem w:val obrigatório', part)
        # Duplicações de outlineLvl no mesmo bloco de propriedades de parágrafo.
        for i, el in enumerate(part_root.iter(W+'pPr'), 1):
            recognized=[local(x.tag) for x in el if x.tag.startswith(W) and local(x.tag) in PPR_RANK]
            ranks=[PPR_RANK[x] for x in recognized]
            if ranks != sorted(ranks):
                report('error','paragraph_properties_internal_order', f'pPr #{i}: ordem interna inválida: {", ".join(recognized)}',part)
            duplicates=[k for k,count in collections.Counter(recognized).items() if count>1 and k!='outlineLvl']
            if duplicates:
                report('error','paragraph_properties_internal_duplicate',f'pPr #{i}: propriedades duplicadas: {", ".join(duplicates)}',part)
            n=len(el.findall(W+'outlineLvl'))
            if n>1:
                report('error', 'duplicate_outline_lvl', f'{n} w:outlineLvl dentro de um mesmo w:pPr', part)
        # Ordem relativa segundo CT_TblPrBase; atributos e extensões não são abrangidos.
        for i, tblpr in enumerate(part_root.iter(W+'tblPr'), start=1):
            names=[local(x.tag) for x in tblpr if x.tag.startswith(W)]
            recognized=[n for n in names if n in TBLPR_RANK]
            rank=[TBLPR_RANK[n] for n in recognized]
            if rank != sorted(rank):
                report('error', 'table_properties_order',
                       f'tblPr #{i} com ordem inválida: {", ".join(recognized)}', part)
            duplicates=[k for k,n in collections.Counter(recognized).items() if n>1]
            if duplicates:
                report('error', 'table_properties_duplicate', f'tblPr #{i} duplicado(s): {", ".join(duplicates)}', part)
    for p in root.iter(W+'p'):
        children=list(p)
        pos=[i for i, ch in enumerate(children) if ch.tag==W+'pPr']
        if pos and pos != [0]:
            report('error', 'paragraph_properties_order', 'w:pPr não é o primeiro filho de w:p: '+text_of(p)[:65], 'word/document.xml')
        if len(pos)>1:
            report('error', 'duplicate_paragraph_properties', 'Mais de um w:pPr no mesmo parágrafo', 'word/document.xml')
        pp=p.find(W+'pPr')
        ps=pp.find(W+'pStyle') if pp is not None else None
        sid=ps.get(W+'val') if ps is not None else None
        ol=pp.find(W+'outlineLvl') if pp is not None else None
        try:
            lev=int(ol.get(W+'val')) if ol is not None and ol.get(W+'val') is not None else style_outline(styles, sid)
        except ValueError:
            lev=None
            report('error','outline_level_invalid',f'Nível estrutural inválido no estilo {sid}', 'word/document.xml')
        content=text_of(p)
        if lev is not None and lev<=8 and content:
            headings.append({'text':content[:160], 'style':sid, 'outlineLvl':lev})
        elif sid and re.fullmatch(r'Heading[1-9]', sid, re.I) and content:
            report('warning','heading_level_unresolved', f'Título sem nível estrutural resolvido: {content[:100]}','word/document.xml')
    if not headings:
        report('warning', 'heading_none', 'Nenhum título estrutural reconhecido; verificar se aplicável', 'word/document.xml')
    for b in root.iter(W+'bookmarkStart'):
        bid=b.get(W+'id'); name=b.get(W+'name')
        if bid is not None:starts.append(bid)
        if name:bookmark_names[name].append(bid)
    for b in root.iter(W+'bookmarkEnd'):
        bid=b.get(W+'id')
        if bid is not None:ends.append(bid)
    for h in root.iter(W+'hyperlink'):
        anchor=h.get(W+'anchor')
        if anchor:anchors.append(anchor)
    for name, ids in sorted(bookmark_names.items()):
        if len(ids)>1: report('error','bookmark_duplicate',f'Bookmark {name!r} duplicado','word/document.xml')
    for missing in sorted(set(starts)-set(ends)):
        report('error','bookmark_end_missing',f'Bookmark {missing!r} sem término','word/document.xml')
    for missing in sorted(set(ends)-set(starts)):
        report('error','bookmark_start_missing',f'Bookmark {missing!r} sem início','word/document.xml')
    for anchor in sorted(set(anchors)):
        if anchor not in bookmark_names:
            report('error','hyperlink_anchor_missing',f'Hyperlink interno sem bookmark: {anchor!r}', 'word/document.xml')
    fields=inspect_fields(root,report,bookmark_names,page_map)
    cover_roles=check_cover_roles(root,report) if check_cover_identification else None
    cell_typography=None
    captions=None
    graphics=None
    vertical=None
    prose=None
    if profile in ('institutional-r1','institutional-r2','institutional-r3','institutional-r4','institutional-r5'):
        check_typography(styles,roots,report)
        cell_typography=check_cell_typography(styles,roots,report)
        if profile in ('institutional-r3','institutional-r4','institutional-r5'):
            check_a4_sections(root, report)
            context={} if profile=='institutional-r5' else None
            captions=check_captions(root, styles, report, bookmark_names, context)
            if context is not None:
                vertical=check_vertical_spacing(root,styles,roots.get('word/styles.xml'),context,report,check_cover_identification)
                prose=check_prose_typography(root,styles,roots.get('word/styles.xml'),context,report,check_cover_identification)
            graphics=check_graphic_figures(path,root,report)
            if profile in ("institutional-r4","institutional-r5"):
                graphics["alignment"]=check_figure_alignment(root,styles,roots.get("word/styles.xml"),roots.get("word/settings.xml"),report)
            if check_cover_identification:
                check_cover_component_spacing(root, styles, report)
        else:
            for i, sect in enumerate(root.iter(W+'sectPr'),start=1):
                pg=sect.find(W+'pgSz')
                if pg is None:
                    report('warning','page_size_unknown', f'Seção {i}: pgSz ausente', 'word/document.xml')
                else:
                    w=int(pg.get(W+'w') or 0); h=int(pg.get(W+'h') or 0)
                    if (w,h) != (12240, 15840):
                        report('error','page_size_not_letter',f'Seção {i}: {w} × {h} twips; esperado Carta/Letter (12240 × 15840)', 'word/document.xml')
    errors=[i for i in issues if i['severity']=='error']
    warnings=[i for i in issues if i['severity']=='warning']
    return {'file':str(path), 'profile':requested_profile, 'technical_profile':profile, 'ok':not errors, 'errors':[i['message'] for i in errors],
            'warnings':[i['message'] for i in warnings], 'issues':issues,
            'heading_count':len(headings), 'headings':headings,
            'bookmark_count':len(starts), 'internal_hyperlink_count':len(anchors),
            'toc_field_detected':bool(fields['toc']), 'pageref_field_count':fields['pageref'],
            'pageref_cache_checked':fields['cache_checked'], 'cover_roles':cover_roles, 'cell_typography':cell_typography, 'captions':captions, 'graphics':graphics,
            **({'vertical_spacing':vertical} if vertical is not None else {}),
            **({'prose_typography':prose} if prose is not None else {}),
            'scope':'Auditoria OOXML e tipografia por papel PARCIAL; não constitui aprovação de gate formal ou de liberação institucional.'}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('docx',type=Path)
    ap.add_argument('--json',action='store_true')
    ap.add_argument('--profile',choices=SUPPORTED_PROFILES,default='none',
                    help='Perfil institucional é opt-in porque templates específicos podem prevalecer')
    ap.add_argument('--check-cover-identification',action='store_true',
                    help='Verifica campos separados de Responsável pelo documento e Autoria na capa padronizada; para templates excepcionais, executar gate manual e registrar a justificativa')
    ap.add_argument('--bookmark-pages',type=Path,help='JSON {"nomeBookmark": númeroPágina} produzido por conferência independente da paginação')
    ap.add_argument('--report',type=Path,help='Grava relatório JSON ligado ao hash SHA-256 do DOCX efetivamente auditado; não sobrescreve relatório existente')
    args=ap.parse_args()
    try:
        pages=json.loads(args.bookmark_pages.read_text(encoding='utf8')) if args.bookmark_pages else None
        if pages is not None and (not isinstance(pages,dict) or any(not isinstance(v,int) or v<1 for v in pages.values())):
            raise ValueError('Mapa de bookmarks deve ser um JSON com números inteiros positivos')
        result=audit(args.docx,profile=args.profile,page_map=pages,check_cover_identification=args.check_cover_identification)
        result['artifact_sha256']=hashlib.sha256(args.docx.read_bytes()).hexdigest()
        result['auditor_version']='1.5.1'
        result['gate_limits']=['sem verificação completa por esquema OOXML/XSD', 'sem inspeção visual',
                              'sem aprovação semântica', 'sem teste no Word para Web']
        if args.report:
            if args.report.exists():
                raise ValueError('Relatório de destino já existe; substituição não permitida')
            args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    except (ValueError,OSError,KeyError,ET.ParseError,zipfile.BadZipFile,TypeError) as exc:
        print('ERRO de inspeção:',exc,file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result,ensure_ascii=False,indent=2))
    else:
        print('OK (parcial)' if result['ok'] else 'REPROVADO (parcial)', '—',args.docx)
        print('Títulos:',result['heading_count'],'bookmarks:',result['bookmark_count'],'PAGEREF:',result['pageref_field_count'])
        for i in result['issues']:
            print(i['severity'].upper(),i['code'],i['message'])
    return 0 if result['ok'] else 1

if __name__=='__main__':
    sys.exit(main())
