"""Component comparison for a frozen run. No reference labels enter the checks."""
from atlas_structured import numeric_guard, relation_audit, vector_ranks
import ast
from collections import Counter
from difflib import SequenceMatcher


def resolve_entities(edges):
    # Preserve uncertain names. Only exact normalized strings are merged.
    groups = {}
    for key,e in edges.items():
        for field in ("actor","object","speaker","upstream"):
            value=e.get(field,'').strip()
            if value:
                groups.setdefault(" ".join(value.casefold().split()),[]).append([key,field])
    return groups


def review_variants(rows, records, relations, ranking):
    """A/B/C/D/E variants. Retrieval orders candidate evidence, never certifies it."""
    lookup={r['i']:r for r in rows}
    report={}
    for v in records:
        k=v['key']
        ids=ast.literal_eval(v['final_ids'])
        text=v['final']
        if not text or not ids:
            report[k]={m:dict(text='',ids=[],state='held') for m in 'ABCDE'}
            continue
        ranked=ranking.get(k,[])
        if any(i not in lookup for i in ids) or len(set(ids))!=len(ids):
            raise ValueError('Invalid baseline citations')
        order=sorted(ids,key=lambda i:ranked.index(i) if i in ranked else len(ranked))
        # Relationship metadata cannot replace the raw source
        edges={i:relations.get(f'{k}/{i}',{}) for i in ids}
        valid=[i for i in ids if edges[i].get('verdict')=='support'
               and edges[i].get('exact') and edges[i].get('quote','').strip()
               and any(edges[i]['quote'] in lookup[i][f] for f in ('title','body'))]
        reviewed={}
        for mode in 'ABCDE':
            citations=order if mode in 'BE' else ids
            if mode in 'CE':
                citations=[i for i in citations if i in valid]
            sources=[lookup[i] for i in citations]
            result=dict(text=text if citations else '',ids=citations,state='retained' if citations else 'held')
            if mode in 'DE' and citations:
                guard=numeric_guard(text,sources)
                result.update(guard)
                if guard['warnings']:
                    result['state']='review'
                elif guard['changes']:
                    result['state']='corrected'
            if mode in 'BE':
                result['candidates']=ranked
            if mode in 'CE':
                result['excluded']=sorted(set(ids)-set(citations))
                result['publishers']=list(dict.fromkeys(a['name'] for a in sources))
                result['common_origin']=shared_origins(sources,edges)
            reviewed[mode]=result
        report[k]=reviewed
    return report


def shared_origins(sources,edges):
    """Indicators of dependence. An empty list does not establish independence."""
    flags=[]
    for field in ('upstream','speaker'):
        counts=Counter(edges[s['i']].get(field,'').strip().casefold() for s in sources)
        if any(v and n>1 for v,n in counts.items()):
            flags.append('repeated '+field)
    if len({s['name'] for s in sources})<len(sources):
        flags.append('same publisher')
    for j,s in enumerate(sources):
        for t in sources[:j]:
            left,right=s['body'].casefold(),t['body'].casefold()
            if min(len(left),len(right))>80 and SequenceMatcher(None,left,right,autojunk=False).ratio()>=.9:
                return flags+['near duplicate']
    return flags


def run_structured(rows, previous, encoder, generate, cache=None, e5=False):
    """Run after verify_atlas. Use only the same headline/lead window used upstream."""
    records=[dict(key=k, final=v['text'] or '', final_ids=str(v['source_ids']))
             for k,v in previous['final_review'].items()]
    queries={v['key']:v['final'] for v in records if v['final']}
    ranking=vector_ranks(queries,rows,encoder,e5)
    edges=relation_audit(records,rows,generate,{} if cache is None else cache)
    return dict(variants=review_variants(rows,records,edges,ranking),relations=edges,
                entities=resolve_entities(edges))


def audit_new_reports(rows, groups, records, generate, encoder, cache):
    """Test a new sample without reference labels or new candidate thresholds.

    Assess each draft against its own source first. Then ask about all *other*
    articles within its predicted event separately, to avoid giving them credit
    based on a high retrieval score or an unrelated shared detail.
    """
    if Counter(i for group in groups for i in group) != Counter(a['i'] for a in rows):
        raise ValueError('Incomplete partition')
    peers = {i:[j for j in group if j != i] for group in groups for i in group}
    extra = []
    for record in records:
        source, = ast.literal_eval(record['final_ids'])
        if peers[source]:
            extra.append(dict(record, final_ids=str(peers[source])))
    queries = {r['key']:r['final'] for r in records}
    ranking = vector_ranks(queries, rows, encoder)
    comparisons = relation_audit(extra, rows, generate, cache)
    return dict(groups=groups, ranking=ranking, comparisons=comparisons)
