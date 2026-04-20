# Orchestration notes for Gemini 2.5 Flash

**Chain, don't cram.** Flash handles each of these prompts fine as a single call, but if you try to combine (e.g. Prompts 1 + 2 + 3 in one invocation) you'll see dropped steps and hallucinated columns. Run them as separate calls, feed results to a final synthesis call with Pro if you want a weekly executive summary.

**Two-phase for text clustering.** Prompt 2 pulls `short_description` examples but does not cluster semantically. For true clustering, run a second call with just the extracted descriptions and ask for thematic grouping — separating SQL generation from NLP work keeps Flash accurate.

**Cache the schema.** The system prompt is long. If you're using Vertex AI, put it in a cached context so you're not paying to re-send it every call.

**Validate before executing.** Have the agent emit SQL as a string first, run it via the BigQuery API from your orchestrator, and feed results back — don't let the agent execute directly. This gives you a dry-run audit log and prevents runaway queries.

**Budget guardrail.** Add `--maximum_bytes_billed` or set `jobConfig.query.maximumBytesBilled` on every job. Flash has been known to generate `SELECT *` scans against wide tables.
