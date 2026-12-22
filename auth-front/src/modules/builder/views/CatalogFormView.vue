<template>
  <BuilderLayout>
    <template #actions>
      <div class="save-status-container flex items-center gap-4">
        <span v-if="saveStatus === 'saved'" class="status-indicator text-emerald-400 text-xs font-bold bg-slate-900/60 px-3 py-1.5 rounded-lg border border-white/5">
          ✔ Guardado
        </span>
        <span v-else-if="saveStatus === 'saving'" class="status-indicator text-amber-400 animate-pulse text-xs font-bold bg-slate-900/60 px-3 py-1.5 rounded-lg border border-white/5">
          ◌ Guardando...
        </span>
        <span v-else-if="saveStatus === 'unsaved'" class="status-indicator text-sky-400 text-xs font-bold bg-slate-900/60 px-3 py-1.5 rounded-lg border border-white/5">
          ● Cambios sin guardar
        </span>
        <span v-else-if="saveStatus === 'error'" class="status-indicator text-rose-500 text-xs font-bold bg-slate-900/60 px-3 py-1.5 rounded-lg border border-white/5">
          ❌ Error al guardar
        </span>

        <button 
          v-if="deploymentSlug"
          @click="openLiveDemo" 
          type="button"
          class="btn btn-sm bg-slate-800 hover:bg-slate-700 text-white font-bold px-4 py-2 rounded-xl border border-slate-700/60 shadow-md transition-all flex items-center gap-1.5"
        >
          👀 Vista Previa
        </button>

        <button 
          @click="saveAllData" 
          class="btn btn-sm bg-primary hover:bg-primary-hover text-white font-bold px-4 py-2 rounded-xl shadow-md transition-all"
          :disabled="saveStatus === 'saving'"
        >
          💾 Guardar
        </button>
      </div>
    </template>

    <div class="form-view-container w-full overflow-y-auto px-4 py-8 bg-slate-900 flex justify-center min-h-screen">
      <div class="max-w-[640px] w-full bg-slate-800 text-white rounded-3xl shadow-xl border border-slate-700/60 overflow-hidden flex flex-col">
        <!-- Card Header -->
        <div class="p-6 border-b border-slate-700/60 bg-slate-800/50 flex flex-col gap-2">
          <div class="flex justify-between items-center">
            <h2 class="text-2xl font-black tracking-tight text-white">Datos de la Invitación</h2>
            <span :class="[
              'badge text-[10px] font-extrabold px-3 py-1.5 rounded-lg uppercase border-none tracking-wider',
              deploymentStatus === 'LIVE' ? 'bg-emerald-500/10 text-emerald-400' : 'bg-amber-500/10 text-amber-400'
            ]">
              {{ deploymentStatus === 'LIVE' ? '🟢 En Vivo' : '🧪 Borrador' }}
            </span>
          </div>
          <p class="text-xs text-slate-400">Completa el formulario para actualizar el contenido de tu invitación digital.</p>
        </div>

        <div v-if="loading" class="flex flex-col items-center justify-center p-12 gap-3 text-slate-400">
          <div class="w-8 h-8 border-4 border-slate-700 border-t-sky-400 rounded-full animate-spin"></div>
          Cargando configuración...
        </div>

        <form v-else @submit.prevent="saveAllData" class="p-8 space-y-8">
          
          <!-- SECTION 1: COVER -->
          <div class="space-y-4">
            <h3 class="text-sm font-black text-sky-400 uppercase tracking-widest border-b border-slate-700/50 pb-2">🌅 Portada de la Invitación</h3>
            
            <div class="form-group">
              <label>Título de la Invitación</label>
              <input v-model="localConfig.cover.title" type="text" placeholder="Ej: Boda de Ana y Juan" />
            </div>

            <div class="form-group">
              <label>Subtítulo</label>
              <input v-model="localConfig.cover.subtitle" type="text" placeholder="Ej: ¡Te invitamos a celebrar!" />
            </div>

            <div class="form-group">
              <label>Etiqueta Superior</label>
              <input v-model="localConfig.cover.headerLabel" type="text" placeholder="Ej: Nuestra Invitación" />
            </div>

            <div class="form-group">
              <label>Fecha del Evento</label>
              <input v-model="localConfig.cover.date" type="text" placeholder="Ej: 25 de Diciembre 2026" />
            </div>

            <div class="form-group">
              <label>URL de Imagen de Fondo</label>
              <input v-model="localConfig.cover.coverPhoto" type="url" placeholder="https://..." />
            </div>
            
            <div class="grid grid-cols-2 gap-4">
              <div class="form-group">
                <label>Color del Título</label>
                <div class="color-picker-wrapper">
                  <input v-model="localConfig.cover.titleColor" type="color" class="color-input" />
                  <span class="color-value font-mono text-xs">{{ localConfig.cover.titleColor }}</span>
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
          </div>

          <!-- SECTION 2: RSVP -->
          <div class="space-y-4">
            <h3 class="text-sm font-black text-sky-400 uppercase tracking-widest border-b border-slate-700/50 pb-2">✉ Confirmación de Asistencia (RSVP)</h3>

            <div class="flex items-start justify-between bg-slate-900/40 p-4 rounded-2xl border border-slate-700/40 gap-4">
              <div class="space-y-1">
                <span class="text-xs font-bold text-slate-200 block">Activar confirmación de asistencia</span>
                <p class="text-[10px] text-slate-400 leading-normal">
                  Si la apagas, el formulario se oculta y no se aceptan nuevas respuestas.
                </p>
              </div>
              <input
                type="checkbox"
                v-model="localConfig.has_rsvp"
                class="switch-input flex-shrink-0"
              />
            </div>

            <div class="form-group">
              <label>Título Sección RSVP</label>
              <input v-model="localConfig.rsvp.title" type="text" placeholder="Ej: Confirma tu Asistencia" />
            </div>

            <div class="form-group">
              <label>Subtítulo RSVP</label>
              <input v-model="localConfig.rsvp.subtitle" type="text" placeholder="Ej: Nos encantaría contar con tu presencia." />
            </div>

            <div class="form-group">
              <label>WhatsApp de Confirmación</label>
              <input v-model="localConfig.rsvp.whatsappPhone" type="tel" placeholder="Ej. +5215512345678" />
              <p class="text-[10px] text-slate-400 leading-normal">
                Número de WhatsApp a donde llegarán las confirmaciones directas de asistencia.
              </p>
            </div>
          </div>

          <!-- SECTION 3: COUNTDOWN TIMER (Cuenta Regresiva) -->
          <div v-if="localConfig.has_timer" class="space-y-4">
            <h3 class="text-sm font-black text-sky-400 uppercase tracking-widest border-b border-slate-700/50 pb-2">🕰️ Cuenta Regresiva</h3>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div class="form-group">
                <label>Título de la Cuenta Regresiva</label>
                <input v-model="localConfig.timer.title" type="text" placeholder="Ej: Cuenta Regresiva" />
              </div>
              <div class="form-group">
                <label>Fecha y Hora del Evento</label>
                <input v-model="localConfig.timer.targetDate" type="datetime-local" class="datetime-input" />
              </div>
            </div>
          </div>

          <!-- SECTION 4: TIMELINE (Cronograma / Itinerario) -->
          <div v-if="localConfig.has_timeline" class="space-y-4">
            <h3 class="text-sm font-black text-sky-400 uppercase tracking-widest border-b border-slate-700/50 pb-2">📅 Cronograma (Itinerario)</h3>
            <div class="space-y-4">
              <div class="form-group">
                <label>Título de la Sección</label>
                <input v-model="localConfig.timeline.title" type="text" placeholder="Ej: Cronograma del Evento" />
              </div>

              <div v-for="(item, idx) in localConfig.timeline.schedule" :key="idx" class="p-4 bg-slate-900/60 rounded-2xl border border-slate-700/50 space-y-3">
                <div class="flex justify-between items-center">
                  <span class="text-xs font-bold text-sky-400">Evento #{{ idx + 1 }}</span>
                  <button type="button" @click="removeScheduleItem(idx)" class="text-rose-500 hover:text-rose-400 text-xs font-bold">🗑️ Eliminar</button>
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

              <button type="button" @click="addScheduleItem" class="w-full py-2.5 border border-dashed border-slate-600 text-slate-400 hover:text-white rounded-xl text-xs font-bold transition-all">
                ➕ Añadir Nuevo Evento
              </button>
            </div>
          </div>

          <!-- SECTION 5: MUSIC (Música de Fondo) -->
          <div v-if="localConfig.has_music || allowedFeatures.background_music" class="space-y-4">
            <div class="flex items-center justify-between border-b border-slate-700/50 pb-2">
              <h3 class="text-sm font-black text-sky-400 uppercase tracking-widest">🎵 Música de Fondo</h3>
              <label class="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  v-model="localConfig.has_music"
                  class="toggle toggle-xs toggle-info"
                  @change="syncMusic"
                />
                <span>{{ localConfig.has_music ? 'Activada' : 'Desactivada' }}</span>
              </label>
            </div>

            <div v-if="localConfig.has_music" class="space-y-4">
              <!-- Carga de archivo (Standard y Premium) -->
              <div class="p-4 bg-slate-900/60 rounded-2xl border border-slate-700/50 space-y-3">
                <div class="flex items-center justify-between">
                  <span class="text-xs font-bold text-amber-400">🎧 Subir canción desde tu dispositivo</span>
                  <span class="text-[10px] font-mono text-slate-400">MP3 / M4A / AAC · Máx. 15 MB</span>
                </div>

                <label
                  class="flex flex-col items-center justify-center gap-1.5 w-full py-4 px-3 rounded-xl border-2 border-dashed border-slate-700 hover:border-sky-400/60 bg-slate-950/60 transition-all cursor-pointer text-center"
                  :class="{ 'opacity-60 pointer-events-none': isUploadingAudio }"
                >
                  <span v-if="isUploadingAudio" class="loading loading-spinner loading-sm text-sky-400"></span>
                  <span v-else class="text-lg">⬆️</span>
                  <span class="text-xs font-bold text-slate-200">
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
                  class="rounded-xl bg-slate-950/80 border border-slate-800 p-3 space-y-2"
                  data-testid="catalog-active-audio-card"
                >
                  <div class="flex items-center justify-between gap-2">
                    <div class="min-w-0 flex-1">
                      <p class="text-xs font-bold text-white truncate">
                        🎵 {{ localConfig.music?.audioTitle || 'Canción configurada' }}
                      </p>
                      <p class="text-[10px] text-slate-400 font-mono">
                        {{ localConfig.music?.audioDuration ? `Duración: ${formatAudioTime(localConfig.music.audioDuration)}` : 'Se reproducirá al abrir el sobre' }}
                      </p>
                    </div>
                    <button
                      type="button"
                      class="btn btn-xs bg-rose-500/15 hover:bg-rose-500/30 border-rose-500/30 text-rose-300"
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
                    class="w-full h-8"
                  ></audio>
                </div>

                <p class="text-[10px] text-slate-500">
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
                class="rounded-xl border border-indigo-500/30 bg-indigo-950/30 p-3 flex items-center justify-between gap-3"
                data-testid="catalog-audio-trim-lock"
              >
                <p class="text-xs text-slate-300">
                  ✂️ <strong>Recorte y punto de inicio personalizado:</strong> disponible en el <strong>Plan Premium</strong>. En tu plan actual la canción suena completa desde el inicio.
                </p>
                <span class="badge badge-sm bg-indigo-500/20 text-indigo-300 border-indigo-400/30 shrink-0 font-bold">
                  PREMIUM 👑
                </span>
              </div>
            </div>
          </div>

          <!-- SECCIÓN NUEVA: UBICACIONES Y MAPAS -->
          <div class="space-y-4">
            <h3 class="text-sm font-black text-sky-400 uppercase tracking-widest border-b border-slate-700/50 pb-2">📍 Ubicaciones del Evento</h3>
            <div class="space-y-4">
              <!-- Ceremonia -->
              <div class="p-4 bg-slate-900/40 rounded-2xl border border-slate-700/40 space-y-3">
                <span class="text-xs font-bold text-amber-400">⛪ Ceremonia Religiosa / Civil</span>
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
              <div class="p-4 bg-slate-900/40 rounded-2xl border border-slate-700/40 space-y-3">
                <span class="text-xs font-bold text-amber-400">🥂 Recepción / Fiesta</span>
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
          </div>

          <!-- SECCIÓN NUEVA: MESA DE REGALOS -->
          <div class="space-y-4">
            <h3 class="text-sm font-black text-sky-400 uppercase tracking-widest border-b border-slate-700/50 pb-2">🎁 Mesa de Regalos</h3>
            <div class="space-y-4">
              <div class="p-4 bg-slate-900/40 rounded-2xl border border-slate-700/40 space-y-3">
                <span class="text-xs font-bold text-amber-400">🏦 Datos de Depósito / Transferencia</span>
                <div class="grid grid-cols-2 gap-3">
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

              <div class="p-4 bg-slate-900/40 rounded-2xl border border-slate-700/40 space-y-3">
                <span class="text-xs font-bold text-amber-400">🛍️ Enlaces de Mesas Externas</span>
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
          </div>

          <!-- SECCIÓN NUEVA: CÓDIGO DE VESTIMENTA -->
          <div class="space-y-4">
            <h3 class="text-sm font-black text-sky-400 uppercase tracking-widest border-b border-slate-700/50 pb-2">👗 Código de Vestimenta (Dress Code)</h3>
            <div class="flex items-start justify-between bg-slate-900/40 p-4 rounded-2xl border border-slate-700/40 gap-4 mb-4">
              <div class="space-y-1">
                <span class="text-xs font-bold text-slate-200 block">Mostrar Código de Vestimenta</span>
                <p class="text-[10px] text-slate-400 leading-normal">
                  Activa esta sección en la invitación para sugerir la vestimenta.
                </p>
              </div>
              <input 
                type="checkbox" 
                v-model="localConfig.has_dress_code" 
                class="switch-input flex-shrink-0"
              />
            </div>
            <div :class="{ 'opacity-40 pointer-events-none': !localConfig.has_dress_code }" class="space-y-4">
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
          </div>

          <!-- SECTION 6: SEO y Redes Sociales (Open Graph) -->
          <div class="space-y-4">
            <div class="flex items-center justify-between border-b border-slate-700/50 pb-2">
              <h3 class="text-sm font-black text-sky-400 uppercase tracking-widest">⚙️ Vista en Redes Sociales (Open Graph)</h3>
              <span
                v-if="!allowedFeatures.custom_og"
                class="text-[10px] font-black uppercase tracking-wider px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300"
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
              class="p-4 rounded-2xl bg-slate-900/70 border border-amber-500/30 text-xs text-slate-300 space-y-1.5"
            >
              <p class="font-bold text-amber-300">🔒 Personalización manual de textos e imagen disponible en Plan Premium</p>
              <p class="text-slate-400 leading-relaxed">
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
                <div class="flex flex-col gap-2">
                  <input v-model="localConfig.og_image" type="url" placeholder="https://..." />
                  <div class="flex items-center gap-2">
                    <input
                      type="file"
                      accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
                      data-testid="catalog-og-file-input"
                      @change="uploadOgImage"
                      class="file-input file-input-bordered file-input-sm w-full max-w-xs"
                      :disabled="isUploadingOg"
                    />
                    <span v-if="isUploadingOg" class="loading loading-spinner loading-sm text-primary"></span>
                  </div>
                </div>
                <span class="text-[11px] text-slate-400">JPG, PNG o WebP. Se optimiza automáticamente a 1200×630 (&lt;220 KB) para WhatsApp.</span>
              </div>
            </div>
          </div>

          <!-- SECTION 8: COMPLETION STATUS (Client A completion checker) -->
          <div class="pt-6 border-t border-slate-700/60 space-y-4">
            <h3 class="text-sm font-black text-emerald-400 uppercase tracking-widest">✓ Finalización de Edición</h3>
            <div class="flex items-start justify-between bg-slate-900/60 p-4 rounded-2xl border border-emerald-500/20 gap-4">
              <div class="space-y-1">
                <span class="text-xs font-bold text-slate-200 block">Marcar como Edición Completada</span>
                <p class="text-[10px] text-slate-400 leading-normal">
                  Al marcar la edición como completada, se removerá el botón de edición en tu panel de control, protegiendo tus datos de modificaciones accidentales. Podrás reactivarlo si es necesario.
                </p>
              </div>
              <input 
                type="checkbox" 
                v-model="localConfig.is_catalog_complete" 
                class="switch-input flex-shrink-0"
              />
            </div>
          </div>

          <!-- Form Actions Footer -->
          <div class="pt-6 border-t border-slate-700/60 flex justify-end gap-3">
            <button 
              type="button" 
              @click="router.push('/dashboard')" 
              class="btn btn-ghost text-slate-400 hover:text-white font-bold rounded-xl px-5 text-sm"
            >
              Cancelar
            </button>
            <button 
              type="submit" 
              class="btn btn-primary rounded-xl px-8 font-black text-sm shadow-md"
              :disabled="saveStatus === 'saving'"
            >
              {{ saveStatus === 'saving' ? 'Guardando...' : 'Guardar y Salir' }}
            </button>
          </div>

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
import { ref, onMounted } from 'vue';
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
      if (custom && Object.keys(custom).length > 0) {
        localConfig.value.cover = { ...localConfig.value.cover, ...(custom.cover || {}) };
        localConfig.value.rsvp = { ...localConfig.value.rsvp, ...(custom.rsvp || {}) };
        
        if (custom.timer) {
          localConfig.value.timer = { ...localConfig.value.timer, ...custom.timer };
        }
        if (custom.timeline) {
          localConfig.value.timeline = { ...localConfig.value.timeline, ...custom.timeline };
        }
        if (custom.music) {
          localConfig.value.music = { ...localConfig.value.music, ...custom.music };
        }
        if (custom.theme) {
          localConfig.value.theme = { ...localConfig.value.theme, ...custom.theme };
        }
        if (custom.locations) {
          localConfig.value.locations = { ...localConfig.value.locations, ...custom.locations };
        }
        if (custom.gifts) {
          localConfig.value.gifts = { ...localConfig.value.gifts, ...custom.gifts };
        }
        if (custom.dressCode) {
          localConfig.value.dressCode = { ...localConfig.value.dressCode, ...custom.dressCode };
        }
        
        localConfig.value.has_timer = custom.has_timer ?? false;
        localConfig.value.has_timeline = custom.has_timeline ?? false;
        localConfig.value.has_music = custom.has_music ?? false;
        localConfig.value.has_dress_code = custom.has_dress_code ?? false;
        localConfig.value.has_rsvp = custom.has_rsvp ?? !custom.hide_rsvp;
        localConfig.value.audioUrl = custom.audioUrl ?? '';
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
        localConfig.value.is_catalog_complete = custom.is_catalog_complete ?? false;
      }
    }
  } catch (error) {
    toast.error('Error al cargar la invitación');
  } finally {
    loading.value = false;
  }
};

