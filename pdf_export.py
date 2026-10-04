"""Saved conversation PDF with lane-specific bibliography and safe link targets."""
import base64,html,io,re,json
from urllib.parse import urlparse
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,KeepTogether
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

def bibliography(out):
 raw=out.get('citations_obj') or out.get('citations') or {}
 items=raw.items() if isinstance(raw,dict) else enumerate(raw,1) if isinstance(raw,list) else []
 rows=[]
 for index,(key,value) in enumerate(items,1):
  if isinstance(value,str):
   try:value=json.loads(value)
   except ValueError:value={'citation':value}
  if not isinstance(value,dict):continue
  match=re.match(r'^\[(\d+)\]',str(key));number=match.group(1) if match else str(key) if str(key).isdigit() else str(index)
  title=str(value.get('title') or value.get('document_number') or value.get('citation') or key)
  title=re.sub(r'\[URL:.*','',title)
  title=re.sub(r'\s+',' ',title).strip()
  for _ in range(4):
   clean=re.sub(r'(.{8,160}?)(?:\s*\1){2,}',r'\1',title)
   if clean==title:break
   title=clean
  title=title[:500]
  authors=value.get('authors') or value.get('source') or ''
  if isinstance(authors,list):authors=', '.join(map(str,authors))
  urls=value.get('url') or value.get('urls') or []
  if isinstance(urls,str):urls=[urls]
  if not urls:urls=re.findall(r'https?://[^\s\]\'"<>]+',str(key))
  safe=[]
  for url in urls if isinstance(urls,list) else []:
   if isinstance(url,str) and urlparse(url).scheme in ('http','https') and urlparse(url).netloc and url not in safe:safe.append(url)
  rows.append((number,title,str(authors)[:300],safe))
 return rows

def build_pdf(turns):
 buffer=io.BytesIO();styles=getSampleStyleSheet()
 for name in ['Title','Heading2','Heading3']:styles[name].keepWithNext=True
 styles['BodyText'].splitLongWords=True
 story=[Paragraph('WirelessChat - saved conversation',styles['Title'])]
 def space(n=8):
  s=Spacer(1,n);s.keepWithNext=True;story.append(s)
 for turn in turns:
  space(16);story.append(Paragraph(html.escape(turn['question']),styles['Heading2']))
  result=turn['result']
  for lane,out in result.get('outputs',{'arxiv':result}).items():
   if not isinstance(out,dict):continue
   space(10);story.append(Paragraph({'arxiv':'arXiv','tdocs':'3GPP TDocs','tstr':'3GPP TS/TR'}.get(lane,lane),styles['Heading3']))
   text=str(out.get('end_output') or out.get('final_output') or '').replace('\\n','\n')
   lines=text.split('\n');i=0
   while i<len(lines):
    line=lines[i]
    if line.strip().startswith('|') and i+1<len(lines) and re.match(r'^\s*\|?[: -]+\|',lines[i+1]):
     cells=lambda x:[Paragraph(html.escape(c.strip()),styles['BodyText']) for c in x.strip().strip('|').split('|')]
     rows=[cells(line)];i+=2
     while i<len(lines) and lines[i].strip().startswith('|'):rows.append(cells(lines[i]));i+=1
     table=Table(rows,repeatRows=1,colWidths=[515.27/len(rows[0])]*len(rows[0]));table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e5e5ff')),('VALIGN',(0,0),(-1,-1),'TOP'),('GRID',(0,0),(-1,-1),.3,colors.lightgrey),('BOTTOMPADDING',(0,0),(-1,-1),8)]));story.append(table);space();continue
    if line.strip():
     if re.match(r'^\s*(?:#{1,4}\s*)?(?:\*\*)?References?\s*:?(?:\*\*)?\s*$',line,re.I):i+=1;continue
     if re.match(r'^#{1,4} ',line):story.append(Paragraph(html.escape(re.sub(r'^#{1,4} ','',line)),styles['Heading3']))
     elif not re.match(r'^\s*\[\d+\].*\[URL:',line):
      clean=re.sub(r'\[URL:[^\]]*\]','',line)
      safe=re.sub(r'\*\*([^*]+)\*\*',r'<b>\1</b>',html.escape(clean));story.append(Paragraph(safe,styles['BodyText']))
    else:space()
    i+=1
   refs=bibliography(out)
   if refs:
    space(12);story.append(Paragraph('Sources',styles['Heading3']))
    story.append(Paragraph('Citation numbers are specific to this source lane. Source records do not independently verify a claim.',styles['BodyText']))
    for number,title,authors,urls in refs:
     group=[Spacer(1,6),Paragraph('['+html.escape(number)+'] '+html.escape(title)+(('<br/>'+html.escape(authors)) if authors else ''),styles['BodyText'])]
     for url in urls:
      target=html.escape(url,quote=True);group.append(Paragraph('<link href="'+target+'" color="#554b92">'+html.escape(url)+'</link>',styles['BodyText']))
     story.append(KeepTogether(group))
 def number(canvas,doc):canvas.setFont('Helvetica',9);canvas.drawRightString(550,24,'WirelessChat by Harsh Kashyap and Shela Wu, advisor Dennis Shasha | Page '+str(doc.page))
 SimpleDocTemplate(buffer,rightMargin=40,leftMargin=40,topMargin=40,bottomMargin=40).build(story,onFirstPage=number,onLaterPages=number)
 return buffer.getvalue()
