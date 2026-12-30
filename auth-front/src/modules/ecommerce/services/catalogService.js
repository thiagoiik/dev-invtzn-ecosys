import invtznClient from '@/core/api/invtznClient';

export const catalogService = {
  // Obtener el catálogo público de productos (soporta filtros opcionales)
  fetchProducts(params = {}) {
    if (params && Object.keys(params).length > 0) {
      return invtznClient.get('products/', { params });
    }
    return invtznClient.get('products/');
  },
  // Obtener el detalle de un producto por ID
  fetchProductById(id) {
    return invtznClient.get(`products/${id}/`);
  },
  validateCoupon(code) {
    return invtznClient.post('orders/validate-coupon/', { code });
  },
  fetchPublicReviews() {
    return invtznClient.get('reviews/public/');
  }
};
