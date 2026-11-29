from __future__ import annotations

import re
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"


def test_every_external_action_uses_an_immutable_full_commit_sha() -> None:
    for workflow in sorted(WORKFLOWS.glob("*.yml")):
        source = workflow.read_text(encoding="utf-8")
        for line_number, line in enumerate(source.splitlines(), 1):
            if re.match(r"^\s*(?:-\s*)?uses:\s*", line):
                reference = line.split("uses:", 1)[1].strip().split()[0]
                if reference.startswith("./"):
                    continue
                assert re.fullmatch(r".+@[0-9a-f]{40}", reference), (
                    f"{workflow.name}:{line_number} has a mutable action reference: {reference}"
                )


def test_every_checkout_disables_persisted_credentials() -> None:
    for workflow in sorted(WORKFLOWS.glob("*.yml")):
        source = workflow.read_text(encoding="utf-8")
        checkout_count = len(
            re.findall(
                r"^\s*(?:-\s*)?uses:\s*actions/checkout@[0-9a-f]{40}\b",
                source,
                re.MULTILINE,
            )
        )
        safe_credential_count = len(
            re.findall(r"^\s*persist-credentials:\s*false\s*$", source, re.MULTILINE)
        )
        assert safe_credential_count == checkout_count, (
            "Workflow checkout count does not match explicit persist-credentials protections: "
            + workflow.name
        )
