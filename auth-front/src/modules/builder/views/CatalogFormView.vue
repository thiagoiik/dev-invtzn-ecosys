<template>
  <BuilderLayout>
    <template #actions>
      <div class="save-status-container flex items-center gap-2 sm:gap-3">
        <span v-if="saveStatus === 'saved'" class="status-indicator text-emerald-300 text-xs font-bold bg-emerald-950/80 px-3 py-1.5 rounded-lg border border-emerald-500/40">
          ✔ Guardado
        </span>
        <span v-else-if="saveStatus === 'saving'" class="status-indicator text-amber-300 animate-pulse text-xs font-bold bg-amber-950/80 px-3 py-1.5 rounded-lg border border-amber-500/40">
          ◌ Guardando...
        </span>
        <span v-else-if="saveStatus === 'unsaved'" class="status-indicator text-sky-300 text-xs font-bold bg-sky-950/80 px-3 py-1.5 rounded-lg border border-sky-500/40">
          ● Sin guardar
        </span>
        <span v-else-if="saveStatus === 'error'" class="status-indicator text-rose-300 text-xs font-bold bg-rose-950/80 px-3 py-1.5 rounded-lg border border-rose-500/40">
          ❌ Error al guardar
        </span>

        <button 
          v-if="deploymentSlug"
          @click="openLiveDemo" 
          type="button"
          class="btn btn-sm bg-slate-800 hover:bg-slate-700 text-slate-100 font-bold px-3.5 py-2 rounded-xl border border-slate-600 shadow-md transition-all flex items-center gap-1.5"
        >
          👀 Vista Previa
        </button>

        <button 
          @click="saveAllData" 
          class="btn btn-sm btn-primary text-white font-bold px-4 py-2 rounded-xl shadow-md transition-all"
          :disabled="saveStatus === 'saving'"
        >
          💾 Guardar
        </button>
      </div>
    </template>

    <div class="form-view-container w-full h-full overflow-y-auto px-4 sm:px-6 py-8 pb-24 bg-slate-950">
      <div class="max-w-3xl mx-auto space-y-6">
        <!-- Encabezado principal -->
        <div class="bg-slate-900 border border-slate-700 rounded-2xl p-6 shadow-xl flex flex-col gap-3">
          <div class="flex flex-wrap justify-between items-center gap-3">
            <div>
              <h2 class="text-2xl font-black tracking-tight text-white">Datos de tu Invitación</h2>
              <p class="text-sm text-slate-300 mt-1">
                Edita los textos, fechas y enlaces de tu diseño. El estilo visual y las secciones de la plantilla se conservan automáticamente.
              </p>
            </div>
            <span :class="[
              'badge text-xs font-extrabold px-3.5 py-3 rounded-xl uppercase tracking-wider border',
              deploymentStatus === 'LIVE'
                ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40'
                : deploymentStatus === 'ACTIVE'
                  ? 'bg-indigo-500/15 text-indigo-300 border-indigo-500/40'
                  : 'bg-amber-500/15 text-amber-300 border-amber-500/40'
            ]">
              {{ deploymentStatus === 'LIVE' ? '🟢 En Vivo' : (deploymentStatus === 'ACTIVE' ? '🎨 Plantilla' : '🧪 Borrador') }}
            </span>
          </div>
          <div
            v-if="preservedExtrasLabels.length > 0"
            class="rounded-xl bg-sky-950/60 border border-sky-500/30 px-4 py-2.5 text-xs text-sky-200 flex items-center gap-2"
          >
            <span>🛡️</span>
            <span>
              <strong>Secciones protegidas de la plantilla:</strong> {{ preservedExtrasLabels.join(', ') }} (se mantienen intactas al guardar).
            </span>
          </div>
        </div>

        <div v-if="loading" class="bg-slate-900 border border-slate-700 rounded-2xl flex flex-col items-center justify-center p-14 gap-3 text-slate-200">
          <div class="w-9 h-9 border-4 border-slate-700 border-t-sky-400 rounded-full animate-spin"></div>
          <span class="text-sm font-semibold">Cargando configuración...</span>
        </div>

        <form v-else @submit.prevent="saveAllData" class="space-y-6">
          
          <!-- SECTION 1: COVER -->
          <section class="section-card">
            <div class="section-header">
              <span class="section-icon">🌅</span>
              <div>
                <h3 class="section-title">Portada de la Invitación</h3>
                <p class="section-subtitle">Textos principales y tipografía que ven tus invitados al abrirla.</p>
              </div>
            </div>
            
            <div class="form-group">
              <label>Título de la Invitación</label>
              <input v-model="localConfig.cover.title" type="text" placeholder="Ej: Boda de Ana y Juan" />
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div class="form-group">
                <label>Subtítulo</label>
                <input v-model="localConfig.cover.subtitle" type="text" placeholder="Ej: ¡Te invitamos a celebrar!" />
              </div>

              <div class="form-group">
                <label>Etiqueta Superior</label>
                <input v-model="localConfig.cover.headerLabel" type="text" placeholder="Ej: Nuestra Invitación" />
              </div>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div class="form-group">
                <label>Fecha del Evento</label>
                <input v-model="localConfig.cover.date" type="text" placeholder="Ej: 25 de Diciembre 2026" />
              </div>

              <div class="form-group">
                <label>URL de Imagen de Fondo</label>
                <input v-model="localConfig.cover.coverPhoto" type="url" placeholder="https://..." />
              </div>
            </div>
            
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div class="form-group">
                <label>Color del Título</label>
                <div class="color-picker-wrapper">
                  <input v-model="localConfig.cover.titleColor" type="color" class="color-input" />
                  <span class="color-value font-mono text-sm text-slate-100">{{ localConfig.cover.titleColor }}</span>
                </div>
              </div>

              <div class="form-group">
                <label>Tipo de Letra</label>
                <select v-model="localConfig.cover.fontFamily" class="select-input">
                  <option value="serif">Serif (Por defecto)</option>
                  <option value="'Playfair Display', serif">Playfair Display</option>
                  <option value="'Great Vibes', cursive">Great Vibes (Manuscrita)</option>
                  <option value="'Montserrat', sans-serif">Montserrat (Moderna)</option>
                </select>
              </div>
            </div>
          </section>

          <!-- SECTION 2: RSVP -->
          <section class="section-card">
            <div class="section-header">
              <span class="section-icon">✉️</span>
              <div>
                <h3 class="section-title">Confirmación de Asistencia (RSVP)</h3>
                <p class="section-subtitle">Configura el mensaje de confirmación y el WhatsApp de recepción.</p>
              </div>
            </div>

            <div class="flex items-center justify-between bg-slate-950 p-4 rounded-xl border border-slate-700 gap-4">
              <div class="space-y-1">
                <span class="text-sm font-bold text-white block">Activar confirmación de asistencia</span>
                <p class="text-xs text-slate-300 leading-normal">
                  Si la apagas, el formulario se oculta y no se aceptan nuevas respuestas.
                </p>
              </div>
              <input
                type="checkbox"
                v-model="localConfig.has_rsvp"
                class="switch-input flex-shrink-0"
              />
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div class="form-group">
                <label>Título Sección RSVP</label>
                <input v-model="localConfig.rsvp.title" type="text" placeholder="Ej: Confirma tu Asistencia" />
              </div>

              <div class="form-group">
                <label>WhatsApp de Confirmación</label>
                <input v-model="localConfig.rsvp.whatsappPhone" type="tel" placeholder="Ej. +5215512345678" />
                <p class="text-xs text-slate-400 leading-normal">
                  Número a donde llegarán las confirmaciones directas.
                </p>
              </div>
            </div>

            <div class="form-group">
              <label>Subtítulo RSVP</label>
              <input v-model="localConfig.rsvp.subtitle" type="text" placeholder="Ej: Nos encantaría contar con tu presencia." />
            </div>
          </section>

          <!-- SECTION 3: COUNTDOWN TIMER (Cuenta Regresiva) -->
          <section v-if="localConfig.has_timer" class="section-card">
            <div class="section-header">
              <span class="section-icon">🕰️</span>
              <div>
                <h3 class="section-title">Cuenta Regresiva</h3>
                <p class="section-subtitle">Fecha y hora exacta hacia la que cuenta el reloj.</p>
              </div>
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div class="form-group">
                <label>Título de la Cuenta Regresiva</label>
                <input v-model="localConfig.timer.title" type="text" placeholder="Ej: Cuenta Regresiva" />
              </div>
              <div class="form-group">
                <label>Fecha y Hora del Evento</label>
                <input v-model="localConfig.timer.targetDate" type="datetime-local" class="datetime-input" />
              </div>
            </div>
          </section>

          <!-- SECTION 4: TIMELINE (Cronograma / Itinerario) -->
          <section v-if="localConfig.has_timeline" class="section-card">
            <div class="section-header">
              <span class="section-icon">📅</span>
              <div>
                <h3 class="section-title">Cronograma (Itinerario)</h3>
                <p class="section-subtitle">Agrega los momentos principales de tu evento.</p>
              </div>
            </div>
            <div class="space-y-4">
              <div class="form-group">
                <label>Título de la Sección</label>
                <input v-model="localConfig.timeline.title" type="text" placeholder="Ej: Cronograma del Evento" />
              </div>

              <div v-for="(item, idx) in localConfig.timeline.schedule" :key="idx" class="sub-card space-y-3">
                <div class="flex justify-between items-center">
                  <span class="text-xs font-extrabold uppercase tracking-wider text-sky-300">Evento #{{ idx + 1 }}</span>
                  <button type="button" @click="removeScheduleItem(idx)" class="text-rose-400 hover:text-rose-300 text-xs font-bold cursor-pointer">🗑️ Eliminar</button>
                </div>

                <div class="grid grid-cols-2 gap-3">
                  <div class="form-group">
                    <label>Hora</label>
                    <input v-model="item.time" type="text" placeholder="Ej: 18:00" class="compact-input" />
                  </div>
                  <div class="form-group">
                    <label>Icono (Emoji)</label>
                    <input v-model="item.icon" type="text" placeholder="💍" class="compact-input text-center" />
                  </div>
                </div>

                <div class="form-group">
                  <label>Título del Evento</label>
                  <input v-model="item.title" type="text" placeholder="Ej: Ceremonia de bodas" class="compact-input" />
                </div>

                <div class="form-group">
                  <label>Descripción</label>
                  <textarea v-model="item.description" placeholder="Ej: En la capilla principal..." class="compact-textarea"></textarea>
                </div>
              </div>

              <button type="button" @click="addScheduleItem" class="w-full py-3 border border-dashed border-slate-500 text-slate-200 hover:text-white hover:border-sky-400 hover:bg-slate-800/60 rounded-xl text-xs font-bold transition-all cursor-pointer">
                ➕ Añadir Nuevo Evento
              </button>
            </div>
          </section>

          <!-- SECTION 5: MUSIC (Música de Fondo) -->
          <section v-if="localConfig.has_music || allowedFeatures.background_music" class="section-card">
            <div class="flex items-center justify-between gap-4 border-b border-slate-700 pb-4">
              <div class="flex items-center gap-3">
                <span class="section-icon">🎵</span>
                <div>
                  <h3 class="section-title">Música de Fondo</h3>
                  <p class="section-subtitle">Sube tu canción o pega un enlace MP3 directo.</p>
                </div>
              </div>
              <label class="flex items-center gap-2 text-xs font-bold text-slate-200 cursor-pointer shrink-0">
                <input
                  type="checkbox"
                  v-model="localConfig.has_music"
                  class="toggle toggle-sm toggle-info"
                  @change="syncMusic"
                />
                <span>{{ localConfig.has_music ? 'Activada' : 'Desactivada' }}</span>
              </label>
            </div>

            <div v-if="localConfig.has_music" class="space-y-4">
              <!-- Carga de archivo (Standard y Premium) -->
              <div class="sub-card space-y-3">
                <div class="flex flex-wrap items-center justify-between gap-2">
                  <span class="text-xs font-bold text-amber-300">🎧 Subir canción desde tu dispositivo</span>
                  <span class="text-xs font-mono text-slate-300">MP3 / M4A / AAC · Máx. 15 MB</span>
                </div>

                <label
                  class="flex flex-col items-center justify-center gap-1.5 w-full py-5 px-3 rounded-xl border-2 border-dashed border-slate-600 hover:border-sky-400 bg-slate-900/80 transition-all cursor-pointer text-center"
                  :class="{ 'opacity-60 pointer-events-none': isUploadingAudio }"
                >
                  <span v-if="isUploadingAudio" class="loading loading-spinner loading-sm text-sky-400"></span>
                  <span v-else class="text-xl">⬆️</span>
                  <span class="text-sm font-bold text-slate-100">
                    {{ isUploadingAudio ? 'Subiendo archivo de audio...' : (localConfig.audioUrl ? 'Cambiar archivo de audio' : 'Seleccionar canción (.mp3 / .m4a)') }}
                  </span>
                  <input
                    type="file"
                    accept=".mp3,.m4a,.aac,audio/mpeg,audio/mp4,audio/aac"
                    class="hidden"
                    data-testid="catalog-audio-file-input"
                    :disabled="isUploadingAudio"
                    @change="uploadBackgroundAudio"
                  />
                </label>

                <div
                  v-if="localConfig.audioUrl"
                  class="rounded-xl bg-slate-900 border border-slate-700 p-3.5 space-y-2"
                  data-testid="catalog-active-audio-card"
                >
                  <div class="flex items-center justify-between gap-2">
                    <div class="min-w-0 flex-1">
                      <p class="text-xs font-bold text-white truncate">
                        🎵 {{ localConfig.music?.audioTitle || 'Canción configurada' }}
                      </p>
                      <p class="text-xs text-slate-300 font-mono">
                        {{ localConfig.music?.audioDuration ? `Duración: ${formatAudioTime(localConfig.music.audioDuration)}` : 'Se reproducirá al abrir el sobre' }}
                      </p>
                    </div>
                    <button
                      type="button"
                      class="btn btn-xs bg-rose-500/20 hover:bg-rose-500/35 border-rose-500/40 text-rose-200"
                      data-testid="catalog-remove-audio-btn"
                      @click="removeBackgroundAudio"
                    >
                      🗑️ Quitar
                    </button>
                  </div>
                  <audio
                    v-if="!allowedFeatures.audio_trim"
                    :src="localConfig.audioUrl"
                    controls
                    preload="metadata"
                    class="w-full h-9"
                  ></audio>
                </div>

                <p class="text-xs text-slate-400">
                  Al subir un archivo confirmas contar con los derechos o permiso de uso personal del audio.
                </p>

                <div class="form-group pt-1">
                  <label>O pega una URL directa (MP3)</label>
                  <input 
                    v-model="localConfig.audioUrl" 
                    type="url" 
                    placeholder="https://..." 
                    @input="syncMusic"
                  />
                </div>
              </div>

              <!-- Recorte visual exclusivo Plan Premium -->
              <AudioTrimmer
                v-if="allowedFeatures.audio_trim && localConfig.audioUrl && localConfig.music"
                :audioUrl="localConfig.audioUrl"
                :localFile="uploadedAudioFile"
                v-model:startOffset="localConfig.music.audioStartOffset"
                v-model:endOffset="localConfig.music.audioEndOffset"
                v-model:duration="localConfig.music.audioDuration"
                @change="saveStatus = 'unsaved'"
              />

              <div
                v-else-if="!allowedFeatures.audio_trim"
                class="rounded-xl border border-indigo-400/40 bg-indigo-950/50 p-4 flex items-center justify-between gap-3"
                data-testid="catalog-audio-trim-lock"
              >
                <p class="text-xs text-slate-200 leading-relaxed">
                  ✂️ <strong>Recorte y punto de inicio personalizado:</strong> disponible en el <strong>Plan Premium</strong>. En tu plan actual la canción suena completa desde el inicio.
                </p>
                <span class="badge badge-sm bg-indigo-500/25 text-indigo-200 border-indigo-400/40 shrink-0 font-bold">
                  PREMIUM 👑
                </span>
              </div>
            </div>
          </section>

          <!-- SECCIÓN NUEVA: UBICACIONES Y MAPAS -->
          <section class="section-card">
            <div class="section-header">
              <span class="section-icon">📍</span>
              <div>
                <h3 class="section-title">Ubicaciones del Evento</h3>
                <p class="section-subtitle">Lugares y enlaces directos a Google Maps para tus invitados.</p>
              </div>
            </div>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
              <!-- Ceremonia -->
              <div class="sub-card space-y-3">
                <span class="text-xs font-extrabold uppercase tracking-wider text-amber-300 block">⛪ Ceremonia Religiosa / Civil</span>
                <div class="form-group">
                  <label>Nombre del Lugar</label>
                  <input v-model="localConfig.locations.ceremonyName" type="text" placeholder="Ej: Parroquia de Santa María" />
                </div>
                <div class="form-group">
                  <label>Enlace de Google Maps</label>
                  <input v-model="localConfig.locations.ceremonyMapsUrl" type="url" placeholder="https://maps.google.com/..." />
                </div>
              </div>

              <!-- Recepción -->
              <div class="sub-card space-y-3">
                <span class="text-xs font-extrabold uppercase tracking-wider text-amber-300 block">🥂 Recepción / Fiesta</span>
                <div class="form-group">
                  <label>Nombre del Salón / Jardín</label>
                  <input v-model="localConfig.locations.receptionName" type="text" placeholder="Ej: Jardín de Eventos Los Pinos" />
                </div>
                <div class="form-group">
                  <label>Enlace de Google Maps</label>
                  <input v-model="localConfig.locations.receptionMapsUrl" type="url" placeholder="https://maps.google.com/..." />
                </div>
              </div>
            </div>
          </section>

          <!-- SECCIÓN NUEVA: MESA DE REGALOS -->
          <section class="section-card">
            <div class="section-header">
              <span class="section-icon">🎁</span>
              <div>
                <h3 class="section-title">Mesa de Regalos</h3>
                <p class="section-subtitle">Datos bancarios opcionales y enlaces a mesas en tiendas.</p>
              </div>
            </div>
            <div class="space-y-4">
              <div class="sub-card space-y-3">
                <span class="text-xs font-extrabold uppercase tracking-wider text-amber-300 block">🏦 Datos de Depósito / Transferencia</span>
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div class="form-group">
                    <label>Nombre del Banco</label>
                    <input v-model="localConfig.gifts.bankName" type="text" placeholder="Ej: BBVA" />
                  </div>
                  <div class="form-group">
                    <label>Titular de la Cuenta</label>
                    <input v-model="localConfig.gifts.bankOwner" type="text" placeholder="Ej: Pedro Pérez" />
                  </div>
                </div>
                <div class="form-group">
                  <label>Cuenta CLABE (18 dígitos)</label>
                  <input v-model="localConfig.gifts.clabe" type="text" placeholder="Ej: 012180000000000000" maxlength="18" />
                </div>
              </div>

              <div class="sub-card space-y-3">
                <span class="text-xs font-extrabold uppercase tracking-wider text-amber-300 block">🛍️ Enlaces de Mesas Externas</span>
                <div class="form-group">
                  <label>Mesa de Regalos 1 (Amazon, Liverpool, etc.)</label>
                  <input v-model="localConfig.gifts.registryUrl1" type="url" placeholder="https://www.amazon.com.mx/baby-reg/..." />
                </div>
                <div class="form-group">
                  <label>Mesa de Regalos 2 (Opcional)</label>
                  <input v-model="localConfig.gifts.registryUrl2" type="url" placeholder="https://mesaderegalos.liverpool.com.mx/..." />
                </div>
              </div>
            </div>
          </section>

          <!-- SECCIÓN NUEVA: CÓDIGO DE VESTIMENTA -->
          <section class="section-card">
            <div class="section-header">
              <span class="section-icon">👗</span>
              <div>
                <h3 class="section-title">Código de Vestimenta (Dress Code)</h3>
                <p class="section-subtitle">Indica el estilo sugerido para los asistentes.</p>
              </div>
            </div>
            <div class="flex items-center justify-between bg-slate-950 p-4 rounded-xl border border-slate-700 gap-4">
              <div class="space-y-1">
                <span class="text-sm font-bold text-white block">Mostrar Código de Vestimenta</span>
                <p class="text-xs text-slate-300 leading-normal">
                  Activa esta sección en la invitación para sugerir la vestimenta.
                </p>
              </div>
              <input 
                type="checkbox" 
                v-model="localConfig.has_dress_code" 
                class="switch-input flex-shrink-0"
              />
            </div>
            <div :class="{ 'opacity-40 pointer-events-none': !localConfig.has_dress_code }" class="space-y-4 transition-opacity">
              <div class="form-group">
                <label>Tipo de Código de Vestimenta</label>
                <select v-model="localConfig.dressCode.type" class="select-input">
                  <option value="FORMAL">Formal</option>
                  <option value="ETIQUETA">Etiqueta (Gala)</option>
                  <option value="COCKTAIL">Cóctel</option>
                  <option value="GUAYABERA">Guayabera / Clima Cálido</option>
                  <option value="CASUAL">Casual</option>
                  <option value="PLAYA">Playa</option>
                </select>
              </div>
              <div class="form-group">
                <label>Especificaciones / Detalles Adicionales</label>
                <textarea v-model="localConfig.dressCode.details" placeholder="Ej: Traje oscuro caballeros y vestido largo damas..." class="compact-textarea"></textarea>
              </div>
            </div>
          </section>

          <!-- SECTION 6: SEO y Redes Sociales (Open Graph) -->
          <section class="section-card">
            <div class="flex flex-wrap items-center justify-between gap-3 border-b border-slate-700 pb-4">
              <div class="flex items-center gap-3">
                <span class="section-icon">⚙️</span>
                <div>
                  <h3 class="section-title">Vista en Redes Sociales (Open Graph)</h3>
                  <p class="section-subtitle">Así se verá el enlace al compartirlo por WhatsApp o Facebook.</p>
                </div>
              </div>
              <span
                v-if="!allowedFeatures.custom_og"
                class="text-[11px] font-black uppercase tracking-wider px-2.5 py-1 rounded-full bg-amber-500/20 text-amber-200 border border-amber-400/30"
              >
                {{ allowedFeatures.og_framing ? 'TEXTOS PREMIUM 👑' : 'DESDE STANDARD' }}
              </span>
            </div>

            <SocialPreviewCard
              v-model:framing="localConfig.og_framing"
              :og-title="localConfig.og_title"
              :og-description="localConfig.og_description"
              :og-image="localConfig.og_image"
              :cover-title="localConfig.cover.title"
              :cover-subtitle="localConfig.cover.subtitle"
              :cover-date="localConfig.cover.date"
              :cover-image="localConfig.cover.posterUrl || localConfig.cover.coverPhoto"
              :slug="deploymentSlug"
              :status="deploymentStatus"
              :is-paid="deploymentIsPaid"
              :allow-framing="allowedFeatures.og_framing"
              :allow-custom-og="allowedFeatures.custom_og"
            />

            <div
              v-if="!allowedFeatures.custom_og"
              data-testid="catalog-og-lock"
              class="p-4 rounded-xl bg-slate-950 border border-amber-500/40 text-xs text-slate-200 space-y-1.5"
            >
              <p class="font-bold text-amber-300">🔒 Personalización manual de textos e imagen disponible en Plan Premium</p>
              <p class="text-slate-300 leading-relaxed">
                {{ allowedFeatures.og_framing
                  ? 'Con tu plan Standard ya puedes ajustar el estilo y encuadre de tu portada arriba. En Premium podrás además personalizar título, descripción e imagen dedicada.'
                  : 'En plan Básico se muestra el banner oficial de Invitazyon. Desde Standard podrás usar y encuadrar tu portada en WhatsApp.' }}
              </p>
            </div>

            <div v-else class="space-y-4" data-testid="catalog-og-fields">
              <div class="form-group">
                <label>Título para Redes Sociales (og_title)</label>
                <input v-model="localConfig.og_title" type="text" placeholder="Ej: ¡Estás invitado a nuestra boda!" />
              </div>

              <div class="form-group">
                <label>Descripción para Redes Sociales (og_description)</label>
                <input v-model="localConfig.og_description" type="text" placeholder="Ej: Acompáñanos este 25 de diciembre..." />
              </div>

              <div class="form-group">
                <label>Imagen para Redes (og_image)</label>
                <div class="flex flex-col gap-2.5">
                  <input v-model="localConfig.og_image" type="url" placeholder="https://..." />
                  <div class="flex items-center gap-2">
                    <input
                      type="file"
                      accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
                      data-testid="catalog-og-file-input"
                      @change="uploadOgImage"
                      class="file-input file-input-bordered file-input-sm w-full max-w-sm bg-slate-950 border-slate-600 text-slate-100"
                      :disabled="isUploadingOg"
                    />
                    <span v-if="isUploadingOg" class="loading loading-spinner loading-sm text-primary"></span>
                  </div>
                </div>
                <span class="text-xs text-slate-400">JPG, PNG o WebP. Se optimiza automáticamente a 1200×630 (&lt;220 KB) para WhatsApp.</span>
              </div>
            </div>
          </section>

          <!-- SECTION 8: COMPLETION STATUS (Client A completion checker) -->
          <section class="section-card border-emerald-500/30">
            <div class="section-header border-emerald-500/20">
              <span class="section-icon bg-emerald-500/15 text-emerald-300 border-emerald-500/30">✓</span>
              <div>
                <h3 class="section-title text-emerald-300">Finalización de Edición</h3>
                <p class="section-subtitle">Protege tus datos cuando hayas terminado de llenar el formulario.</p>
              </div>
            </div>
            <div class="flex items-center justify-between bg-slate-950 p-4 rounded-xl border border-emerald-500/30 gap-4">
              <div class="space-y-1">
                <span class="text-sm font-bold text-white block">Marcar como Edición Completada</span>
                <p class="text-xs text-slate-300 leading-normal">
                  Al marcar la edición como completada, se protege tu invitación frente a cambios accidentales. Podrás reactivarlo si es necesario.
                </p>
              </div>
              <input 
                type="checkbox" 
                v-model="localConfig.is_catalog_complete" 
                class="switch-input flex-shrink-0"
              />
            </div>

            <!-- Form Actions Footer -->
            <div class="pt-4 border-t border-slate-700 flex flex-wrap justify-end gap-3">
              <button 
                type="button" 
                @click="router.push('/dashboard')" 
                class="btn btn-outline border-slate-600 text-slate-200 hover:bg-slate-800 hover:border-slate-500 hover:text-white font-bold rounded-xl px-6 text-sm"
              >
                Cancelar
              </button>
              <button 
                type="submit" 
                class="btn btn-primary rounded-xl px-8 font-black text-sm shadow-lg"
                :disabled="saveStatus === 'saving'"
              >
                {{ saveStatus === 'saving' ? 'Guardando...' : '💾 Guardar Cambios' }}
              </button>
            </div>
          </section>

        </form>
      </div>
    </div>

    <!-- Modal de Upgrade (Glassmorphism) -->
    <UpgradeModal 
      v-if="showUpgradeModal" 
      @close="showUpgradeModal = false" 
      @select-tier="handleTierSelection" 
    />
  </BuilderLayout>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useToast } from 'vue-toastification';
