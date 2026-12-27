import numpy as np

import src.index as ix
from src.index import Index


def test_chi_nap_bge_khi_co_cau(monkeypatch):
    loads = []

    class Dummy:
        def __init__(self, mode):
            loads.append(mode)

        def encode(self, texts):
            return np.array([[1.0, 0.0] for t in texts])

    class FakeCollection:
        def query(self, **kwargs):
            return {"ids": [["lg-code-IE"]], "distances": [[0.04]]}

    i = Index.__new__(Index)
    i.encoder = object()
    i.vectors = {}
    i.collection = FakeCollection()
    i.docs = [{}]
    monkeypatch.setattr(ix, "Encoder", Dummy)
    i.on_demand_lite()
    assert not loads
    assert i.search("LG", []) == []
    assert not loads
    assert i.search("LG", ["lg"]) == [("lg-code-IE", 0.96)]
    assert loads == ["lite"]
