import { describe, it, expect, vi, beforeEach } from 'vitest';
import workspaceRoutes from '@/modules/workspace/router/routes';

const mockRole = { value: null };
const mockToken = { value: 'valid.jwt.token' };
const mockFetchUser = vi.fn();
const mockLogout = vi.fn();

vi.mock('jwt-decode', () => ({
  jwtDecode: () => ({ exp: Math.floor(Date.now() / 1000) + 3600 })
}));

vi.mock('@/modules/auth/store/auth', () => ({
  useAuthStore: () => ({
    get token() {
      return mockToken.value;
    },
    get role() {
      return mockRole.value;
    },
    fetchUser: mockFetchUser,
    logout: mockLogout
  })
}));

describe('Workspace RBAC routes (Taiga #137)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockToken.value = 'valid.jwt.token';
    mockRole.value = null;
  });

  it('declara requiresRole (y no roles) en workspace-tools y workspace-coupons', () => {
    const children = workspaceRoutes[0].children;
    const toolsRoute = children.find((r) => r.name === 'workspace-tools');
    const couponsRoute = children.find((r) => r.name === 'workspace-coupons');

    expect(toolsRoute.meta.requiresRole).toEqual(['ADMIN', 'FRANCHISEE']);
    expect(toolsRoute.meta.roles).toBeUndefined();

    expect(couponsRoute.meta.requiresRole).toEqual(['ADMIN', 'FRANCHISEE']);
    expect(couponsRoute.meta.roles).toBeUndefined();
  });

  it.each(['MANAGER', 'VENDOR', 'DESIGNER'])(
    'redirige a dashboard cuando un %s intenta acceder a /workspace/tools y /workspace/coupons',
    async (deniedRole) => {
      mockRole.value = deniedRole;
      const { default: router } = await import('@/core/router/index');

      await router.push('/workspace/tools');
      await router.isReady();
      expect(router.currentRoute.value.name).toBe('dashboard');

      await router.push('/workspace/coupons');
      expect(router.currentRoute.value.name).toBe('dashboard');
    }
  );

  it.each(['ADMIN', 'FRANCHISEE'])(
    'permite acceso a /workspace/tools y /workspace/coupons para %s',
    async (allowedRole) => {
      mockRole.value = allowedRole;
      const { default: router } = await import('@/core/router/index');

      await router.push('/workspace/tools');
      await router.isReady();
      expect(router.currentRoute.value.name).toBe('workspace-tools');

      await router.push('/workspace/coupons');
      expect(router.currentRoute.value.name).toBe('workspace-coupons');
    }
  );
});