import BuilderLayout from '@/layouts/BuilderLayout.vue';
import AudioTrimmer from '@/modules/builder/components/AudioTrimmer.vue';
import SocialPreviewCard from '@/modules/builder/components/SocialPreviewCard.vue';
import { builderService } from '@/modules/builder/services/builderService';
import { isDeploymentMediaUrl, formatAudioTime } from '@/modules/builder/utils/mediaUrl';
import { useAuthStore } from '@/modules/auth/store/auth';

const route = useRoute();
const router = useRouter();
const toast = useToast();
const deploymentId = route.params.id;

const loading = ref(true);
const saveStatus = ref('saved'); // 'saved', 'unsaved', 'saving', 'error'
const showUpgradeModal = ref(false);
const rawCustomData = ref({});

const preservedExtrasLabels = computed(() => {
  const raw = rawCustomData.value || {};
  const labels = [];
  const blocks = Array.isArray(raw.blocks) ? raw.blocks : [];
  if (raw.has_photo_carousel || blocks.some(b => b.id === 'photo_carousel' && b.visible !== false)) {
    labels.push('Galería de fotos');
  }
  if (blocks.some(b => b.id?.startsWith('protocol_words_') && b.visible !== false)) {
    labels.push('Palabras protocolares');
  }
  if (blocks.some(b => (b.id?.startsWith('invitation_text_') || b.id === 'invitation_text') && b.visible !== false)) {
    labels.push('Pensamientos');
  }
  if (raw.envelope_type || raw.envelope) {
    labels.push('Sobre interactivo');
  }
  if (raw.cover?.mediaType === 'video' || raw.cover?.videoUrl) {
    labels.push('Video de portada');
  }
  return labels;
});

