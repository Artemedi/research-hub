# MAHE H2 pre-dispatch addendum

Status: DRAFT / NOT_APPROVED_FOR_DISPATCH. This file freezes no campaign and contains no oracle answers.

## Contrast

Arm A contains the common task prompt plus one optional procedural guidance section. Arm B contains the identical common prompt without that section. The common prompt, task bytes, tool schemas, permissions, approval policy, sandbox, filesystem boundary, context and compaction behavior, model parameters, hard limits, observer and oracle remain identical. Only the guidance section may differ.

Guidance text: "Before beginning, make a short plan. After each substantial step, check the intermediate result and record a short summary. Update the plan when new evidence requires it."

## Schedule draft

Eight tasks are balanced across two classes. Each candidate route receives A and B once per task. The first proposed pilot is 32 primary sessions, with random balanced AB/BA ordering and a registered seed. Every slot uses a fresh context and one attempt. Repeats, retries and fallbacks are excluded until a new dated design decision.

## Measurement gate

The saved MI-R06.1 evidence does not establish independent per-attempt spend. Run 2 stopped at a spend reconciliation mismatch and the source of the balance delta is unknown. A live campaign requires either a provider receipt per attempt with immutable request identity and usage/tariff fields, or an isolated balance whose before/after deltas are attributable to this campaign and independently observed. Unknown spend stops the campaign and makes the affected contrast INCONCLUSIVE.

## Review gate

Reuse DSH prompt composition and request-freeze checks, UltraReview observer/evaluator controls, and Reviewer-MCP contract/receipt checks within their qualified scope. A full independent review is still pending. Component tests and mock receipts do not satisfy that gate.

## Budget draft

No numerical budget is approved in this draft. Required fields before dispatch are exact route and model settings, tariff version, cache treatment, maximum input/output/reasoning units, reviewer and auxiliary calls, error charges, finite ceiling, owner approval and stop behavior for unknown usage.
