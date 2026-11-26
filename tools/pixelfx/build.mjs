import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';
import { tmpdir } from 'node:os';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const banner = '/*Auto-generated;PixelFX;MIT;tools/pixelfx/LICENSE,NOTICE.md*/';
execFileSync(process.platform === 'win32' ? 'npx.cmd' : 'npx', ['--yes', 'esbuild@0.21.5', 'tools/pixelfx/entry.mjs', '--bundle', '--minify', '--format=iife', '--global-name=PixelFXBundle', '--target=es2020', '--outfile=js/pixelfx-bundle.js', '--banner:js=' + banner], { cwd: root, stdio: 'inherit', shell: process.platform === 'win32', env: { ...process.env, npm_config_cache: process.env.npm_config_cache || resolve(tmpdir(), 'pixelfx-npm-cache') } });
