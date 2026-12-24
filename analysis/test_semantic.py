import json
import unittest
from atlas_events import exact_check
from atlas_semantic import verify_atlas

ROWS = [dict(i=i, name=str(i), title="Plans", body=body) for i,body in enumerate(
    ["About 35 people are expected.", "A crowd is expected."])]
def fixture():
    items = [{"claim":"35 people arrived.", "evidence":[[r["i"], r["body"]] for r in ROWS]},
             {"claim":"No evidence", "evidence":[[1,"invented"]]}]
    return dict(reviews=[dict(ids=[0,1], checked=exact_check(ROWS,[0,1],items))])

class TestReview(unittest.TestCase):
    def test_source_first_and_cache(self):
        prompts = []
        replies = iter([
            [dict(key="0-0", action="keep",ids=[0,1])],
            [dict(key="0-0",ids=[0,1])],
            {"0":"about 35 expected","1":""},
            {"0-0":dict(ids=[0],text="About 35 people are expected.")}])
        def generate(p):
            prompts.append(p)
            return json.dumps(next(replies))
        cache = {}
        for _ in range(2):
            review = verify_atlas(ROWS,fixture(),generate,cache)["final_review"]
            self.assertEqual(review["0-0"]["status"],"revised")
            self.assertEqual(review["0-0"]["source_ids"],[0])
            self.assertEqual(len(review["0-0"]["evidence"]),1)
            self.assertEqual(review["0-1"]["status"],"hold")
        self.assertEqual(len(prompts),4)
        self.assertNotIn("people arrived",prompts[2])

    def test_stale(self):
        with self.assertRaises(ValueError):
            verify_atlas([dict(r,body="edited") for r in ROWS],fixture(),None)

    def test_wrong_source(self):
        with self.assertRaises(ValueError):
            verify_atlas(ROWS,fixture(),lambda _:json.dumps([dict(key="0-0", action="keep", ids=[100])]))

    def test_review_abstention(self):
        answer=verify_atlas(ROWS,fixture(),lambda _:json.dumps([dict(key="0-0", action="hold", ids=[])]))
        self.assertTrue(all(v["status"]=="hold" for v in answer["final_review"].values()))

if __name__=="__main__":
    unittest.main()
