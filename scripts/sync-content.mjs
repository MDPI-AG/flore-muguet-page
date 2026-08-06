#!/usr/bin/env node
/**
 * Syncs Visual Editor JSON content into static HTML pages.
 * Netlify Visual Editor (Git CMS) cannot edit .html files directly — content
 * lives in content/pages/*.json and is written into annotated HTML regions.
 */
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, '..');
const contentDir = path.join(root, 'content/pages');

const BIOGRAPHY_PAGES = [
  {
    contentFile: 'content/pages/index.json',
    htmlFile: 'index.html',
    objectId: 'content/pages/index.json',
  },
  {
    contentFile: 'content/pages/fr.json',
    htmlFile: 'fr/index.html',
    objectId: 'content/pages/fr.json',
  },
];

const THESIS_SECTIONS = [
  { slug: 'front', htmlFile: 'fr/these/front/index.html' },
  { slug: 'introduction', htmlFile: 'fr/these/introduction/index.html' },
  { slug: 'chapitre-1', htmlFile: 'fr/these/chapitre-1/index.html' },
  { slug: 'chapitre-2', htmlFile: 'fr/these/chapitre-2/index.html' },
  { slug: 'chapitre-3', htmlFile: 'fr/these/chapitre-3/index.html' },
  { slug: 'chapitre-4', htmlFile: 'fr/these/chapitre-4/index.html' },
  { slug: 'chapitre-5', htmlFile: 'fr/these/chapitre-5/index.html' },
  { slug: 'chapitre-6', htmlFile: 'fr/these/chapitre-6/index.html' },
  { slug: 'conclusion', htmlFile: 'fr/these/conclusion/index.html' },
  { slug: 'bibliographie', htmlFile: 'fr/these/bibliographie/index.html' },
  { slug: 'annexes', htmlFile: 'fr/these/annexes/index.html' },
  { slug: 'resume', htmlFile: 'fr/these/resume/index.html' },
];

