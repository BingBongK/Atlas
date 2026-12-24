import json, csv, urllib.request, re, html, email.utils,datetime,concurrent.futures,xml.etree.ElementTree as ET
from pathlib import Path
a=json.loads(Path('datasets/private/set.json').read_text(encoding='utf8'))
old={r[k] for r in a for k in ['url','title']}
src=[r for r in csv.DictReader(open('reports/coverage/Malaysia-RSS.csv',encoding='utf-8-sig')) if int(r['Last24h'])]
def clean(txt):
 return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]*>',' ',txt or ''))).strip()
def read(r):
 out=[]
 try:
  resp=urllib.request.urlopen(urllib.request.Request(r['Feed'],headers={'User-Agent':'Atlas RSS reader/1.0'}),timeout=12)
  for item in ET.fromstring(resp.read(5000000)).iter('item'):
   d={k.tag.split('}')[-1]:k.text for k in item}
   title=clean(d.get('title')); link=d.get('link');body=max(clean(d.get(k)) for k in ['description','encoded'])
   if not title or title in old or link in old or len(body)<90:continue
   when=email.utils.parsedate_to_datetime(d['pubDate']).astimezone(datetime.timezone.utc)
   if not '2026-12-21'<=when.isoformat()<=datetime.datetime.now(datetime.timezone.utc).isoformat():continue
   out.append(dict(title=title,body=body[:600],name=r['Publisher'],url=link,date=when.isoformat(),lang='ms' if '/bahasa/' in link else {'English':'en','Chinese':'zh','Malay':'ms','Tamil':'ta'}[r['Language']]))
 except Exception as e: print(r['Publisher'],type(e).__name__,str(e)[:95])
 print(r['Publisher'],len(out));return out[:3]
with concurrent.futures.ThreadPoolExecutor(8) as ex:f=[a for b in ex.map(read,src) for a in b]
for i,r in enumerate(f): r['i']=304+i
Path('datasets/private/new-sample.json').write_text(json.dumps(f,ensure_ascii=False),encoding='utf8')
Path('datasets/private/new-sample-input.txt').write_text(json.dumps([{k:v for k,v in r.items() if k!='url'} for r in f],ensure_ascii=False),encoding='utf8')
