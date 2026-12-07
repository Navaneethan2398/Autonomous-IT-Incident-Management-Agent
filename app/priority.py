
# ==========================================
# INTELLIGENT INCIDENT PRIORITIZATION
# ==========================================

IMPACT_WEIGHTS = {
    "low": 1,
    "moderate": 2,
    "high": 3,
    "critical": 4
}

URGENCY_WEIGHTS = {
    "low": 1,
    "moderate": 2,
    "high": 3,
    "critical": 4
}


def calculate_priority(
    business_impact: str,
    urgency: str,
    affected_servers: int,
    environment: str
) -> dict:

    # Validate inputs
    if business_impact not in IMPACT_WEIGHTS:
        raise ValueError("Invalid business impact")

    if urgency not in URGENCY_WEIGHTS:
        raise ValueError("Invalid urgency")

    if affected_servers < 1:
        raise ValueError("Affected servers must be at least 1")

    if environment not in ["production", "development", "test"]:
        raise ValueError("Invalid environment")

    # 1. Business impact score (maximum 30)
    impact_score = (
        IMPACT_WEIGHTS[business_impact] / 4
    ) * 30

    # 2. Urgency score (maximum 30)
    urgency_score = (
        URGENCY_WEIGHTS[urgency] / 4
    ) * 30

    # 3. Infrastructure scope score (maximum 20)
    if affected_servers == 1:
        scope_level = 1
    elif affected_servers <= 5:
        scope_level = 2
    elif affected_servers <= 20:
        scope_level = 3
    else:
        scope_level = 4

    scope_score = (scope_level / 4) * 20

    # 4. Environment score (maximum 20)
    environment_score = (
        20 if environment == "production" else 0
    )

    # Calculate total score
    total_score = round(
        impact_score
        + urgency_score
        + scope_score
        + environment_score,
        2
    )

    # Assign priority
    if total_score >= 80:
        priority = "P1"
    elif total_score >= 60:
        priority = "P2"
    elif total_score >= 35:
        priority = "P3"
    else:
        priority = "P4"

    # Non-production priority cap
    if environment != "production" and priority == "P1":
        priority = "P2"

    reason = (
        f"Business impact: {business_impact}, "
        f"Urgency: {urgency}, "
        f"Affected servers: {affected_servers}, "
        f"Environment: {environment}"
    )

    return {
        "priority": priority,
        "priority_score": total_score,
        "impact_score": round(impact_score, 2),
        "urgency_score": round(urgency_score, 2),
        "scope_score": round(scope_score, 2),
        "environment_score": environment_score,
        "priority_reason": reason
    }