function escapeRegExp(value) {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function replaceMeta(html, attrName, attrValue, newContent) {
  const re = new RegExp(
    `(<meta\\s+[^>]*${escapeRegExp(attrName)}=["']${escapeRegExp(attrValue)}["'][^>]*content=["'])([^"']*)(["'])`,
    'i'
  );
  if (re.test(html)) {
    return html.replace(re, `$1${newContent}$3`);
  }
  const re2 = new RegExp(
    `(<meta\\s+[^>]*content=["'])([^"']*)(["'][^>]*${escapeRegExp(attrName)}=["']${escapeRegExp(attrValue)}["'])`,
    'i'
  );
  return html.replace(re2, `$1${newContent}$3`);
}

function replaceTitle(html, title) {
  return html.replace(/<title>[^<]*<\/title>/i, `<title>${title}</title>`);
}

function replaceMarkedRegion(html, fieldName, innerHtml) {
  const start = `<!--sb:${fieldName}-->`;
  const end = `<!--/sb:${fieldName}-->`;
  const startIdx = html.indexOf(start);
  const endIdx = html.indexOf(end);
  if (startIdx === -1 || endIdx === -1 || endIdx < startIdx) {
    throw new Error(`Missing <!--sb:${fieldName}--> markers in HTML`);
  }
  return html.slice(0, startIdx + start.length) + innerHtml + html.slice(endIdx);
}

function hasMarkedRegion(html, fieldName) {
  return html.includes(`<!--sb:${fieldName}-->`) && html.includes(`<!--/sb:${fieldName}-->`);
}

function replaceTextField(html, fieldPath, text) {
  const re = new RegExp(
    `(data-sb-field-path=["']${escapeRegExp(fieldPath)}["'][^>]*>)([^<]*)(</)`,
    'i'
  );
  if (!re.test(html)) {
    throw new Error(`Missing data-sb-field-path="${fieldPath}" annotation`);
  }
  return html.replace(re, `$1${text}$3`);
}

function replaceImgAlt(html, fieldPath, alt) {
  const re = new RegExp(
    `(data-sb-field-path=["']${escapeRegExp(fieldPath)}["'][^>]*\\salt=["'])([^"']*)(["'])`,
    'i'
  );
  if (re.test(html)) {
    return html.replace(re, `$1${alt}$3`);
  }
  const re2 = new RegExp(
    `(alt=["'])([^"']*)(["'][^>]*data-sb-field-path=["']${escapeRegExp(fieldPath)}["'])`,
    'i'
  );
  if (!re2.test(html)) {
    throw new Error(`Missing annotated img for field "${fieldPath}"`);
  }
  return html.replace(re2, `$1${alt}$3`);
}

function syncSeo(html, content) {
  html = replaceTitle(html, content.title);
  html = replaceMeta(html, 'name', 'description', content.description);
  html = replaceMeta(html, 'property', 'og:title', content.title);
  html = replaceMeta(html, 'property', 'og:description', content.description);
  html = replaceMeta(html, 'name', 'twitter:title', content.title);
  html = replaceMeta(html, 'name', 'twitter:description', content.description);
  return html;
}

function syncBiographyPage({ contentFile, htmlFile }) {
  const content = JSON.parse(fs.readFileSync(path.join(root, contentFile), 'utf8'));
  const htmlPath = path.join(root, htmlFile);
  let html = fs.readFileSync(htmlPath, 'utf8');

  html = syncSeo(html, content);
  html = replaceTextField(html, 'heading', content.heading);
  html = replaceMarkedRegion(html, 'body', `\n            ${content.body}\n          `);
  html = replaceImgAlt(html, 'portraitAlt', content.portraitAlt);
  html = replaceTextField(html, 'cvFrLabel', content.cvFrLabel);
  html = replaceTextField(html, 'cvEnLabel', content.cvEnLabel);

  fs.writeFileSync(htmlPath, html);
  console.log(`Synced ${contentFile} → ${htmlFile}`);
}

function syncThesisLanding() {
  const contentFile = 'content/pages/these.json';
  const htmlFile = 'fr/these/index.html';
  const content = JSON.parse(fs.readFileSync(path.join(root, contentFile), 'utf8'));
  const htmlPath = path.join(root, htmlFile);
  let html = fs.readFileSync(htmlPath, 'utf8');

  html = syncSeo(html, content);
  html = replaceTextField(html, 'kicker', content.kicker);
  html = replaceTextField(html, 'heading', content.heading);
  html = replaceMarkedRegion(html, 'meta', content.meta);
  html = replaceMarkedRegion(html, 'license', content.license);
  html = replaceTextField(html, 'abstractHeadingFr', content.abstractHeadingFr);
  html = replaceMarkedRegion(
    html,
    'abstractFr',
    `\n            <p>${content.abstractFr}</p>\n          `
  );
  html = replaceTextField(html, 'abstractHeadingEn', content.abstractHeadingEn);
  html = replaceMarkedRegion(
    html,
    'abstractEn',
    `\n            <p lang="en">${content.abstractEn}</p>\n          `
  );
  html = replaceTextField(html, 'tocHeading', content.tocHeading);
  html = replaceMarkedRegion(html, 'toc', `\n            ${content.toc}\n          `);

  fs.writeFileSync(htmlPath, html);
  console.log(`Synced ${contentFile} → ${htmlFile}`);
}

function syncThesisSection({ slug, htmlFile }) {
  const contentFile = `content/pages/these-${slug}.json`;
  const content = JSON.parse(fs.readFileSync(path.join(root, contentFile), 'utf8'));
  const htmlPath = path.join(root, htmlFile);
  let html = fs.readFileSync(htmlPath, 'utf8');

  html = syncSeo(html, content);
  html = replaceTextField(html, 'heading', content.heading);
  html = replaceMarkedRegion(html, 'body', `\n          ${content.body}\n          `);

  if (hasMarkedRegion(html, 'pageToc')) {
    html = replaceMarkedRegion(
      html,
      'pageToc',
      content.pageToc ? `\n            ${content.pageToc}\n          ` : ''
    );
  }

  fs.writeFileSync(htmlPath, html);
  console.log(`Synced ${contentFile} → ${htmlFile}`);
}

function main() {
  if (!fs.existsSync(contentDir)) {
    throw new Error('content/pages missing — run node scripts/extract-content.mjs first');
  }

  for (const page of BIOGRAPHY_PAGES) {
    syncBiographyPage(page);
  }

  if (fs.existsSync(path.join(root, 'content/pages/these.json'))) {
    syncThesisLanding();
  }

  for (const section of THESIS_SECTIONS) {
    const contentPath = path.join(root, `content/pages/these-${section.slug}.json`);
    if (fs.existsSync(contentPath)) {
      syncThesisSection(section);
    }
  }
}

main();