const cloneDeep = (value) => {
  if (value === undefined) return undefined;
  return JSON.parse(JSON.stringify(value));
};

const inferStoreName = (url, fallback) => {
  if (!url) return fallback;
  const lower = url.toLowerCase();
  if (lower.includes('amazon')) return 'Amazon';
  if (lower.includes('liverpool')) return 'Liverpool';
  if (lower.includes('palacio')) return 'El Palacio de Hierro';
  if (lower.includes('sears')) return 'Sears';
  if (lower.includes('mercadolibre')) return 'Mercado Libre';
  return fallback;
};

const deploymentStatus = ref('DRAFT');
const deploymentSlug = ref('');
const deploymentIsPaid = ref(false);
const isUploadingAudio = ref(false);
const isUploadingOg = ref(false);
const uploadedAudioFile = ref(null);
const allowedFeatures = ref({
  background_music: false,
  custom_audio_url: false,
  audio_trim: false,
  og_framing: false,
  custom_og: false
});

let authStore = null;
try {
  authStore = useAuthStore();
} catch {
  // Fail-safe en entornos de pruebas unitarias sin Pinia
}

const localConfig = ref({
  cover: {
    title: '',
    subtitle: '',
    date: '',
    coverPhoto: '',
    titleColor: '#ffffff',
    headerLabel: 'Nuestra Invitación',
    fontFamily: 'serif'
  },
  rsvp: {
    bgColor: '#f8fafc',
    btnColor: '#3b82f6',
    title: 'Confirma tu Asistencia',
    subtitle: 'Nos encantaría contar con tu presencia.',
    whatsappPhone: ''
  },
  has_rsvp: true,
  has_timer: false,
  timer: {
    title: 'Cuenta Regresiva',
    targetDate: '2026-12-25T18:00:00'
  },
  has_timeline: false,
  timeline: {
    title: 'Cronograma del Evento',
    schedule: [
      { time: '17:00', title: 'Ceremonia de Boda', description: 'Bajo el gran árbol del jardín principal.', icon: '💍' },
      { time: '18:30', title: 'Cóctel de Bienvenida', description: 'Bebidas selectas y bocadillos en la terraza.', icon: '🥂' }
    ]
  },
  has_music: false,
  audioUrl: '',
  music: {
    audioUrl: '',
    has_music: false,
    audioTitle: '',
    audioDuration: 0,
    audioStartOffset: 0,
    audioEndOffset: null
  },
  theme: {
    hue: 38,
    saturation: '80%',
    lightness: '50%'
  },
  og_title: '',
  og_description: '',
  og_image: '',
  og_framing: {
    mode: 'auto',
    x: 50,
    y: 50,
    zoom: 100
  },
  envelope_type: null,
  envelope: null,
  is_catalog_complete: false,
  
  // Estructuras de datos para bodas
  locations: {
    ceremonyName: '',
    ceremonyMapsUrl: '',
    receptionName: '',
    receptionMapsUrl: ''
  },
  gifts: {
    bankName: '',
    bankOwner: '',
    clabe: '',
    registryUrl1: '',
    registryUrl2: ''
  },
  has_dress_code: false,
  dressCode: {
    type: 'FORMAL',
    details: ''
  }
});

