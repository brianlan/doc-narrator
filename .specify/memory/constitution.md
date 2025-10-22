<!--
Sync Impact Report:
- Version change: 0.0.0 → 1.0.0
- Modified principles: N/A (initial adoption)
- Added sections: Core Principles; Development Workflow Standards; Quality Assurance Workflow; Governance
- Removed sections: None
- Templates requiring updates:
  - ✅ .specify/templates/plan-template.md (Updated Constitution Check gates for TDD, automation, UX, performance)
  - ✅ .specify/templates/spec-template.md (Added alignment checklist plus performance and automation guardrails)
  - ✅ .specify/templates/tasks-template.md (Made automated tests mandatory to reinforce TDD-first delivery)
- Follow-up TODOs: None
-->

# Doc Narrator Constitution

## Core Principles

### I. Code Quality by Intent
- MUST design every solution following KISS, DRY, SOLID, and YAGNI; deviations require an explicit, documented waiver in the relevant spec or plan.
- MUST add code comments only to capture design rationale, trade-offs, or constraints that are not self-evident from the code; never restate implementation details.
- SHOULD prefer small, composable modules whose names express responsibility and side effects, enabling fast comprehension and modification.

**Rationale**: Lean, intention-revealing code keeps the narration pipeline adaptable while preventing entropy.

### II. TDD-First Implementation
- MUST write failing automated tests before implementing any new capability or regression fix, covering both happy paths and edge cases.
- MUST follow the Red-Green-Refactor cycle with commits that document each turn; commits without a preceding failing test are non-compliant.
- SHOULD codify discovery tests during design reviews so executable specifications stay in sync with user expectations.

**Rationale**: Test-first execution hardens requirements into code, ensuring audio outputs remain trustworthy.

### III. Continuous Quality Automation
- MUST run the full automated test suite (unit, integration, regression, and static checks) on every local commit before pushing.
- MUST enforce identical suites in CI for every pull request; merges are blocked until all checks pass.
- SHOULD keep pipelines fast and deterministic; performance degradations in CI receive the same priority as failing tests.

**Rationale**: Consistent automation eliminates drift between local changes and production reality.

### IV. Consistent User Experience
- MUST ensure every user-facing flow—including CLI interactions, prompts, error messaging, and generated audio metadata—matches the documented Doc Narrator conventions.
- MUST update user guides, quickstarts, and in-tool help whenever user experience changes to preserve guidance parity.
- SHOULD validate UX changes through scripted acceptance tests or demos that replicate primary user journeys.

**Rationale**: Consistency sustains user trust and lowers the cognitive load for repeat narrations.

### V. Performance Guardrails
- MUST define measurable performance budgets (throughput, latency, memory) for each feature during specification and encode them into automated checks where feasible.
- MUST diagnose and remediate any change that breaches established budgets before release; temporary exceptions require a documented rollback plan.
- SHOULD profile critical paths regularly so extraction and synthesis stay responsive on target hardware.

**Rationale**: Performance guardrails prevent regressions that would erode the value of narrated documents.

## Development Workflow Standards
- Every feature begins with an updated spec and plan that capture UX expectations, performance budgets, and the tests that will enforce them.
- Teams execute features by writing or updating tests first, implementing the minimal code to pass, then refactoring for clarity while re-running the suite.
- Commits bundle the failing test evidence, passing implementation, and rationale-focused comments, forming an auditable history.
- Automation scripts, linters, and formatters are treated as part of the codebase and evolve alongside the feature to keep local and CI tooling aligned.

## Quality Assurance Workflow
1. Designers and engineers review specs to confirm UX consistency, performance budgets, and test plans before coding starts.
2. CI pipelines execute the complete automated suite (tests, lint, type checks, security scans) on every push and pull request; failures block merge.
3. Code reviews verify compliance with all Core Principles, including evidence of TDD execution, adherence to performance budgets, and rationale-rich comments.
4. Release readiness requires a green CI run, documented UX validation, and updated user-facing documentation reflecting any experience change.

## Governance
- This constitution supersedes other process documents for Doc Narrator; conflicts are resolved in favor of these principles.
- Amendments require a written proposal, impact analysis on existing automation and UX, and unanimous approval from the core maintainers; upon approval, update version metadata and the Sync Impact Report.
- Constitution versions follow SemVer: MAJOR for principle removals or incompatible rewrites, MINOR for new principles or materially new mandates, PATCH for textual clarifications.
- Compliance reviews run at least once per release cycle; findings must be logged in the project tracker with remediation owners and deadlines.

**Version**: 1.0.0 | **Ratified**: 2025-10-22 | **Last Amended**: 2025-10-22
