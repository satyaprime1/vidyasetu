import fs from 'node:fs';
import path from 'node:path';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

const MAX_PRECACHE_FILE_BYTES = 2 * 1024 * 1024; // 2 MB cap per asset

/**
 * Production-only plugin that injects Vite-generated JS/CSS asset paths
 * (respecting the configured `base` path) into dist/sw.js.
 */
function vidyasetuPrecachePlugin() {
  let outDir = 'dist';
  let basePath = '/';

  return {
    name: 'vidyasetu-precache-manifest',
    apply: 'build',
    configResolved(config) {
      outDir = config.build?.outDir || 'dist';
      const rawBase = config.base || '/';
      basePath = rawBase.endsWith('/') ? rawBase : `${rawBase}/`;
    },
    closeBundle() {
      const resolvedOut = path.resolve(outDir);
      const swPath = path.join(resolvedOut, 'sw.js');
      const assetsDir = path.join(resolvedOut, 'assets');
      if (!fs.existsSync(swPath)) return;

      const precacheUrls = [];
      if (fs.existsSync(assetsDir)) {
        const entries = fs.readdirSync(assetsDir);
        for (const name of entries) {
          if (!/\.(js|css|svg|woff2?)$/i.test(name)) continue;
          const full = path.join(assetsDir, name);
          const stat = fs.statSync(full);
          if (stat.isFile() && stat.size <= MAX_PRECACHE_FILE_BYTES) {
            precacheUrls.push(`${basePath}assets/${name}`);
          }
        }
      }

      let swSource = fs.readFileSync(swPath, 'utf-8');
      swSource = swSource
        .replace(
          /const BASE_PATH = .*?; \/\/ __VS_BASE_PATH__/,
          `const BASE_PATH = ${JSON.stringify(basePath)}; // __VS_BASE_PATH__`
        )
        .replace(
          /const PRECACHE_ASSETS = .*?; \/\/ __VS_PRECACHE_ASSETS__/,
          `const PRECACHE_ASSETS = ${JSON.stringify(precacheUrls)}; // __VS_PRECACHE_ASSETS__`
        );
      fs.writeFileSync(swPath, swSource, 'utf-8');
    },
  };
}

export default defineConfig(({ command }) => ({
  plugins: [
    react(),
    tailwindcss(),
    ...(command === 'build' ? [vidyasetuPrecachePlugin()] : []),
  ],
  server: {
    port: 5176,
    watch: {
      ignored: ['**/backend/**', '**/ai/**', '**/.venv/**', '**/docs/**'],
    },
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
      },
    },
  },
  test: {
    exclude: ['**/node_modules/**', '**/dist/**'],
  },
}));
