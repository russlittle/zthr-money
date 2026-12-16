from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


VALID_CLASSIFICATIONS = ("public", "internal", "personal", "sensitive", "secret")


@dataclass(frozen=True)
class ClassifiedRecord:
    key: str
    value: str
    classification: str
    subject_id: str
    updated_at: str


@dataclass
class SealedClassifiedStore:
    """
    ZTHR Block 04: Sealed Classified Store & Consent Ledger (Patterns 28, 30, 31).
    Enforces structural sink isolation:
      - `sensitive` and `secret` fields live exclusively in the sealed partition.
      - External/outbound projections require an explicit active grant in the consent ledger.
      - Logs and public exports automatically scrub `personal`, `sensitive`, and `secret` values.
    """

    general_partition: dict[str, ClassifiedRecord] = field(default_factory=dict)
    sealed_partition: dict[str, ClassifiedRecord] = field(default_factory=dict)
    consent_grants: dict[tuple[str, str, str], bool] = field(default_factory=dict)

    def put(self, key: str, value: str, classification: str, subject_id: str = "default") -> ClassifiedRecord:
        if classification not in VALID_CLASSIFICATIONS:
            raise ValueError(f"Invalid classification '{classification}'. Must be one of {VALID_CLASSIFICATIONS}.")
        rec = ClassifiedRecord(
            key=key,
            value=str(value),
            classification=classification,
            subject_id=subject_id,
            updated_at=datetime.now(timezone.utc).isoformat(),
        )
        if classification in ("sensitive", "secret"):
            self.sealed_partition[key] = rec
            self.general_partition.pop(key, None)
        else:
            self.general_partition[key] = rec
            self.sealed_partition.pop(key, None)
        return rec

    def grant_consent(self, subject_id: str, key: str, destination: str) -> None:
        self.consent_grants[(subject_id, key, destination)] = True

    def revoke_consent(self, subject_id: str, key: str, destination: str) -> None:
        self.consent_grants.pop((subject_id, key, destination), None)

    def export_for_sink(self, sink_name: str, subject_id: str = "default") -> dict[str, str]:
        """
        Produce a sink-safe projection:
          - `sealed_store`: `sensitive` and `secret` records
          - `store`: `public`, `internal`, `personal` records
          - `public_export` / `logs`: `public` only (all others omitted or redacted)
          - `outbound_network`: requires explicit consent grant for `personal`/`sensitive`, never exports `secret`
        """
        if sink_name == "sealed_store":
            return {k: r.value for k, r in self.sealed_partition.items() if r.subject_id == subject_id}
        if sink_name == "store":
            return {k: r.value for k, r in self.general_partition.items() if r.subject_id == subject_id}
        if sink_name in ("public_export", "logs", "evidence"):
            return {
                k: r.value
                for k, r in self.general_partition.items()
                if r.subject_id == subject_id and r.classification == "public"
            }
        if sink_name == "outbound_network":
            out: dict[str, str] = {}
            for k, r in {**self.general_partition, **self.sealed_partition}.items():
                if r.subject_id != subject_id or r.classification == "secret":
                    continue
                if r.classification == "public":
                    out[k] = r.value
                elif self.consent_grants.get((subject_id, k, sink_name), False):
                    out[k] = r.value
            return out
        raise ValueError(f"Unknown sink '{sink_name}'.")

    def scrub_text(self, text: str) -> str:
        """Deterministically redact any stored personal, sensitive, or secret value from arbitrary text."""
        scrubbed = text
        for rec in list(self.general_partition.values()) + list(self.sealed_partition.values()):
            if rec.classification in ("personal", "sensitive", "secret") and rec.value:
                digest = hashlib.sha256(rec.value.encode("utf-8")).hexdigest()[:8]
                scrubbed = scrubbed.replace(rec.value, f"[REDACTED:{rec.classification.upper()}:{digest}]")
        return scrubbed
