import re,json,csv,html,collections,itertools,difflib
from pathlib import Path
rows=json.loads(Path('datasets/private/set.json').read_text(encoding='utf8'))
arts=[rows[int(r['i'])] for r in csv.DictReader(open('datasets/private/bench/groups.csv',encoding='utf-8-sig')) if r['lead_group']=='13']
verbs=r'\b(?:said|says|warned|challenged|dared|stressed|reported|told|berkata|menegaskan|katanya|dilaporkan|menolak|menyifatkan|mencabar|menggesa|mengulas|menurut|merujuk)\b|表示|回应|强调|声称|促请|指出|提醒|கூறினார்|தெரிவித்தார்|குறிப்பிட்டார்|மறுத்த|நிராகரித்தார்'
patterns={
'Conditional government change':[r'Fuziah|புசியா|புஸியா|傅芝雅',r'could fall|boleh tumbang|mampu menumbangkan|使国阵州政府倒台|可能会垮|கவிழ்ந்துவிடும்'],
'Stability rationale':[r'prioritise stability|interests of political stability|mengutamakan kestabilan|ஸ்திரத்தன்மைக்கும்'],
'Challenge from Wan Rosdy':[r'if she dares|kalau dia berani|jika.*berani|有胆量|துணிச்சல் இருந்தால்'],
'No PH discussion or consensus':[r'tidak pernah dibincangkan|从未讨论'],
'PAS rejects cooperation':[r'\bpas\b',r'menolak',r'kerjasama|bekerjasama'],
'Review agreement':[r'umno|巫统',r'perjanjian|协议'],
'Seat count':[r'\bPH\b',r'eight|lapan|எட்டு',r'seats|kerusi|இடங்க'],
}

if __name__ == "__main__":
    hits=collections.defaultdict(set);out=[]
    for a in arts:
     text=re.split('The post |©',a['body'])[0]
     parts=[x.strip() for x in re.split(r'(?<=[.!?])\s+|(?<=。)',text) if x.strip()]
     for j,s in enumerate(parts):
      topics=[k for k,rx in patterns.items() if all(re.search(p,s,re.I) for p in rx)]
      for k in topics:hits[k].add(a['i'])
      if re.search(verbs,s,re.I) or topics:
       out.append([a['i'],a['name'],a['lang'],j+1,' / '.join(topics) or 'Other attribution',a['url']])
    print(len(out),hits)
    for a,b in itertools.combinations(arts,2):
     if a['lang']==b['lang']:
      words=lambda t:re.findall(r'\w+',t['body'].lower())
      score=difflib.SequenceMatcher(None,words(a),words(b),autojunk=False).ratio()
      if score>.5:print(a['i'],b['i'],score)
    with open('reports/private/Pahang-candidates.csv','w',encoding='utf-8-sig',newline='') as f:
     w=csv.writer(f);w.writerow(['ID','Publisher','Language','Sentence number','Rule match','Link']);w.writerows(out)
