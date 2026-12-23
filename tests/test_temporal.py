import pytest

from snainsight.temporal import jaccard, temporal_communities


def clique(nodes, year):
    return [(u, v, 1.0, year) for u in nodes for v in nodes if u < v]


def kinds(events, start):
    return sorted(e.kind for e in events if e.start == start)


def test_birth_continue_merge_split_death():
    a, b = range(0, 5), range(5, 10)
    edges = (
        clique(a, 2000)
        + clique(b, 2000)
        + clique(a, 2001)
        + clique(b, 2001)
        + clique(range(0, 10), 2002)  # nhập
        + clique(a, 2003)
        + clique(b, 2003)  # tách
        + clique(range(20, 25), 2004)  # hai cái cũ biến mất, một cái mới
    )
    slices, events = temporal_communities(edges)
    assert [s.start for s in slices] == [2000, 2001, 2002, 2003, 2004]
    assert kinds(events, 2000) == ["birth", "birth"]
    assert kinds(events, 2001) == ["continue", "continue"]
    assert kinds(events, 2002) == ["merge"]
    assert kinds(events, 2003) == ["split"]
    assert kinds(events, 2004) == ["birth", "death", "death"]
    assert [c.id for c in slices[0].communities] == [c.id for c in slices[1].communities]


def test_window_groups_years():
    slices, _ = temporal_communities(clique(range(4), 2000) + clique(range(4), 2001), window=2)
    assert len(slices) == 1 and (slices[0].start, slices[0].end) == (2000, 2001)


def test_bad_arguments():
    assert temporal_communities([]) == ([], [])
    with pytest.raises(ValueError):
        temporal_communities([(0, 1, 1.0, None)])
    with pytest.raises(ValueError):
        temporal_communities([], window=0)
    with pytest.raises(ValueError):
        temporal_communities([], threshold=0)
    assert jaccard(frozenset(), frozenset()) == 0.0
