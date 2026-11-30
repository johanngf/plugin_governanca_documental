#!/usr/bin/env python3
"""Gerador institucional determinístico (Pillow; fontes locais, sem rede).
Layout limitado a diagramas de cards, não substitui UML/BPMN nem valida semântica.
Entrada JSON documentada em docs/DIAGRAMAS_GRAFICOS.md. Saída SVG, PNG e relatório.
"""
import argparse, hashlib, json, math, re, shutil, subprocess, sys
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr
from PIL import Image, ImageDraw, ImageFont

SCALE=4
PALETTE={'white':'#FFFFFF','frame':'#C5CAD1','card':'#F4F6F8','border':'#D3DCE8','accent':'#2F5597','title':'#17365D','text':'#202020','note':'#4A4A4A'}
TYPES={'sequential','concepts','lifecycle','branch','comparison','hierarchy','decision','relationship'}

def font_paths(regular=None,bold=None):
    if bool(regular)!=bool(bold): raise ValueError('Informe as duas fontes ou nenhuma')
    if not regular:
        if not shutil.which('fc-match'): raise ValueError('Fontconfig indisponível: informe arquivos regular e bold')
        regular=subprocess.check_output(['fc-match','-f','%{file}','Arial:style=Regular'],text=True).strip()
        bold=subprocess.check_output(['fc-match','-f','%{file}','Arial:style=Bold'],text=True).strip()
    fonts=[ImageFont.truetype(str(p),44) for p in (regular,bold)]
    names=[f.getname() for f in fonts]
    allowed={'arial','arimo','liberation sans'}
    if names[0][0].casefold() not in allowed or names[1][0].casefold()!=names[0][0].casefold() or 'bold' not in names[1][1].casefold() or 'bold' in names[0][1].casefold() or any('italic' in n[1].casefold() for n in names):
        raise ValueError(f'Fontes não reconhecidas como par regular/negrito métrico: {names}')
    return (Path(regular),Path(bold)),names[0][0]

