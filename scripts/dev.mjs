#!/usr/bin/env node
/**
 * Dev server for Netlify Visual Editor.
 * Watches content JSON, syncs into HTML, and serves the static site.
 */
import http from 'http';
import path from 'path';
import { fileURLToPath } from 'url';
import { spawn } from 'child_process';
import chokidar from 'chokidar';
import handler from 'serve-handler';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, '..');

function getPort() {
  const idx = process.argv.indexOf('--port');
  if (idx !== -1 && process.argv[idx + 1]) {
    return Number(process.argv[idx + 1]);
  }
  return Number(process.env.PORT) || 3000;
}

function sync() {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [path.join(__dirname, 'sync-content.mjs')], {
      cwd: root,
      stdio: 'inherit',
    });
    child.on('exit', (code) => {
      if (code === 0) resolve();
      else reject(new Error(`sync-content exited with code ${code}`));
    });
  });
}

async function main() {
  await sync();

  const port = getPort();
  const server = http.createServer((request, response) =>
    handler(request, response, {
      public: root,
      cleanUrls: true,
      trailingSlash: true,
    })
  );

  chokidar
    .watch(path.join(root, 'content/pages'), {
      ignoreInitial: true,
      awaitWriteFinish: { stabilityThreshold: 150, pollInterval: 50 },
    })
    .on('all', async (event, filePath) => {
      if (!filePath.endsWith('.json')) return;
      console.log(`[content] ${event}: ${path.relative(root, filePath)}`);
      try {
        await sync();
      } catch (err) {
        console.error(err);
      }
    });

  server.listen(port, '127.0.0.1', () => {
    console.log(`Serving at http://127.0.0.1:${port}`);
  });
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
