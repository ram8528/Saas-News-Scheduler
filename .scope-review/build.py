from content import *
import re
from pathlib import Path
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE

doc=Document()
doc.core_properties.title=title
doc.core_properties.author="Product planning"
sec=doc.sections[0]
sec.page_width=Inches(8.5)
sec.page_height=Inches(11)
sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Inches(1)
sec.footer_distance=Inches(.48)
def ot(name,**atts):
    o=OxmlElement('w:'+name)
    for k,v in atts.items():o.set(qn('w:'+k),str(v))
    return o
def style(name,size,heavy=False,before=0,after=6,spacing=1.10,color='000000'):
    if name not in doc.styles: doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
    st=doc.styles[name]
    st.font.name='Times New Roman'
    fonts=st.element.get_or_add_rPr().rFonts
    for key in list(fonts.attrib):
        if 'theme' in key.lower(): del fonts.attrib[key]
    st.font.size=Pt(size)
    st.font.bold=heavy
    st.font.color.rgb=RGBColor.from_string(color)
    st.font.italic=False
    pf=st.paragraph_format
    pf.line_spacing=spacing
    pf.space_before=Pt(before);pf.space_after=Pt(after)
    for border in st.element.xpath('w:pPr/w:pBdr'):border.getparent().remove(border)
    for node in st.element.xpath('w:rPr/w:spacing'):node.getparent().remove(node)
    return st
style('Normal',12)
style('Title',19,True,after=7)
style('Heading 1',15,True,before=11,after=5)
style('Heading 2',13,True,before=9,after=5)
style('Cell text',11.5,after=0,spacing=1.04)
style('Column',11.5,True,after=0,spacing=1.02,color='FFFFFF')
style('Side note',11,after=5,color='364A5C')
style('Exit',11.5,before=5,after=0)
style('Footer',10,after=0,color='536579')
foot=sec.footer.paragraphs[0]
foot.style='Footer'
foot.alignment=WD_ALIGN_PARAGRAPH.CENTER
foot.add_run('Live News Scheduler     /     Project scope                                      ')
foot.add_run('Page ')
foot._p.append(ot('fldSimple',instr='PAGE'))
foot.add_run(' of ')
foot._p.append(ot('fldSimple',instr='NUMPAGES'))
md=[]
def heading(t,new=False):
    p=doc.add_paragraph(t,'Heading 1')
    if new:
        p.paragraph_format.page_break_before=True
        p.paragraph_format.space_before=Pt(0)
        for r in p.runs:r.font.size=Pt(17)
    md.extend(['## '+t,''])
def paragraph(t,st='Normal'):
    doc.add_paragraph(t,st)
    md.extend([t,''])
def link(p,txt):
    rid=p.part.relate_to(url,RT.HYPERLINK,is_external=True)
    h=ot('hyperlink');h.set(qn('r:id'),rid)
    r=ot('r');props=ot('rPr')
    props.append(ot('color',val='005C8A'));props.append(ot('u',val='single'))
    r.append(props);x=ot('t');x.text=txt;r.append(x);h.append(r);p._p.append(h)
def text(p,s):
    if '[Open original]' in s:
        a,b=s.split('[Open original]')
        h,t=a.split('\n',1)
        p.add_run(h+'\n').bold=True;p.add_run(t);link(p,'Open original');p.add_run(b).bold=True
    else:p.add_run(s)
