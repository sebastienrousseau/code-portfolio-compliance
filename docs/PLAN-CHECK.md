<!-- SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com> -->
<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# Implementation plan check

`~/Code/AGENTS.md` section 13 gives every repository one implementation
plan, `docs/IMPLEMENTATION-PLAN.md`, in the shape of
`IMPLEMENTATION-PLAN-TEMPLATE.md` (sebastienrousseau/standards v0.0.19 and
later). The audit checks it under C2 and reports the result as the `plan`
object of each repository in `audit.json`.

The check is **advisory** in this release (decision D5): it is reported
and counted in the summary, but it is not one of the 24 signals, so it
moves no score and no candidate tier. It becomes required for L2 in a
later release.

## What a plan must have

1. A first-level title that is exactly `# <repository> - Plan`, where
   `<repository>` is the directory name of the repository audited.
2. The 14 numbered sections of the template, with these headings, in this
   order: `## 1. Status`, `## 2. Decisions`, `## 3. Snapshot`,
   `## 4. Commercial Lens`, `## 5. Scored Audit`, `## 6. Findings`,
   `## 7. The Plan`, `## 8. Risks and Trade-offs`, `## 9. Not to Build`,
   `## 10. Definition of Done`, `## 11. Method and Evidence`,
   `## 12. Family Members`, `## 13. Sources`, `## 14. Plan History`.
3. An `| As of | YYYY-MM-DD |` row in the header table, no more than 30
   days before the audit date (UTC), and not after it.
4. Sections deep enough for the repository's criticality in
   `.compliance.yml` (decision D8), as `scripts/check_plan.py` in
   sebastienrousseau/standards checks them. A section of one line or none
   is *short*.

   | Criticality | A short section is allowed |
   | :--- | :--- |
   | `incubator` | anywhere but sections 1, 2, 6, 10 and 11, with any wording |
   | `standard`, `core`, or none declared | only as the template's `This section does not apply: <reason>.` |

   A `core` plan also needs at least one link to a `docs/adr/` file in
   section 2's `### Made` table.

HTML comments (the template's instructions) are ignored.

## A family member's pointer

One plan covers a product family and lives in the lead repository. Another
member may carry a pointer instead of a plan: a
`docs/IMPLEMENTATION-PLAN.md` with no numbered sections that links to the
lead's plan, with the lead's plan title as the link text:

```markdown
# pain001-mcp - Plan

This repository is covered by its family's plan:
[pain001 - Plan](https://github.com/sebastienrousseau/pain001/blob/main/docs/IMPLEMENTATION-PLAN.md).
```

The link text's repository name must match the repository in the URL, and
must not be the repository itself. A pointer has no `As of` and no
sections, so `fresh` is `null`; the lead's own plan is checked where it
lives.

## The `plan` object

```json
{
  "category": "C2",
  "advisory": true,
  "ok": false,
  "present": true,
  "kind": "plan",
  "as_of": "2026-12-10",
  "fresh": true,
  "sections": 14,
  "lead": null,
  "issues": ["no ADR link (docs/adr/) in section 2's Made table (core)"]
}
```

`kind` is `"plan"`, `"pointer"` or `null` when the file is missing;
`sections` counts the template's headings found; `lead` names the lead
repository of a pointer; `issues` lists every reason `ok` is false.
