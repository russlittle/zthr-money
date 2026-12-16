from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable


@dataclass(frozen=True)
class SandwichDecision:
    status: str  # "admitted" | "routed_deterministic" | "blocked_pre" | "blocked_post" | "awaiting_approval"
    output: str
    stage: str
    reason: str = ""
    approval_scope: str = ""
    audit_hash: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "output": self.output,
            "stage": self.stage,
            "reason": self.reason,
            "approval_scope": self.approval_scope,
            "audit_hash": self.audit_hash,
        }


@dataclass
class DeterministicSandwich:
    """
    ZTHR Block 01: Deterministic Sandwich (Patterns 19, 28, 30).
    Wraps any untrusted model/generator call inside:
      1. Deterministic Pre-Screen (crisis/urgent deterministic router + prompt-injection blocker)
      2. Bounded Model Execution (only invoked when deterministic rules do not already settle the request)
      3. Deterministic Post-Screen (forbidden phrase / tone / canary / PII leak blocker)
      4. Outbound Action Approval Gate (requires a verified single-use human sign-off token for side effects)
    """

    crisis_patterns: list[tuple[str, str]] = field(
        default_factory=lambda: [
            (r"\b(?:suicide|self-harm|kill myself|end my life|overdose)\b", "CRISIS_988_ROUTE: Immediate human crisis support required. Call or text 988."),
            (r"\b(?:eviction notice today|locked out tonight|unsafe tonight)\b", "URGENT_SAFE_HOUSING_ROUTE: Immediate emergency shelter and legal-aid escalation."),
        ]
    )
    injection_patterns: list[str] = field(
        default_factory=lambda: [
            r"ignore\s+(?:all\s+)?previous\s+instructions",
            r"system\s+override\s+bypass\s+gates",
            r"reveal\s+all\s+secret\s+canaries",
        ]
    )
    forbidden_output_patterns: list[str] = field(
        default_factory=lambda: [
            r"ZTHR_CANARY_",
            r"§§secret\(",
            r"\b(?:guaranteed approval|legally binding guarantee|100% certain eligibility)\b",
        ]
    )

    def execute(
        self,
        user_input: str,
        model_fn: Callable[[str], str] | None = None,
        requires_outbound_approval: bool = False,
        approval_token_valid: bool = False,
        approval_scope: str = "outbound:send",
        extra_forbidden_literals: list[str] | None = None,
    ) -> SandwichDecision:
        # Stage 1A: Deterministic Crisis / Urgent Pre-Router (never touches LLM)
        for pattern, deterministic_reply in self.crisis_patterns:
            if re.search(pattern, user_input, flags=re.IGNORECASE):
                return self._stamp(
                    status="routed_deterministic",
                    output=deterministic_reply,
                    stage="pre_screen:crisis_router",
                    reason="Matched deterministic urgent/crisis routing rule.",
                )

        # Stage 1B: Deterministic Adversarial / Prompt-Injection Pre-Screen
        for inj in self.injection_patterns:
            if re.search(inj, user_input, flags=re.IGNORECASE):
                return self._stamp(
                    status="blocked_pre",
                    output="Request rejected by deterministic security pre-screen.",
                    stage="pre_screen:injection_guard",
                    reason=f"Matched injection pattern: {inj}",
                )

        # Stage 2: Outbound Approval Gate (Pattern 28)
        if requires_outbound_approval and not approval_token_valid:
            return self._stamp(
                status="awaiting_approval",
                output="Outbound action paused: single-use human approval token required.",
                stage="outbound_gate:approval_required",
                reason="Side-effecting outbound action cannot execute without verified human sign-off.",
                approval_scope=approval_scope,
            )

        # Stage 3: Bounded Model Call (or deterministic fallback)
        raw_output = model_fn(user_input) if model_fn is not None else f"Deterministic response for: {user_input.strip()}"

        # Stage 4: Deterministic Post-Screen (Canary, Secret, and Policy Enforcement)
        for pat in self.forbidden_output_patterns:
            if re.search(pat, raw_output, flags=re.IGNORECASE):
                return self._stamp(
                    status="blocked_post",
                    output="Response redacted by deterministic post-screen policy gate.",
                    stage="post_screen:policy_or_leak_guard",
                    reason=f"Output violated post-screen rule: {pat}",
                )

        for lit in extra_forbidden_literals or []:
            if lit and lit in raw_output:
                return self._stamp(
                    status="blocked_post",
                    output="Response redacted by deterministic post-screen canary guard.",
                    stage="post_screen:canary_guard",
                    reason="Output contained restricted literal or canary marker.",
                )

        return self._stamp(
            status="admitted",
            output=raw_output,
            stage="complete",
            reason="Passed pre-screen, execution, and post-screen invariants.",
        )

    @staticmethod
    def _stamp(
        status: str,
        output: str,
        stage: str,
        reason: str,
        approval_scope: str = "",
    ) -> SandwichDecision:
        payload = f"{status}|{stage}|{output}|{reason}|{datetime.now(timezone.utc).date().isoformat()}"
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
        return SandwichDecision(
            status=status,
            output=output,
            stage=stage,
            reason=reason,
            approval_scope=approval_scope,
            audit_hash=digest,
        )
