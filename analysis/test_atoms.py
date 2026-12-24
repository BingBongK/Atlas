import unittest
import json
from atlas_atoms import split_claims
from atlas_nli import audit, supported
from atomic_judge import judge, verify_combined
from atomic_passages import passages
from score_atoms import grade

class TestAtoms(unittest.TestCase):
    def test_stacked_keeps_only_complete_sources(self):
        rows = [dict(i=i,title='Headline',body='Evidence') for i in (1,2)]
        prior = {'a':dict(E=dict(state='retained',text='A and B',ids=[1,2])),
                 'b':dict(E=dict(state='review',text='Wait',ids=[1]))}
        replies = iter([{'a':['A','B']},{'a/1':'EN','a/2':'EE'}])
        result = verify_combined(rows,prior,lambda p:json.dumps(next(replies)))
        self.assertEqual(result['a']['ids'],[2])
        self.assertEqual(result['b']['ids'],[])
        self.assertEqual(result['b']['state'],'review')
        self.assertEqual(prior['a']['E']['ids'],[1,2])
    def test_split_cache_and_schema(self):
        replies = iter(['{"x":[]}', '{"x":["a","b","b"]}'])
        cache = {}
        for _ in range(2):
            self.assertEqual(split_claims({'x':'a and b'},lambda p:next(replies),cache),{'x':['a','b']})

    def test_no_added_ids(self):
        with self.assertRaises(ValueError):
            split_claims({'x':'a'},lambda p:'{"y":["a"]}')

    def test_bundled_sources(self):
        yes = dict(label='entailment')
        no = dict(label='neutral')
        edges = {1:[yes,yes,no],2:[yes,no,yes],3:[no,yes,yes]}
        self.assertEqual(supported(edges,[1,2]),[])
        self.assertEqual(supported(edges,[1,2,3]),[3])
        self.assertEqual(supported(edges,[1,2,3],'whole'),[1,2])
        self.assertEqual(supported(edges,[1,2,3],'both'),[])
        self.assertEqual(supported({},[4]),[])

    def test_exact_passages(self):
        self.assertEqual(passages({'title':'Headline','body':'A. B. 中文。第二句。'}),
                         ['Headline','A.','B.','中文。','第二句。'])

    def test_audit_dedup_and_order(self):
        def predict(pairs):
            self.assertEqual(pairs,[('T\nBody','fact')])
            return [dict(label='entailment')]
        out=audit([dict(i=9,title='T',body='Body')],{'a':'fact'},{'a':[9]},{'a':['fact']},predict)
        self.assertEqual(supported(out['a'],[9]),[9])

    def test_invalid_judge(self):
        with self.assertRaises(ValueError):
            judge({'1':['a','b',['x','y']]},lambda p:'{"1":"E"}',{})
        self.assertEqual(judge({'1':['a','b',['x','y']]},lambda p:'{"1":"NC"}',{}),{'1':'NC'})

    def test_grade_unchanged_parent(self):
        ref={'unsupported':[2]}
        self.assertEqual(grade('A',[2],ref,'A'),'unsupported')
        self.assertEqual(grade('A',[],ref,'A'),'held')
        with self.assertRaises(ValueError):
            grade('shorter',[1],ref,'A')
