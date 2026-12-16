from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class RoleTemplate:
    """Reusable role blueprint for synthesizing realistic personas in an app space."""

    role: str
    weight: float
    title: str
    backstory_templates: tuple[str, ...]
    goals_pool: tuple[str, ...]
    barriers_pool: tuple[str, ...]
    active_states_pool: tuple[str, ...]
    actions_pool: tuple[str, ...]
    info_needs_pool: tuple[str, ...]
    expected_outcomes_pool: tuple[str, ...]
    synthetic_attributes: dict[str, tuple[Any, ...]] = field(default_factory=dict)


@dataclass(frozen=True)
class UserPersona:
    """Grounded, deterministic user persona with >=3 concrete actions and synthetic data."""

    persona_id: str
    name: str
    role: str
    title: str
    app_space: str
    backstory: str
    intent_posture: str  # "active_intent" | "goal_seeking" | "idle"
    primary_intent: str
    acceptance_criterion: str
    goals: tuple[str, ...]
    barriers: tuple[str, ...]
    active_state: str
    actions: tuple[str, ...]
    information_needs: tuple[str, ...]
    expected_outcomes: tuple[str, ...]
    synthetic_profile: dict[str, Any]
    rich_context: dict[str, Any] = field(default_factory=dict)
    latent_hypothesis_probes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "persona_id": self.persona_id,
            "name": self.name,
            "role": self.role,
            "title": self.title,
            "app_space": self.app_space,
            "backstory": self.backstory,
            "intent_posture": self.intent_posture,
            "primary_intent": self.primary_intent,
            "acceptance_criterion": self.acceptance_criterion,
            "goals": list(self.goals),
            "barriers": list(self.barriers),
            "active_state": self.active_state,
            "actions": list(self.actions),
            "information_needs": list(self.information_needs),
            "expected_outcomes": list(self.expected_outcomes),
            "synthetic_profile": self.synthetic_profile,
            "rich_context": self.rich_context,
            "latent_hypothesis_probes": list(self.latent_hypothesis_probes),
        }


@dataclass(frozen=True)
class SyntheticIntentPackage:
    """Complete Intent Studio payload: personas + derived intents + synthetic seed dataset."""

    package_id: str
    app_name: str
    app_space: str
    seed: int
    role_distribution: dict[str, int]
    personas: tuple[UserPersona, ...]
    intent_statements: tuple[dict[str, Any], ...]
    synthetic_dataset: tuple[dict[str, Any], ...]
    datum_hash: str
    twin_fault_profile: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "package_id": self.package_id,
            "app_name": self.app_name,
            "app_space": self.app_space,
            "seed": self.seed,
            "persona_count": len(self.personas),
            "role_distribution": self.role_distribution,
            "personas": [p.to_dict() for p in self.personas],
            "intent_statements": list(self.intent_statements),
            "synthetic_dataset": list(self.synthetic_dataset),
            "datum_hash": self.datum_hash,
            "twin_fault_profile": self.twin_fault_profile,
        }


_FIRST_NAMES: tuple[str, ...] = (
    "Maya", "Marcus", "Elena", "Devon", "Priya", "Carlos", "Hannah", "Tariq",
    "Sofia", "Jordan", "Keiko", "Liam", "Amara", "Noah", "Camila", "Darius",
    "Nadia", "Ethan", "Zara", "Mateo", "Aaliyah", "Owen", "Fatima", "Lucas",
)
_LAST_NAMES: tuple[str, ...] = (
    "Patel", "Ramirez", "Chen", "Washington", "Okafor", "Nguyen", "Kowalski",
    "Al-Mansoor", "Morales", "Brooks", "Tanaka", "O'Connor", "Haddad", "Kim",
    "Gomez", "Bennett", "Singh", "Fernandez", "park", "Reyes", "Sullivan", "Cho",
)

_RICH_CONTEXT_DIMENSIONS: dict[str, tuple[str, ...]] = {
    "device_context": ("mobile_portrait_375px", "shared_floor_tablet", "desktop_1440px", "low_end_chromebook"),
    "connectivity_posture": ("reliable_broadband", "intermittent_offline_drops", "high_latency_3g", "corporate_vpn_strict"),
    "accessibility_needs": ("none", "keyboard_only_navigation", "screen_reader_aria", "high_contrast_large_text"),
    "language_register": ("plain_language_first_time", "domain_fluent", "esl_clear_jargon_free"),
    "time_pressure": ("cutoff_in_15_minutes", "end_of_cycle_crunch", "interrupted_mid_task", "calm_routine"),
    "cognitive_load": ("multitasking_high_distraction", "fatigue_late_shift", "focused_desk_work"),
    "error_recovery_expectation": ("needs_draft_autosave_and_undo", "needs_clear_escalation_contact", "expects_idempotent_retry"),
    "trust_posture": ("skeptical_after_prior_tool_failure", "cautious_privacy_sensitive", "high_trust_daily_driver"),
    "handoff_dependency": ("waits_on_manager_approval", "cross_team_async_handoff", "self_contained"),
}


def _rt(
    role: str,
    weight: float,
    title: str,
    backstory: tuple[str, ...],
    goals: tuple[str, ...],
    barriers: tuple[str, ...],
    states: tuple[str, ...],
    actions: tuple[str, ...],
    info: tuple[str, ...],
    outcomes: tuple[str, ...],
    attrs: dict[str, tuple[Any, ...]] | None = None,
) -> RoleTemplate:
    return RoleTemplate(
        role=role,
        weight=weight,
        title=title,
        backstory_templates=backstory,
        goals_pool=goals,
        barriers_pool=barriers,
        active_states_pool=states,
        actions_pool=actions,
        info_needs_pool=info,
        expected_outcomes_pool=outcomes,
        synthetic_attributes=attrs or {},
    )


