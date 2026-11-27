from agent.handoffs import Claim, ProposalDraft
from rag.ingest.loaders import evidence
from rag.retriever import rank
from rag.verify import verify


def test_all_variants_return_portfolio_items():
    items=evidence("web_developer")
    for variant in ("v0","v1","v2","v3","v8"):
        result=rank("React TypeScript booking forms",items,variant,5,["React","TypeScript"])
        assert result and set(x.id for x in result)<=set(x.id for x in items)


def test_deleted_evidence_removes_claim():
    draft=ProposalDraft(text="I built Booking Portal using React.",
                        claims=[Claim(sentence="I built Booking Portal using React.",
                                      evidence_ids=["web-01"])])
    assert "I built" in verify(draft,evidence("web_developer")).text
    assert "I built" not in verify(draft,[]).text