class Scene:
    def __init__(self,w,h,paths,family):
        self.w=w;self.h=h;self.paths=paths;self.family=family;self.commands=[];self.boxes=[]
        self.fonts={}
    def font(self,size,bold=False):
        key=(size,bold)
        if key not in self.fonts:self.fonts[key]=ImageFont.truetype(str(self.paths[int(bold)]),round(size*SCALE))
        return self.fonts[key]
    def measure(self,text,size,bold=False):
        f=self.font(size,bold);b=f.getbbox(text,anchor='ls');return max(f.getlength(text),b[2]-min(0,b[0]))/SCALE
    def wrap(self,text,width,size,bold=False):
        lines=[]
        for explicit in text.split('\n'):
            line=''
            for word in explicit.split():
                if self.measure(word,size,bold)>width:raise ValueError(f'Termo não cabe sem reduzir fonte: {word!r}')
                test=(line+' '+word).strip()
                if line and self.measure(test,size,bold)>width:lines.append(line);line=word
                else:line=test
            lines.append(line)
        return lines if text else []
    def block_metrics(self,lines,size,bold=False):
        if not lines:return (0,0,0)
        f=self.font(size,bold);a,d=f.getmetrics();a/=SCALE;d/=SCALE;step=max(size*1.16,a+d)
        return a,d,a+d+(len(lines)-1)*step
    def texts(self,lines,x,y,size,bold=False,color='text',align='center'):
        a,d,h=self.block_metrics(lines,size,bold);step=max(size*1.16,a+d)
        for i,line in enumerate(lines):
            if line:self.commands.append(('text',x,y+a+i*step,line,size,bold,PALETTE[color],align))
        return h
    def rect(self,x,y,w,h,fill,stroke=None,radius=0):self.commands.append(('rect',x,y,w,h,PALETTE[fill],PALETTE[stroke] if stroke else None,radius))
    def line(self,pts,arrow=False):
        self.commands.append(('line',pts))
        if arrow:
            x,y=pts[-1];px,py=pts[-2];dx=x-px;dy=y-py;n=math.hypot(dx,dy)
            if n<4.6:raise ValueError('Conector curto demais')
            ux,uy=dx/n,dy/n;bx,by=x-4.6*ux,y-4.6*uy
            self.commands.append(('poly',[(x,y),(bx-2.6*uy,by+2.6*ux),(bx+2.6*uy,by-2.6*ux)]))
    def card(self,node,x,y,w,h,layout):
        tl,bl,th,bh=layout
        self.boxes.append({'id':node['id'],'x':x,'y':y,'width':w,'height':h,'title_lines':tl,'body_lines':bl})
        self.rect(x,y,w,h,'card','border',3);self.rect(x,y,w,3,'accent')
        top=y+3+(h-3-th-bh-(5 if bl else 0))/2
        self.texts(tl,x+w/2,top,11,True,'title');
        if bl:self.texts(bl,x+w/2,top+th+5,9.5)
    def outputs(self,prefix,alt):
        im=Image.new('RGB',(round(self.w*SCALE),round(self.h*SCALE)),PALETTE['white']);d=ImageDraw.Draw(im)
        svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}pt" height="{self.h}pt" viewBox="0 0 {self.w} {self.h}" role="img">',f'<title>{escape(alt)}</title>']
        def p(x,y):return (round(x*SCALE),round(y*SCALE))
        for cmd in self.commands:
            k,*a=cmd
            if k=='rect':
                x,y,w,h,fill,stroke,r=a;bounds=(*p(x,y),*p(x+w,y+h));d.rounded_rectangle(bounds,radius=round(r*SCALE),fill=fill,outline=stroke,width=SCALE if stroke else 1)
                svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke or "none"}" stroke-width="1"/>')
            elif k=='diamond':
                x,y,w,h=a;pts=[(x+w/2,y),(x+w,y+h/2),(x+w/2,y+h),(x,y+h/2)];d.polygon([p(*v) for v in pts],fill=PALETTE['card'],outline=PALETTE['accent'],width=SCALE);svg.append(f'<polygon points="{" ".join(f"{xx},{yy}" for xx,yy in pts)}" fill="{PALETTE["card"]}" stroke="{PALETTE["accent"]}"/>')
            elif k=='text':
                x,y,text,size,bold,color,align=a;d.text(p(x,y),text,font=self.font(size,bold),fill=color,anchor='ms' if align=='center' else 'ls')
                svg.append(f'<text x="{x}" y="{y}" font-family={quoteattr(self.family)} font-size="{size}" font-weight="{"bold" if bold else "normal"}" text-anchor="{"middle" if align=="center" else "start"}" fill="{color}">{escape(text)}</text>')
            elif k=='line':
                pts=a[0];d.line([p(*v) for v in pts],fill=PALETTE['accent'],width=round(1.25*SCALE));svg.append(f'<polyline points="{" ".join(f"{x},{y}" for x,y in pts)}" fill="none" stroke="{PALETTE["accent"]}" stroke-width="1.25"/>')
            elif k=='poly':
                pts=a[0];d.polygon([p(*v) for v in pts],fill=PALETTE['accent']);svg.append(f'<polygon points="{" ".join(f"{x},{y}" for x,y in pts)}" fill="{PALETTE["accent"]}"/>')
        svg.append('</svg>');prefix=Path(prefix);prefix.parent.mkdir(parents=True,exist_ok=True)
        im.save(str(prefix)+'.png',dpi=(288,288));Path(str(prefix)+'.svg').write_text('\n'.join(svg)+'\n',encoding='utf8')

def require_str(v,name,optional=False):
    if not isinstance(v,str) or (not optional and not v.strip()) or len(v)>3000 or any(ord(c)<32 and c not in '\n\t' for c in v):raise ValueError(f'{name} inválido')
    return v.strip()