// Acciones removidas ya que no hay modales de upgrade en el formulario del cliente final

const syncMusic = () => {
  if (!localConfig.value.music) {
    localConfig.value.music = {};
  }
  localConfig.value.music.has_music = localConfig.value.has_music;
  localConfig.value.music.audioUrl = localConfig.value.audioUrl;
  uploadedAudioFile.value = null;
  if (!localConfig.value.audioUrl) {
    localConfig.value.music.audioTitle = '';
    localConfig.value.music.audioDuration = 0;
    localConfig.value.music.audioStartOffset = 0;
    localConfig.value.music.audioEndOffset = null;
  }
  saveStatus.value = 'unsaved';
};

const ALLOWED_AUDIO_EXTS = ['mp3', 'm4a', 'aac'];
const MAX_AUDIO_BYTES = 15 * 1024 * 1024; // 15 MB

const uploadBackgroundAudio = async (event) => {
  const file = event.target?.files?.[0];
  if (!file) return;

  const ext = file.name.includes('.') ? file.name.split('.').pop().toLowerCase() : '';
  if (!ALLOWED_AUDIO_EXTS.includes(ext)) {
    toast.error('Formato no compatible. Sube un archivo .mp3, .m4a o .aac.');
    event.target.value = '';
    return;
  }
  if (file.size > MAX_AUDIO_BYTES) {
    toast.error('El archivo de audio supera el límite máximo de 15 MB.');
    event.target.value = '';
    return;
  }

  isUploadingAudio.value = true;
  try {
    const previousUrl = localConfig.value.audioUrl || localConfig.value.music?.audioUrl;
    if (isDeploymentMediaUrl(previousUrl, deploymentSlug.value)) {
      try {
        await builderService.deleteMedia(deploymentId, previousUrl);
      } catch (e) {}
    }

    const formData = new FormData();
    formData.append('file', file);
    formData.append('media_type', 'audio');

    const response = await builderService.uploadMedia(deploymentId, formData);
    if (response.data && response.data.url) {
      localConfig.value.has_music = true;
      localConfig.value.audioUrl = response.data.url;
      if (!localConfig.value.music) {
        localConfig.value.music = {};
      }
      localConfig.value.music.has_music = true;
      localConfig.value.music.audioUrl = response.data.url;
      localConfig.value.music.audioTitle = response.data.filename || file.name;
      localConfig.value.music.audioDuration = 0;
      localConfig.value.music.audioStartOffset = 0;
      localConfig.value.music.audioEndOffset = null;
      uploadedAudioFile.value = file;
      saveStatus.value = 'unsaved';
      toast.success('¡Canción subida exitosamente!');
    }
  } catch (error) {
    toast.error(error.response?.data?.error || 'No se pudo subir el archivo de audio.');
  } finally {
    isUploadingAudio.value = false;
    if (event.target) event.target.value = '';
  }
};

