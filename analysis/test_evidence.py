import json
import unittest
from evidence_trials import frames, annotated, select
from score_evidence import outcome


class EvidenceTests(unittest.TestCase):
    def test_source_only(self):
        def generate(prompt):
            self.assertNotIn('hidden draft', prompt)
            return json.dumps({'k':[['a','b','c','','报道'], ['a','b','c','','invented']]})
        inputs = {'k':['标题','报道',['hidden draft']]}
        notes = frames(inputs,generate)
        self.assertEqual(len(notes['k']),1)
        self.assertIn('报道', annotated(inputs,notes)['k'][1])
        self.assertEqual(inputs['k'][1], '报道')

    def test_original_source_order_and_ties(self):
        inputs = {'k':['headline','A B C',['one','two','three']]}
        scores = {'k':dict(parts=['A','B','C'],multi=[[0,1,2],[2,2,1],[0,0,1]])}
        self.assertEqual(select(inputs,scores,'multi')['k'][1],'A C')

    def test_reference_positive_is_supported(self):
        self.assertEqual(outcome(True,False),'FN')
        self.assertEqual(outcome(False,True),'FP')
        self.assertEqual(outcome(True,True),'TP')
        self.assertEqual(outcome(False,False),'TN')