DEFAULT_APP_SPACES: dict[str, tuple[RoleTemplate, ...]] = {
    "enterprise_erp": (
        _rt(
            "cfo_controller", 0.15, "VP Finance / Controller",
            ("Oversees multi-entity GL close, cash-flow forecasting, and board audit readiness.",),
            ("Close monthly books in <=3 days with zero unreconciled variances", "Enforce dual-control approval on disbursements >$25k"),
            ("Manual spreadsheet reconciliations across subsidiaries", "Delayed PO-to-invoice three-way match visibility"),
            ("Month-end close Day 2 with 4 pending intercompany eliminations", "Q4 budget variance review active"),
            ("Review & approve journal entries over threshold", "Run consolidated P&L and cash-flow variance report", "Audit segregation-of-duties exception log", "Export signed close packet for external auditors"),
            ("Real-time GL trial balance", "Open AP/AR aging >60 days", "Pending approval queue with audit trail"),
            ("Zero unapproved material postings", "100% traceable close attestation"),
            {"cost_center": ("CC-100-CORP", "CC-210-OPS", "CC-340-RND"), "approval_limit_usd": (50000, 100000, 250000)},
        ),
        _rt(
            "procurement_officer", 0.20, "Senior Procurement & Vendor Ops",
            ("Manages vendor onboarding, RFPs, contract renewals, and 3-way PO matching.",),
            ("Eliminate maverick spend outside approved vendor contracts", "Automate W-9/COI compliance checks before payout"),
            ("Vendors stalled in compliance review", "Duplicate vendor records across departments"),
            ("3 vendor renewals expiring within 14 days", "12 POs awaiting receiving confirmation"),
            ("Onboard new vendor with tax/insurance verification", "Issue competitive RFQ and compare supplier bids", "Approve 3-way match invoice exception", "Trigger contract renewal alert workflow"),
            ("Vendor risk & compliance status", "Contract spend vs cap", "Open PO receiving status"),
            ("100% compliant vendor payouts", "On-time renewals without service lapse"),
            {"vendor_tier": ("strategic", "preferred", "probation"), "po_volume_monthly": (18, 42, 75)},
        ),
        _rt(
            "hr_benefits_admin", 0.20, "HR & Payroll Administrator",
            ("Runs bi-weekly payroll, ACA 1095-C compliance, onboarding, and leave tracking.",),
            ("Run error-free payroll with automated tax/garnishment rules", "Ensure zero PII leakage in HR exports"),
            ("Late manager timesheet approvals", "Manual benefits eligibility adjustments"),
            ("Bi-weekly payroll cutoff in 6 hours with 3 unapproved timesheets", "Open enrollment window active"),
            ("Validate payroll pre-check exception report", "Process new-hire I-9 and benefits enrollment", "Generate redacted ACA compliance summary", "Approve FMLA/leave balance adjustment"),
            ("Timesheet approval status", "Payroll variance vs prior run", "Benefits eligibility & deduction rules"),
            ("Zero missed paychecks", "100% statutory compliance and PII isolation"),
            {"pay_group": ("salaried_biweekly", "hourly_weekly"), "headcount_scope": (120, 450, 900)},
        ),
        _rt(
            "department_manager", 0.25, "Operational Department Manager",
            ("Leads a 15-40 person team balancing headcount budget, requisitions, and PTO.",),
            ("Keep department spend within quarterly budget", "Approve team requests in <24 hours"),
            ("No unified view of committed POs vs remaining budget", "Approval bottlenecks when traveling"),
            ("2 open headcount requisitions and $18.4k remaining Q3 opex", "4 PTO requests awaiting sign-off"),
            ("Submit headcount or contractor requisition", "Approve team timesheets and expense claims", "Inspect real-time department budget vs actuals", "Delegate approval authority during OOO"),
            ("Committed + actual spend vs budget", "Team capacity and PTO calendar"),
            ("On-budget execution", "Fast employee turnaround"),
            {"department": ("Engineering", "Field Ops", "Customer Care", "Supply Chain"), "team_size": (12, 24, 38)},
        ),
        _rt(
            "internal_auditor", 0.10, "Internal Audit & Compliance Lead",
            ("Verifies SOX/SOC2 controls, RBAC denials, and immutable audit logs.",),
            ("Prove zero unauthorized privilege escalations", "Verify tamper-evident audit chains on demand"),
            ("Fragmented logs across legacy subsystems", "Unverified ad-hoc admin overrides"),
            ("Quarterly SOX access-review campaign active", "Sampling 25 high-value disbursements"),
            ("Run RBAC least-privilege & SoD conflict scan", "Verify hash-chain integrity on financial ledger", "Export immutable evidence packet for regulators", "Flag & track remediation findings to closure"),
            ("Role-by-denial matrix", "Privileged action audit trail", "Open findings register"),
            ("Clean audit opinion", "Zero unresolved critical SoD conflicts"),
            {"audit_framework": ("SOX-404", "SOC2-Type2", "ISO-27001")},
        ),
        _rt(
            "it_iam_admin", 0.10, "Enterprise IT & IAM Administrator",
            ("Owns SSO/OIDC federation, SCIM provisioning, API keys, and webhook health.",),
            ("Zero orphan accounts after offboarding", "Enforce MFA and least-privilege defaults"),
            ("Shadow SaaS integrations without rotated credentials", "Delayed HR-to-IT deprovisioning"),
            ("2 webhook endpoints in retry backoff", "SSO certificate rotation due in 21 days"),
            ("Configure OIDC/SAML SSO and role mapping", "Rotate scoped API tokens and inspect egress logs", "Deprovision offboarded user across all modules", "Replay dead-letter integration webhooks"),
            ("Active sessions & token inventory", "Webhook delivery & DLQ metrics"),
            ("100% automated joiner/mover/leaver sync", "Zero stale credentials"),
            {"idp_provider": ("Google_Workspace", "Okta", "Entra_ID")},
        ),
    ),
    "b2b_saas": (
        _rt(
            "tenant_owner", 0.15, "Workspace / Account Owner",
            ("Purchased the SaaS subscription for their company; cares about ROI, billing, and security.",),
            ("See measurable team adoption within 14 days", "Control seat overages and contract renewals"),
            ("Unclear value realization across invited seats", "Surprise usage-based overage charges"),
            ("Trial-to-paid conversion Day 10 with 18/25 active seats", "Annual renewal decision in 30 days"),
            ("Review workspace adoption & outcome scorecard", "Manage subscription plan and billing payment method", "Enforce workspace SSO and domain allowlist", "Download usage & ROI executive summary"),
            ("Active vs provisioned seats", "Feature adoption depth", "Current invoice & usage meter"),
            ("Clear ROI justification", "Predictable billing with zero surprises"),
            {"plan_tier": ("starter", "growth", "enterprise"), "seats_licensed": (15, 50, 200)},
        ),
        _rt(
            "workspace_admin", 0.20, "SaaS Workspace Administrator",
            ("Configures RBAC roles, project templates, guardrails, and team onboarding.",),
            ("Onboard new teams in <10 minutes with safe defaults", "Prevent accidental public data sharing"),
            ("Confusing permission inheritance across workspaces", "No dry-run preview before applying policy changes"),
            ("Onboarding 12 new regional analysts today", "Reviewing 3 external guest-access requests"),
            ("Invite users and assign deny-first RBAC roles", "Configure workspace settings and feature flags", "Audit external sharing and API token scopes", "Run sandboxed policy test before rollout"),
            ("Role permissions matrix", "Pending invites & guest access", "Configuration change log"),
            ("Zero misconfigured permissions", "Smooth self-serve onboarding"),
            {"tenant_region": ("us-central1", "europe-west1"), "sso_enforced": (True, False)},
        ),
        _rt(
            "power_user_analyst", 0.30, "Daily Operator / Power User",
            ("Lives inside the product 4+ hours/day executing core workflows, filters, and exports.",),
            ("Complete core tasks in <=3 clicks with keyboard shortcuts", "Save and share live filtered views"),
            ("Slow or broken bulk actions on large tables", "Opaque error messages on failed runs"),
            ("Processing a batch of 140 records before 3pm cutoff", "2 saved views pinned to home"),
            ("Create, filter, and bulk-update primary domain records", "Save reusable workflow template or view", "Export clean CSV/JSON report with audit stamp", "Inspect inline error diagnostics and retry failed item"),
            ("Real-time item status", "Validation feedback before submit", "Batch job progress"),
            ("High daily throughput", "Zero lost work"),
            {"daily_sessions": (3, 6, 10), "preferred_view": ("kanban", "table", "timeline")},
        ),
        _rt(
            "billing_finance_ops", 0.10, "Billing & FinOps Specialist",
            ("Tracks metered usage, tax/VAT invoices, dunning recovery, and PO billing.",),
            ("Reconcile metered usage to invoices to the exact cent", "Prevent involuntary churn from expired cards"),
            ("Usage meters lagging behind billing cycle", "Missing tax IDs on enterprise invoices"),
            ("1 failed payment in grace period", "Generating Q3 consolidated invoice"),
            ("Inspect real-time metered usage breakdown", "Update tax ID and billing contact", "Retry failed invoice payment or issue credit memo", "Export GAAP-ready billing ledger"),
            ("Line-item meter events", "Dunning state", "Payment history"),
            ("Exact-cent invoice accuracy", "Zero unplanned service suspension"),
            {"currency": ("USD", "EUR", "GBP"), "billing_cycle": ("monthly", "annual")},
        ),
        _rt(
            "developer_integrator", 0.15, "Platform / API Integrator",
            ("Connects the SaaS product to internal pipelines via REST, GraphQL, MCP, and webhooks.",),
            ("Authenticate cleanly with scoped tokens and OpenAPI/MCP docs", "Handle rate limits and webhook retries idempotently"),
            ("Undocumented error codes or breaking payload changes", "No local sandbox or replay tool for webhooks"),
            ("Integrating customer CRM sync via MCP/REST", "Testing idempotency key handling"),
            ("Mint scoped API/MCP token with expiry", "Fetch self-describing OpenAPI / MCP tool schema", "Send idempotent write request and inspect trace ID", "Replay failed webhook event in sandbox"),
            ("OpenAPI/MCP schema", "Rate-limit headers", "Webhook delivery logs & payloads"),
            ("Reliable zero-drift integration in <1 hour"),
            {"sdk_lang": ("typescript", "python", "go"), "webhook_rps": (5, 25, 100)},
        ),
        _rt(
            "customer_success_mgr", 0.10, "Customer Success / Enablement",
            ("Monitors account health, onboarding milestones, and proficiency blockers.",),
            ("Spot stalled accounts before renewal risk", "Guide users to proficiency on underused workflows"),
            ("No telemetry distinguishing login from real outcome completion", "Manual check-ins required"),
            ("3 accounts stuck at <30% workflow completion", "Running QBR prep for Tier-1 customer"),
            ("Inspect account adoption & proficiency telemetry", "Launch guided in-app walkthrough for stalled role", "Escalate product friction ticket with reproduction trace", "Generate QBR outcome-value report"),
            ("Time-to-first-value", "Role proficiency scores", "Support ticket trends"),
            ("Higher net retention", "Measurable customer proficiency"),
            {"book_size": (25, 45, 70)},
        ),
    ),
    "higher_ed_sis": (
        _rt(
            "student", 0.30, "Community College Student",
            ("Balancing part-time/full-time work, family care, and degree or workforce certificate completion.",),
            ("Register for required pathway courses without surprise holds", "Understand exact net financial aid and SAP standing"),
            ("Jargon-heavy advising holds and hidden prerequisites", "Basic needs or transportation disruptions mid-term"),
            ("Enrolled 9 credits; SAP warning threshold watch; needs Fall schedule", "Pending FAFSA verification document"),
            ("Check degree pathway & next-term eligible courses", "View real-time financial aid award & SAP pace", "Request advisor appointment or basic-needs support", "Register/swap section and confirm zero-balance plan"),
            ("Plain-language hold resolution steps", "Net out-of-pocket cost", "Available evening/online sections"),
            ("On-time term registration", "Clear path to credential completion"),
            {"enrollment_status": ("part_time", "full_time"), "aid_eligible": (True, False), "first_gen": (True, False)},
        ),
        _rt(
            "faculty", 0.30, "Faculty Instructor / Program Chair",
            ("Teaches 4-5 sections per term; submits attendance, early alerts, and final grades.",),
            ("Submit census attendance and early alerts in <5 minutes per section", "Track student mastery against program outcomes"),
            ("Disconnected LMS gradebook and SIS roster", "Late notifications when students drop or have holds"),
            ("Mid-term grading window open for 3 sections (82 students)", "4 students flagged for attendance drop"),
            ("Verify 14-day census roster & last-date-of-attendance", "Raise early-alert referral to advising/basic needs", "Submit mid-term and final grade batch", "Review course learning-outcome assessment metrics"),
            ("Live section roster & drop status", "Early-alert referral feedback", "Grade submission validation"),
            ("100% on-time census & grade reporting", "Early intervention for at-risk learners"),
            {"modality": ("in_person", "hybrid", "online_async"), "sections_taught": (3, 4, 5)},
        ),
        _rt(
            "academic_advisor", 0.15, "Academic & Career Advisor",
            ("Supports a caseload of 250+ students across transfer and workforce pathways.",),
            ("Prioritize highest-risk students before registration deadlines", "Document advising notes and degree-plan changes cleanly"),
            ("Switching across 5 tabs to see holds, SAP, and LMS alerts", "Accidental exposure of restricted notes"),
            ("18 caseload alerts queued; 6 registration holds pending review", "Transfer articulation check active"),
            ("Triage caseload by risk score and hold type", "Update multi-term academic plan & prerequisite check", "Approve or escalate registration hold release", "Route student to emergency aid or basic-needs hub"),
            ("Unified student 360 summary", "Hold authority rules", "Articulation equivalencies"),
            ("Faster hold resolution", "Higher term-to-term persistence"),
            {"caseload_size": (180, 260, 340)},
        ),
        _rt(
            "financial_aid_counselor", 0.10, "Financial Aid & Compliance Officer",
            ("Processes FAFSA ISIRs, SAP appeals, R2T4 calculations, and Title IV disbursements.",),
            ("Calculate R2T4 and SAP to exact statutory cent", "Prevent any PII/SSN leakage in student comms"),
            ("Manual R2T4 calendar day counting", "Incomplete verification checklists delaying aid"),
            ("11 R2T4 withdrawals within 45-day statutory clock", "9 SAP appeals awaiting committee decision"),
            ("Run statutory R2T4 oracle calculation", "Verify ISIR checklist and clear disbursement hold", "Adjudicate SAP appeal with academic plan", "Audit Title IV disbursement ledger"),
            ("Exact statutory schedule & calendar days", "Student aid eligibility & Pell lifetime limit"),
            ("Zero audit findings", "Timely aid disbursement"),
            {"title_iv_batch": ("2026-FA-01", "2026-FA-02")},
        ),
        _rt(
            "registrar", 0.08, "Registrar & Curriculum Steward",
            ("Governs catalog curriculum, room scheduling, FERPA privacy, and official transcripts.",),
            ("Maintain clean curriculum prerequisites and room utilization", "Enforce strict FERPA consent and hold controls"),
            ("Last-minute room conflicts and unapproved catalog edits", "Manual transcript/consortium reconciliation"),
            ("Fall schedule lock in 5 days; 4 room-capacity conflicts", "2 curriculum change proposals in review"),
            ("Resolve room & time-block scheduling conflicts", "Publish approved catalog/CMT course revision", "Process official transcript / consortium agreement", "Audit FERPA directory-opt-out enforcement"),
            ("Room capacity & utilization matrix", "Curriculum governance workflow"),
            ("Zero schedule conflicts", "100% FERPA compliance"),
            {"term": ("2026FA", "2027SP")},
        ),
        _rt(
            "institutional_researcher", 0.07, "Institutional Research & Compliance",
            ("Owns IPEDS, state reporting, Perkins V, and equity/retention analytics.",),
            ("Generate audit-ready IPEDS and state submissions directly from live data", "Protect k-anonymity on small-cell cohorts"),
            ("Re-cleaning inconsistent extracts every reporting cycle", "Risk of small-cell re-identification"),
            ("IPEDS Fall Enrollment & Completions submission window open", "Board KPI packet due Friday"),
            ("Run automated IPEDS validation & cross-edit checks", "Verify k-anonymity suppression on small cohorts", "Publish board retention & completion scorecard", "Lock signed compliance snapshot"),
            ("Cohort definitions & edit rules", "Disaggregated completion metrics (k-suppressed)"),
            ("Zero rejected state/federal filings", "Trusted institutional metrics"),
            {"reporting_cycle": ("IPEDS-Fall", "IPEDS-Spring", "State-HEI")},
        ),
    ),
    "workforce_scheduling": (
        _rt(
            "shift_manager", 0.25, "Frontline Shift Supervisor",
            ("Builds weekly shift rosters across 15-60 hourly staff and covers last-minute callouts.",),
            ("Publish conflict-free weekly schedules 14 days ahead", "Fill open callout shifts in <15 minutes without accidental overtime"),
            ("Clopening and rest-period violations hidden until payroll", "Text-message chaos when employees trade shifts"),
            ("Drafting next week roster with 3 unfilled weekend slots", "Handling 2 morning callouts before 7am open"),
            ("Publish shift schedule and notify assigned staff", "Broadcast open shift to eligible non-overtime pool", "Approve or deny employee shift-swap request", "Resolve overtime and minimum-rest conflict alert"),
            ("Live overtime hours accrued", "Certifications & skill tags per worker", "Minimum rest-period warnings"),
            ("Zero uncovered shifts", "Zero accidental overtime or rest-law violations"),
            {"site_code": ("STORE-104", "PLANT-B", "CLINIC-2"), "roster_size": (18, 35, 60)},
        ),
        _rt(
            "hourly_worker", 0.40, "Hourly Shift Employee",
            ("Balances shift work with childcare, classes, or a second job; relies on predictable hours and fair swaps.",),
            ("Claim open shifts and swap conflicts cleanly on mobile", "Track exact hours, break compliance, and estimated pay"),
            ("Sudden last-minute schedule changes without notice", "Denied PTO or availability preferences ignored by auto-scheduler"),
            ("Submitted weekend availability change for next cycle", "Offering Thursday evening shift for swap"),
            ("Set recurring availability and submit PTO request", "Bid on open eligible shift", "Initiate shift swap with qualified coworker", "Review timesheet punches and break deductions"),
            ("Published schedule & notice timestamp", "Swap eligibility rules", "Accrued PTO & hours worked"),
            ("Predictable income and schedules", "Fast self-service shift swaps"),
            {"employment_type": ("part_time", "full_time"), "max_weekly_hours": (24, 32, 40)},
        ),
        _rt(
            "hr_labor_compliance", 0.15, "Labor & Predictive Scheduling Compliance",
            ("Enforces predictive scheduling premiums, minor-labor curfews, meal-break laws, and union seniority rules.",),
            ("Block non-compliant minor or rest-period assignments before publish", "Audit predictability-pay premiums automatically"),
            ("Managers editing published shifts without logging reason codes", "Missing meal-break attestation records"),
            ("Auditing 42 schedule edits made after 14-day lock", "Reviewing minor-age curfew rules for summer hires"),
            ("Configure jurisdiction rest-period and predictive-pay rules", "Audit post-publish schedule change reasons", "Verify meal-break and minor-labor compliance report", "Export statutory labor-compliance evidence log"),
            ("Jurisdiction rule set", "Post-publish change log", "Break/minor exception flags"),
            ("Zero statutory labor penalties", "Audit-ready compliance trail"),
            {"jurisdiction": ("NYC-FairWorkweek", "OR-Predictive", "CA-MealRest")},
        ),
        _rt(
            "payroll_admin", 0.10, "Timeclock & Payroll Administrator",
            ("Reconciles geofenced timeclock punches, shift differentials, overtime multipliers, and meal penalties.",),
            ("Close bi-weekly timecards with zero unapproved punch exceptions", "Compute overtime and shift differentials to the exact cent"),
            ("Missing clock-out punches delaying payroll export", "Mismatched job-code rates when workers float across sites"),
            ("Payroll cutoff in 4 hours with 9 missed-punch exceptions", "Validating night-shift differential calculations"),
            ("Resolve missed-punch and early-clock-in exceptions", "Apply shift differential and overtime rate rules", "Approve locked timecard batch for payroll export", "Reconcile scheduled vs actual worked hours variance"),
            ("Punch exception queue", "Job-code pay rates", "Scheduled vs actual variance"),
            ("100% accurate on-time paychecks"),
            {"pay_frequency": ("weekly", "biweekly")},
        ),
        _rt(
            "operations_director", 0.10, "Multi-Site Operations Director",
            ("Monitors labor-cost-to-sales %, callout rates, and SLA coverage across 5-30 locations.",),
            ("Keep labor spend within target % of demand forecast", "Spot chronic understaffing or turnover hotspots early"),
            ("Delayed visibility into overtime spikes until month-end", "No cross-site float-pool visibility"),
            ("Reviewing Q3 labor % across 12 locations", "Rebalancing float-pool coverage for holiday peak"),
            ("Compare scheduled vs actual labor cost against demand forecast", "Authorize cross-site float-pool borrowing", "Inspect site-level callout and overtime trends", "Approve labor budget threshold override"),
            ("Multi-site labor % vs forecast", "Overtime & callout heatmap"),
            ("Balanced staffing and margin control"),
            {"sites_overseen": (5, 12, 28)},
        ),
    ),
    "generic_default": (
        _rt(
            "primary_operator", 0.35, "Primary Domain Operator",
            ("Executes the core daily workflow of the application to deliver the main business outcome.",),
            ("Complete end-to-end tasks reliably with minimal friction", "Receive clear validation and next-step feedback"),
            ("Unclear state transitions or silent failures", "Missing bulk actions and search/filter controls"),
            ("Active mid-workflow with pending items in queue", "Reviewing exceptions flagged by rules"),
            ("Create and validate a new primary domain item", "Search, filter, and update existing items", "Resolve flagged exception or warning state", "Export or hand off completed work packet"),
            ("Current queue & item status", "Clear validation rules"),
            ("High completion rate", "Zero silent errors"),
            {"experience_level": ("new", "proficient", "expert")},
        ),
        _rt(
            "end_user_beneficiary", 0.25, "End User / Customer",
            ("Interacts with the self-service portal or receives the output/service produced by the app.",),
            ("Understand status and required next steps in plain language", "Protect personal data and consent preferences"),
            ("Technical jargon and opaque status codes", "No visibility into request progress"),
            ("Submitted request awaiting review/fulfillment", "Updating contact or consent preferences"),
            ("Submit self-service request with guided validation", "Track real-time request status and timeline", "Manage privacy/consent preferences", "Download confirmation or receipt"),
            ("Plain-language status", "Turnaround estimate"),
            ("Self-service resolution", "High trust"),
            {"channel": ("web", "mobile")},
        ),
        _rt(
            "workspace_administrator", 0.20, "System & Policy Administrator",
            ("Configures settings, roles, integrations, and operational health for the organization.",),
            ("Enforce safe defaults and role boundaries", "Monitor integration and queue health"),
            ("Lack of admin controls for external feeds and feature flags", "No quarantine/replay UI for failed jobs"),
            ("Configuring new tenant policy & external API feed", "Inspecting 2 quarantined background jobs"),
            ("Manage user roles and deny-first permissions", "Configure system settings, feature flags, and API feeds", "Triage quarantined jobs and issue replay/approval", "Rotate secrets and verify health probes"),
            ("RBAC matrix", "Settings diff & version history", "Queue & DLQ telemetry"),
            ("Zero unguarded admin actions", "Self-healing operations"),
            {"environment": ("staging", "production")},
        ),
        _rt(
            "auditor_compliance", 0.10, "Compliance & Quality Reviewer",
            ("Verifies that outputs, privacy boundaries, and audit trails meet policy and statutory standards.",),
            ("Verify immutable audit trails and zero PII/secret leaks", "Confirm all gates pass with independent evidence"),
            ("Unverified claims or missing audit logs", "Over-privileged accounts"),
            ("Periodic compliance & gate readiness review", "Inspecting high-risk outbound actions"),
            ("Inspect tamper-evident audit ledger", "Verify PII/canary redaction across exports and logs", "Review exception approvals and expiry dates", "Sign off or reject release readiness"),
            ("Audit ledger", "Gate verdicts", "Exception register"),
            ("100% verifiable compliance"),
            {"review_cadence": ("weekly", "quarterly")},
        ),
        _rt(
            "support_specialist", 0.10, "Support & Enablement Specialist",
            ("Helps blocked users complete their intents and turns recurring friction into permanent fixes.",),
            ("Diagnose user blockers in <2 minutes", "Track proficiency and adoption across roles"),
            ("No reproduction context when users report issues", "Repeatedly answering the same workflow questions"),
            ("Handling 5 escalated user tickets", "Updating role onboarding checklist"),
            ("Inspect redacted session/action trace for failing user", "Guide user through blocked workflow step", "Pin recurring failure pattern as a guardrail/FAQ", "Verify user successfully completed intent"),
            ("Redacted error trace", "Role adoption metrics"),
            ("Faster resolution", "Compounding reduction in repeat tickets"),
            {"tier": ("tier_1", "tier_2")},
        ),
    ),
    "healthcare_ehr": (
        _rt(
            "patient", 0.30, "Patient / Caregiver",
            ("Manages appointments, lab results, prescriptions, and portal messaging from mobile.",),
            ("Book visits and read lab results in plain language", "Protect PHI privacy and consent boundaries"),
            ("Medical jargon without plain-language explanations", "Missed follow-up instructions after discharge"),
            ("Awaiting lab result notification", "Requesting prescription refill"),
            ("Review visit summary and lab trends", "Request appointment or telehealth slot", "Submit prescription renewal with pharmacy check", "Manage HIPAA proxy/consent preferences"),
            ("Plain-language lab reference range", "Next appointment & prep checklist"),
            ("Timely care adherence", "Zero unauthorized PHI exposure"),
            {"visit_type": ("primary_care", "telehealth", "lab_only")},
        ),
        _rt(
            "clinician", 0.30, "Clinician / Nurse Practitioner",
            ("Reviews charts, orders diagnostics, and signs clinical notes between 15-minute encounters.",),
            ("Complete charting and e-prescribing in <3 minutes per patient", "Catch drug-allergy and critical-lab alerts immediately"),
            ("Alert fatigue from low-priority popups", "Disconnected prior-auth workflows"),
            ("Mid-clinic with 6 patients queued", "Reviewing 2 critical lab alerts"),
            ("Review patient problem list and allergies", "Place medication or diagnostic order with safety check", "Sign structured encounter note", "Route urgent abnormal result to care team"),
            ("Active allergies & interactions", "Pending critical results"),
            ("Zero missed critical alerts", "High clinical throughput"),
            {"specialty": ("family_medicine", "pediatrics", "behavioral_health")},
        ),
        _rt(
            "care_coordinator", 0.20, "Care Coordinator",
            ("Tracks referrals, social determinants, and high-risk post-discharge follow-ups.",),
            ("Close 100% of specialist referrals within 14 days", "Connect patients to transportation or food support"),
            ("Dropped faxed referrals with no status tracking", "Missing patient contact updates"),
            ("Triaging 9 overdue post-discharge follow-ups", "Coordinating behavioral health referral"),
            ("Track open referral status and SLA clock", "Log outreach attempt and barrier resolution", "Escalate overdue high-risk patient", "Coordinate crisis 988 or warm handoff"),
            ("Overdue referral queue", "Patient barrier & consent status"),
            ("Reduced readmissions", "Closed-loop referrals"),
            {"risk_tier": ("rising", "high", "complex")},
        ),
        _rt(
            "privacy_officer", 0.20, "HIPAA Privacy & Compliance Officer",
            ("Audits break-the-glass access, PHI exports, and BAA/retention compliance.",),
            ("Detect inappropriate chart snooping immediately", "Verify 100% redaction in non-clinical logs"),
            ("Unaudited bulk patient exports", "Missing break-the-glass justification"),
            ("Auditing 4 break-the-glass chart accesses", "Reviewing DSAR/patient record export"),
            ("Audit break-the-glass access justification", "Verify PHI canary/token redaction in logs", "Approve or revoke minimum-necessary data export", "Generate HIPAA compliance audit packet"),
            ("Access audit trail", "PHI redaction & canary report"),
            ("Zero HIPAA breach incidents"),
            {"audit_scope": ("break_glass", "export_redaction")},
        ),
    ),
    "fintech_banking": (
        _rt(
            "account_holder", 0.35, "Account Holder / SMB Treasurer",
            ("Sends ACH/wire transfers, monitors cash balances, and disputes unauthorized charges.",),
            ("Verify exact-cent balances and settlement ETAs", "Protect account with step-up MFA on high-value transfers"),
            ("Unclear pending vs settled balance", "Hidden wire cutoff times"),
            ("Initiating $18,500 vendor ACH batch", "Checking disputed card transaction"),
            ("Inspect settled vs pending ledger balance", "Initiate ACH/wire transfer with dual approval check", "Freeze compromised card and file dispute", "Download reconciled monthly statement"),
            ("Exact-cent available balance", "Cutoff & settlement window"),
            ("Zero unexpected overdrafts", "Fast dispute resolution"),
            {"account_tier": ("smb_checking", "treasury_plus")},
        ),
        _rt(
            "compliance_analyst", 0.25, "AML / KYC Compliance Analyst",
            ("Reviews KYC/KYB verification holds, sanctions hits, and SAR filing deadlines.",),
            ("Resolve false-positive KYC holds quickly", "Maintain immutable audit trail for every compliance decision"),
            ("Incomplete beneficial-owner documentation", "Alert queues flooded with stale duplicates"),
            ("Reviewing 14 KYC onboarding holds", "Investigating 2 velocity-threshold alerts"),
            ("Review KYC/KYB identity evidence packet", "Clear or escalate sanctions/PEP match with reason", "Place or release compliance hold with single-use signoff", "Export regulator-ready SAR/audit dossier"),
            ("Identity match confidence", "Transaction velocity history"),
            ("Compliant onboarding", "Zero missed statutory filings"),
            {"risk_score": ("low", "medium", "elevated")},
        ),
        _rt(
            "treasury_operator", 0.20, "Treasury & Settlement Operator",
            ("Reconciles payment rails, failed ACH returns, and double-entry ledger proofs.",),
            ("Achieve zero-cent ledger imbalance across all rails", "Replay or quarantine failed settlement batches cleanly"),
            ("Partial rail drops leaving orphaned pending entries", "Manual Nacha return-code lookups"),
            ("Reconciling end-of-day FedACH batch", "Triaging 3 R01 insufficient-funds returns"),
            ("Run double-entry ledger balance proof", "Quarantine and reconcile failed settlement item", "Process ACH return / reversal with audit hash", "Verify idempotency keys on retried payouts"),
            ("Rail settlement status", "Unreconciled variance queue"),
            ("Exact-cent ledger parity"),
            {"rail": ("ACH", "FedNow", "Wire")},
        ),
        _rt(
            "fraud_investigator", 0.20, "Fraud & Risk Investigator",
            ("Stops account takeover, credential stuffing, and anomalous payout velocity in real time.",),
            ("Block fraudulent outbound transfers before settlement", "Minimize false-positive friction on legitimate users"),
            ("Delayed device/IP signals", "No instant quarantine toggle for compromised tokens"),
            ("Triaging 5 high-risk device-change transfers", "Auditing API token anomaly"),
            ("Inspect anomalous session & device risk signals", "Trigger step-up MFA or temporary payout freeze", "Quarantine compromised API/session token", "Document investigation outcome & update rule"),
            ("Session risk telemetry", "Payout hold status"),
            ("Prevented fraud loss", "Low false-positive rate"),
            {"alert_type": ("ato", "velocity", "device_drift")},
        ),
    ),
    "ecommerce_retail": (
        _rt(
            "shopper", 0.35, "Online Shopper",
            ("Browses catalog, checks real-time inventory, applies promos, and tracks returns.",),
            ("See accurate stock & delivery dates before checkout", "Complete self-service return/exchange in <2 minutes"),
            ("Out-of-stock surprises at final payment step", "Confusing promo exclusions"),
            ("Checking out 3 items with promo code", "Initiating size exchange on recent order"),
            ("Search & filter products by live availability", "Apply promo & verify exact tax/shipping total", "Complete idempotent checkout", "Initiate self-service return label"),
            ("Live stock count", "Itemized tax/shipping breakdown"),
            ("High checkout conversion", "Hassle-free returns"),
            {"channel": ("mobile_web", "desktop")},
        ),
        _rt(
            "merchandising_mgr", 0.20, "Merchandising & Pricing Manager",
            ("Manages SKUs, bundles, promotional rules, and margin guardrails.",),
            ("Launch promos without accidental negative-margin stacking", "Keep catalog attributes clean across channels"),
            ("Discount codes stacking unexpectedly", "Stale SKU pricing cache"),
            ("Scheduling weekend flash sale", "Auditing 8 low-margin bundle SKUs"),
            ("Configure SKU pricing and margin floor guardrail", "Schedule time-bound promo rule with dry-run", "Publish catalog update with version rollback", "Audit promo redemption & margin impact"),
            ("Unit margin after promo", "Active promo conflict check"),
            ("Protected gross margin", "Error-free launches"),
            {"catalog_size": (250, 1500, 8000)},
        ),
        _rt(
            "warehouse_operator", 0.25, "Fulfillment & Warehouse Operator",
            ("Picks, packs, prints carrier labels, and reconciles inventory counts.",),
            ("Pick & ship same-day orders before carrier cutoff", "Keep bin inventory accurate in real time"),
            ("Ghost inventory causing pick exceptions", "Carrier label API timeouts"),
            ("Packing 45 priority orders before 4pm carrier pickup", "Resolving 2 bin count discrepancies"),
            ("Claim pick wave & scan bin locations", "Generate carrier label with fallback retry", "Flag inventory discrepancy & trigger cycle count", "Mark shipment manifested with tracking"),
            ("Pick wave priority", "Bin stock & carrier status"),
            ("On-time SLA fulfillment", "Accurate inventory"),
            {"warehouse": ("DC-EAST", "DC-WEST")},
        ),
        _rt(
            "support_specialist_ecom", 0.20, "Order Support Specialist",
            ("Handles lost packages, partial refunds, and carrier claims.",),
            ("Issue policy-compliant refunds/reships in one screen", "Prevent duplicate refund abuse"),
            ("Switching between carrier tracking and payment gateway", "No audit trail on goodwill credits"),
            ("Resolving 7 damaged-in-transit tickets", "Approving partial refund"),
            ("Inspect order timeline & carrier scan history", "Issue idempotent partial/full refund within limit", "Trigger replacement shipment", "Log carrier claim evidence"),
            ("Carrier tracking events", "Refund cap & history"),
            ("Fast CSAT recovery", "Zero duplicate refunds"),
            {"ticket_queue": ("priority", "standard")},
        ),
    ),
    "gov_civic": (
        _rt(
            "resident_applicant", 0.35, "Resident / Permit Applicant",
            ("Applies for business licenses, building permits, or public benefits online.",),
            ("Know exact required documents upfront", "Track application review stage without calling office"),
            ("Legalese forms and unclear rejection reasons", "Lost uploads requiring re-submission"),
            ("Submitting contractor permit renewal", "Responding to missing-document notice"),
            ("Complete guided eligibility & application form", "Upload required supporting document", "Track review stage & SLA countdown", "Respond to deficiency notice without restarting"),
            ("Plain-language checklist", "Current reviewer stage & ETA"),
            ("First-time-right submission", "Transparent civic service"),
            {"application_type": ("building_permit", "business_license", "assistance")},
        ),
        _rt(
            "caseworker", 0.30, "Agency Caseworker / Examiner",
            ("Reviews applications against statutory checklists, requests clarifications, and approves permits.",),
            ("Process queue within statutory SLA deadlines", "Apply consistent eligibility rules with audit trail"),
            ("Incomplete packets clogging review queue", "Manual cross-checks against zoning/tax status"),
            ("Reviewing 14 pending permit packets", "Flagging 2 incomplete applications"),
            ("Verify applicant checklist & statutory rule compliance", "Issue structured deficiency notice to applicant", "Approve or deny application with statutory citation", "Log determination in immutable public register"),
            ("Checklist completeness", "Statutory SLA clock"),
            ("Fair, timely determinations"),
            {"caseload": (35, 75, 120)},
        ),
        _rt(
            "public_records_officer", 0.20, "Public Records / FOIA Officer",
            ("Fulfills public-records requests while redacting exempt PII/SSN/juvenile fields.",),
            ("Meet statutory response deadlines with zero PII leaks", "Track redaction exemptions accurately"),
            ("Manual PDF redaction missing embedded text", "Unclear exemption code citations"),
            ("Fulfilling 6 FOIA/public-records requests", "Reviewing PII redaction pass"),
            ("Scope & gather responsive records", "Run automated PII/canary redaction & exemption tag", "Approve redacted release packet", "Log statutory fulfillment timestamp"),
            ("Exemption matrix", "Redaction verification report"),
            ("100% on-time FOIA compliance", "Zero PII leaks"),
            {"request_type": ("standard", "expedited")},
        ),
        _rt(
            "agency_director", 0.15, "Agency Operations Director",
            ("Monitors backlog SLA, equity/access metrics, and statutory compliance.",),
            ("Eliminate SLA bottlenecks across departments", "Publish transparent public performance metrics"),
            ("No real-time backlog visibility by stage", "Small-cell privacy risks in public dashboards"),
            ("Preparing monthly civic performance report", "Reallocating examiners to backlog"),
            ("Inspect backlog & SLA aging by application type", "Reassign caseloads to clear bottlenecks", "Verify k-anonymity on public equity dashboard", "Export signed oversight report"),
            ("Stage aging metrics", "Staffing capacity vs inflow"),
            ("Shorter resident wait times", "Public accountability"),
            {"division": ("permitting", "licensing", "benefits")},
        ),
    ),
}

