// Mirror of backend/app/roles.py. Keep both in sync.
export const ROLES = ["officer", "rm", "branch_manager", "regional_head", "strategy", "analyst", "admin"] as const;
export type Role = (typeof ROLES)[number];

const DASHBOARDS: Record<string, Role[]> = {
  pipeline: ["officer", "branch_manager"],
  copilot: ["officer"],
  crosssell: ["rm"],
  value: ["rm", "branch_manager"],
  leaderboard: ["branch_manager", "regional_head"],
  territory: ["strategy"],
  rates: ["officer", "strategy"],
  executive: ["regional_head", "strategy"],
  admin: ["admin", "analyst"],
};

export const canOpen = (role: Role, dashboard: string) => DASHBOARDS[dashboard]?.includes(role) ?? false;
