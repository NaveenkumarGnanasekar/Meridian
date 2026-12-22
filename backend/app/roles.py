"""Single source of truth for roles and dashboard access (mirror in frontend/src/auth/roles.ts)."""
ROLES = ["officer", "rm", "branch_manager", "regional_head", "strategy", "analyst", "admin"]

DASHBOARDS = {
    "pipeline": ["officer", "branch_manager"],
    "copilot": ["officer"],
    "crosssell": ["rm"],
    "value": ["rm", "branch_manager"],
    "leaderboard": ["branch_manager", "regional_head"],
    "territory": ["strategy"],
    "rates": ["officer", "strategy"],
    "executive": ["regional_head", "strategy"],
    "admin": ["admin", "analyst"],
    "rm": ["crosssell", "value"],

}
