import invtznClient from '@/core/api/invtznClient';
import { catalogService } from '@/modules/ecommerce/services/catalogService';

export const deploymentService = {
  async resolveBasicProductId() {
    try {
      const response = await catalogService.fetchProducts();
      const products = Array.isArray(response?.data) ? response.data : [];
      const baseProduct =
        products.find((p) => p.display_pcard) ||
        products.find((p) => p.tier_level === 'BASIC' && p.product_type === 'DIGITAL') ||
        products.find((p) => p.product_type === 'DIGITAL');
      if (baseProduct?.id) {
        return baseProduct.id;
      }
    } catch {
      // Fallback seguro si el catálogo público no responde
    }
    return 1;
  },

  createSandbox(productId, customData = null) {
    // Crea una invitación en estado DRAFT asociada al producto seleccionado
    return invtznClient.post('deployments/', {
      product: productId,
      status: 'DRAFT',
      custom_data: customData || {
        message: "¡Diseña tu invitación aquí!",
        theme: "light"
      }
    });
  },
  
  fetchMyDeployments() {
    return invtznClient.get('deployments/');
  },
  
  deleteDeployment(id) {
    return invtznClient.delete(`deployments/${id}/`);
  },
  
  fetchDeploymentGuests(id) {
    return invtznClient.get(`deployments/${id}/guests/`);
  }
};