_SPACE_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("workforce_scheduling", ("shift", "roster", "timeclock", "overtime", "callout", "swap", "scheduling", "hourly", "workforce", "clopening", "timecard")),
    ("higher_ed_sis", ("sis", "college", "university", "student", "fafsa", "r2t4", "ipeds", "ferpa", "enrollment", "registrar", "lms", "curriculum")),
    ("healthcare_ehr", ("patient", "clinic", "ehr", "hipaa", "phi", "clinician", "prescription", "referral", "telehealth", "triage", "medical")),
    ("fintech_banking", ("bank", "fintech", "ach", "wire", "treasury", "kyc", "aml", "fraud", "settlement", "ledger", "payout", "payment")),
    ("ecommerce_retail", ("ecommerce", "e-commerce", "shopper", "cart", "checkout", "sku", "warehouse", "fulfillment", "promo", "refund", "retail")),
    ("gov_civic", ("permit", "foia", "civic", "resident", "caseworker", "municipal", "agency", "public records", "license", "government")),
    ("enterprise_erp", ("erp", "procurement", "general ledger", "payroll", "hris", "sox", "accounts payable", "inventory", "enterprise")),
    ("b2b_saas", ("saas", "multi-tenant", "workspace", "subscription", "metered", "webhook", "b2b", "onboarding", "crm", "platform")),
)

