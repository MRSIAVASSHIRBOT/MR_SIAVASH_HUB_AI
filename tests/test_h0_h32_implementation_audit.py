AUDIT = "docs/operations/H0_H32_IMPLEMENTATION_AUDIT_2026-11-29.md"
CROSSWALK = "docs/roadmap/EXTENDED_PHASE_CROSSWALK.md"


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def _phase_numbers(document: str) -> list[int]:
    numbers: list[int] = []
    for line in document.splitlines():
        if not line.startswith("| H"):
            continue
        first_cell = line.split("|", 2)[1].strip()
        identifier = first_cell.split(maxsplit=1)[0]
        suffix = identifier[1:]
        if suffix.isdecimal():
            numbers.append(int(suffix))
    return numbers


def test_h0_h32_audit_covers_each_expanded_h_phase_once():
    document = _read(AUDIT)

    assert _phase_numbers(document) == list(range(33))


def test_h0_h32_audit_has_conservative_status_counts_and_exact_main_sha():
    document = _read(AUDIT)

    assert "**Exact audited main commit:** `cd166db6188385cffc5b811e8281836364206797`" in document
    assert "| Evidence exists; phase acceptance remains pending | 13 |" in document
    assert "| Partial; material implementation exists, named gaps remain | 17 |" in document
    assert "| Planned / deliberately gated | 3 |" in document
    assert "| Fully accepted by this phase-level audit | 0 |" in document


def test_crosswalk_does_not_claim_merged_h23_work_is_still_pending():
    document = _read(CROSSWALK)

    h23 = next(line for line in document.splitlines() if line.startswith("| H23 |"))
    assert "PR #658" in h23
    assert "PR #665" in h23
    assert "unified compute/storage/API quota allocation" in h23
    assert "IN_PROGRESS" not in h23
