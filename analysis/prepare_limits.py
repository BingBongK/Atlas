"""Prepare a standalone local replay with the fixed texts, no grades or keys."""
import base64
import json
import zlib
from archive_inputs import packet,load
from retest_atoms import OUT,ROOT


def code():
    texts = [packet()['texts'],load('arch-Translations.json')]
    b = base64.b64encode(zlib.compress(json.dumps(texts,ensure_ascii=False).encode())).decode()
    source = (ROOT/'analysis/token_limits.py').read_text(encoding='utf-8-sig')
    return '# Atlas 304 | fixed LaBSE token limits\nimport json,base64,zlib\n'+source+'''
limit_inputs=json.loads(zlib.decompress(base64.b64decode(
'''+'\n'.join(repr(b[j:j+144])for j in range(0,len(b),144))+'''
)))
limit_results=run_limits(*limit_inputs)
print("TokenStart"+base64.b64encode(zlib.compress(json.dumps(limit_results).encode())).decode()+"TokenEnd")
'''


if __name__=='__main__':
    s=code()
    compile(s,'trial','exec')
    OUT.mkdir(exist_ok=True,parents=True)
    s+='\nfrom google.colab import files\nwith open("arch-Token.json","w") as f: json.dump(limit_results,f)\nfiles.download("arch-Token.json")\n'
    notebook=dict(nbformat=4,nbformat_minor=4,metadata={'kernelspec':dict(name='python3',display_name='Python 3')},
                  cells=[dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=s.splitlines(keepends=True))])
    (OUT/'Atlas-token-replay.ipynb').write_text(json.dumps(notebook),encoding='utf8')
