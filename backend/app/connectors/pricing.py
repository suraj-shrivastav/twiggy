"""What one model call cost. The app's spend guard and the eval report both ask here."""

from app.connectors.llm import Usage

MTOK = 1_000_000


def cost_usd(
    usage: Usage | None, input_usd_per_mtok: float | None, output_usd_per_mtok: float | None
) -> tuple[float | None, str]:
    """(cost, basis). basis is "provider", "list price" or "unknown". Unknown is None, never 0."""
    if usage is None:
        return None, "unknown"
    if usage.cost_usd is not None:
        return usage.cost_usd, "provider"
    if input_usd_per_mtok is None or output_usd_per_mtok is None:
        return None, "unknown"
    cost = usage.input_tokens * input_usd_per_mtok + usage.output_tokens * output_usd_per_mtok
    return cost / MTOK, "list price"
