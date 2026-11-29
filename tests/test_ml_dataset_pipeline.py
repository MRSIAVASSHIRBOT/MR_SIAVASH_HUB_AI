import json

import pytest

from mrhub.ml_lab.dataset_pipeline import DatasetInspectionError, inspect_jsonl


def test_inspector_reports_digest_schema_duplicates_and_missing_fields(tmp_path):
    source = tmp_path / "sample.jsonl"
    source.write_text(
        '{"prompt":"سلام","completion":"درود"}\n'
        '{"prompt":"سلام","completion":"درود"}\n'
        '{"prompt":"سؤال"}\n',
        encoding="utf-8",
    )

    report = inspect_jsonl(source, required_fields=("prompt", "completion"))

    assert report["content_sha256"]
    assert len(report["content_sha256"]) == 64
    assert report["record_count"] == 3
    assert report["duplicate_record_count"] == 1
    assert report["missing_required_field_counts"] == {"completion": 1}
    assert report["quality_status"] == "needs_review"
    assert report["raw_records_persisted"] is False
    assert "سلام" not in json.dumps(report, ensure_ascii=False)


def test_inspector_accepts_clean_jsonl_and_required_fields(tmp_path):
    source = tmp_path / "clean.jsonl"
    source.write_text('{"input":"a","target":"b"}\n', encoding="utf-8")

    report = inspect_jsonl(source, required_fields=("input", "target"))

    assert report["quality_status"] == "passed"
    assert report["record_count"] == 1
    assert report["field_types"] == {"input": ["string"], "target": ["string"]}


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ('{"a":1}\n{"a":1,"a":2}\n', "duplicate JSON object key"),
        ('{"a":NaN}\n', "non-finite JSON number"),
        ('[]\n', "non-empty JSON object"),
        ('{}\n', "non-empty JSON object"),
        ('{"a":1}\n\n', "blank line"),
        ('{"a":1', "invalid or excessively nested JSON"),
        ('', "no records"),
    ],
)
def test_inspector_rejects_malformed_or_ambiguous_jsonl(tmp_path, payload, message):
    source = tmp_path / "invalid.jsonl"
    source.write_text(payload, encoding="utf-8")

    with pytest.raises(DatasetInspectionError, match=message):
        inspect_jsonl(source)


def test_inspector_rejects_excessively_nested_json(tmp_path):
    source = tmp_path / "deep.jsonl"
    source.write_text("[" * 1500 + "0" + "]" * 1500 + "\n", encoding="utf-8")

    with pytest.raises(DatasetInspectionError, match="excessively nested JSON"):
        inspect_jsonl(source)


def test_inspector_enforces_file_record_and_count_limits(tmp_path):
    source = tmp_path / "bounded.jsonl"
    source.write_text('{"text":"12345"}\n{"text":"x"}\n', encoding="utf-8")

    with pytest.raises(DatasetInspectionError, match="byte limit"):
        inspect_jsonl(source, max_bytes=4)
    with pytest.raises(DatasetInspectionError, match="record at line 1"):
        inspect_jsonl(source, max_record_bytes=4)
    with pytest.raises(DatasetInspectionError, match="record limit"):
        inspect_jsonl(source, max_records=1)


@pytest.mark.parametrize("limits", [
    {"max_bytes": True},
    {"max_record_bytes": 1.5},
    {"max_records": "10"},
])
def test_inspector_rejects_non_integer_limits(tmp_path, limits):
    source = tmp_path / "limits.jsonl"
    source.write_text('{"x":1}\\n', encoding="utf-8")

    with pytest.raises(DatasetInspectionError, match="limits must be integers"):
        inspect_jsonl(source, **limits)


@pytest.mark.parametrize("required_fields", [
    "prompt",
    (1,),
    ("prompt", "x" * 129),
])
def test_inspector_rejects_invalid_required_field_configuration(tmp_path, required_fields):
    source = tmp_path / "required.jsonl"
    source.write_text('{"prompt":"x"}\\n', encoding="utf-8")

    with pytest.raises(DatasetInspectionError, match="required fields must be"):
        inspect_jsonl(source, required_fields=required_fields)


def test_inspector_rejects_symlink_sources(tmp_path):
    source = tmp_path / "source.jsonl"
    source.write_text('{"x":1}\n', encoding="utf-8")
    link = tmp_path / "linked.jsonl"
    try:
        link.symlink_to(source)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are unavailable on this platform")

    with pytest.raises(DatasetInspectionError, match="symbolic links"):
        inspect_jsonl(link)


def test_inspector_enforces_unique_field_schema_limit(tmp_path):
    source = tmp_path / "too_many_fields.jsonl"
    record = {f"field_{index}": index for index in range(4097)}
    source.write_text(json.dumps(record) + "\n", encoding="utf-8")

    with pytest.raises(DatasetInspectionError, match="field schema limit"):
        inspect_jsonl(source)


def test_inspector_limits_required_field_configuration(tmp_path):
    source = tmp_path / "required_fields.jsonl"
    source.write_text('{"x":1}\n', encoding="utf-8")

    with pytest.raises(DatasetInspectionError, match="required field count"):
        inspect_jsonl(source, required_fields=tuple(f"field_{i}" for i in range(257)))


def test_inspector_rejects_mixed_field_types(tmp_path):
    source = tmp_path / "mixed.jsonl"
    source.write_text('{"score":1}\n{"score":"one"}\n', encoding="utf-8")

    report = inspect_jsonl(source)

    assert report["field_type_conflicts"] == ["score"]
    assert report["quality_status"] == "needs_review"
