# Prompt 1 — Volume & trend drivers

**When to use:** Weekly ops review, identifying what's trending up.

```
TASK: Identify what is driving incident volume changes over the last 12 weeks.

STEPS:
1. Query weekly incident counts for the last 12 ISO weeks, grouped by
   category and priority. Exclude Cancelled.
2. For each category, compute week-over-week % change. Flag categories
   where the most recent week is > 25% above the trailing 4-week average.
3. For each flagged category, query the top 3 cmdb_ci values by incident
   count in the flagged week, with their count and MTTR.
4. Compare to the same CIs' baseline (trailing 8 weeks prior) to confirm
   the CI is actually a driver and not just a high-volume-always CI.

OUTPUT JSON:
{
  "analysis_window": {"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"},
  "flagged_categories": [
    {
      "category": "string",
      "current_week_volume": int,
      "baseline_avg": float,
      "pct_change": float,
      "priority_mix": {"P1": int, "P2": int, "P3": int, "P4": int},
      "top_driver_cis": [
        {
          "ci": "string",
          "current_week_count": int,
          "baseline_count": float,
          "lift": float,
          "avg_mttr_minutes": float
        }
      ]
    }
  ],
  "sql_executed": ["..."],
  "recommended_next_action": "string"
}
```
