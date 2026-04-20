# Prompt 6 — Early-warning signal detection

**When to use:** Proactive — which services are likely to have a P1 soon?

```
TASK: Identify services showing leading indicators of an imminent major
incident.

STEPS:
1. For each cmdb_ci with activity in the last 90 days, compute:
   - P3/P4 incident rate in the last 14 days vs trailing 8 weeks
   - MTTR trend (slope) over the last 14 days
   - Open problem tickets count
   - Change activity in the last 7 days
   - Reopen count in the last 14 days
2. Score each CI on a 0-100 risk scale. Use simple weighted sum:
   - 30% P3/P4 rate lift
   - 20% MTTR trend
   - 20% open problems
   - 15% recent change activity
   - 15% recent reopens
3. Return the top 10 CIs by risk score, with the contributing signals
   broken out so humans can judge.
4. For each, also return whether this CI has had a P1 in the last 12
   months (historical base rate).

OUTPUT JSON:
{
  "scored_at": "YYYY-MM-DDTHH:MM:SSZ",
  "top_risk_cis": [
    {
      "cmdb_ci": "string",
      "risk_score": float,
      "signals": {
        "p3_p4_rate_lift": float,
        "mttr_trend": float,
        "open_problems": int,
        "recent_changes": int,
        "recent_reopens": int
      },
      "had_p1_last_12mo": bool,
      "historical_p1_count": int,
      "suggested_preemptive_action": "string"
    }
  ],
  "sql_executed": ["..."]
}
```
