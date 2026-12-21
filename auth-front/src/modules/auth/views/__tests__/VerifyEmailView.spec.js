import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import VerifyEmailView from '../VerifyEmailView.vue';
import { authService } from '@/modules/auth/services/authService';

const mockPush = vi.fn();
const mockRoute = {
  params: { key: 'test-verification-key' },
  query: {}
};

vi.mock('vue-router', () => ({
  useRouter: () => ({ push: mockPush }),
  useRoute: () => mockRoute
}));

const mockToastSuccess = vi.fn();
const mockToastError = vi.fn();

vi.mock('vue-toastification', () => ({
  useToast: () => ({
    success: mockToastSuccess,
    error: mockToastError
  })
}));

vi.mock('@/modules/auth/services/authService', () => ({
  authService: {
    verifyEmail: vi.fn()
  }
}));

describe('VerifyEmailView.vue (Taiga #139)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.useFakeTimers();
    mockRoute.params = { key: 'test-verification-key' };
    mockRoute.query = {};
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  const mountView = () =>
    mount(VerifyEmailView, {
      global: {
        stubs: {
          'router-link': { template: '<a><slot /></a>' }
        }
      }
    });

  it('muestra botón de confirmación en estado inicial sin disparar verificación automática', () => {
    const wrapper = mountView();

    expect(wrapper.text()).toContain('Verificación de Cuenta');
    expect(wrapper.find('button').text()).toContain('Confirmar mi correo electrónico');
    expect(authService.verifyEmail).not.toHaveBeenCalled();
  });

  it('muestra error inmediato si falta la clave de verificación en la URL', async () => {
    mockRoute.params = {};
    mockRoute.query = {};

    const wrapper = mountView();
    await flushPromises();

    expect(wrapper.find('.alert-error').exists()).toBe(true);
    expect(mockToastError).toHaveBeenCalledWith('Falta la clave de verificación en la URL.');
  });

  it('muestra estado loading, éxito y redirige a login al verificar correctamente', async () => {
    let resolveRequest;
    authService.verifyEmail.mockImplementation(
      () => new Promise((resolve) => { resolveRequest = resolve; })
    );

    const wrapper = mountView();
    await wrapper.find('button').trigger('click');

    expect(wrapper.text()).toContain('Verificando tu correo electrónico');
    expect(authService.verifyEmail).toHaveBeenCalledWith('test-verification-key');

    resolveRequest({ data: { detail: 'ok' } });
    await flushPromises();

    expect(wrapper.find('.alert-success').exists()).toBe(true);
    expect(mockToastSuccess).toHaveBeenCalledWith('Correo verificado exitosamente.');

    vi.advanceTimersByTime(3000);
    expect(mockPush).toHaveBeenCalledWith({ name: 'login' });
  });

  it('maneja error cuando la verificación falla en el backend', async () => {
    authService.verifyEmail.mockRejectedValueOnce(new Error('Invalid key'));

    const wrapper = mountView();
    await wrapper.find('button').trigger('click');
    await flushPromises();

    expect(wrapper.find('.alert-error').exists()).toBe(true);
    expect(mockToastError).toHaveBeenCalledWith('El enlace es inválido o ya fue utilizado.');
  });
});
