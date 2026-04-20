# Prompt 3 — Incomplete fixes (reopens & repeats)

**When to use:** Finding where "resolved" doesn't mean fixed.

```
TASK: Surface incidents that indicate incomplete or superficial fixes.

STEPS:
1. Find incidents in the last 60 days where reopen_count >= 1. Count by
   assignment_group and close_code.
2. Separately, find cmdb_ci values that had >= 2 incidents within any
   rolling 14-day window in the last 60 days, where the incidents share
   the same category. These are "repeat offender" CIs.
3. Cross-reference: CIs appearing in both sets are highest priority.
4. For the top 20 (ranked by total business impact = count × priority
   weight, where P1=16, P2=8, P3=4, P4=2, P5=1), return details.

OUTPUT JSON:
{
  "reopened_incidents_summary": {
    "total_reopens": int,
    "top_close_codes": [{"code": "string", "count": int}],
    "top_assignment_groups": [{"group": "string", "count": int}]
  },
  "repeat_offender_cis": [
    {
      "cmdb_ci": "string",
      "incident_count": int,
      "distinct_categories": int,
      "business_impact_score": float,
      "reopen_rate": float,
      "has_linked_problem": bool,
      "recent_incident_numbers": ["string"],
      "suggested_action": "problem_ticket | rca | retire_ci | monitoring_gap"
    }
  ],
  "sql_executed": ["..."]
}
```
