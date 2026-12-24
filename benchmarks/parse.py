import csv, re, html, datetime, email.utils, xml.etree.ElementTree as ET, pathlib,json
from pathlib import Path
def clean(x):
 return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>', ' ', x or ''))).strip()
rows=[]
for src in csv.DictReader(open('reports/coverage/Malaysia-RSS.csv',encoding='utf-8-sig')):
 if not int(src['Last24h']):continue
 n=src['Publisher']
 p='Oriental Daily' if n=='Oriental Daily' else src['Feed'].split('/')[2].removeprefix('www.')
 for item in ET.parse('datasets/private/my/'+p+'.xml').iter('item'):
  a={x.tag.split('}')[-1]:x.text for x in item}
  age=(datetime.datetime.fromisoformat(src['CheckedUTC']+'+00:00')-email.utils.parsedate_to_datetime(a['pubDate'])).total_seconds()
  if not 0<=age<=86400:continue
  title=clean(a['title'])
  body=max([clean(a.get(k)) for k in ('description','encoded')],key=len)
  txt=title+'\n'+body
  lang='ms' if '/bahasa/' in a['link'] else {'English':'en','Malay':'ms','Tamil':'ta','Chinese':'zh'}[src['Language']]
  if re.search('Pahang|Fuziah|Rosdy|kingmaker|彭亨|彭希盟|彭大臣|傅芝雅|旺罗斯迪|பகாங்|ரோஸ்டி',txt,re.I): print(len(rows),n,title[:95])
  rows.append(dict(i=len(rows),name=n,title=title,body=body,url=a['link'],lang=lang))
print(len(rows),len(set(r['url'] for r in rows)))
Path('datasets/private/reparsed.json').write_text(json.dumps(rows),encoding='utf8')
