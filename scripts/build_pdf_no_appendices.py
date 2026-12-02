from pathlib import Path
from io import BytesIO
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, DecodedStreamObject
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit

ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'output/documents/Library_Book_Circulation_Project_Report.pdf'
target=ROOT/'output/documents/Library_Book_Circulation_Project_Report_No_Appendices.pdf'
PAGE_W,PAGE_H=letter
INK='#222B36'; MUTED='#697886'; NAVY='#16243E'; TEAL='#0D817C'

# Use Times New Roman from the machine for replacement text where available.
fonts=[Path('C:/Windows/Fonts/times.ttf'),Path('C:/Windows/Fonts/times.TTF')]
bold_fonts=[Path('C:/Windows/Fonts/timesbd.ttf'),Path('C:/Windows/Fonts/timesbd.TTF')]
font_path=next((x for x in fonts if x.exists()),None)
bold_path=next((x for x in bold_fonts if x.exists()),None)
if font_path:
 pdfmetrics.registerFont(TTFont('ReportTimes',str(font_path))); regular='ReportTimes'
else: regular='Times-Roman'
if bold_path:
 pdfmetrics.registerFont(TTFont('ReportTimes-Bold',str(bold_path))); bold='ReportTimes-Bold'
else: bold='Times-Bold'

def header_footer(c,n):
 c.setFillColor(MUTED); c.setFont(regular,8.04)
 c.drawCentredString(PAGE_W/2,PAGE_H-41.7,'LIBRARY BOOK CIRCULATION & FINE CALCULATION SYSTEM')
 c.setFont(regular,9); c.drawCentredString(PAGE_W/2,34.2,str(n))

def toc_page():
 b=BytesIO(); c=canvas.Canvas(b,pagesize=letter); header_footer(c,7)
 rows=[
  ('3.9 Design Constraints and Ethical Considerations','16','sub'),
  ('3.10 Summary','16','sub'),
  ('CHAPTER FOUR','17','major'),
  ('IMPLEMENTATION AND VERIFICATION','17','major2'),
  ('4.1 Development Environment','17','sub'),
  ('4.2 Implementing the Abstract Item Hierarchy','17','sub'),
  ('4.3 Implementing Loans and Circulation','17','sub'),
  ('4.4 Implementing Local Persistence','17','sub'),
  ('4.5 Terminal Interaction','18','sub'),
  ('4.6 Manual Verification','18','sub'),
  ('4.7 Limitations of the Verification','18','sub'),
  ('4.8 Discussion','18','sub'),
  ('CHAPTER FIVE','20','major'),
  ('SUMMARY, CONCLUSION, AND RECOMMENDATIONS','20','major2'),
  ('5.1 Summary of the Project','20','sub'),
  ('5.2 Summary of Findings','20','sub'),
  ('5.3 Conclusion','20','sub'),
  ('5.4 Recommendations','20','sub'),
  ('5.5 Limitations','21','sub'),
  ('5.6 Suggestions for Further Work','21','sub'),
  ('5.7 Contribution of the Project','21','sub'),
  ('REFERENCES','22','major'),
 ]
 y=720
 for label,num,kind in rows:
  indent=12 if kind=='sub' else 0
  size=9.2 if kind.startswith('major') else 9.0
  face=bold if kind.startswith('major') else regular
  c.setFillColor(INK); c.setFont(face,size)
  x=72+indent; right=540
  c.drawString(x,y,label)
  c.drawRightString(right,y,num)
  label_w=pdfmetrics.stringWidth(label,face,size)
  num_w=pdfmetrics.stringWidth(num,face,size)
  dot_w=pdfmetrics.stringWidth('.',face,size)
  dots=max(0,int((right-x-label_w-num_w-12)/dot_w))
  c.setFont(regular,size); c.drawString(x+label_w+5,y,'.'*dots)
  y-=19.4
 c.save(); b.seek(0); return PdfReader(b).pages[0]

def list_page():
 b=BytesIO(); c=canvas.Canvas(b,pagesize=letter); header_footer(c,8)
 c.setFillColor(NAVY); c.setFont(bold,16.5); c.drawCentredString(PAGE_W/2,690,'LIST OF TABLES AND FIGURES')
 x=72; y=642
 c.setFillColor(INK); c.setFont(bold,11); c.drawString(x,y,'Tables'); y-=28
 tables=['Table 3.1 Functional requirements','Table 3.2 Non-functional requirements','Table 3.3 Main classes and responsibilities','Table 3.4 Sample fine policies','Table 4.1 Manual verification record']
 c.setFont(regular,11)
 for item in tables:
  c.circle(x+4,y+4,2.2,stroke=0,fill=1); c.drawString(x+18,y,item); y-=23
 y-=16; c.setFont(bold,11); c.drawString(x,y,'Figures'); y-=28; c.setFont(regular,11)
 figures=['Figure 3.1 System architecture','Figure 3.2 Item inheritance and polymorphic fine calculation','Figure 3.3 Circulation and fine assessment workflow']
 for item in figures:
  c.circle(x+4,y+4,2.2,stroke=0,fill=1); c.drawString(x+18,y,item); y-=23
 c.save(); b.seek(0); return PdfReader(b).pages[0]

def paragraph_overlay():
 b=BytesIO(); c=canvas.Canvas(b,pagesize=letter)
 text='Chapter One introduces the project and its scope. Chapter Two reviews the relevant concepts and the chosen design approach. Chapter Three describes requirements, architecture, data design, and algorithms. Chapter Four explains the Java implementation and the manual verification performed. Chapter Five summarises the work, states its limitations, and recommends possible extensions. References follow the chapters.'
 font_size=11.52; lines=simpleSplit(text,regular,font_size,468)
 # Match the original paragraph's position and leading on page 10.
 y=162.14
 c.setFillColor(INK); c.setFont(regular,font_size)
 for line in lines:
  c.drawString(72.024,y,line); y-=14.52
 c.save(); b.seek(0); return PdfReader(b).pages[0]

reader=PdfReader(str(source)); writer=PdfWriter()
if len(reader.pages)!=24: raise RuntimeError(f'Expected 24-page source, got {len(reader.pages)}')
for i in range(22):
 page=reader.pages[i]
 if i==6: page=toc_page()
 elif i==7: page=list_page()
 elif i==9:
  data=page.get_contents().get_data()
  start=data.find(b'/Span <</MCID 31')
  if start<0: raise RuntimeError('Could not find Chapter 1.7 paragraph content to update')
  next_span=data.find(b'/Span <</MCID 32',start)
  if next_span<0: raise RuntimeError('Could not delimit the old report-organization paragraph')
  end=data.rfind(b'EMC',start,next_span)+3
  if end<start: raise RuntimeError('Could not find paragraph boundary')
  new_data=data[:start]+data[end:]
  stream=DecodedStreamObject(); stream.set_data(new_data)
  page[NameObject('/Contents')]=stream
  overlay=paragraph_overlay()
  page.merge_page(overlay)
 writer.add_page(page)
writer.add_metadata({
 '/Title':'Library Book Circulation & Fine Calculation System',
 '/Subject':'CSC 303 Java group project report',
 '/Author':'CSC 303 Group',
 '/Keywords':'Java, library circulation, polymorphism, fine calculation'
})
with target.open('wb') as f: writer.write(f)
print(target)
