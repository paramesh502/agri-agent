"""Unit tests for the sparse side of hybrid retrieval (no embedding model needed)."""
from app.rag import retriever
from app.rag.retriever import SparseIndex, merge_candidates, tokenize

TEXTS = [
    "Tomato early blight: spray mancozeb at 2.5 g per litre.",
    "Rice blast is controlled with tricyclazole.",
    "Apply urea in split doses for wheat.",
]


def _index() -> SparseIndex:
    return SparseIndex.build(ids=["t", "r", "w"], texts=TEXTS, sources=["tomato", "rice", "wheat"])


def test_tokenize_is_case_and_punctuation_insensitive():
    assert tokenize("Tomato, MANCOZEB!") == ["tomato", "mancozeb"]


def test_sparse_search_finds_exact_keyword():
    hits = _index().search("Which fungicide is tricyclazole?", k=2)
    assert hits[0]["id"] == "r"
    assert hits[0]["source"] == "rice"


def test_sparse_search_drops_zero_score_chunks():
    assert _index().search("completely unrelated words", k=3) == []


def test_merge_candidates_dedupes_by_id_and_keeps_order():
    dense = [{"id": "a"}, {"id": "b"}]
    sparse = [{"id": "b"}, {"id": "c"}]
    assert [c["id"] for c in merge_candidates(dense, sparse)] == ["a", "b", "c"]


class FakeCollection:
    def __init__(self, texts):
        self.texts = list(texts)
        self.get_calls = 0

    def count(self):
        return len(self.texts)

    def get(self, include):
        self.get_calls += 1
        return {
            "ids": [str(i) for i in range(len(self.texts))],
            "documents": self.texts,
            "metadatas": [{"source": "s"} for _ in self.texts],
        }


def test_sparse_index_is_cached_and_rebuilt_when_collection_grows(monkeypatch):
    monkeypatch.setattr(retriever, "_sparse_index", None)
    monkeypatch.setattr(retriever, "_sparse_size", -1)
    col = FakeCollection(TEXTS[:2])

    first = retriever.get_sparse_index(col)
    assert retriever.get_sparse_index(col) is first
    assert col.get_calls == 1

    col.texts.append(TEXTS[2])
    rebuilt = retriever.get_sparse_index(col)
    assert rebuilt is not first
    assert len(rebuilt.texts) == 3


def test_empty_collection_has_no_index(monkeypatch):
    monkeypatch.setattr(retriever, "_sparse_index", None)
    assert retriever.get_sparse_index(FakeCollection([])) is None
