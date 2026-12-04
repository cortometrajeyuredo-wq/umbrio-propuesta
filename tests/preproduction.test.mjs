import assert from 'node:assert/strict';
import test from 'node:test';
import { readFile, stat } from 'node:fs/promises';

const root = new URL('../', import.meta.url);
const read = (path) => readFile(new URL(path, root), 'utf8');

test('Making links to a directly loadable preproduction page', async () => {
  const [making, vite, entry] = await Promise.all([
    read('src/components/Making.tsx'),
    read('vite.config.ts'),
    read('preproduccion/index.html'),
  ]);
  assert.match(making, /href="\/preproduccion\/"/);
  assert.match(vite, /preproduccion\/index\.html/);
  assert.match(entry, /preproductionMain\.tsx/);
});

test('preproduction header uses the gold Umbrío logo', async () => {
  const page = await read('src/components/Preproduction.tsx');
  assert.match(page, /import umbrioLogo from '\.\.\/assets\/brand\/umbrio-logo-gold\.png'/);
  assert.match(page, /<img src=\{umbrioLogo\} alt="Umbrío"/);
  await stat(new URL('src/assets/brand/umbrio-logo-gold.png', root));
});

test('the archive holds every sketch, character concept, lighting study, colour set and texture', async () => {
  const manifest = JSON.parse(await read('src/data/preproduction.json'));
  assert.equal(new Set(manifest.map((item) => item.id)).size, manifest.length);
  assert.doesNotMatch(JSON.stringify(manifest), /color-script-noah|P[oó]ster/);
  const count = (section) => manifest.filter((item) => item.section === section).length;
  assert.ok(count('bocetos') >= 100);
  assert.ok(count('concepto') >= 18);
  assert.equal(count('iluminacion'), 9);
  assert.ok(count('texturas') >= 60);
  // Los planos de escenarios van con los bocetos, no en concept art.
  assert.ok(manifest.filter((item) => item.section === 'concepto').every((item) => item.source.includes('1. Personajes')));
  for (const title of ['Mano Peluda', 'Perro de San Francisco', 'Mano de la Pared Variante 1']) {
    assert.ok(manifest.some((item) => item.section === 'concepto' && item.title === title), title);
  }
  for (const item of manifest) {
    assert.ok(item.title && item.alt && item.source);
    const ext = item.section === 'texturas' ? 'webp' : 'jpg';
    await stat(new URL(`../2. Arte/${item.source.split("/").map(encodeURIComponent).join("/")}`, root));
    await stat(new URL(`public/preproduccion/${item.id}-thumb.${ext}`, root));
    await stat(new URL(`public/preproduccion/${item.id}.${ext}`, root));
  }
});

test('the storyboard is offered with a spoiler warning and artbook link', async () => {
  const page = await read('src/components/Preproduction.tsx');
  assert.match(page, /spoilers/i);
  assert.match(page, /href="\/preproduccion\/storyboard-umbrio\.pdf"/);
  assert.match(page, /href="\/#Artbook"/);
  assert.match(page, /href="\/#Making"/);
  await stat(new URL('public/preproduccion/storyboard-umbrio.pdf', root));
});
