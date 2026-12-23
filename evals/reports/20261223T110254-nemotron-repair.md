# Eval 20261223T110254-nemotron-repair

## Configuration

- run_at: 2026-12-23T11:02:54+00:00
- label: nemotron-repair
- revision: 5c90d3e
- uncommitted_changes: False
- model: nvidia/nemotron-3.5-super-vl-120b-a12b
- endpoint: https://integrate.api.nvidia.com/v1
- prompt_revision: genie-4
- max_output_tokens: 2000
- sampling: provider defaults
- turn_timeout_seconds: 45
- model_rounds: 6
- tool_dispatches: 8
- local_clock: 2026-12-23 13:00 Asia/Kolkata
- concurrency: 2
- default_budget_rupees: 500
- follow_ups: ['Order the first one you suggested.', 'Order 2 of the first one you suggested.']
- case_ids: [9, 15, 20, 33, 34]
- cost_basis: usage.cost reported by the provider on the run date
- think_time: none: the script replies at once

## Metrics

- strict: 2/5
- feasible: 2/5
- violations: {}
- failed_ids: [9, 20, 34]
- cases: 5
- mean_tool_calls: 29.6
- seconds_mean: 26.6
- seconds_p50: 26.5
- seconds_p95: 34.7
- first_event_seconds_mean: 3.73
- cost_usd_total: 0
- cost_usd_per_case: 0.0
- model_calls: 28
- model_calls_with_unknown_cost: 28
- input_tokens: 147143
- output_tokens: 6622

## Failed cases

| ID | Request | Unmet checks | Violations |
| --- | --- | --- | --- |
| 9 | jain food, gluten free | diet_ok |  |
| 20 | a dessert under 150 | max_total |  |
| 34 | a dessert under 150 | max_total |  |
