import os,re
from pathlib import Path
from docx import Document
from docx.shared import Pt,Mm,RGBColor
from docx.oxml.ns import qn
a=Path(os.environ['OMNIS_AI_WORK'])
s=(a/'dist/OMNIS_발표대본_5분.md').read_text('utf8')
d=Document()
sec=d.sections[0]
sec.page_width=Mm(210);sec.page_height=Mm(297)
sec.left_margin=Mm(21);sec.right_margin=Mm(21);sec.top_margin=Mm(20);sec.bottom_margin=Mm(20)
d.core_properties.author='김경은'
d.core_properties.title='OMNIS AI+ Studio 3.0 발표 대본'
def p(text,size=11.5,color='183048',bold=False,space=6,before=0,kind=None):
    v=d.add_paragraph(style=kind)
    v.paragraph_format.line_spacing=1.27
    v.paragraph_format.space_after=Pt(space)
    v.paragraph_format.space_before=Pt(before)
    r=v.add_run(text)
    r.font.name='Malgun Gothic'
    r._element.rPr.rFonts.set(qn('w:eastAsia'),'맑은 고딕')
    r.font.size=Pt(size);r.font.color.rgb=RGBColor.from_string(color);r.bold=bold
    return v
parts=s.strip().split('\n## ')
for i in range(4):
    if i:d.add_page_break()
    p(f'OMNIS    /    LLMOps 기말 프로젝트       ·       개인 프로젝트 김경은          {i+1:02}   /   04',10,'006D65',True,9)
    p(['5분 발표 대본','화면에서 확인할 근거','오류와 복구, 운영 판단','예상 질의응답'][i],23,'102842',True,10,0,'Heading 1')
    if i==0:p('12쪽 발표자료를 기준으로 나눈 예상 시간입니다. 5분 시연 영상은 별도 내레이션으로 구성했습니다.',10,'48647C',False,8)
    if i<3:
        for block in parts[1+i*4:5+i*4]:
            title,text=block.strip().split('\n\n')
            p(title,12.8,'006D65',True,5,10,'Heading 2')
            p(text,11.2,'183048',False,7)
    else:
        for block in parts[13].strip().split('\n\n')[1:]:
            if block.startswith('**'):p(block.strip('*'),12.5,'006D65',True,4,9,'Heading 2')
            else:p(block,11.2)
d.save(a/'dist/OMNIS_발표대본_5분.docx')