const removeBackgroundAudio = async () => {
  const currentUrl = localConfig.value.audioUrl || localConfig.value.music?.audioUrl;
  if (isDeploymentMediaUrl(currentUrl, deploymentSlug.value)) {
    try {
      await builderService.deleteMedia(deploymentId, currentUrl);
    } catch (e) {}
  }

  localConfig.value.audioUrl = '';
  uploadedAudioFile.value = null;
  if (!localConfig.value.music) {
    localConfig.value.music = {};
  }
  localConfig.value.music.audioUrl = '';
  localConfig.value.music.audioTitle = '';
  localConfig.value.music.audioDuration = 0;
  localConfig.value.music.audioStartOffset = 0;
  localConfig.value.music.audioEndOffset = null;
  saveStatus.value = 'unsaved';
};

const ALLOWED_OG_IMAGE_EXTS = ['jpg', 'jpeg', 'png', 'webp'];
const MAX_OG_IMAGE_BYTES = 15 * 1024 * 1024;

const uploadOgImage = async (event) => {
  const file = event.target?.files?.[0];
  if (!file) return;

  const ext = file.name.includes('.') ? file.name.split('.').pop().toLowerCase() : '';
  if (!ALLOWED_OG_IMAGE_EXTS.includes(ext)) {
    toast.error('Formato no compatible para redes sociales. Sube un archivo .jpg, .png o .webp.');
    event.target.value = '';
    return;
  }
  if (file.size > MAX_OG_IMAGE_BYTES) {
    toast.error('La imagen supera el límite máximo de 15 MB.');
    event.target.value = '';
    return;
  }

  isUploadingOg.value = true;
  try {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('media_type', 'og_image');
    const response = await builderService.uploadMedia(deploymentId, formData);
    if (response.data && response.data.url) {
      localConfig.value.og_image = response.data.url;
      saveStatus.value = 'unsaved';
      toast.success('¡Imagen OG subida exitosamente!');
    }
  } catch (error) {
    toast.error(error.response?.data?.error || 'No se pudo subir la imagen para redes.');
  } finally {
    isUploadingOg.value = false;
    if (event.target) event.target.value = '';
  }
};