def table(cols,rows,widths,pad=72,write=True):
    if write:
        md.append('| '+' | '.join(cols)+' |')
        md.append('| '+' | '.join(['---']*len(cols))+' |')
        for row in rows:
            md.append('| **'+row[0]+'** | '+' | '.join(row[1:]).replace('\n','<br>').replace('[Open original]','[Open original]('+url+')')+' |')
        md.append('')
    tbl=doc.add_table(rows=0,cols=len(cols))
    tbl.autofit=False
    pr=tbl._tbl.tblPr
    pr.find(qn('w:tblW')).set(qn('w:w'),'9360')
    pr.find(qn('w:tblW')).set(qn('w:type'),'dxa')
    for c,w in zip(tbl.columns,widths):c.width=Inches(w)
    borders=ot('tblBorders')
    for side in ('top','bottom','left','right','insideV','insideH'):
        borders.append(ot(side,val='single',sz=4,color='D9D9D9'))
    pr.append(borders)
    margins=ot('tblCellMar')
    for side in ('top','bottom','left','right'):margins.append(ot(side,w=pad if side in ('top','bottom') else 104,type='dxa'))
    pr.append(margins)
    for i,row in enumerate([cols]+rows):
        tr=tbl.add_row()
        opt=tr._tr.get_or_add_trPr();opt.append(ot('cantSplit'))
        if i==0:opt.append(ot('tblHeader',val=1))
        for j,(cell,s) in enumerate(zip(tr.cells,row)):
            cell.width=Inches(widths[j])
            cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP
            cell._tc.get_or_add_tcPr().append(ot('shd',fill='254965' if not i else ('F2F6F8' if i%2==0 else 'FFFFFF')))
            p=cell.paragraphs[0]
            p.style='Cell text' if i else 'Column'
            if not i:p.paragraph_format.keep_with_next=True
            if isinstance(s,tuple):
                for k,task in enumerate(s):
                    if k:
                        p=cell.add_paragraph(style='Cell text')
                        p.paragraph_format.space_before=Pt(2)
                    p.paragraph_format.left_indent=Pt(14)
                    p.paragraph_format.first_line_indent=Pt(-14)
                    p.add_run(('a.  ','b.  ')[k]+task)
            elif i and j==0:
                p.add_run(s).bold=True
            else:text(p,s)
doc.add_paragraph(title,'Title')
md.extend(['# '+title,''])
paragraph(goal)
heading('Delivery and freshness')
table(['Requirement','Dashboard behavior'],schedule,[1.37,5.13])
heading('News coverage')
table(['Topic','Include'],topics,[1.62,4.88])
heading('Scope boundaries')
for label,t in constraints:
    p=doc.add_paragraph();p.add_run(label+'. ').bold=True;p.add_run(t)
    md.extend(['**'+label+'.** '+t,''])
heading('Dashboard layout',True)
paragraph(ui_note)
table(['Screen order','What the reader sees'],ui,[1.43,5.07],84)
heading('What enters the feed')
table(['Situation','Selection rule'],conditions,[1.45,5.05],80)
estimate=("Estimate for one full-stack developer with part-time product review. Allow 13 working days, "
          "including a two-day pilot, assuming source access and hosting are available. Each phase builds on the previous one.")
for idx,(name,days,owner,items,gate) in enumerate(phases,1):
    if idx==1:
        heading('Work plan for discovery and news collection',True)
        paragraph(estimate,'Side note')
    if idx==4:
        heading('Work plan for the dashboard and launch',True)
        paragraph('The dashboard can use sample data while collection is being tested. Connect the live feed before the scheduling tests and run the pilot only after those tests pass.','Side note')
    h=f'Phase {idx}. {name}'
    p=doc.add_paragraph(h,'Heading 2')
    p.add_run('    '+days).font.size=Pt(11.5)
    md.extend(['### '+h,'',f'{days}, led by the {owner.lower()}.',''])
    rows=[]
    for j,(task,a,b) in enumerate(items,1):
        code=f'{idx}.{j}'
        rows.append((code+'  '+task,(a,b)))
        md.extend([f'**{code}  {task}**','',f'- [ ] {a}',f'- [ ] {b}',''])
    table(['Task','Subtasks'],rows,[1.81,4.69],60,False)
    p=doc.add_paragraph(style='Exit')
    p.add_run(owner+' sign-off. ').bold=True
    p.add_run(gate)
    md.extend(['**Completion check.** '+gate,''])
heading('Acceptance tests and launch decision',True)
paragraph('Run these checks before the pilot. Use a controlled clock so the team can test a full week, late arrivals and expiry in minutes. All times below are IST.','Side note')
table(['Test','Scenario','Expected result'],acceptance,[1.22,2.30,2.98],66)
heading('Release criteria')
for label,t in release:
    p=doc.add_paragraph();p.add_run(label+'. ').bold=True;p.add_run(t)
    md.extend(['**'+label+'.** '+t,''])
doc.save('Live News Scheduler - Project Scope.docx')
Path('PROJECT_SCOPE.md').write_text('\n'.join(md),encoding='utf-8')
