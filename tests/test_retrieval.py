import numpy as np

from actions.actions import get_similar_answers


def test_threshold_and_rerank_behavior(monkeypatch):
    # Build a tiny fake index interface
    class FakeIndex:
        def search(self, arr, k=8):
            # distances for 3 items
            D = np.array([[0.5, 1.0, 10.0]])  # closer is more similar when converted via 1/(1+d)
            I = np.array([[0, 1, 2]])
            return D, I

    index = FakeIndex()
    texts = [
        "Computer Engineering program details and internships.",
        "Law degree admission requirements and courses.",
        "Random unrelated text that should fall below threshold.",
    ]
    user_emb = np.zeros(2)  # unused by fake index
    results = get_similar_answers(index, texts, user_emb, user_query_text="internships requirements", top_k=3, similarity_threshold=0.3)
    assert results, "Expected non-empty results above threshold"
    # Top result should be re-ranked sensibly; at least the first candidate should be a dict with text
    assert isinstance(results[0], dict) and "text" in results[0]