const addScheduleItem = () => {
  if (!localConfig.value.timeline.schedule) {
    localConfig.value.timeline.schedule = [];
  }
  localConfig.value.timeline.schedule.push({
    time: '18:00',
    title: 'Nuevo Evento',
    description: 'Descripción del evento.',
    icon: '✨'
  });
  saveStatus.value = 'unsaved';
};

const removeScheduleItem = (idx) => {
  localConfig.value.timeline.schedule.splice(idx, 1);
  saveStatus.value = 'unsaved';
};

const loadData = async () => {
  loading.value = true;
  try {
    const res = await builderService.getDeployment(deploymentId);
    if (res.data) {
      deploymentStatus.value = res.data.status || 'DRAFT';
      deploymentSlug.value = res.data.slug || '';
      deploymentIsPaid.value = Boolean(res.data.is_paid);

      const role = authStore?.role || null;
      if (['ADMIN', 'DESIGNER'].includes(role)) {
        allowedFeatures.value = {
          background_music: true,
          custom_audio_url: true,
          audio_trim: true,
          og_framing: true,
          custom_og: true
        };
      } else if (res.data.allowed_features) {
        allowedFeatures.value = {
          ...allowedFeatures.value,
          ...res.data.allowed_features
        };
      }
      
      const custom = res.data.custom_data;
      rawCustomData.value = custom && typeof custom === 'object' ? cloneDeep(custom) : {};

      if (custom && Object.keys(custom).length > 0) {
        localConfig.value.cover = { ...localConfig.value.cover, ...(cloneDeep(custom.cover) || {}) };
        localConfig.value.rsvp = { ...localConfig.value.rsvp, ...(cloneDeep(custom.rsvp) || {}) };
        
        if (custom.timer) {
          localConfig.value.timer = { ...localConfig.value.timer, ...cloneDeep(custom.timer) };
        }
        if (custom.timeline) {
          localConfig.value.timeline = { ...localConfig.value.timeline, ...cloneDeep(custom.timeline) };
        }
        if (custom.music) {
          localConfig.value.music = { ...localConfig.value.music, ...cloneDeep(custom.music) };
        }
        if (custom.theme && typeof custom.theme === 'object' && !Array.isArray(custom.theme)) {
          localConfig.value.theme = { ...localConfig.value.theme, ...cloneDeep(custom.theme) };
        }

        // Hidratar locations desde custom.locations y, si faltan datos, desde custom.locationsList
        const legacyLocations = custom.locations && typeof custom.locations === 'object'
          ? cloneDeep(custom.locations)
          : {};
        const locationsList = Array.isArray(custom.locationsList) ? custom.locationsList : [];
        const firstLoc = locationsList[0] || {};
        const secondLoc = locationsList[1] || {};
        if (custom.locations || locationsList.length > 0) {
          localConfig.value.locations = {
            ...localConfig.value.locations,
            ...legacyLocations,
            ceremonyName: legacyLocations.ceremonyName || firstLoc.venueName || firstLoc.title || '',
            ceremonyMapsUrl: legacyLocations.ceremonyMapsUrl || firstLoc.googleMapsUrl || '',
            receptionName: legacyLocations.receptionName || secondLoc.venueName || secondLoc.title || '',
            receptionMapsUrl: legacyLocations.receptionMapsUrl || secondLoc.googleMapsUrl || ''
          };
        }

        // Hidratar gifts desde custom.gifts y/o custom.gift_table (bank_accounts[0] y gift_registries[0..1])
        const legacyGifts = custom.gifts && typeof custom.gifts === 'object'
          ? cloneDeep(custom.gifts)
          : {};
        const giftTable = custom.gift_table && typeof custom.gift_table === 'object' ? custom.gift_table : null;
        const primaryBank = Array.isArray(giftTable?.bank_accounts) ? giftTable.bank_accounts[0] || {} : {};
        const giftRegistries = Array.isArray(giftTable?.gift_registries) ? giftTable.gift_registries : [];
        if (custom.gifts || giftTable) {
          localConfig.value.gifts = {
            ...localConfig.value.gifts,
            ...legacyGifts,
            bankName: legacyGifts.bankName || primaryBank.bank || '',
            bankOwner: legacyGifts.bankOwner || primaryBank.holder || '',
            clabe: legacyGifts.clabe || primaryBank.clabe || '',
            registryUrl1: legacyGifts.registryUrl1 || giftRegistries[0]?.url || '',
            registryUrl2: legacyGifts.registryUrl2 || giftRegistries[1]?.url || ''
          };
        }

        if (custom.dressCode) {
          localConfig.value.dressCode = { ...localConfig.value.dressCode, ...cloneDeep(custom.dressCode) };
        }
        
        localConfig.value.has_timer = custom.has_timer ?? false;
        localConfig.value.has_timeline = custom.has_timeline ?? false;
        localConfig.value.has_music = custom.has_music ?? false;
        localConfig.value.has_dress_code = custom.has_dress_code ?? false;
        localConfig.value.has_rsvp = custom.has_rsvp ?? !custom.hide_rsvp;
        localConfig.value.audioUrl = custom.audioUrl ?? custom.music?.audioUrl ?? '';
        localConfig.value.og_title = custom.og_title ?? '';
        localConfig.value.og_description = custom.og_description ?? '';
        localConfig.value.og_image = custom.og_image ?? '';
        if (custom.og_framing && typeof custom.og_framing === 'object') {
          localConfig.value.og_framing = {
            mode: custom.og_framing.mode || 'auto',
            x: custom.og_framing.x ?? 50,
            y: custom.og_framing.y ?? 50,
            zoom: custom.og_framing.zoom ?? 100
          };
        }
        localConfig.value.envelope_type = custom.envelope_type ?? null;
        localConfig.value.envelope = custom.envelope !== undefined
          ? cloneDeep(custom.envelope)
          : (custom.envelope_type ?? null);
        localConfig.value.is_catalog_complete = custom.is_catalog_complete ?? false;
      }
    }
  } catch (error) {
    toast.error('Error al cargar la invitación');
  } finally {
    loading.value = false;
  }
};

