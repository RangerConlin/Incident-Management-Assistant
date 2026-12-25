# GitHub project management

The shared Arc-Horizon development board is [ACS SARapp](https://github.com/users/RangerConlin/projects/3). ChatGPT, Codex, Claude and human contributors should use the same issue records and keep `backlog.md` in sync for durable changes. Do not duplicate existing issues. The repository is public; never put real incident data, credentials, private diagnostics, private user details or internal infrastructure configurations in GitHub issues or comments.

## Workflow
- Ideas: potential scope, not approved.
- Needs decision: product/design decision from the user is blocking progress.
- Backlog: approved, not yet ready for implementation.
- Ready: clear requirements, dependencies resolved.
- In progress: active implementation.
- In review: implementation awaiting code/design review.
- Testing: functional verification/acceptance outstanding.
- Done: implementation, required tests and acceptance verified. Do not close or mark Done merely because code was merged or a checkbox was ticked.
- Use issue dependencies for blocking relationships and native parent/sub-issues for large objectives; do not create a competing status or human-review-required label. If a UI option is not yet configured, leave the nearest existing status and record the blocker; do not falsely mark it complete.

## Classification
Use topical labels (multiple where necessary), work type (native Type if supported, otherwise labels), and technical labels only where useful. Module labels: command, ops, planning, logistics, fasc, intel, shared, gis, communications, personnel, forms, resources, mobile, training, administration, integrations, reporting, weather. Work types: bug, feature, enhancement, redesign, research, documentation, refactor, technical-debt, testing, duplicate. Technical: backend, desktop, mobile, web, api, database, authentication, security, synchronization, offline, performance, ui, deployment, dependencies. Special: breaking-change. Do not duplicate native Status or Priority as labels. Tag mobile-repository items mobile so the combined board filter works.

Priority: P0 critical (unusable, data loss, major security issue); P1 high (core functionality / important dependency); P2 normal; P3 low (optional polish). Leave unapproved ideas unprioritized. Size: XS minor change; S isolated fix; M several components; L substantial module work; XL major system or umbrella issue. Break XL into verifiable sub-issues. Do not invent numerical estimates, release dates or release commitments. Milestones represent agreed releases; parent issues represent outcomes.

## AI workflow
Before starting, read current issue, related decisions, applicable repo instructions, board status, dependencies, and existing implementation. Search before creating an issue. Put the objective, requirements, testable acceptance criteria, dependencies, module, priority and size in the work records as applicable. Update the board as work progresses; record design decisions in the appropriate issue. Preserve user-approved requirements; ask the user and set Needs decision for unresolved product choices. Record actual tests and evidence or state what was not run. Review linked PRs and coordinate concurrent work; never overwrite another contributor's changes. Keep project and backlog aligned; do not treat a project status as proof of implemented functionality. Scope edits to the issue and preserve existing issue history. Use a shared issue for handoffs, with concise progress and next steps.

Suggested milestone names (not release commitments): Desktop alpha, Mobile alpha, Client-server functionality, Initial operational testing, Production readiness. Use only when actual release scope has been agreed. The shared development board is the tracking source; existing source documents remain design authority.
