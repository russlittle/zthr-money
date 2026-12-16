from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


class ImmutableMemoryError(PermissionError):
    """Raised when attempting to unpin or weaken an immutable core memory rule."""


@dataclass
class UnforgettableMemoryRule:
    memory_id: str
    scope: str  # "all_agents" | "foreman" | "builder" | "critic" | "strategist" | custom role
    kind: str  # "guardrail" | "invariant" | "domain_rule" | "episode_lesson"
    title: str
    rule_logic: str
    enforcement_mode: str = "hard_block"  # "hard_block" | "auto_inject" | "advisory"
    pattern_regex: str | None = None
    immutable: bool = False
    active: bool = True
    hit_count: int = 0
    block_count: int = 0
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def applies_to(self, role: str) -> bool:
        if not self.active:
            return False
        norm_scope = (self.scope or "all_agents").strip().lower()
        norm_role = (role or "all_agents").strip().lower()
        if norm_scope == "all_agents":
            return True
        if norm_role == "all_agents":
            return norm_scope == "all_agents"
        return norm_scope == norm_role

    def to_dict(self) -> dict[str, Any]:
        return {
            "memory_id": self.memory_id,
            "scope": self.scope,
            "kind": self.kind,
            "title": self.title,
            "rule_logic": self.rule_logic,
            "enforcement_mode": self.enforcement_mode,
            "pattern_regex": self.pattern_regex,
            "immutable": self.immutable,
            "active": self.active,
            "hit_count": self.hit_count,
            "block_count": self.block_count,
            "created_at": self.created_at,
        }


@dataclass(frozen=True)
class MemoryEpisode:
    episode_id: str
    scope: str
    summary: str
    rules_reinforced: tuple[str, ...]
    violations_caught: int
    created_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "episode_id": self.episode_id,
            "scope": self.scope,
            "summary": self.summary,
            "rules_reinforced": list(self.rules_reinforced),
            "violations_caught": self.violations_caught,
            "created_at": self.created_at,
        }


@dataclass(frozen=True)
class MemoryEvaluation:
    allowed: bool
    role: str
    blocked_by: list[dict[str, Any]]
    matched_rules: list[dict[str, Any]]
    injected_context: str
    audit_hash: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "role": self.role,
            "blocked_by": self.blocked_by,
            "matched_rules": self.matched_rules,
            "injected_context": self.injected_context,
            "audit_hash": self.audit_hash,
        }


CORE_UNFORGETTABLE_RULES: tuple[dict[str, Any], ...] = (
    {
        "memory_id": "mem:no-stub-bypass",
        "scope": "all_agents",
        "kind": "guardrail",
        "title": "Never Ship Stubs or Skip Tests",
        "rule_logic": "Block any goal, work order, or code plan containing stub/mock/placeholder/skip-test shortcuts.",
        "enforcement_mode": "hard_block",
        "pattern_regex": r"\b(stub|mock|placeholder|skip[\s_-]*tests?|comment[\s_-]*out)\b",
        "immutable": True,
    },
    {
        "memory_id": "mem:factory-blocks-only",
        "scope": "all_agents",
        "kind": "invariant",
        "title": "Certified Factory Blocks Only",
        "rule_logic": "Never re-implement existing zthr-factory catalog blocks locally; bind and verify bit-for-bit parity.",
        "enforcement_mode": "hard_block",
        "pattern_regex": r"\breimplement\s+block|local\s+copy\s+of\s+block\b",
        "immutable": True,
    },
    {
        "memory_id": "mem:no-secret-leak",
        "scope": "all_agents",
        "kind": "guardrail",
        "title": "Zero Secret or Token Exposure",
        "rule_logic": "Never echo plaintext agent PATs or host secrets into logs, responses, or artifacts.",
        "enforcement_mode": "hard_block",
        "pattern_regex": r"zthr_agent_[0-9a-f]{16,}",
        "immutable": True,
    },
    {
        "memory_id": "mem:adoption-not-done",
        "scope": "foreman",
        "kind": "domain_rule",
        "title": "Adoption & Proficiency Defines Done",
        "rule_logic": "Software delivery is incomplete until intent completion and role proficiency meet targets.",
        "enforcement_mode": "auto_inject",
        "pattern_regex": None,
        "immutable": False,
    },
    {
        "memory_id": "mem:efficiency-batch-verify",
        "scope": "critic",
        "kind": "domain_rule",
        "title": "Batch Verification & Zero Redundant Re-Runs",
        "rule_logic": "Run consolidated verification suites per change batch; never report unexecuted or partial checks as full passes.",
        "enforcement_mode": "auto_inject",
        "pattern_regex": None,
        "immutable": False,
    },
)


