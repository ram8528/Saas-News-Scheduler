from pathlib import Path
import pypdfium2 as pdf
from docx import Document
from content import url
import re
doc=Document('Live News Scheduler - Project Scope.docx')
md=Path('PROJECT_SCOPE.md').read_text(encoding='utf8')
assert any(rel.target_ref==url for rel in doc.part.rels.values() if rel.is_external)
assert url in md and md.count('- [ ]')==36
assert len(re.findall(r'^\*\*[1-6]\.[1-3] ',md,re.M))==18
assert len(re.findall(r'^### Phase ',md,re.M))==6
folder=Path('.scope-review')
pfd=pdf.PdfDocument(folder/'layout.pdf')
for i,page in enumerate(pfd):
    pgtext=page.get_textpage().get_text_bounded().replace('\r\n',' ')
    print(i+1,pgtext[:64],'...',pgtext[-145:])
    page.render(scale=4/3).to_pil().save(folder/('page-%d.png'%(i+1)))
