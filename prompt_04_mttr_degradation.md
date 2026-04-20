# Prompt 4 — MTTR degradation by stage

**When to use:** Finding where the resolution process is slowing down.

```
TASK: Break down MTTR into lifecycle stages and identify where delays are
growing.

STEPS:
1. Using sys_audit (state transitions), compute for each incident in the
   last 90 days:
   - time_to_assignment = first 'In Progress' state - opened_at
   - time_in_progress = total minutes in 'In Progress'
   - time_on_hold = total minutes in 'On Hold'
   - time_to_resolve = resolved_at - opened_at
   - bounce_count = number of distinct assignment_group values in audit
2. Aggregate by assignment_group and by month. Compute trend slope over
   the last 3 months for each stage.
3. Identify the 5 assignment_groups with the largest MTTR increase, and
   attribute the increase to the stage (assignment / in-progress / on-hold
   / bouncing) contributing the most minutes.
4. Flag incidents with bounce_count >= 3 separately — these indicate
   ownership ambiguity.

OUTPUT JSON:
{
  "period": {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"},
  "degrading_groups": [
    {
      "assignment_group": "string",
      "mttr_trend_minutes_per_month": float,
      "current_mttr_p50": float,
      "current_mttr_p90": float,
      "dominant_delay_stage": "assignment | in_progress | on_hold | bouncing",
      "stage_contribution_pct": {
        "assignment": float,
        "in_progress": float,
        "on_hold": float,
        "bouncing": float
      },
      "bounce_rate": float
    }
  ],
  "triage_gap_incidents": {
    "count": int,
    "example_numbers": ["string"]
  },
  "sql_executed": ["..."]
}
```
