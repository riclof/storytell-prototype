import { defineConfig } from 'vite'
import { spatialRealVitePlugin } from '@spatialreal/web-sdk/vite'

// Page d'essai publiée dans ../essai-avatar/ (GitHub Pages : https://riclof.github.io/storytell-prototype/essai-avatar/)
export default defineConfig({
  base: './',
  plugins: [spatialRealVitePlugin()],
  build: { outDir: '../essai-avatar', emptyOutDir: true, target: 'es2020' },
})
