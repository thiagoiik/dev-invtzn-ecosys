import { describe, it, expect, vi, beforeEach } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import HelpView from '../HelpView.vue';
import invtznClient from '@/core/api/invtznClient';

const mockToastSuccess = vi.fn();
const mockToastError = vi.fn();

vi.mock('vue-toastification', () => ({
  useToast: () => ({
    success: mockToastSuccess,
    error: mockToastError
  })
}));

vi.mock('@/core/api/invtznClient', () => ({
  default: {
    post: vi.fn()
  }
}));

describe('HelpView.vue (Taiga #140)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.scrollTo = vi.fn();
  });

  it('envía el payload al endpoint real y limpia el formulario al tener éxito', async () => {
    invtznClient.post.mockResolvedValueOnce({ data: { detail: 'ok' } });

    const wrapper = mount(HelpView);
    const inputs = wrapper.findAll('input');
    const textInput = inputs.find((i) => i.attributes('type') === 'text' && i.attributes('placeholder')?.includes('Ana'));
    const emailInput = inputs.find((i) => i.attributes('type') === 'email');
    const subjectInput = inputs.find((i) => i.attributes('placeholder')?.includes('música'));
    const textarea = wrapper.find('textarea');

    await textInput.setValue('Ana Pérez');
    await emailInput.setValue('ana@example.com');
    await subjectInput.setValue('Consulta de evento');
    await textarea.setValue('Hola, necesito apoyo para configurar mi invitación.');

    await wrapper.find('form').trigger('submit.prevent');
    await flushPromises();

    expect(invtznClient.post).toHaveBeenCalledWith('public/support-ticket/', {
      name: 'Ana Pérez',
      email: 'ana@example.com',
      subject: 'Consulta de evento',
      message: 'Hola, necesito apoyo para configurar mi invitación.'
    });
    expect(mockToastSuccess).toHaveBeenCalled();
    expect(textInput.element.value).toBe('');
    expect(emailInput.element.value).toBe('');
    expect(subjectInput.element.value).toBe('');
    expect(textarea.element.value).toBe('');
  });

  it('muestra error y conserva los datos del formulario si la petición falla', async () => {
    invtznClient.post.mockRejectedValueOnce({
      response: { data: { error: 'Servicio no disponible temporalmente.' } }
    });

    const wrapper = mount(HelpView);
    const inputs = wrapper.findAll('input');
    const textInput = inputs.find((i) => i.attributes('type') === 'text' && i.attributes('placeholder')?.includes('Ana'));
    const emailInput = inputs.find((i) => i.attributes('type') === 'email');
    const subjectInput = inputs.find((i) => i.attributes('placeholder')?.includes('música'));
    const textarea = wrapper.find('textarea');

    await textInput.setValue('Carlos');
    await emailInput.setValue('carlos@example.com');
    await subjectInput.setValue('Soporte');
    await textarea.setValue('Este mensaje no debería borrarse si hay error.');

    await wrapper.find('form').trigger('submit.prevent');
    await flushPromises();

    expect(mockToastError).toHaveBeenCalledWith('Servicio no disponible temporalmente.');
    expect(textInput.element.value).toBe('Carlos');
    expect(textarea.element.value).toBe('Este mensaje no debería borrarse si hay error.');
  });
});
