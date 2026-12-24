import unittest
from score_archive import fuse, outcome, stats
from archive_trials import translate, news


class ArchiveTests(unittest.TestCase):
    def test_equal_weight_and_id_tie_break(self):
        a,b = {'q':[5,1,2]}, {'q':[1,5,7]}
        self.assertEqual(fuse(a,b),fuse(b,a))
        self.assertEqual(fuse(a,b)['q'],[1,5,2,7])
        with self.assertRaises(ValueError):
            fuse(a,{})

    def test_unchanged_english_and_cached_translation(self):
        data = {'texts':{'a':'Original','b':'Tajuk'},'translate':['b']}
        calls = []
        def generate(prompt):
            self.assertNotIn('Original',prompt)
            calls.append(prompt)
            return '{"b":"Title"}'
        cache = {}
        for _ in range(2):
            self.assertEqual(translate(data,generate,cache),{'a':'Original','b':'Title'})
        self.assertEqual(len(calls),1)
        self.assertEqual(data['texts']['b'],'Tajuk')

    def test_source_only_then_pair_judgments(self):
        data = dict(sources={'1':['Title','Body']},links={'q':[1]},atoms={'q':['First','Second']})
        def generate(p):
            if 'extract an array' in p:
                self.assertNotIn('First',p)
                return '{"1":["Statement"]}'
            self.assertIn('Body',p)
            return '{"q/1":"EC"}' if 'Statement' in p else '{"q/1":"EN"}'
        results = news(data,generate,{})
        self.assertEqual(results['news'],{'q/1':'EC'})
        self.assertEqual(results['control'],{'q/1':'EN'})

    def test_positive_is_full_support(self):
        values = [{'test':outcome(v,k)} for v,k in [(True,True),(True,False),(True,False),(False,True)]]
        result = stats(values,'test','')
        self.assertEqual((result['fp'],result['fn'],result['recall']),(1,2,33.3))