def render(spec,prefix,regular=None,bold=None):
    """Generate from explicit semantics; reject unsupported graph rather than guess edges."""
    typ=spec['type'];w=float(spec['width_pt']);max_h=float(spec.get('max_height_pt',720));limit=spec.get('max_per_row',3)
    if typ not in TYPES or not math.isfinite(w) or not 120<=w<=1000 or not math.isfinite(max_h) or not 80<=max_h<=1500 or type(limit)!=int or not 1<=limit<=4:raise ValueError('Tipo ou dimensões fora dos limites do gerador')
    alt=require_str(spec['alt_text'],'alt_text');note=require_str(spec.get('note',''),'note',True)
    groups=spec['groups'];
    if not isinstance(groups,list) or not groups or len(groups)>30:raise ValueError('groups inválido')
    nodes={};rows=[];row_labels=[];row_groups=[];group_ids=[]
    for gi,g in enumerate(groups):
        ns=g['nodes'];label=require_str(g.get('label',''),'label',True)
        if not isinstance(ns,list) or not ns:raise ValueError('Grupo vazio')
        ids=[]
        for n in ns:
            nid=require_str(n['id'],'id');
            if nid in nodes or not re.fullmatch('[A-Za-z0-9_-]{1,40}',nid):raise ValueError('ID duplicado/inválido')
            nodes[nid]={'id':nid,'title':require_str(n['title'],'title'),'body':require_str(n.get('body',''),'body',True)};ids.append(nid)
        group_ids.append(ids)
        for off in range(0,len(ids),limit):rows.append(ids[off:off+limit]);row_labels.append(label if not off else '');row_groups.append(gi)
    if len(nodes)>60:raise ValueError('Divida diagramas com mais de 60 elementos')
    edges=spec.get('edges',[]);emap={}
    for e in edges:
        a,b=e['from'],e['to'];lab=require_str(e.get('label',''),'edge label',True)
        if a not in nodes or b not in nodes or a==b or (a,b) in emap:raise ValueError('Aresta inválida/duplicada')
        emap[a,b]=lab
    chain=lambda ids:list(zip(ids,ids[1:]))
    ids=list(nodes);expected=[];return_edge=None;branch=False
    if typ=='concepts':
        if emap:raise ValueError('Conceitos independentes não admitem conectores')
    elif typ in ('sequential','lifecycle','comparison'):
        if typ!='comparison' and len(groups)!=1:raise ValueError('Fluxo único requer um grupo')
        if typ=='comparison' and (len(groups)<2 or any(not g.get('label') for g in groups)):raise ValueError('Cenários requerem rótulos independentes')
        expected=[edge for g in group_ids for edge in chain(g)]
        if typ=='lifecycle' and spec.get('recurring',False):
            if len(ids)<2:raise ValueError('Ciclo recorrente exige múltiplos elementos')
            return_edge=(ids[-1],ids[0]);expected.append(return_edge)
        if set(expected)!=set(emap):raise ValueError('Arestas não correspondem ao fluxo declarado')
        if any(lab for key,lab in emap.items() if key!=return_edge):raise ValueError('Rótulos de aresta em sequência não suportados; descreva a condição no card ou use fluxo decisório')
    elif typ in ('branch','hierarchy','decision') or (typ=='relationship' and len(groups)==2 and len(group_ids[0])==1):
        branch=True
        if len(groups)!=2 or len(group_ids[0])!=1 or not 2<=len(group_ids[1])<=limit:raise ValueError('Ramificação simples: uma origem e 2–4 destinos em uma linha')
        if any(row_labels):raise ValueError('Rótulos de grupo não suportados nesta topologia')
        expected=[(ids[0],b) for b in group_ids[1]]
        if set(expected)!=set(emap):raise ValueError('Arestas não correspondem à ramificação declarada')
        if typ=='decision' and (any(not emap[e] for e in expected) or len(set(emap.values()))!=len(expected)):raise ValueError('Decisão requer condições distintas em cada saída')
    else: # relationship linear: dependency/association, not necessarily temporal
        if len(groups)!=1 or len(ids)>limit or set(emap)!=set(chain(ids)):raise ValueError('Relacionamento suportado: cadeia em uma linha ou ramificação simples; para topologias complexas use mecanismo equivalente')
    paths,family=font_paths(regular,bold);scene=Scene(w,0,paths,family)
    max_cols=max(map(len,rows));gap=15
    if typ=='relationship' and not branch and any(emap.values()):
        gap=max(15,max(scene.measure(lab,8.5)+8 for lab in emap.values()))
    card_w=(w-30-(max_cols-1)*gap)/max_cols
    if card_w<65:raise ValueError('Largura insuficiente; redistribua em menos colunas')
    if return_edge:
        if any(row_labels):raise ValueError('Ciclo recorrente com rótulo de grupo requer outro layout')
        label=emap[return_edge] or 'Retorno ao início'
        note=(note+'\n' if note else '')+f'{label}: {nodes[return_edge[0]]["title"]} → {nodes[return_edge[1]]["title"]}.'
    layouts={};heights={}
    for nid,n in nodes.items():
        tl=scene.wrap(n['title'],card_w-12,11,True);bl=scene.wrap(n['body'],card_w-12,9.5)
        th=scene.block_metrics(tl,11,True)[2];bh=scene.block_metrics(bl,9.5)[2];layouts[nid]=(tl,bl,th,bh);heights[nid]=max(58,3+12+th+bh+(5 if bl else 0))
    all_h=max(heights.values());ys=[];positions={};y=15
    # Frame drawn after height calculation but before the recorded commands.
    for i,row in enumerate(rows):
        if row_labels[i]:
            ls=scene.wrap(row_labels[i],w-30,10,True);height=scene.texts(ls,15,y,10,True,'title','left');y+=max(15,height+3)
        h=max(heights[n] for n in row) if branch else all_h
        if branch and typ=='decision' and i==0: # diamond with safe central text area
            h=max(76,heights[row[0]]*1.8)
        start=(w-(len(row)*card_w+(len(row)-1)*gap))/2
        for j,nid in enumerate(row):
            x=start+j*(card_w+gap);positions[nid]=(x,y,card_w,h)
            if branch and typ=='decision' and i==0:
                # A rectangle-like diamond has limited interior width. Rewrap to 45% width and check height.
                n=nodes[nid];tl=scene.wrap(n['title'],card_w*.45,11,True);bl=scene.wrap(n['body'],card_w*.45,9.5);th=scene.block_metrics(tl,11,True)[2];bh=scene.block_metrics(bl,9.5)[2];total=th+bh+(5 if bl else 0)
                if total>h*.45:raise ValueError('Decisão longa demais para losango; simplifique sem perda semântica ou use mecanismo equivalente')
                # polygon with border, see custom drawing command
                scene.commands.append(('diamond',x,y,card_w,h));scene.boxes.append({'id':nid,'x':x,'y':y,'width':card_w,'height':h,'title_lines':tl,'body_lines':bl})
                top=y+(h-total)/2;scene.texts(tl,x+card_w/2,top,11,True,'title');scene.texts(bl,x+card_w/2,top+th+(5 if bl else 0),9.5)
            else:scene.card(nodes[nid],x,y,card_w,h,layouts[nid])
        y+=h;ys.append(y)
        if i<len(rows)-1:y+=max(24,30 if any(emap.values()) else 24) if branch else 13
    if branch:
        x0,y0,cw,ch=positions[ids[0]];sx=x0+cw/2;bottom=y0+ch;dest=[positions[n] for n in group_ids[1]];top=dest[0][1];bus=bottom+8
        scene.line([(sx,bottom),(sx,bus)]);centers=[x+cw/2 for x,_,cw,_ in dest];scene.line([(min(centers+[sx]),bus),(max(centers+[sx]),bus)])
        for nid,center in zip(group_ids[1],centers):
            label=emap[ids[0],nid];scene.line([(center,bus),(center,top)],True)
            if label:
                # Offset labels to right of arrows; prevent collision with neighboring routes.
                ls=scene.wrap(label,card_w/2-5,8.5);hh=scene.block_metrics(ls,8.5)[2]
                if hh>top-bus-5:raise ValueError('Rótulo de relação demasiado longo para a área reservada')
                scene.texts(ls,center+4,bus+1,8.5,False,'text','left')
    else:
        for a,b in emap:
            if (a,b)==return_edge:continue
            ax,ay,aw,ah=positions[a];bx,by,bw,bh=positions[b]
            if ay==by:
                scene.line([(ax+aw+1,ay+ah/2),(bx-1,by+bh/2)],True)
                if emap[a,b]:
                    scene.texts([emap[a,b]],(ax+aw+bx)/2,ay+ah/2-14,8.5,False,'text')
            else:scene.line([(bx-12,by+bh/2),(bx-1,by+bh/2)],True)
    if return_edge:
        a,b=return_edge;ax,ay,aw,ah=positions[a];bx,by,bw,bh=positions[b]
        scene.line([(ax+aw,ay+ah/2),(w-7,ay+ah/2),(w-7,7),(bx+bw/2,7),(bx+bw/2,by)],True)
    if note:
        y+=7;ls=scene.wrap(note,w-30,8.5);y+=scene.texts(ls,w/2,y,8.5,False,'note')
    scene.h=round(y+15,3)
    if scene.h>max_h:raise ValueError(f'Figura {scene.h:.1f} pt excede altura disponível {max_h:.1f} pt; redistribua/divida ou solicite orientação alternativa')
    scene.commands.insert(0,('rect',.5,.5,w-1,scene.h-1,PALETTE['white'],PALETTE['frame'],0))
    if any(Path(str(prefix)+'.'+ext).exists() for ext in ('png','svg','json')):raise ValueError('Prefixo de saída existente; preserve as evidências anteriores')
    scene.outputs(prefix,alt)
    report={'type':typ,'width_pt':w,'height_pt':scene.h,'scale_px_per_pt':SCALE,'font_family':family,'font_sha256':{k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in zip(('regular','bold'),paths)},'cards':scene.boxes,'edges':edges,'alt_text':alt,'note':note,'scope':'Geometria planejada, medidas de texto e topologia suportada; não prova fidelidade semântica, fonte instalada no editor SVG nem legibilidade no DOCX final.'}
    report['outputs_sha256']={ext:hashlib.sha256(Path(str(prefix)+'.'+ext).read_bytes()).hexdigest() for ext in ('png','svg')};Path(str(prefix)+'.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('spec',type=Path);p.add_argument('--output-prefix',required=True,type=Path);p.add_argument('--font-regular');p.add_argument('--font-bold');a=p.parse_args()
    try:r=render(json.loads(a.spec.read_text(encoding='utf8')),a.output_prefix,a.font_regular,a.font_bold);print(json.dumps(r,ensure_ascii=False,indent=2))
    except (ValueError,KeyError,TypeError,OSError) as e:print('ERRO:',e,file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())
