import json
import unittest
from unittest.mock import patch

from colab_benchmark import new_claims
from atlas_compare import audit_new_reports, review_variants, run_structured
from atlas_structured import relation_audit, numeric_guard
from score_snapshot import assess, metrics, pair_metrics, validate


ROWS = [dict(i=8, name="News", title="Plan", body="The minister denied the sale.", lang="en"),
        dict(i=11, name="Harian", title="Berita", body="Menteri menafikan penjualan.", lang="ms")]

RECORDS = [dict(key="a", final="The minister denied the sale.", final_ids="[8, 11]")]


def reply(prompt):
    return json.dumps({"a/8":["minister", "denied", "sale", "minister", "denial", "", "",
                                "support", ROWS[0]["body"]],
                       "a/11":["minister", "denied", "sale", "minister", "denial", "", "",
                                 "support", ROWS[1]["body"]]})


class CompareTests(unittest.TestCase):
    def test_wrong_keys_and_fabricated_citations(self):
        answers = iter(['{"a/999":[]}', '{"a/8":[],"a/11":null}'])
        edges = relation_audit(RECORDS, ROWS, lambda _:next(answers), {})
        self.assertTrue(all(e["verdict"] == "unclear" for e in edges.values()))
        v = review_variants(ROWS, RECORDS, edges, {"a":[11,8]})
        self.assertEqual(v["a"]["E"]["state"], "held")

    def test_supported_text_required_even_on_saved_replay(self):
        edges = relation_audit(RECORDS, ROWS, reply, {})
        validate(ROWS, RECORDS, edges, {})
        edges["a/8"]["quote"] = "Menteri menafikan penjualan."
        with self.assertRaises(ValueError):
            validate(ROWS, RECORDS, edges, {})
        v = review_variants(ROWS, RECORDS, edges, {"a":[8,11]})
        self.assertEqual(v["a"]["E"]["ids"], [11])
        self.assertEqual(v["a"]["C"]["excluded"], [8])

    def test_retrieval_does_not_certify(self):
        ranks = {"a":[11,8]}
        v = review_variants(ROWS, RECORDS, {}, ranks)
        self.assertEqual(v["a"]["E"]["state"], "held")
        self.assertEqual(v["a"]["B"]["ids"], [11,8])
        self.assertEqual(metrics(RECORDS,ranks,ROWS)["cross3"], 1)
        with self.assertRaises(ValueError):
            metrics(RECORDS, {"a":[11,11]}, ROWS)

    def test_hold_does_not_improve_support_count(self):
        v = review_variants(ROWS, RECORDS, {}, {})
        scores = assess(v, {"a":{"unsupported":[11]}})
        self.assertEqual(scores["A"]["a"], "unsupported")
        self.assertEqual(scores["E"]["a"], "held")

    def test_pipeline_and_dependence(self):
        previous = {"final_review":{
            "a":{"source_ids":[8,11],"text":RECORDS[0]["final"]},
            "b":{"source_ids":[],"text":None}}}
        with patch("atlas_compare.vector_ranks",return_value={"a":[11,8]}):
            res = run_structured(ROWS, previous, None, reply)
        self.assertEqual(res["variants"]["b"]["E"]["state"],"held")
        self.assertEqual(res["variants"]["a"]["E"]["common_origin"],["repeated speaker"])
        self.assertEqual(previous["final_review"]["a"]["source_ids"],[8,11])

    def test_pairs_and_holdout(self):
        self.assertEqual(pair_metrics([[3,5],[4]],{(4,5)})["extra"],[(3,5)])
        with self.assertRaises(ValueError):
            audit_new_reports(ROWS, [[8],[8]], [], None, None, {})
        with patch("atlas_compare.vector_ranks",return_value={"a":[8,11]}):
            r = audit_new_reports(ROWS, [[8],[11]], [dict(RECORDS[0],final_ids="[8]")],
                                  None, None, {})
        self.assertFalse(r["comparisons"])

    def test_disagreement_requires_review(self):
        self.assertTrue(numeric_guard("The sum is RM2 million.",[
            dict(ROWS[0],body="RM2 million"),dict(ROWS[1],body="USD2 million")])["warnings"])
        self.assertTrue(numeric_guard("It will sell its 30% stake.",[
            dict(ROWS[0],body="30% of its stake"),dict(ROWS[1],body="30% stake")])["warnings"])

    def test_fresh_extraction_retries_invalid_ids(self):
        responses = iter(['{"1":"not a source"}',
                          '{"8":"A denial.","11":"A denial."}'])
        rows = new_claims(ROWS, lambda prompt:next(responses))
        self.assertEqual([r["final_ids"] for r in rows], ["[8]","[11]"])

    def test_rewrite_needs_new_label(self):
        r = [dict(key="n", final="It has nearly 12% support.", final_ids="[8]")]
        versions = review_variants([dict(ROWS[0],body="12% support.")], r, {}, {})
        g = {"n":{"unsupported":[8]}}
        self.assertEqual(assess(versions,g)["D"]["n"],"ungraded change")
        g["n"].update(allowed=[8],correction="It has 12% support.")
        self.assertEqual(assess(versions,g)["D"]["n"],"supported")
