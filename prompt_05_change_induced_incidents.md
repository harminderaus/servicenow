# Prompt 5 — Change-induced incidents

**When to use:** Connecting incidents back to change activity — often the single biggest fixable class.

```
TASK: Quantify change-induced incidents and identify the riskiest change
types.

STEPS:
1. For each P1/P2 incident in the last 90 days, find any change_request
   closed within 48 hours before opened_at on the same cmdb_ci (or a CI
   in the same service). Call these "change-correlated incidents".
2. Compute the % of P1/P2 incidents that are change-correlated.
3. Group the correlated changes by change.type (Normal/Standard/Emergency),
   change.category, and implementer group. For each group, compute the
   correlation rate: correlated_incidents / total_changes.
4. Return the change categories with the highest correlation rate (min 10
   changes to avoid small-sample noise).

OUTPUT JSON:
{
  "summary": {
    "total_p1_p2_incidents": int,
    "change_correlated_count": int,
    "change_correlated_pct": float
  },
  "risky_change_categories": [
    {
      "change_type": "string",
      "change_category": "string",
      "implementer_group": "string",
      "total_changes": int,
      "correlated_incidents": int,
      "correlation_rate": float,
      "avg_incident_priority": float,
      "example_change_incident_pairs": [
        {"change": "CHG...", "incident": "INC..."}
      ]
    }
  ],
  "recommendation": "string",
  "sql_executed": ["..."]
}
```
