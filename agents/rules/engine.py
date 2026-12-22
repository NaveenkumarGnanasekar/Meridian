"""Eligibility and pricing. The single source of truth used by both agents.
Reads nbfc.eligibility_rules and nbfc.pricing_grid. No LLM in this file."""

def check_eligibility(product_code: str, applicant: dict) -> dict:
    """Return {"eligible": bool, "reasons": [...], "rule_version": str}."""
    raise NotImplementedError

def indicative_price(product_code: str, amount: float, tenure_months: int, risk_grade: str) -> dict:
    """Return {"rate_min": float, "rate_max": float, "fee_pct": float, "emi_estimate": float}."""
    raise NotImplementedError
