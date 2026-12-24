import unittest
from score_limits import classify, transitions


class LimitTests(unittest.TestCase):
    def test_top_three_cutoff(self):
        p=dict(source='3', supported='True',prior_pass='True',baseline_codes='EE')
        self.assertEqual(classify(p,[1,2,3,4]),('TP','TP'))
        self.assertEqual(classify(p,[1,2,4,3]),('FN','FN'))

    def test_verifier_stays_fixed(self):
        p=dict(source='3',supported='False',prior_pass='True',baseline_codes='EN')
        self.assertEqual(classify(p,[3]),('FP','TN'))
        p.update(prior_pass='False',baseline_codes='EE')
        self.assertEqual(classify(p,[3]),('FP','TN'))

    def test_transitions_preserve_swaps(self):
        changes=[dict(before=a,after=b) for a,b in [('FP','TN'),('TN','FP'),('FN','TP'),('TP','FN')]]
        self.assertEqual(transitions(changes,'before','after'),
                         dict(recovered=1,lost=1,blocked=1,introduced=1))
