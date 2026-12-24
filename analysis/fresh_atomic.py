"""Reuse Atlas's frozen per-article verification experiment on a new RSS batch."""
from atlas_structured import relation_audit
from atlas_compare import review_variants
from atlas_atoms import split_claims
from atomic_judge import examples_for, judge
from colab_benchmark import new_claims


def fresh_atomic(rows, generate, cache):
    records = new_claims(rows, generate)
    relations = relation_audit(records, rows, generate, cache)
    variants = review_variants(rows, records, relations, {})
    drafts = {k:v['D']['text'] for k,v in variants.items()}
    sources = {k:v['D']['ids'] for k,v in variants.items()}
    atoms = split_claims(drafts, generate, cache)
    verdicts = judge(examples_for(rows, atoms, sources), generate, cache)
    return dict(records=records,relations=relations,atoms=atoms,verdicts=verdicts,drafts=drafts)
