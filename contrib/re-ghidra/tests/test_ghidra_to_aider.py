import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ghidra_to_aider as g  # noqa: E402


def make_export(tmp_path, functions):
    """functions: {addr: dict(name, callees, callers, code, thunk=False)}"""
    (tmp_path / "functions").mkdir()
    entries = []
    for addr, f in functions.items():
        code = f.get("code")
        file = None
        if code is not None:
            file = f"functions/{addr}_{f['name']}.c"
            (tmp_path / file).write_text(code, encoding="utf-8")
        entries.append(
            {
                "name": f["name"],
                "address": addr,
                "file": file,
                "lines": len(code.split("\n")) if code else 0,
                "thunk": f.get("thunk", False),
                "external": f.get("external", False),
                "callees": f.get("callees", []),
                "callers": f.get("callers", []),
            }
        )
    (tmp_path / "index.json").write_text(json.dumps({"functions": entries}), encoding="utf-8")
    return tmp_path


BODY = "void f(void)\n{\n  return;\n}\n"


@pytest.fixture
def export(tmp_path):
    return make_export(
        tmp_path,
        {
            "1000": dict(name="main", callees=["2000", "3000"], code=BODY),
            "2000": dict(name="helper", callees=["4000"], callers=["1000"], code=BODY),
            "3000": dict(name="thunk_x", callees=["4000"], callers=["1000"], code=BODY, thunk=True),
            "4000": dict(name="leaf", callers=["2000", "3000"], code=BODY),
            "5000": dict(name="memcpy", external=True, callers=["4000"]),
        },
    )


def test_callees_come_before_callers(export):
    funcs = g.load_functions(export)
    order = g.order_bottom_up(funcs)
    assert order.index("4000") < order.index("2000") < order.index("1000")
    assert sorted(order) == sorted(funcs)  # every function appears exactly once


def test_cycles_terminate(tmp_path):
    make_export(
        tmp_path,
        {
            "1": dict(name="a", callees=["2"], callers=["2"], code=BODY),
            "2": dict(name="b", callees=["1"], callers=["1"], code=BODY),
        },
    )
    order = g.order_bottom_up(g.load_functions(tmp_path))
    assert sorted(order) == ["1", "2"]


def test_select_skips_thunks_externals_and_tiny(export):
    funcs = g.load_functions(export)
    names = [f.name for f in g.select(funcs, g.order_bottom_up(funcs))]
    assert names == ["leaf", "helper", "main"]
    assert "thunk_x" in [
        f.name for f in g.select(funcs, g.order_bottom_up(funcs), keep_thunks=True)
    ]
    assert g.select(funcs, g.order_bottom_up(funcs), min_lines=100) == []


def test_chunks_respect_limit_and_keep_order(export):
    funcs = g.load_functions(export)
    selected = g.select(funcs, g.order_bottom_up(funcs))
    one = len(g.render(selected[0]))
    chunks = g.build_chunks(selected, max_chars=one * 2)
    assert len(chunks) == 2
    assert [f.name for c in chunks for f, _ in c] == ["leaf", "helper", "main"]
    assert all(sum(len(t) for _, t in c) <= one * 2 for c in chunks)


def test_oversized_function_gets_its_own_chunk(export):
    funcs = g.load_functions(export)
    selected = g.select(funcs, g.order_bottom_up(funcs))
    chunks = g.build_chunks(selected, max_chars=10)
    assert [len(c) for c in chunks] == [1, 1, 1]


def test_cli_writes_outputs_and_removes_stale_chunks(export, capsys):
    stale = export / "chunks"
    stale.mkdir()
    (stale / "chunk_099.c").write_text("old")

    assert g.main([str(export)]) == 0

    assert (export / "PROMPT.md").is_file()
    assert not (stale / "chunk_099.c").exists()
    manifest = json.loads((stale / "manifest.json").read_text())
    assert manifest[0]["file"] == "chunk_001.c"
    text = (stale / "chunk_001.c").read_text()
    assert "==== 4000 leaf" in text and "callers: 2000, 3000" in text
    assert "aider --read PROMPT.md --read chunks/chunk_001.c renames.json" in capsys.readouterr().out


def test_missing_index_is_an_error(tmp_path, capsys):
    assert g.main([str(tmp_path)]) == 1
    assert "index.json not found" in capsys.readouterr().err
