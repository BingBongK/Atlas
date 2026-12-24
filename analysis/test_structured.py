import unittest
from atlas_structured import quantities, numeric_guard, relation_audit
from atlas_compare import review_variants,resolve_entities


def src(text,i=1):
    return dict(i=i,name='Daily',title='update',body=text)


class TestStructured(unittest.TestCase):
    def test_scope(self):
        claim='The fund may sell its 35 percent stake in Z.'
        g=numeric_guard(claim,[src("The proposal is to sell about 35% of the fund’s stake.")])
        self.assertEqual(g['text'],'The fund may sell about 35 percent of its stake in Z.')
        self.assertEqual(numeric_guard(claim,[src("It owns a 35% stake.")])['text'],claim)

    def test_preserve_uncertainty(self):
        c='The party claims nearly 28% support.'
        self.assertEqual(numeric_guard(c,[src("28% support")])['text'],'The party claims 28% support.')
        self.assertEqual(numeric_guard(c,[src("hampir 28 peratus")])['text'],c)
        self.assertEqual(numeric_guard(c,[src("28%"),src("hampir 28 peratus",2)])['text'],c)

    def test_units(self):
        for v in ['RM2 million','RM2 juta','200万令吉','2,000,000 ringgit']:
            q=quantities(v)[0]
            self.assertEqual((q['unit'],q['value']),('MYR','2000000'))
        self.assertEqual(quantities('empat kerusi')[0]['value'],'4')
        self.assertEqual(quantities('约17英亩')[0]['mode'],'about')
        self.assertEqual(quantities('at least 7 people')[0]['mode'],'min')

    def test_unseen_quote(self):
        rows=[src('A denied it.')]
        v=[dict(key='1-0',final='A did it.',final_ids='[1]')]
        edges=relation_audit(v,rows,lambda prompt:'{"1-0/1":["A","did","it","A","action","","","support","A did it."]}',{})
        self.assertFalse(edges['1-0/1']['exact'])
        verdict=review_variants(rows,v,edges,{'1-0':[1]})['1-0']
        self.assertEqual(verdict['E']['state'],'held')
        self.assertEqual(verdict['B']['text'],v[0]['final'])

    def test_order_and_scope(self):
        v=[dict(key='a',final='X announced a vote.',final_ids='[1, 2]')]
        rows=[src('X announced a vote.',i) for i in (1,2)]
        edges={'a/'+str(i):dict(verdict='support',exact=True,quote='announced',actor='X') for i in (1,2)}
        result=review_variants(rows,v,edges,{'a':[3,2,1]})['a']
        self.assertEqual(result['E']['ids'],[2,1])
        self.assertIn('same publisher',result['E']['common_origin'])
        self.assertEqual(len(resolve_entities(edges)['x']),2)