TWIN_FAULT_PROFILES: dict[str, dict[str, Any]] = {
    "workforce_scheduling": {
        "twin_target": "payroll_and_timeclock_api",
        "fault_modes": ["throttle", "drop_mid_write", "garbled", "schema_drift", "expired_auth"],
        "critical_probe": "Verify timeclock punch drop_mid_write reconciles without duplicate overtime payouts.",
    },
    "higher_ed_sis": {
        "twin_target": "fafsa_isir_and_lms_rosters",
        "fault_modes": ["throttle", "drop_mid_write", "garbled", "schema_drift", "expired_auth"],
        "critical_probe": "Verify ISIR schema_drift and LMS gradebook sync failures quarantine safely without dropping aid holds.",
    },
    "healthcare_ehr": {
        "twin_target": "hl7_fhir_lab_and_eprescribe",
        "fault_modes": ["throttle", "drop_mid_write", "garbled", "schema_drift", "expired_auth"],
        "critical_probe": "Verify critical lab alert delivery retries idempotently on 503 throttle without PHI leakage.",
    },
    "fintech_banking": {
        "twin_target": "fedach_and_kyc_provider",
        "fault_modes": ["throttle", "drop_mid_write", "garbled", "schema_drift", "expired_auth"],
        "critical_probe": "Verify drop_mid_write during ACH payout preserves double-entry cent parity via idempotency key.",
    },
    "ecommerce_retail": {
        "twin_target": "payment_gateway_and_carrier_labels",
        "fault_modes": ["throttle", "drop_mid_write", "garbled", "schema_drift", "expired_auth"],
        "critical_probe": "Verify carrier label throttle falls back cleanly without double-charging shopper card.",
    },
    "gov_civic": {
        "twin_target": "document_ocr_and_zoning_registry",
        "fault_modes": ["throttle", "drop_mid_write", "garbled", "schema_drift", "expired_auth"],
        "critical_probe": "Verify resident upload drop_mid_write preserves draft form state and never loses attachments.",
    },
    "enterprise_erp": {
        "twin_target": "bank_feed_and_tax_engine",
        "fault_modes": ["throttle", "drop_mid_write", "garbled", "schema_drift", "expired_auth"],
        "critical_probe": "Verify tax-engine schema_drift blocks unverified GL posting and routes to operator quarantine.",
    },
    "b2b_saas": {
        "twin_target": "stripe_billing_and_oidc_idp",
        "fault_modes": ["throttle", "drop_mid_write", "garbled", "schema_drift", "expired_auth"],
        "critical_probe": "Verify metered webhook drop_mid_write replays idempotently without double-billing tenant.",
    },
    "generic_default": {
        "twin_target": "primary_external_api",
        "fault_modes": ["throttle", "drop_mid_write", "garbled", "schema_drift", "expired_auth"],
        "critical_probe": "Verify all 5 calibrated twin fault modes recover cleanly without silent state corruption.",
    },
}


