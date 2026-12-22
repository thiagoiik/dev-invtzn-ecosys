import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import path from 'path'

function resolvePublicAppOrigin(env) {
  const explicit = process.env.VITE_PUBLIC_APP_URL || env.VITE_PUBLIC_APP_URL
  if (explicit) {
    return explicit.replace(/\/+$/, '')
  }
  const apiUrl = process.env.VITE_API_INVTZN_URL || env.VITE_API_INVTZN_URL || ''
  try {
    const parsed = new URL(apiUrl)
    const isLocal =
      parsed.protocol !== 'https:' ||
      parsed.hostname === 'localhost' ||
      parsed.hostname.endsWith('.local')
    if (!isLocal && parsed.hostname.startsWith('api.invtzn.')) {
      return `${parsed.protocol}//${parsed.hostname.replace(/^api\.invtzn\./, 'app.')}`
    }
  } catch {
    // Fallback al dominio productivo principal
  }
  return 'https://app.invitazyon.online'
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, path.resolve(__dirname, '..'), '')
  const publicOrigin = resolvePublicAppOrigin(env)

  return {
    envDir: '../',
    plugins: [
      vue(),
      tailwindcss(),
      {
        name: 'inject-og-origin',
        transformIndexHtml(html) {
          return html.replace(/__PUBLIC_APP_ORIGIN__/g, publicOrigin)
        },
      },
    ],
    resolve: {
      alias: {
        '@': path.resolve(__dirname, './src'),
      },
    },
  }
})
