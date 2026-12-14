import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import validate_renames as v  # noqa: E402


def entry(**kw):
    return {"name": "parse_header", "comment": "ok", "confidence": "high", **kw}


def test_valid_file_has_no_errors_or_warnings():
    errors, warnings = v.validate({"functions": {"1000": entry()}})
    assert errors == [] and warnings == []


def test_bad_shape():
    assert v.validate([])[0]
    assert v.validate({"functions": []})[0]


def test_invalid_identifiers_and_keywords():
    data = {"functions": {"1": entry(name="9lives"), "2": entry(name="while"),
                          "3": entry(name="has space")}}
    errors, _ = v.validate(data)
    assert len(errors) == 3


def test_duplicate_names_are_errors():
    data = {"functions": {"1": entry(), "2": entry()}}
    errors, _ = v.validate(data)
    assert any("used for several functions" in e for e in errors)


def test_placeholders_and_low_confidence_are_warnings_only():
    data = {"functions": {"1": entry(name="FUN_00401a30", confidence="low")}}
    errors, warnings = v.validate(data)
    assert errors == []
    assert len(warnings) == 2


def test_unknown_confidence_is_error():
    errors, _ = v.validate({"functions": {"1": entry(confidence="certain")}})
    assert errors


def test_address_must_exist_in_index():
    errors, _ = v.validate({"functions": {"9999": entry()}}, known_addresses={"1000"})
    assert any("not in index.json" in e for e in errors)


def test_cli_exit_status(tmp_path, capsys):
    good = tmp_path / "good.json"
    good.write_text(json.dumps({"functions": {"1": entry()}}))
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"functions": {"1": entry(name="int")}}))
    assert v.main([str(good)]) == 0
    assert v.main([str(bad)]) == 1
    assert v.main([str(tmp_path / "missing.json")]) == 1
    assert "ERROR" in capsys.readouterr().out