class PersonaIntentSynthesizer:
    """
    ZTHR Governed Block (Pattern 34): Persona-Driven Intent & Synthetic Data Synthesizer.

    Deterministically generates realistic, role-authentic user personas (with goals,
    barriers, active states, >=3 concrete actions, information needs, and synthetic
    seed data) for known app spaces (Enterprise ERP, B2B SaaS, Higher Ed SIS) or any
    unknown/custom app space via `generic_default` + optional `custom_roles`.
    """

    def __init__(self) -> None:
        self._spaces: dict[str, tuple[RoleTemplate, ...]] = dict(DEFAULT_APP_SPACES)

    def list_app_spaces(self) -> list[str]:
        return sorted(self._spaces.keys())

    def define_app_space(self, space_id: str, templates: list[RoleTemplate] | tuple[RoleTemplate, ...]) -> None:
        if not space_id or not templates:
            raise ValueError("space_id and non-empty templates are required")
        self._spaces[space_id] = tuple(templates)

    def detect_app_space(self, app_name: str, description: str = "") -> str:
        haystack = f"{app_name} {description}".lower()
        best_space = "generic_default"
        best_hits = 0
        for space_id, keywords in _SPACE_KEYWORDS:
            hits = sum(1 for kw in keywords if kw in haystack)
            if hits > best_hits:
                best_hits = hits
                best_space = space_id
        return best_space

    def generate_personas(
        self,
        app_name: str,
        description: str = "",
        *,
        app_space: str | None = None,
        count: int = 12,
        custom_roles: list[str] | None = None,
        idle_ratio: float = 0.15,
        seed: int = 42,
    ) -> SyntheticIntentPackage:
        if count < 1:
            raise ValueError("count must be >= 1")
        clamped_idle = max(0.0, min(0.5, float(idle_ratio)))

        resolved_space = app_space if (app_space and app_space in self._spaces) else self.detect_app_space(app_name, description)
        templates = list(self._spaces.get(resolved_space, self._spaces["generic_default"]))

        # If caller provides custom_roles for an unknown/custom app, adapt generic templates to those roles
        if custom_roles:
            base_generic = self._spaces["generic_default"]
            adapted: list[RoleTemplate] = []
            w = round(1.0 / len(custom_roles), 4)
            for idx, raw_role in enumerate(custom_roles):
                base = base_generic[idx % len(base_generic)]
                clean_role = raw_role.strip().lower().replace(" ", "_")
                title = raw_role.strip().title()
                adapted.append(
                    RoleTemplate(
                        role=clean_role,
                        weight=w,
                        title=title,
                        backstory_templates=(f"Serves as {title} in {app_name}, responsible for reliable daily execution and outcomes.",),
                        goals_pool=tuple(f"[{title}] {g}" for g in base.goals_pool),
                        barriers_pool=base.barriers_pool,
                        active_states_pool=base.active_states_pool,
                        actions_pool=base.actions_pool,
                        info_needs_pool=base.info_needs_pool,
                        expected_outcomes_pool=base.expected_outcomes_pool,
                        synthetic_attributes={"custom_role": (clean_role,)},
                    )
                )
            templates = adapted

        rng = random.Random(seed)
        role_counts = self._allocate_counts(templates, count)

        personas: list[UserPersona] = []
        intents: list[dict[str, Any]] = []
        dataset: list[dict[str, Any]] = []
        seen_names: set[str] = set()
        seq = 0

        for tmpl in templates:
            n_for_role = role_counts.get(tmpl.role, 0)
            for _ in range(n_for_role):
                seq += 1
                name = self._unique_name(rng, seen_names, seq)
                pid = f"persona:{resolved_space}:{tmpl.role}:{seq:03d}"
                actions = tuple(list(tmpl.actions_pool)[: max(3, min(4, len(tmpl.actions_pool)))])
                goals = tuple(tmpl.goals_pool[:2])
                barriers = tuple(tmpl.barriers_pool[:2])
                active_state = rng.choice(tmpl.active_states_pool)
                backstory = rng.choice(tmpl.backstory_templates)
                info_needs = tuple(tmpl.info_needs_pool[:3])
                outcomes = tuple(tmpl.expected_outcomes_pool[:2])

                synth_attrs: dict[str, Any] = {
                    "synthetic_id": f"SYN-{seq:04d}",
                    "synthetic_email": f"{name.lower().replace(' ', '.').replace(chr(39), '')}.{seq}@synthetic.example.invalid",
                    "app_name": app_name,
                    "role": tmpl.role,
                    "is_synthetic": True,
                }
                for k, choices in tmpl.synthetic_attributes.items():
                    synth_attrs[k] = rng.choice(choices)

                # Explicit intent posture so measurement has teeth:
                # "active_intent" | "goal_seeking" | "idle"
                roll = rng.random()
                if count >= 4 and roll < clamped_idle:
                    posture = "idle"
                    primary_intent = "NONE (explicitly idle — excluded from active-intent denominator)"
                    acceptance_criterion = "No unrequested mutations, alerts, or false-positive triggers on idle account"
                    active_state = f"Idle observer ({tmpl.role}); no active workflow this cycle"
                elif roll < clamped_idle + 0.55:
                    posture = "active_intent"
                    primary_intent = f"Complete '{actions[0]}' and resolve '{barriers[0]}'"
                    acceptance_criterion = f"{outcomes[0]} verified with {info_needs[0]}"
                else:
                    posture = "goal_seeking"
                    primary_intent = f"Advance ongoing goal: {goals[0]}"
                    acceptance_criterion = f"Measurable progress toward '{goals[0]}' with {outcomes[0]}"

                synth_attrs["intent_posture"] = posture

                # Depth exceeding the underlying data schema: situational, accessibility, pressure & latent probes
                rich_ctx = {dim: rng.choice(vals) for dim, vals in _RICH_CONTEXT_DIMENSIONS.items()}
                rich_ctx["schema_depth_ratio"] = round(len(rich_ctx) / max(1, len(synth_attrs)), 2)
                probes = (
                    f"What happens when {tmpl.title} attempts '{actions[0]}' under {rich_ctx['time_pressure']} on {rich_ctx['device_context']}?",
                    f"Does the workflow recover cleanly under {rich_ctx['connectivity_posture']} without losing state ({rich_ctx['error_recovery_expectation']})?",
                    f"Is '{barriers[0]}' understandable for {rich_ctx['language_register']} with {rich_ctx['accessibility_needs']}?",
                )

                persona = UserPersona(
                    persona_id=pid,
                    name=name,
                    role=tmpl.role,
                    title=tmpl.title,
                    app_space=resolved_space,
                    backstory=backstory,
                    intent_posture=posture,
                    primary_intent=primary_intent,
                    acceptance_criterion=acceptance_criterion,
                    goals=goals,
                    barriers=barriers,
                    active_state=active_state,
                    actions=actions,
                    information_needs=info_needs,
                    expected_outcomes=outcomes,
                    synthetic_profile=synth_attrs,
                    rich_context=rich_ctx,
                    latent_hypothesis_probes=probes,
                )
                personas.append(persona)
                dataset.append(synth_attrs)

                if posture != "idle":
                    intents.append(
                        {
                            "intent_id": f"intent:{tmpl.role}:{seq:03d}",
                            "persona_id": pid,
                            "role": tmpl.role,
                            "intent_posture": posture,
                            "title": f"{tmpl.title}: {actions[0]}",
                            "primary_intent": primary_intent,
                            "objective": goals[0],
                            "barrier_addressed": barriers[0],
                            "required_actions": list(actions),
                            "acceptance_criterion": acceptance_criterion,
                            "synthetic_record_id": synth_attrs["synthetic_id"],
                        }
                    )

        digest_payload = json.dumps(
            {
                "app_name": app_name,
                "app_space": resolved_space,
                "seed": seed,
                "persona_ids": [p.persona_id for p in personas],
            },
            sort_keys=True,
        )
        datum_hash = hashlib.sha256(digest_payload.encode("utf-8")).hexdigest()
        pkg_id = f"pkg:{resolved_space}:{datum_hash[:12]}"

        twin_profile = dict(TWIN_FAULT_PROFILES.get(resolved_space, TWIN_FAULT_PROFILES["generic_default"]))
        return SyntheticIntentPackage(
            package_id=pkg_id,
            app_name=app_name,
            app_space=resolved_space,
            seed=seed,
            role_distribution=role_counts,
            personas=tuple(personas),
            intent_statements=tuple(intents),
            synthetic_dataset=tuple(dataset),
            datum_hash=datum_hash,
            twin_fault_profile=twin_profile,
        )

    @staticmethod
    def _allocate_counts(templates: list[RoleTemplate], total: int) -> dict[str, int]:
        total_w = sum(max(0.01, t.weight) for t in templates)
        raw = [(t.role, (max(0.01, t.weight) / total_w) * total) for t in templates]
        counts = {r: int(val) for r, val in raw}
        # Ensure at least 1 per role when total >= len(templates)
        if total >= len(templates):
            for r in counts:
                if counts[r] == 0:
                    counts[r] = 1
        diff = total - sum(counts.values())
        idx = 0
        roles_sorted = [r for r, _ in sorted(raw, key=lambda x: x[1] - int(x[1]), reverse=True)]
        while diff != 0 and roles_sorted:
            r = roles_sorted[idx % len(roles_sorted)]
            if diff > 0:
                counts[r] += 1
                diff -= 1
            elif counts[r] > 1 or (total < len(templates) and counts[r] > 0):
                counts[r] -= 1
                diff += 1
            idx += 1
        return counts

    @staticmethod
    def _unique_name(rng: random.Random, seen: set[str], seq: int) -> str:
        for _ in range(25):
            candidate = f"{rng.choice(_FIRST_NAMES)} {rng.choice(_LAST_NAMES).capitalize()}"
            if candidate not in seen:
                seen.add(candidate)
                return candidate
        fallback = f"{_FIRST_NAMES[seq % len(_FIRST_NAMES)]} User{seq}"
        seen.add(fallback)
        return fallback


