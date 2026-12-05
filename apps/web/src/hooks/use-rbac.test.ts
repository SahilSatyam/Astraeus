import { describe, it, expect } from 'vitest';
import { renderHook } from '@testing-library/react';
import { useRbac, useHasPermission } from './use-rbac';

describe('useRbac', () => {
  it('returns operator role in scope mode', () => {
    const { result } = renderHook(() => useRbac());
    expect(result.current.role).toBe('operator');
  });

  it('operator has full permissions', () => {
    const { result } = renderHook(() => useRbac());
    const { permissions } = result.current;

    expect(permissions.canApproveRecommendations).toBe(true);
    expect(permissions.canRunAgents).toBe(true);
    expect(permissions.canViewAnalytics).toBe(true);
    expect(permissions.canManageStrategies).toBe(true);
  });
});

describe('useHasPermission', () => {
  it('returns true for operator strategy permission', () => {
    const { result } = renderHook(() => useHasPermission('canManageStrategies'));
    expect(result.current).toBe(true);
  });

  it('returns true for agent execution permission', () => {
    const { result } = renderHook(() => useHasPermission('canRunAgents'));
    expect(result.current).toBe(true);
  });
});