const buildSavePayload = () => {
  const base = rawCustomData.value && typeof rawCustomData.value === 'object'
    ? cloneDeep(rawCustomData.value)
    : {};
  const form = cloneDeep(localConfig.value);

  const mergedPayload = {
    ...base,
    ...form,
    cover: { ...(base.cover || {}), ...(form.cover || {}) },
    rsvp: { ...(base.rsvp || {}), ...(form.rsvp || {}) },
    timer: { ...(base.timer || {}), ...(form.timer || {}) },
    timeline: { ...(base.timeline || {}), ...(form.timeline || {}) },
    music: { ...(base.music || {}), ...(form.music || {}) },
    theme: { ...(base.theme || {}), ...(form.theme || {}) },
    og_framing: { ...(base.og_framing || {}), ...(form.og_framing || {}) },
    locations: { ...(base.locations || {}), ...(form.locations || {}) },
    gifts: { ...(base.gifts || {}), ...(form.gifts || {}) },
    dressCode: { ...(base.dressCode || {}), ...(form.dressCode || {}) },
    envelope_type: form.envelope_type !== undefined ? form.envelope_type : (base.envelope_type ?? null),
    envelope: form.envelope !== null && form.envelope !== undefined
      ? form.envelope
      : (base.envelope !== undefined ? base.envelope : null)
  };

  if ('hide_rsvp' in base) {
    mergedPayload.hide_rsvp = !mergedPayload.has_rsvp;
  }

  // Sincronizar gifts -> gift_table preservando bloque/entradas existentes
  const gifts = mergedPayload.gifts || {};
  const hasBankInput = Boolean(gifts.bankName || gifts.bankOwner || gifts.clabe);
  const hasRegistry1 = Boolean(gifts.registryUrl1);
  const hasRegistry2 = Boolean(gifts.registryUrl2);
  const hasAnyGiftInput = hasBankInput || hasRegistry1 || hasRegistry2;
  const hasExistingGiftTable = Boolean(base.gift_table && typeof base.gift_table === 'object');

  if (hasAnyGiftInput || hasExistingGiftTable) {
    const existingGiftTable = hasExistingGiftTable ? cloneDeep(base.gift_table) : {};
    const bankAccounts = Array.isArray(existingGiftTable.bank_accounts)
      ? cloneDeep(existingGiftTable.bank_accounts)
      : [];
    const giftRegistries = Array.isArray(existingGiftTable.gift_registries)
      ? cloneDeep(existingGiftTable.gift_registries)
      : [];

    if (hasBankInput) {
      const existingBank0 = bankAccounts[0] || {};
      bankAccounts[0] = {
        ...existingBank0,
        bank: gifts.bankName || '',
        holder: gifts.bankOwner || '',
        clabe: gifts.clabe || ''
      };
    }

    if (hasRegistry1) {
      const existingReg0 = giftRegistries[0] || {};
      giftRegistries[0] = {
        ...existingReg0,
        store: existingReg0.store || inferStoreName(gifts.registryUrl1, 'Mesa de Regalos 1'),
        event_id: existingReg0.event_id || '',
        url: gifts.registryUrl1
      };
    }

    if (hasRegistry2) {
      const targetIdx = hasRegistry1 || giftRegistries.length > 0 ? 1 : 0;
      const existingReg1 = giftRegistries[targetIdx] || {};
      giftRegistries[targetIdx] = {
        ...existingReg1,
        store: existingReg1.store || inferStoreName(gifts.registryUrl2, 'Mesa de Regalos 2'),
        event_id: existingReg1.event_id || '',
        url: gifts.registryUrl2
      };
    }

    mergedPayload.gift_table = {
      title: 'Mesa de Regalos',
      description: 'Tu presencia es nuestro mejor regalo, pero si deseas tener un detalle con nosotros...',
      icon: '🎁',
      ...existingGiftTable,
      bank_accounts: bankAccounts,
      gift_registries: giftRegistries
    };
    mergedPayload.has_gift_table = hasAnyGiftInput
      ? true
      : (base.has_gift_table ?? false);
  }

  // Sincronizar locations -> locationsList sin destruir entradas adicionales (> 2)
  const locs = mergedPayload.locations || {};
  const hasCeremonyInput = Boolean(locs.ceremonyName || locs.ceremonyMapsUrl);
  const hasReceptionInput = Boolean(locs.receptionName || locs.receptionMapsUrl);
  const hasAnyLocationInput = hasCeremonyInput || hasReceptionInput;
  const hasExistingLocationsList = Array.isArray(base.locationsList) && base.locationsList.length > 0;

  if (hasAnyLocationInput || hasExistingLocationsList) {
    const nextLocationsList = Array.isArray(base.locationsList)
      ? cloneDeep(base.locationsList)
      : [];

    if (hasCeremonyInput) {
      const existingLoc0 = nextLocationsList[0] || {};
      nextLocationsList[0] = {
        ...existingLoc0,
        id: existingLoc0.id || 'catalog_ceremony',
        isActive: existingLoc0.isActive ?? true,
        title: existingLoc0.title || '⛪ Ceremonia',
        address: existingLoc0.address ?? '',
        zoom: existingLoc0.zoom ?? 14,
        venueName: locs.ceremonyName || '',
        googleMapsUrl: locs.ceremonyMapsUrl || ''
      };
    }

    if (hasReceptionInput) {
      const targetIdx = hasCeremonyInput || nextLocationsList.length > 0 ? 1 : 0;
      const existingLoc1 = nextLocationsList[targetIdx] || {};
      nextLocationsList[targetIdx] = {
        ...existingLoc1,
        id: existingLoc1.id || 'catalog_reception',
        isActive: existingLoc1.isActive ?? true,
        title: existingLoc1.title || '🥂 Recepción / Fiesta',
        address: existingLoc1.address ?? '',
        zoom: existingLoc1.zoom ?? 14,
        venueName: locs.receptionName || '',
        googleMapsUrl: locs.receptionMapsUrl || ''
      };
    }

    mergedPayload.locationsList = nextLocationsList;
    if (hasAnyLocationInput) {
      mergedPayload.has_location = true;
    } else if (base.has_location !== undefined) {
      mergedPayload.has_location = base.has_location;
    }
  }

  return mergedPayload;
};

