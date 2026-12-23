import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from snainsight.io import GraphFormatError, load_bytes, load_file, parse_csv, parse_graphml
from snainsight.weighted import WeightedGraph as Graph


def test_from_edges_merges_duplicates_and_keeps_loops_once():
    g = Graph.from_edges(3, [(0, 1, 2.0), (1, 0, 3.0), (2, 2, 1.0)])
    assert list(g.edges()) == [(0, 1, 5.0), (2, 2, 1.0)]
    assert g.m == 2
    assert np.array_equal(g.neighbors(0), [1])


def test_from_edges_rejects_unknown_vertex():
    with pytest.raises(ValueError):
        Graph.from_edges(2, [(0, 2)])


def test_csv_with_weight_year_and_semicolon():
    net = parse_csv(
        "\ufeff".lstrip("\ufeff") + "source;target;weight;year\nAn;Bình;2;2020\nBình;Chi;1;2021\n"
    )
    assert net.graph.labels == ["An", "Bình", "Chi"]
    assert net.has_time
    assert net.edges == [(0, 1, 2.0, 2020), (1, 2, 1.0, 2021)]


def test_csv_without_time():
    net = load_bytes("\ufeffsource,target\na,b\n\nb,c\n".encode(), "x.CSV")
    assert net.graph.n == 3 and not net.has_time


@pytest.mark.parametrize(
    "text, line",
    [
        ("", None),
        ("a,b\n1,2\n", 1),
        ("source,target\na\n", 2),
        ("source,target\na,\n", 2),
        ("source,target,weight\na,b,xyz\n", 2),
        ("source,target,weight\na,b,-1\n", 2),
        ("source,target,weight\na,b,nan\n", 2),
        ("source,target,year\na,b,20.5\n", 2),
        ('source,target\n"a,b\n', None),
        ("source,target\n", None),
    ],
)
def test_bad_csv_raises_format_error(text, line):
    with pytest.raises(GraphFormatError) as err:
        parse_csv(text)
    if line is not None:
        assert err.value.line == line


GRAPHML = """<?xml version="1.0"?>
<graphml xmlns="http://graphml.graphdrawing.org/xmlns">
  <key id="d0" for="edge" attr.name="weight" attr.type="double"/>
  <key id="d1" for="edge" attr.name="year" attr.type="int"/>
  <graph edgedefault="directed">
    <node id="a"/><node id="b"/><node id="lonely"/>
    <edge source="a" target="b"><data key="d0">2.5</data><data key="d1">2019</data></edge>
  </graph>
</graphml>"""


def test_graphml():
    net = parse_graphml(GRAPHML)
    assert net.graph.directed and net.graph.n == 3
    assert net.edges == [(0, 1, 2.5, 2019)]


@pytest.mark.parametrize(
    "text",
    [
        "<graphml",
        "<x/>",
        "<graphml/>",
        "<!DOCTYPE graphml []><graphml/>",
        "<graphml><graph><node/></graph></graphml>",
        "<graphml><graph><node id='a'/><edge source='a'/></graph></graphml>",
        "<graphml><graph><node id='a'/><edge source='a' target='z'/></graph></graphml>",
        "<graphml><graph/></graphml>",
    ],
)
def test_bad_graphml(text):
    with pytest.raises(GraphFormatError):
        parse_graphml(text)


@pytest.mark.parametrize(
    "data, name",
    [
        (b"\xff\xfe\x00", "a.csv"),
        (b"source,target\n\x00,b", "a.csv"),
        (b"x", "a.pdf"),
        (b"x", "noext"),
    ],
)
def test_bad_bytes(data, name):
    with pytest.raises(GraphFormatError):
        load_bytes(data, name)


def test_load_file(tmp_path):
    path = tmp_path / "g.graphml"
    path.write_text(GRAPHML, encoding="utf-8")
    assert load_file(path).graph.n == 3


@given(st.binary(max_size=300), st.sampled_from(["a.csv", "a.graphml"]))
def test_random_input_never_crashes_with_other_errors(data, name):
    """R6: dữ liệu rác chỉ được phép gây GraphFormatError."""
    try:
        load_bytes(data, name)
    except GraphFormatError:
        pass


@given(st.text(alphabet=',;\t\n"abc0123.-', max_size=200))
def test_random_csv_text(text):
    try:
        parse_csv("source,target,weight\n" + text)
    except GraphFormatError:
        pass
