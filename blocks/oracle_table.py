from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Callable


@dataclass(frozen=True)
class OracleCheckResult:
    oracle_id: str
    citation: str
    total_cases: int
    passed_cases: int
    failed_cases: list[dict[str, Any]]
    table_hash: str

    @property
    def admits(self) -> bool:
        return self.total_cases > 0 and len(self.failed_cases) == 0


class StatutoryOracleTable:
    """
    ZTHR Block 03: Oracles from the Record (Pattern 17).
    Computes expected outcomes directly from external statutory tables, regulatory schedules,
    or published agency worksheets (rounded to the exact cent/basis point) so generators
    never invent their own expected test values.
    """

    def __init__(self, oracle_id: str, citation: str, table_rows: list[dict[str, Any]]) -> None:
        self.oracle_id = oracle_id
        self.citation = citation
        self.table_rows = list(table_rows)
        self.table_hash = hashlib.sha256(
            json.dumps(self.table_rows, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()[:16]

    @staticmethod
    def round_cents(amount: float | str | Decimal) -> Decimal:
        return Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def verify_implementation(
        self,
        candidate_fn: Callable[[dict[str, Any]], float | str | Decimal | dict[str, Any]],
        expected_key: str = "expected",
        tolerance: Decimal = Decimal("0.00"),
    ) -> OracleCheckResult:
        failures: list[dict[str, Any]] = []
        passed = 0
        for idx, row in enumerate(self.table_rows):
            expected_raw = row[expected_key]
            actual_raw = candidate_fn(row)
            if isinstance(expected_raw, (int, float, Decimal)) and isinstance(actual_raw, (int, float, Decimal)):
                exp_d = self.round_cents(expected_raw)
                act_d = self.round_cents(actual_raw)
                if abs(exp_d - act_d) <= tolerance:
                    passed += 1
                else:
                    failures.append(
                        {
                            "case_index": idx,
                            "input": {k: v for k, v in row.items() if k != expected_key},
                            "expected": str(exp_d),
                            "actual": str(act_d),
                            "citation": self.citation,
                        }
                    )
            else:
                if actual_raw == expected_raw:
                    passed += 1
                else:
                    failures.append(
                        {
                            "case_index": idx,
                            "input": {k: v for k, v in row.items() if k != expected_key},
                            "expected": expected_raw,
                            "actual": actual_raw,
                            "citation": self.citation,
                        }
                    )
        return OracleCheckResult(
            oracle_id=self.oracle_id,
            citation=self.citation,
            total_cases=len(self.table_rows),
            passed_cases=passed,
            failed_cases=failures,
            table_hash=self.table_hash,
        )