@dataclass(frozen=True)
class PersonaRating:
    """Single persona's evaluation of an intent specification for clarity & need coverage."""

    persona_id: str
    role: str
    intent_posture: str
    clarity_score: float
    need_coverage_score: float
    verdict: str  # "pass" | "partial" | "fail" | "idle_excluded"
    unmet_needs: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "persona_id": self.persona_id,
            "role": self.role,
            "intent_posture": self.intent_posture,
            "clarity_score": self.clarity_score,
            "need_coverage_score": self.need_coverage_score,
            "verdict": self.verdict,
            "unmet_needs": list(self.unmet_needs),
        }


@dataclass(frozen=True)
class CohortRatingReport:
    """Aggregated Persona-as-Rater evaluation strictly over non-idle personas (measurement with teeth)."""

    package_id: str
    app_space: str
    rater_count: int
    active_rater_count: int
    idle_count: int
    overall_clarity: float
    overall_coverage: float
    pass_rate: float
    role_scores: dict[str, dict[str, Any]]
    top_blind_spots: tuple[dict[str, Any], ...]
    ratings: tuple[PersonaRating, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "package_id": self.package_id,
            "app_space": self.app_space,
            "rater_count": self.rater_count,
            "active_rater_count": self.active_rater_count,
            "idle_count": self.idle_count,
            "overall_clarity": self.overall_clarity,
            "overall_coverage": self.overall_coverage,
            "pass_rate": self.pass_rate,
            "role_scores": self.role_scores,
            "top_blind_spots": list(self.top_blind_spots),
            "ratings": [r.to_dict() for r in self.ratings],
        }


