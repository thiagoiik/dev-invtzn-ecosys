<template>
  <div class="min-h-screen bg-slate-50 py-16 px-6 font-sans">
    <div class="max-w-4xl mx-auto bg-white rounded-[2.5rem] p-10 md:p-16 shadow-xl border border-slate-100 space-y-10">
      <header class="space-y-4 text-center">
        <span class="text-xs font-black text-primary uppercase tracking-[0.3em]">Compra Protegida y Clara</span>
        <h1 class="text-4xl md:text-5xl font-black text-slate-900 tracking-tight">Política de Devoluciones</h1>
        <p class="text-slate-400 font-medium text-sm">Última actualización: 15 de Diciembre, 2026</p>
        <div class="w-16 h-1 bg-primary mx-auto rounded-full mt-4"></div>
      </header>

      <div class="prose prose-slate max-w-none text-slate-600 leading-relaxed space-y-8">
        <section class="space-y-3">
          <h2 class="text-2xl font-bold text-slate-800">Vista Previa Gratuita y Reglas Claras</h2>
          <p>
            En <strong>Invitazyon</strong>, creemos en la transparencia absoluta. Antes de realizar cualquier pago, puedes armar, personalizar y revisar la vista previa de tu invitación en modo borrador gratuito. Todos nuestros precios se expresan en Pesos Mexicanos (MXN) con IVA incluido y sin cargos ocultos.
          </p>
        </section>

        <section class="space-y-3">
          <h2 class="text-2xl font-bold text-slate-800">1. Cancelación dentro de las primeras 24 horas (Reembolso íntegro del 100%)</h2>
          <p>
            Siempre que un reembolso resulte procedente conforme a esta política, devolvemos el <strong>100% íntegro del monto pagado</strong> sin descontar comisiones de pasarela bancaria:
          </p>
          <ul class="list-disc pl-6 space-y-2">
            <li><strong>Modalidad Autoservicio:</strong> Procede reembolso íntegro del 100% si lo solicitas dentro de las <strong>24 horas posteriores al pago</strong> y siempre que el enlace de la invitación <strong>no haya sido publicado/activado ni registre confirmaciones de invitados</strong>.</li>
            <li><strong>Modalidad Servicio Concierge y Diseño a Medida:</strong> Procede reembolso íntegro del 100% únicamente si se solicita <strong>antes de que nuestro equipo inicie el armado o el diseño personalizado</strong>.</li>
            <li><strong>Lotes de Créditos (Portal de Vendedores):</strong> Procede reembolso íntegro del 100% dentro de las primeras <strong>24 horas posteriores al pago</strong>, siempre que el lote permanezca intacto (<strong>0 créditos utilizados</strong>).</li>
          </ul>
        </section>

        <section class="space-y-3">
          <h2 class="text-2xl font-bold text-slate-800">2. Servicio Activado y Cambio de Fecha sin Costo</h2>
          <ul class="list-disc pl-6 space-y-2">
            <li><strong>Servicio activado o en ejecución:</strong> Una vez publicada o activada la invitación digital, iniciado el armado/diseño personalizado o consumido al menos un crédito del lote mayorista, el servicio se considera consumido o en ejecución y los pagos son definitivos, por lo que no aplican reembolsos voluntarios.</li>
            <li><strong>Cambio de fecha sin costo:</strong> Si postergas tu evento social, podrás actualizar la fecha desde tu panel <strong>sin costo adicional</strong> conforme a la vigencia de tu paquete.</li>
          </ul>
        </section>

        <section class="space-y-3">
          <h2 class="text-2xl font-bold text-slate-800">3. Garantía Técnica y Cobros Erróneos (Aplica en todo momento)</h2>
          <p>
            Independientemente del estado de activación del servicio, procede <strong>reembolso íntegro del 100%</strong> en los siguientes casos:
          </p>
          <ul class="list-disc pl-6 space-y-2">
            <li><strong>Cobro duplicado o erróneo comprobado</strong> en el procesamiento del pago.</li>
            <li><strong>Fallo técnico grave</strong> atribuible a la plataforma que impida el funcionamiento de tu invitación y que nuestro equipo no resuelva en un plazo máximo de <strong>48 horas hábiles</strong> contadas a partir de tu reporte formal.</li>
          </ul>
        </section>

        <section class="space-y-3">
          <h2 class="text-2xl font-bold text-slate-800">4. Productos Físicos e Impresos (Opcional)</h2>
          <p>
            Cuando solicites servicios opcionales de papelería impresa física (cotizados y producidos por nuestro proveedor logístico e impresor externo independiente):
          </p>
          <ul class="list-disc pl-6 space-y-2">
            <li>Se admite cancelación y reembolso del 100% del costo físico únicamente si el pedido aún no ha sido enviado al taller de impresión.</li>
            <li>Una vez impresos los productos personalizados, no se admiten devoluciones por tratarse de piezas únicas hechas a la medida, salvo defectos de fabricación evidentes o discrepancias graves respecto a los textos aprobados.</li>
          </ul>
        </section>

        <section class="space-y-3">
          <h2 class="text-2xl font-bold text-slate-800">5. Procedimiento y Plazos de Reembolso</h2>
          <p>
            Para solicitar una cancelación o reembolso, escríbenos a <a href="mailto:soporte@invitazyon.online" class="text-primary font-semibold hover:underline">soporte@invitazyon.online</a> (o desde nuestra sección de <router-link to="/ayuda" class="text-primary hover:underline">Soporte y Ayuda</router-link>) indicando tu <strong>correo de registro y número de orden</strong>.
          </p>
          <p>
            Invitazyon emitirá un <strong>folio de seguimiento</strong> y, de proceder, aplicará la devolución íntegra al mismo método de pago original (reflejada en un plazo estimado de <strong>5 a 10 días hábiles bancarios</strong>), junto con la <strong>nota de crédito o cancelación de CFDI 4.0</strong> correspondiente cuando se haya emitido factura. Consulta también nuestros <router-link to="/terminos" class="text-primary hover:underline">Términos y Condiciones</router-link>.
          </p>
        </section>
      </div>

      <footer class="pt-8 border-t border-slate-100 flex justify-between items-center text-xs text-slate-400 font-bold uppercase tracking-wider">
        <span>Invitazyon © 2026</span>
        <router-link to="/catalog" class="text-primary hover:underline">Volver al Catálogo</router-link>
      </footer>
    </div>
  </div>
</template>

<script setup>
import { onMounted } from 'vue';
onMounted(() => {
  window.scrollTo(0, 0);
});
</script>
