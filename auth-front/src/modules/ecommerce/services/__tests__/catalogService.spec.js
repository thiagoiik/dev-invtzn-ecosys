import { describe, it, expect, vi, beforeEach } from 'vitest';
import { catalogService } from '../catalogService';
import invtznClient from '@/core/api/invtznClient';

vi.mock('@/core/api/invtznClient', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn()
  }
}));

describe('catalogService', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('fetchProducts hace un GET a products/ sin parámetros', async () => {
    const mockProducts = [
      { id: 1, name: 'Prod A', is_active: true },
      { id: 2, name: 'Prod B', is_active: false }
    ];
    invtznClient.get.mockResolvedValue({ data: mockProducts });

    const response = await catalogService.fetchProducts();

    expect(invtznClient.get).toHaveBeenCalledWith('products/');
    expect(response.data).toEqual(mockProducts);
  });

  it('fetchProducts envía params cuando se proporcionan filtros', async () => {
    const mockProducts = [{ id: 1, name: 'Boda Clásica', tier_level: 'PREMIUM' }];
    invtznClient.get.mockResolvedValue({ data: mockProducts });

    const params = { product_type: 'DIGITAL', tier_level: 'PREMIUM', search: 'Boda' };
    const response = await catalogService.fetchProducts(params);

    expect(invtznClient.get).toHaveBeenCalledWith('products/', { params });
    expect(response.data).toEqual(mockProducts);
  });

  it('fetchProductById hace un GET a products/:id/', async () => {
    const mockProduct = { id: 42, name: 'Invitación Imperial', tier_level: 'PREMIUM' };
    invtznClient.get.mockResolvedValue({ data: mockProduct });

    const response = await catalogService.fetchProductById(42);

    expect(invtznClient.get).toHaveBeenCalledWith('products/42/');
    expect(response.data).toEqual(mockProduct);
  });
});
