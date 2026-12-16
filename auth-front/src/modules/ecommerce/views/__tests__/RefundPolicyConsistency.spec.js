import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const viewsDir = resolve(dirname(fileURLToPath(import.meta.url)), '..');

describe('Política Oficial de Reembolsos (Opción C — DOC-INV-LEG-001 v2.2.0)', () => {
  const checkoutSrc = readFileSync(resolve(viewsDir, 'CheckoutView.vue'), 'utf8');
  const refundsSrc = readFileSync(resolve(viewsDir, 'RefundsView.vue'), 'utf8');
  const termsSrc = readFileSync(resolve(viewsDir, 'TermsView.vue'), 'utf8');

  it('elimina la promesa contradictoria de 24h sin preguntas en CheckoutView', () => {
    expect(checkoutSrc).not.toContain('24h de uso');
    expect(checkoutSrc).not.toContain('sin preguntas');
    expect(checkoutSrc).toContain('Compra Protegida y Clara');
    expect(checkoutSrc).toContain('100% de tu pago');
    expect(checkoutSrc).toContain('24 horas');
    expect(checkoutSrc).toContain('sin costo adicional');
    expect(checkoutSrc).toContain('to="/devoluciones"');
    expect(checkoutSrc).toContain('to="/terminos"');
  });

  it('alinea RefundsView con la Opción C y elimina jerga técnica interna', () => {
    expect(refundsSrc).not.toContain('Render Engine');
    expect(refundsSrc).not.toContain('sandbox');
    expect(refundsSrc).toContain('24 horas posteriores al pago');
    expect(refundsSrc).toContain('0 créditos utilizados');
    expect(refundsSrc).toContain('sin costo adicional');
    expect(refundsSrc).toContain('48 horas hábiles');
    expect(refundsSrc).toContain('5 a 10 días hábiles bancarios');
    expect(refundsSrc).toContain('soporte@invitazyon.online');
    expect(refundsSrc).toContain('CFDI 4.0');
  });

  it('alinea TermsView con DOC-INV-LEG-001 v2.2.0 y elimina jerga técnica interna', () => {
    expect(termsSrc).not.toContain('Render Engine');
    expect(termsSrc).not.toContain('DRAFT / Sandbox');
    expect(termsSrc).toContain('CFDI 4.0');
    expect(termsSrc).toContain('24 horas posteriores al pago');
    expect(termsSrc).toContain('sin descuentos de pasarela');
    expect(termsSrc).toContain('sin costo adicional');
    expect(termsSrc).toContain('48 horas hábiles');
    expect(termsSrc).toContain('5 a 10 días hábiles bancarios');
    expect(termsSrc).toContain('soporte@invitazyon.online');
  });
});