const saveAllData = async () => {
  saveStatus.value = 'saving';
  try {
    const payload = buildSavePayload();
    await builderService.saveCustomData(deploymentId, payload);
    rawCustomData.value = cloneDeep(payload);
    saveStatus.value = 'saved';
    toast.success('¡Cambios guardados con éxito!');
  } catch (error) {
    saveStatus.value = 'error';
    toast.error('No se pudieron guardar los cambios.');
  }
};

const openLiveDemo = () => {
  if (deploymentSlug.value) {
    window.open(`/i/${deploymentSlug.value}`, '_blank');
  }
};

onMounted(() => {
  loadData();
});
</script>

<style scoped>
.form-view-container {
  color-scheme: dark;
}

.section-card {
  background-color: #0f172a;
  border: 1px solid #334155;
  border-radius: 1.25rem;
  padding: 1.5rem;
  box-shadow: 0 12px 28px rgba(0, 0, 0, 0.35);
  display: flex;
  flex-direction: column;
  gap: 1.15rem;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding-bottom: 0.9rem;
  border-bottom: 1px solid #1e293b;
}

.section-icon {
  width: 2.35rem;
  height: 2.35rem;
  border-radius: 0.75rem;
  background-color: rgba(56, 189, 248, 0.12);
  border: 1px solid rgba(56, 189, 248, 0.3);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.1rem;
  flex-shrink: 0;
}

.section-title {
  font-size: 0.95rem;
  font-weight: 800;
  letter-spacing: 0.03em;
  text-transform: uppercase;
  color: #f8fafc;
}

.section-subtitle {
  font-size: 0.78rem;
  color: #94a3b8;
  margin-top: 0.1rem;
}

.sub-card {
  background-color: #020617;
  border: 1px solid #334155;
  border-radius: 1rem;
  padding: 1rem;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.form-group label {
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0.03em;
  color: #e2e8f0;
}

.form-group input[type="text"],
.form-group input[type="url"],
.form-group input[type="tel"],
.form-group input[type="datetime-local"] {
  background-color: #020617;
  border: 1.5px solid #475569;
  color: #f8fafc;
  padding: 0.7rem 0.95rem;
  border-radius: 0.75rem;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
  font-size: 0.9rem;
  width: 100%;
  color-scheme: dark;
}

.form-group input::placeholder,
.compact-input::placeholder,
.compact-textarea::placeholder {
  color: #94a3b8;
  opacity: 1;
}

.form-group input:hover,
.select-input:hover,
.compact-input:hover,
.compact-textarea:hover {
  border-color: #64748b;
}

.form-group input:focus,
.select-input:focus,
.compact-input:focus,
.compact-textarea:focus {
  outline: none;
  border-color: #38bdf8;
  box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.2);
}

.select-input {
  background-color: #020617;
  border: 1.5px solid #475569;
  color: #f8fafc;
  padding: 0.7rem 0.95rem;
  border-radius: 0.75rem;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
  font-size: 0.9rem;
  width: 100%;
  color-scheme: dark;
}

.select-input option {
  background-color: #0f172a;
  color: #f8fafc;
}

.color-picker-wrapper {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  background-color: #020617;
  padding: 0.5rem 0.85rem;
  border-radius: 0.75rem;
  border: 1.5px solid #475569;
  min-height: 44px;
}

.color-input {
  -webkit-appearance: none;
  appearance: none;
  width: 28px;
  height: 28px;
  background-color: transparent;
  border: none;
  cursor: pointer;
}

.color-input::-webkit-color-swatch {
  border-radius: 50%;
  border: 2px solid #94a3b8;
}

.switch-input {
  appearance: none;
  background-color: #475569;
  width: 40px;
  height: 22px;
  border-radius: 11px;
  position: relative;
  outline: none;
  cursor: pointer;
  transition: background-color 0.2s ease;
}

.switch-input:checked {
  background-color: #38bdf8;
}

.switch-input::before {
  content: '';
  position: absolute;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background-color: #ffffff;
  top: 3px;
  left: 3px;
  transition: transform 0.2s ease;
}

.switch-input:checked::before {
  transform: translateX(18px);
}

.switch-input:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.compact-input {
  background-color: #0f172a;
  border: 1.5px solid #475569 !important;
  color: #f8fafc;
  padding: 0.65rem 0.85rem !important;
  border-radius: 0.7rem !important;
  font-size: 0.875rem !important;
  width: 100%;
  color-scheme: dark;
}

.compact-textarea {
  background-color: #020617;
  border: 1.5px solid #475569;
  color: #f8fafc;
  padding: 0.7rem 0.9rem;
  border-radius: 0.75rem;
  font-size: 0.875rem;
  width: 100%;
  min-height: 76px;
  resize: vertical;
  color-scheme: dark;
}
</style>