const saveAllData = async () => {
  saveStatus.value = 'saving';
  try {
    await builderService.saveCustomData(deploymentId, localConfig.value);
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
.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}
.form-group label {
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #94a3b8;
}
.form-group input[type="text"],
.form-group input[type="url"],
.form-group input[type="tel"],
.form-group input[type="datetime-local"] {
  background: #0f172a;
  border: 1px solid #334155;
  color: white;
  padding: 0.75rem 1rem;
  border-radius: 12px;
  transition: all 0.2s ease;
  font-size: 0.875rem;
  width: 100%;
}
.form-group input:focus {
  outline: none;
  border-color: #38bdf8;
  box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.15);
}

.select-input {
  background: #0f172a;
  border: 1px solid #334155;
  color: white;
  padding: 0.75rem 1rem;
  border-radius: 12px;
  transition: all 0.2s ease;
  font-size: 0.875rem;
  width: 100%;
}
.select-input:focus {
  outline: none;
  border-color: #38bdf8;
}

.color-picker-wrapper {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  background: #0f172a;
  padding: 0.5rem 0.75rem;
  border-radius: 12px;
  border: 1px solid #334155;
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
  border: 2px solid #334155;
}

.switch-input {
  appearance: none;
  background-color: #334155;
  width: 36px;
  height: 20px;
  border-radius: 10px;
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
  background-color: white;
  top: 2px;
  left: 2px;
  transition: transform 0.2s ease;
}
.switch-input:checked::before {
  transform: translateX(16px);
}
.switch-input:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.hue-range {
  width: 100%;
  cursor: pointer;
  height: 6px;
  background: #334155;
  border-radius: 3px;
  outline: none;
}
.color-hue-preview-bar {
  background: linear-gradient(to right, 
    hsl(0, 80%, 50%), 
    hsl(60, 80%, 50%), 
    hsl(120, 80%, 50%), 
    hsl(180, 80%, 50%), 
    hsl(240, 80%, 50%), 
    hsl(300, 80%, 50%), 
    hsl(360, 80%, 50%)
  );
}

.compact-input {
  background: #0f172a;
  border: 1px solid #334155 !important;
  color: white;
  padding: 0.6rem 0.85rem !important;
  border-radius: 10px !important;
  font-size: 0.85rem !important;
  width: 100%;
}
.compact-textarea {
  background: #0f172a;
  border: 1px solid #334155;
  color: white;
  padding: 0.6rem 0.85rem;
  border-radius: 10px;
  font-size: 0.85rem;
  width: 100%;
  height: 64px;
  resize: vertical;
}
.compact-input:focus,
.compact-textarea:focus {
  outline: none;
  border-color: #38bdf8;
}
</style>
