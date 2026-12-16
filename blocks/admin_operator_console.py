from __future__ import annotations

import re
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class QuarantineItem:
    item_id: str
    tenant_id: str
    source: str
    reason: str
    payload_preview: str
    status: str = "quarantined"  # "quarantined" | "replayed" | "discarded"


@dataclass
class AdminOperatorConsole:
    """
    ZTHR Block 10: Operator & Admin Back-Office Console (Patterns 24, 29, 30).
    Treats the human operator as a first-class user with governed journeys:
      1. Quarantine Queue inspection, replay, or discard (Pattern 29: Quarantine Bad Input)
      2. Single-use Human Sign-Off Token issuance with mandatory justification (>= 20 chars)
      3. Redacted Audit View (automatically scrubs secrets/canaries before rendering to admin UI)
      4. Tenant health summary
    """

    quarantine_queue: dict[str, QuarantineItem] = field(default_factory=dict)
    pending_approvals: dict[str, dict[str, Any]] = field(default_factory=dict)
    issued_tokens: dict[str, dict[str, Any]] = field(default_factory=dict)

    @staticmethod
    def redact_for_operator(text: str) -> str:
        text = re.sub(r"ZTHR_CANARY_[A-Za-z0-9_\-]+", "[REDACTED_CANARY]", text)
        text = re.sub(r"§§secret\([^)]+\)", "[REDACTED_SECRET_ALIAS]", text)
        return text

    def quarantine_input(self, item_id: str, tenant_id: str, source: str, reason: str, raw_payload: str) -> QuarantineItem:
        item = QuarantineItem(
            item_id=item_id,
            tenant_id=tenant_id,
            source=source,
            reason=reason,
            payload_preview=self.redact_for_operator(raw_payload)[:240],
        )
        self.quarantine_queue[item_id] = item
        return item

    def resolve_quarantine(self, item_id: str, resolution: str, operator_id: str, reason: str) -> QuarantineItem:
        if resolution not in ("replayed", "discarded"):
            raise ValueError("Resolution must be 'replayed' or 'discarded'.")
        if len(reason.strip()) < 10:
            raise ValueError("Operator resolution reason must be at least 10 characters.")
        item = self.quarantine_queue[item_id]
        item.status = resolution
        return item

    def issue_operator_signoff(self, operator_id: str, scope: str, target: str, reason: str) -> dict[str, Any]:
        if len(reason.strip()) < 20:
            raise ValueError("Sign-off reason must be at least 20 characters (Pattern 6 & 30).")
        token_id = f"op-signoff-{secrets.token_hex(8)}"
        rec = {
            "token_id": token_id,
            "operator_id": operator_id,
            "scope": scope,
            "target": target,
            "reason": reason.strip(),
            "issued_at": datetime.now(timezone.utc).isoformat(),
            "used": False,
        }
        self.issued_tokens[token_id] = rec
        return rec

    def health_snapshot(self) -> dict[str, Any]:
        active_q = sum(1 for i in self.quarantine_queue.values() if i.status == "quarantined")
        unused_t = sum(1 for t in self.issued_tokens.values() if not t["used"])
        return {
            "status": "degraded_quarantine_pending" if active_q > 0 else "healthy",
            "quarantined_items_open": active_q,
            "quarantined_items_total": len(self.quarantine_queue),
            "unused_signoff_tokens": unused_t,
        }