_STOP_WORDS: frozenset[str] = frozenset(
    {
        "the", "and", "for", "with", "that", "this", "from", "into", "over", "under",
        "must", "will", "should", "when", "then", "than", "also", "all", "any", "per",
        "are", "was", "were", "have", "has", "had", "not", "but", "can", "may", "your",
        "their", "they", "them", "what", "how", "who", "each", "only", "make", "need",
    }
)


def _significant_tokens(text: str) -> set[str]:
    import re as _re

    tokens = _re.findall(r"[a-z0-9]{3,}", (text or "").lower())
    return {t for t in tokens if t not in _STOP_WORDS}


def evaluate_intent_with_personas(intent_text: str, package: SyntheticIntentPackage) -> CohortRatingReport:
    """
    Pattern 36: Persona-as-Rater Intent Coverage & Blind-Spot Discovery.

    Scores an intent specification against every persona in `package` for:
      1. Intent Clarity (concrete actors, actions, states, measurable bounds vs vague prose)
      2. Need & Barrier Coverage (how well the spec addresses that persona's goals, barriers,
         concrete actions, and information needs)
      3. Blind-Spot Aggregation (ranks unmet needs across the full cohort so open-source
         teams catch domain edge cases before building).
    """
    spec_tokens = _significant_tokens(intent_text)
    spec_lower = (intent_text or "").lower()

    # Clarity heuristics: concrete verbs, role mentions, measurable constraints/numbers
    clarity_signals = 0
    if len(spec_tokens) >= 12:
        clarity_signals += 1
    if any(ch.isdigit() for ch in spec_lower):
        clarity_signals += 1
    if any(w in spec_lower for w in ("approve", "block", "audit", "verify", "notify", "export", "schedule", "swap", "publish", "calculate")):
        clarity_signals += 1
    if any(w in spec_lower for w in ("error", "conflict", "exception", "timeout", "compliance", "permission", "hold", "limit")):
        clarity_signals += 1
    base_clarity = round(min(1.0, 0.25 * clarity_signals), 3)

    ratings: list[PersonaRating] = []
    blind_spot_counts: dict[str, dict[str, Any]] = {}
    role_accum: dict[str, list[PersonaRating]] = {}

    for p in package.personas:
        if p.intent_posture == "idle":
            ratings.append(
                PersonaRating(
                    persona_id=p.persona_id,
                    role=p.role,
                    intent_posture="idle",
                    clarity_score=1.0,
                    need_coverage_score=1.0,
                    verdict="idle_excluded",
                    unmet_needs=(),
                )
            )
            continue

        checks = list(p.actions) + list(p.barriers) + list(p.information_needs)
        matched = 0
        unmet: list[str] = []
        for item in checks:
            item_toks = _significant_tokens(item)
            overlap = len(item_toks & spec_tokens)
            # An item is considered addressed if >=2 significant domain tokens (or >=40%) match
            threshold = 1 if len(item_toks) <= 2 else 2
            if overlap >= threshold:
                matched += 1
            else:
                unmet.append(item)
                key = f"{p.role}::{item}"
                if key not in blind_spot_counts:
                    blind_spot_counts[key] = {"role": p.role, "title": p.title, "unmet_need": item, "affected_personas": 0}
                blind_spot_counts[key]["affected_personas"] += 1

        coverage = round(matched / max(1, len(checks)), 3)
        role_mentioned = 1.0 if (p.role.replace("_", " ") in spec_lower or any(t in spec_tokens for t in _significant_tokens(p.title))) else 0.0
        clarity = round(min(1.0, 0.75 * base_clarity + 0.25 * role_mentioned), 3)

        if coverage >= 0.65 and clarity >= 0.6:
            verdict = "pass"
        elif coverage >= 0.35:
            verdict = "partial"
        else:
            verdict = "fail"

        rating = PersonaRating(
            persona_id=p.persona_id,
            role=p.role,
            intent_posture=p.intent_posture,
            clarity_score=clarity,
            need_coverage_score=coverage,
            verdict=verdict,
            unmet_needs=tuple(unmet[:5]),
        )
        ratings.append(rating)
        role_accum.setdefault(p.role, []).append(rating)

    active_ratings = [r for r in ratings if r.verdict != "idle_excluded"]
    idle_count = len(ratings) - len(active_ratings)
    n_active = max(1, len(active_ratings))
    overall_clarity = round(sum(r.clarity_score for r in active_ratings) / n_active, 3) if active_ratings else 0.0
    overall_coverage = round(sum(r.need_coverage_score for r in active_ratings) / n_active, 3) if active_ratings else 0.0
    pass_rate = round(sum(1 for r in active_ratings if r.verdict == "pass") / n_active, 3) if active_ratings else 0.0

    role_scores: dict[str, dict[str, Any]] = {}
    for role, rlist in role_accum.items():
        rn = len(rlist)
        role_scores[role] = {
            "count": rn,
            "avg_clarity": round(sum(r.clarity_score for r in rlist) / rn, 3),
            "avg_coverage": round(sum(r.need_coverage_score for r in rlist) / rn, 3),
            "pass_rate": round(sum(1 for r in rlist if r.verdict == "pass") / rn, 3),
        }

    top_blind_spots = tuple(
        sorted(blind_spot_counts.values(), key=lambda x: (-x["affected_personas"], x["role"], x["unmet_need"]))[:10]
    )

    return CohortRatingReport(
        package_id=package.package_id,
        app_space=package.app_space,
        rater_count=len(ratings),
        active_rater_count=len(active_ratings),
        idle_count=idle_count,
        overall_clarity=overall_clarity,
        overall_coverage=overall_coverage,
        pass_rate=pass_rate,
        role_scores=role_scores,
        top_blind_spots=top_blind_spots,
        ratings=tuple(ratings),
    )


@dataclass(frozen=True)
class UserJourney:
    """Executable walk journey derived from a persona's active state, rich context, and actions."""

    journey_id: str
    persona_id: str
    role: str
    title: str
    precondition_state: str
    steps: tuple[dict[str, Any], ...]
    expected_outcomes: tuple[str, ...]
    synthetic_record_id: str
    context_envelope: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "journey_id": self.journey_id,
            "persona_id": self.persona_id,
            "role": self.role,
            "title": self.title,
            "precondition_state": self.precondition_state,
            "steps": list(self.steps),
            "expected_outcomes": list(self.expected_outcomes),
            "synthetic_record_id": self.synthetic_record_id,
            "context_envelope": self.context_envelope,
        }


@dataclass(frozen=True)
class TestPlatformCase:
    """Executable acceptance/regression test case generated from a persona's walk journey & rich context."""

    test_id: str
    journey_id: str
    persona_id: str
    role: str
    synthetic_seed: dict[str, Any]
    walk_transitions: tuple[str, ...]
    assertions: tuple[str, ...]
    context_envelope: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "test_id": self.test_id,
            "journey_id": self.journey_id,
            "persona_id": self.persona_id,
            "role": self.role,
            "synthetic_seed": self.synthetic_seed,
            "walk_transitions": list(self.walk_transitions),
            "assertions": list(self.assertions),
            "context_envelope": self.context_envelope,
        }


@dataclass(frozen=True)
class PersonaPlatformPipelineResult:
    """
    End-to-end closed-loop artifact:
      Raw Intent -> N Personas (dozens/hundreds) -> User Intents & Walk Journeys
      -> Persona-as-Rater Coverage Report -> Executable Test Platform
    """

    raw_intent: str
    package: SyntheticIntentPackage
    synthesized_spec_text: str
    rater_report: CohortRatingReport
    journeys: tuple[UserJourney, ...]
    test_platform_cases: tuple[TestPlatformCase, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "raw_intent": self.raw_intent,
            "package": self.package.to_dict(),
            "synthesized_spec_text": self.synthesized_spec_text,
            "rater_report": self.rater_report.to_dict(),
            "journeys": [j.to_dict() for j in self.journeys],
            "test_platform_cases": [t.to_dict() for t in self.test_platform_cases],
        }


