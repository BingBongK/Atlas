import unittest
from atlas_events import exact_check, split_events, extract

rows = [dict(i=i, name="Same", title="水灾", body="4,870 personnel", url="https://example.org") for i in range(3)]

class TestEvents(unittest.TestCase):
    def test_quotes(self):
        result = exact_check(rows,[0,1],[dict(claim="staff", evidence=[
            [0,"水灾"],[0,"4,870"],[0,"水灾"],[1,"水灾"],[2,"水灾"],[False,"水灾"],
            [1,"4870"],[1,""],[1,"水灾4,870"],None])])[0]
        self.assertEqual(result["source_ids"],[0,1])
        self.assertEqual(result["status"],"one publisher")
        self.assertEqual(len(result["accepted"]),3)
        self.assertEqual(len(result["rejected"]),7)
        self.assertEqual(result["accepted"][1]["field"],"body")

    def test_cross_or_missing(self):
        for reply in ("[[0],[0]]","[[0,2],[1]]","[[0]]","[[false,1]]","[]"):
            with self.assertRaises(ValueError):
                split_events(rows,[[0,1],[2]],lambda p:reply,{})

    def test_retry_and_cache(self):
        replies=iter(["invalid","[[0],[1]]"])
        cache={}
        for n in range(2):
            self.assertEqual(split_events(rows,[[0,1],[2]],lambda p:next(replies),cache),[[0],[1],[2]])

    def test_hallucination(self):
        data=extract(rows,[0],lambda p:'[{"claim":"claim","evidence":[[0,"invented"]]}]')
        self.assertEqual(exact_check(rows,[0],data)[0]["status"],"no evidence")

if __name__=="__main__":
    unittest.main()
