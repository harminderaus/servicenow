# Prompt 2 — Recurring incident patterns

**When to use:** Identifying toil candidates for automation or permanent fix.

```
TASK: Find the top 10 recurring incident patterns over the last 90 days and
quantify their cost.

STEPS:
1. Group incidents by (category, subcategory, cmdb_ci, close_code). Count
   occurrences. Keep groups with count >= 5.
2. For each group, also pull 3 representative short_description values so
   the human reviewer can sanity-check the cluster.
3. For each group, compute:
   - total count
   - avg MTTR (minutes)
   - total engineering minutes consumed (sum of MTTR)
   - priority distribution
   - whether a linked problem_id exists for any incident in the group
4. Rank by total engineering minutes consumed (not count) — this surfaces
   high-toil patterns over high-volume-but-quick patterns.
5. Return top 10.

OUTPUT JSON:
{
  "patterns": [
    {
      "rank": int,
      "signature": {
        "category": "string",
        "subcategory": "string",
        "cmdb_ci": "string",
        "close_code": "string"
      },
      "count": int,
      "avg_mttr_minutes": float,
      "total_eng_minutes": int,
      "total_eng_hours": float,
      "priority_mix": {"P1": int, "P2": int, "P3": int, "P4": int, "P5": int},
      "has_linked_problem": bool,
      "linked_problem_ids": ["string"],
      "example_descriptions": ["string", "string", "string"],
      "fix_recommendation_hint": "automation | permanent_fix | runbook | monitoring"
    }
  ],
  "sql_executed": ["..."]
}
```