def build_intent_to_test_pipeline(
    raw_intent: str,
    app_name: str,
    *,
    app_space: str | None = None,
    count: int = 50,
    custom_roles: list[str] | None = None,
    idle_ratio: float = 0.15,
    seed: int = 42,
) -> PersonaPlatformPipelineResult:
    """
    Execute the complete 4-stage Persona-Driven Factory Pipeline:
      1. Take `raw_intent` and detect/select the target app space.
      2. Generate `count` (dozens or hundreds) role-weighted personas + synthetic data.
      3. Have those personas author concrete User Intents + executable Walk Journeys,
         and rate the resulting spec for clarity & blind-spot coverage.
      4. Emit the Executable Test Platform (`test_platform_cases`) so those same
         personas and synthetic records drive FAT/SAT & regression walks.
    """
    synth = PersonaIntentSynthesizer()
    package = synth.generate_personas(
        app_name=app_name,
        description=raw_intent,
        app_space=app_space,
        count=count,
        custom_roles=custom_roles,
        idle_ratio=idle_ratio,
        seed=seed,
    )

    journeys: list[UserJourney] = []
    test_cases: list[TestPlatformCase] = []
    spec_clauses: list[str] = [f"Application: {app_name} ({package.app_space}). Raw Intent: {raw_intent}."]

    # Build a rich, persona-grounded spec & walk journey + test case for every persona
    seen_role_clauses: set[str] = set()
    for idx, p in enumerate(package.personas, start=1):
        if p.intent_posture == "idle":
            transitions = (f"{p.role}:verify_idle_no_spurious_notifications",)
            assertions = ("assert:idle_persona_remains_untriggered", f"criterion:{p.acceptance_criterion}")
            test_cases.append(
                TestPlatformCase(
                    test_id=f"test:{p.role}:{idx:03d}:idle",
                    journey_id=f"idle:{p.role}:{idx:03d}",
                    persona_id=p.persona_id,
                    role=p.role,
                    synthetic_seed=dict(p.synthetic_profile),
                    walk_transitions=transitions,
                    assertions=assertions,
                    context_envelope=dict(p.rich_context),
                )
            )
            continue

        jid = f"journey:{p.role}:{idx:03d}"
        rc = p.rich_context
        action_steps = [
            {
                "step": s_idx,
                "actor": p.role,
                "action": action,
                "device": rc.get("device_context", "desktop_1440px"),
                "connectivity": rc.get("connectivity_posture", "reliable_broadband"),
                "verify_info_visible": p.information_needs[min(s_idx - 1, len(p.information_needs) - 1)],
            }
            for s_idx, action in enumerate(p.actions, start=1)
        ]
        if rc or p.latent_hypothesis_probes:
            action_steps.append(
                {
                    "step": len(action_steps) + 1,
                    "actor": p.role,
                    "action": f"Stress & recovery check ({rc.get('connectivity_posture', 'normal')} / {rc.get('time_pressure', 'routine')})",
                    "error_recovery_expected": rc.get("error_recovery_expectation", "idempotent_retry"),
                    "accessibility_mode": rc.get("accessibility_needs", "none"),
                    "hypothesis_probe": p.latent_hypothesis_probes[0] if p.latent_hypothesis_probes else "",
                }
            )
        steps = tuple(action_steps)
        journey = UserJourney(
            journey_id=jid,
            persona_id=p.persona_id,
            role=p.role,
            title=f"{p.title} ({p.name}): {p.actions[0]}",
            precondition_state=p.active_state,
            steps=steps,
            expected_outcomes=p.expected_outcomes,
            synthetic_record_id=str(p.synthetic_profile["synthetic_id"]),
            context_envelope=dict(rc),
        )
        journeys.append(journey)

        transitions = tuple(
            [f"{p.role}:step_{s['step']}:{s['action']}" for s in steps]
            + (
                [
                    f"{p.role}:context_envelope:{rc.get('device_context', 'default')}+{rc.get('connectivity_posture', 'default')}+{rc.get('accessibility_needs', 'none')}",
                    f"{p.role}:recovery_expectation:{rc.get('error_recovery_expectation', 'none')}",
                ]
                if rc
                else []
            )
        )
        assertions = tuple(
            [f"outcome:{o}" for o in p.expected_outcomes]
            + [f"barrier_resolved:{b}" for b in p.barriers]
            + [f"info_present:{i}" for i in p.information_needs]
            + ([f"accessibility:{rc['accessibility_needs']}"] if rc.get("accessibility_needs") else [])
            + ([f"language_register:{rc['language_register']}"] if rc.get("language_register") else [])
            + ([f"recovery:{rc['error_recovery_expectation']}"] if rc.get("error_recovery_expectation") else [])
            + [f"probe:{pr}" for pr in p.latent_hypothesis_probes]
        )
        test_cases.append(
            TestPlatformCase(
                test_id=f"test:{p.role}:{idx:03d}",
                journey_id=jid,
                persona_id=p.persona_id,
                role=p.role,
                synthetic_seed=dict(p.synthetic_profile),
                walk_transitions=transitions,
                assertions=assertions,
                context_envelope=dict(rc),
            )
        )

        if p.role not in seen_role_clauses:
            seen_role_clauses.add(p.role)
            spec_clauses.append(
                f"{p.title} ({p.role}) must: {'; '.join(p.actions)}. "
                f"Must resolve barriers: {'; '.join(p.barriers)}. "
                f"Must surface: {'; '.join(p.information_needs)}."
            )

    synthesized_spec_text = " ".join(spec_clauses)
    rater_report = evaluate_intent_with_personas(synthesized_spec_text, package)

    return PersonaPlatformPipelineResult(
        raw_intent=raw_intent,
        package=package,
        synthesized_spec_text=synthesized_spec_text,
        rater_report=rater_report,
        journeys=tuple(journeys),
        test_platform_cases=tuple(test_cases),
    )


def propose_rules_from_blind_spots(
    report: CohortRatingReport,
    min_affected: int = 2,
) -> list[dict[str, Any]]:
    """
    Improvement #4: Convert recurring Persona-as-Rater blind spots into draft
    UnforgettableMemoryRule candidates ready for Foreman approval/pinning.
    """
    proposals: list[dict[str, Any]] = []
    for bs in report.top_blind_spots:
        affected = int(bs.get("affected_personas", 0))
        if affected < min_affected:
            continue
        role = str(bs.get("role", "all_agents"))
        need = str(bs.get("unmet_need", "")).strip()
        slug = hashlib.sha256(f"{role}:{need}".encode("utf-8")).hexdigest()[:10]
        proposals.append(
            {
                "memory_id": f"mem:proposed:{role}:{slug}",
                "scope": role,
                "kind": "domain_rule",
                "title": f"{bs.get('title', role)} Blind-Spot Guard",
                "rule_logic": f"Always address '{need}' for {role} workflows (flagged by {affected} persona raters).",
                "enforcement_mode": "auto_inject",
                "affected_personas": affected,
                "status": "proposed_for_foreman_approval",
            }
        )
    return proposals


def evaluate_intent_hybrid(
    intent_text: str,
    package: SyntheticIntentPackage,
    semantic_challenger_fn: Any = None,
) -> dict[str, Any]:
    """
    Improvement #2: Hybrid Deterministic + Semantic Persona-as-Rater Evaluation.
    Runs the 0ms deterministic CohortRatingReport floor, then samples 1 representative
    non-idle persona per role and challenges the spec against their latent_hypothesis_probes
    using `semantic_challenger_fn(persona, intent_text)` (or built-in probe check).
    """
    base_report = evaluate_intent_with_personas(intent_text, package)
    spec_tokens = _significant_tokens(intent_text)

    sampled_by_role: dict[str, UserPersona] = {}
    for p in package.personas:
        if p.intent_posture != "idle" and p.role not in sampled_by_role:
            sampled_by_role[p.role] = p

    semantic_challenges: list[dict[str, Any]] = []
    for role, persona in sampled_by_role.items():
        if callable(semantic_challenger_fn):
            challenge_res = semantic_challenger_fn(persona, intent_text)
            semantic_challenges.append({"role": role, "persona_id": persona.persona_id, "result": challenge_res})
        else:
            # Built-in structural probe check: does the spec mention recovery/offline/accessibility/cutoff?
            probe_hits = 0
            for probe in persona.latent_hypothesis_probes:
                if len(_significant_tokens(probe) & spec_tokens) >= 2:
                    probe_hits += 1
            semantic_challenges.append(
                {
                    "role": role,
                    "persona_id": persona.persona_id,
                    "probes_checked": len(persona.latent_hypothesis_probes),
                    "probes_addressed": probe_hits,
                    "status": "pass" if probe_hits >= 1 else "needs_edge_case_detail",
                    "sample_probe": persona.latent_hypothesis_probes[0] if persona.latent_hypothesis_probes else "",
                }
            )

    return {
        "deterministic_report": base_report.to_dict(),
        "semantic_challenges": semantic_challenges,
        "proposed_memory_rules": propose_rules_from_blind_spots(base_report),
    }


def emit_persona_artifacts_to_workspace(
    pipeline_result: PersonaPlatformPipelineResult,
    workspace_dir: str | Any,
    *,
    write_journeys: bool = False,
) -> dict[str, str]:
    """
    Improvement #1: Materialize persona synthetic data, walk journeys, and executable
    pytest walk tests directly into a target workspace.
    - Always safe to write `tests/test_persona_walks.py` and `docs/personas_intent_report.json`.
    - Writes `control/journeys/persona_journeys.json` only when `write_journeys=True`
      (so locked control-plane tiers are respected unless explicitly authorized).
    """
    from pathlib import Path

    ws = Path(workspace_dir).resolve()
    tests_dir = ws / "tests"
    docs_dir = ws / "docs"
    tests_dir.mkdir(parents=True, exist_ok=True)
    docs_dir.mkdir(parents=True, exist_ok=True)

    report_path = docs_dir / "personas_intent_report.json"
    report_path.write_text(json.dumps(pipeline_result.to_dict(), indent=2), encoding="utf-8")

    test_path = tests_dir / "test_persona_walks.py"
    test_code = (
        '"""Auto-generated Persona-Driven Walk Tests (Pattern 34 & Pattern 36)."""\n'
        "import json\n"
        "from pathlib import Path\n\n\n"
        "def test_persona_walk_cases_and_synthetic_seeds():\n"
        "    report_file = Path(__file__).resolve().parent.parent / 'docs' / 'personas_intent_report.json'\n"
        "    data = json.loads(report_file.read_text(encoding='utf-8'))\n"
        "    cases = data['test_platform_cases']\n"
        "    assert len(cases) > 0\n"
        "    for tc in cases:\n"
        "        assert tc['synthetic_seed']['is_synthetic'] is True\n"
        "        assert len(tc['walk_transitions']) >= 1\n"
        "        assert len(tc['assertions']) >= 1\n"
        "    assert data['rater_report']['pass_rate'] >= 0.8\n"
    )
    test_path.write_text(test_code, encoding="utf-8")

    written = {
        "report_json": str(report_path),
        "test_file": str(test_path),
    }

    if write_journeys:
        j_dir = ws / "control" / "journeys"
        j_dir.mkdir(parents=True, exist_ok=True)
        j_path = j_dir / "persona_journeys.json"
        j_path.write_text(
            json.dumps([j.to_dict() for j in pipeline_result.journeys], indent=2),
            encoding="utf-8",
        )
        written["journeys_file"] = str(j_path)

    return written
