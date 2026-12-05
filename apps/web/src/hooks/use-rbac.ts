'use client';

/**
 * RBAC hook — defensive UI-level role checks.
 *
 * Backend is the authority. This hook only hides UI elements for UX;
 * it never trusts the frontend for security decisions.
 *
 * In scope mode (single-user), the role is always 'operator' with full access.
 * The scaffolding stays for resume-relevance and future multi-user support.
 */

export type Role = 'operator' | 'analyst' | 'viewer';

export interface Permission {
  canApproveRecommendations: boolean;
  canRunAgents: boolean;
  canViewAnalytics: boolean;
  canManageStrategies: boolean;
}

const ROLE_PERMISSIONS: Record<Role, Permission> = {
  operator: {
    canApproveRecommendations: true,
    canRunAgents: true,
    canViewAnalytics: true,
    canManageStrategies: true,
  },
  analyst: {
    canApproveRecommendations: true,
    canRunAgents: true,
    canViewAnalytics: true,
    canManageStrategies: false,
  },
  viewer: {
    canApproveRecommendations: false,
    canRunAgents: false,
    canViewAnalytics: true,
    canManageStrategies: false,
  },
};

export function useRbac(): { role: Role; permissions: Permission } {
  // Single-user scope mode — always operator
  const role: Role = 'operator';
  return { role, permissions: ROLE_PERMISSIONS[role] };
}

/**
 * Check if the current user has a specific permission.
 */
export function useHasPermission(key: keyof Permission): boolean {
  const { permissions } = useRbac();
  return permissions[key];
}