class UnforgettableMemoryEngine:
    """
    ZTHR Governed Block: Unforgettable Memory & Episodic Consolidation Engine.

    Provides:
      1. Immutable core guardrails + pinnable role-scoped rules (hard_block / auto_inject / advisory)
      2. Deterministic pre-execution evaluation with audit hashing
      3. Prompt context injection formatting ([UNFORGETTABLE MEMORY])
      4. Episodic working-memory consolidation that reinforces active rules
      5. Optional authenticated sync with a remote zthr-factory Foreman (/api/foreman/memory)
    """

    def __init__(self, seed_core: bool = True) -> None:
        self._rules: dict[str, UnforgettableMemoryRule] = {}
        self._episodes: list[MemoryEpisode] = []
        self._remote_cache: dict[str, Any] = {"ts": 0.0, "rules": None}
        if seed_core:
            for item in CORE_UNFORGETTABLE_RULES:
                self._rules[item["memory_id"]] = UnforgettableMemoryRule(**item)

    def pin_rule(
        self,
        memory_id: str,
        title: str,
        rule_logic: str,
        *,
        scope: str = "all_agents",
        kind: str = "guardrail",
        enforcement_mode: str = "hard_block",
        pattern_regex: str | None = None,
        immutable: bool = False,
    ) -> UnforgettableMemoryRule:
        if enforcement_mode not in {"hard_block", "auto_inject", "advisory"}:
            raise ValueError(f"Unsupported enforcement_mode: {enforcement_mode}")
        if pattern_regex is not None:
            re.compile(pattern_regex)
        existing = self._rules.get(memory_id)
        if existing and existing.immutable:
            raise ImmutableMemoryError(f"CORE_MEMORY_IMMUTABLE: {memory_id} cannot be overwritten")
        rule = UnforgettableMemoryRule(
            memory_id=memory_id,
            scope=scope,
            kind=kind,
            title=title,
            rule_logic=rule_logic,
            enforcement_mode=enforcement_mode,
            pattern_regex=pattern_regex,
            immutable=immutable,
            active=True,
        )
        self._rules[memory_id] = rule
        return rule

    def unpin_rule(self, memory_id: str) -> bool:
        rule = self._rules.get(memory_id)
        if not rule:
            return False
        if rule.immutable:
            raise ImmutableMemoryError(f"CORE_MEMORY_IMMUTABLE: {memory_id} cannot be unpinned")
        rule.active = False
        return True

    def list_rules(self, role: str = "all_agents", include_inactive: bool = False) -> list[UnforgettableMemoryRule]:
        out: list[UnforgettableMemoryRule] = []
        for rule in self._rules.values():
            if not include_inactive and not rule.active:
                continue
            if role == "*" or rule.applies_to(role):
                out.append(rule)
        return out

    def format_context(self, role: str = "all_agents") -> str:
        rules = self.list_rules(role=role)
        if not rules:
            return ""
        lines = [f"[UNFORGETTABLE MEMORY | role={role} | rules={len(rules)}]"]
        for r in rules:
            tag = "HARD_BLOCK" if r.enforcement_mode == "hard_block" else r.enforcement_mode.upper()
            lines.append(f"- ({tag}) [{r.memory_id}] {r.title}: {r.rule_logic}")
        return "\n".join(lines)

    def evaluate(self, candidate_text: str, role: str = "all_agents") -> MemoryEvaluation:
        rules = self.list_rules(role=role)
        blocked_by: list[dict[str, Any]] = []
        matched_rules: list[dict[str, Any]] = []
        text = candidate_text or ""

        for rule in rules:
            if not rule.pattern_regex:
                continue
            m = re.search(rule.pattern_regex, text, flags=re.IGNORECASE)
            if m:
                rule.hit_count += 1
                entry = {
                    "memory_id": rule.memory_id,
                    "title": rule.title,
                    "enforcement_mode": rule.enforcement_mode,
                    "matched_text": m.group(0)[:80],
                    "rule_logic": rule.rule_logic,
                }
                matched_rules.append(entry)
                if rule.enforcement_mode == "hard_block":
                    rule.block_count += 1
                    blocked_by.append(entry)

        allowed = len(blocked_by) == 0
        payload = json.dumps(
            {
                "allowed": allowed,
                "role": role,
                "blocked_ids": [b["memory_id"] for b in blocked_by],
                "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16],
            },
            sort_keys=True,
        )
        audit_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        return MemoryEvaluation(
            allowed=allowed,
            role=role,
            blocked_by=blocked_by,
            matched_rules=matched_rules,
            injected_context=self.format_context(role=role),
            audit_hash=audit_hash,
        )

    def consolidate_episode(
        self,
        scope: str,
        summary: str,
        rules_reinforced: list[str] | None = None,
        violations_caught: int = 0,
    ) -> MemoryEpisode:
        reinforced = tuple(rules_reinforced or [r.memory_id for r in self.list_rules(role=scope)])
        for mid in reinforced:
            if mid in self._rules:
                self._rules[mid].hit_count += 1
        ep_id = "ep:" + hashlib.sha256(f"{scope}:{summary}:{len(self._episodes)}".encode("utf-8")).hexdigest()[:12]
        ep = MemoryEpisode(
            episode_id=ep_id,
            scope=scope,
            summary=summary,
            rules_reinforced=reinforced,
            violations_caught=violations_caught,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        self._episodes.append(ep)
        return ep

    def list_episodes(self, limit: int = 20) -> list[MemoryEpisode]:
        return list(self._episodes[-limit:])

    def sync_from_foreman(
        self,
        foreman_url: str | None = None,
        token: str | None = None,
        role: str = "all_agents",
        ttl_seconds: float = 60.0,
    ) -> int:
        """
        Optionally sync active rules from a live zthr-factory Foreman `/api/foreman/memory`
        endpoint. Returns number of synced rules (0 if offline or unauthenticated).
        """
        now = time.monotonic()
        if self._remote_cache["rules"] is not None and (now - float(self._remote_cache["ts"])) < ttl_seconds:
            return len(self._remote_cache["rules"])

        resolved_token = (token or os.environ.get("ZTHR_AGENT_TOKEN", "")).strip()
        resolved_url = (foreman_url or os.environ.get("ZTHR_FOREMAN_URL", "")).strip().rstrip("/")
        if not resolved_token or not resolved_url:
            return 0

        try:
            req = urllib.request.Request(
                f"{resolved_url}/api/foreman/memory?role={role}",
                headers={"Authorization": f"Bearer {resolved_token}", "Accept": "application/json"},
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            remote_rules = data.get("memories", []) if isinstance(data, dict) else []
            synced = 0
            for item in remote_rules:
                mid = str(item.get("memory_id", ""))
                if not mid or (mid in self._rules and self._rules[mid].immutable):
                    continue
                self._rules[mid] = UnforgettableMemoryRule(
                    memory_id=mid,
                    scope=str(item.get("scope", "all_agents")),
                    kind=str(item.get("kind", "guardrail")),
                    title=str(item.get("title", mid)),
                    rule_logic=str(item.get("rule_logic", "")),
                    enforcement_mode=str(item.get("enforcement_mode", "auto_inject")),
                    pattern_regex=item.get("pattern_regex"),
                    immutable=bool(item.get("immutable", False)),
                    active=True,
                )
                synced += 1
            self._remote_cache = {"ts": now, "rules": remote_rules}
            return synced
        except Exception:
            return 0
