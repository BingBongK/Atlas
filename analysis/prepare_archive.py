"""Prepare the local private Colab replay. Model execution requires Colab."""
import base64
import json
import zlib
from archive_inputs import packet
from retest_atoms import OUT, ROOT


def cell(code):
    return dict(cell_type='code',metadata={},execution_count=None,outputs=[],
                source=code.strip().splitlines(keepends=True))


def prepare():
    data = packet()
    packed = base64.b64encode(zlib.compress(json.dumps(data,ensure_ascii=False).encode())).decode()
    lines = '\n'.join(repr(packed[j:j+144]) for j in range(0,len(packed),144))
    def module(name):
        return (ROOT/'analysis'/name).read_text(encoding='utf-8-sig')
    judge = 'def judge('+module('atomic_judge.py').split('def judge(')[1]
    trial = module('archive_trials.py').replace('from atomic_judge import judge','')
    setup = """import base64,zlib,json
from google.colab import ai
def generate(prompt):
    return ai.generate_text(prompt,model_name='google/gemini-3.5-flash-lite')
def save(key,data):
    with open('arch-'+key+'.json','w',encoding='utf-8') as f:
        json.dump(data,f)
if 'cache304' not in globals(): cache304={}
"""
    cells = [cell(setup+judge+'\n'+trial+'\ndata=json.loads(zlib.decompress(base64.b64decode(\n'+lines+'\n)))'),
             cell("""n=news(data,generate,cache304)
save('NewsVerdicts',{k:n[k] for k in ['control','news']})
save('NewsFacts',n['claims'])"""),
             cell("""english=translate(data,generate,cache304)
save('Translations',english)
save('TranslatedLabse',embed(english,'sentence-transformers/LaBSE'))"""),
             cell("""save('EnglishRanks',embed(english,'sentence-transformers/all-MiniLM-L6-v2'))"""),
             cell("""from google.colab import files
import zipfile
with zipfile.ZipFile('atlas304-results.zip','w',zipfile.ZIP_DEFLATED) as z:
    for key in ('NewsVerdicts','NewsFacts','Translations','TranslatedLabse','EnglishRanks'):
        z.write('arch-'+key+'.json')
files.download('atlas304-results.zip')""")]
    for c in cells:
        compile(''.join(c['source']),'replay','exec')
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'Atlas-304-replay.ipynb').write_text(json.dumps(dict(nbformat=4,nbformat_minor=4,
        metadata={'kernelspec':dict(name='python3',display_name='Python 3')},cells=cells)),encoding='utf8')


if __name__=='__main__':
    prepare()
