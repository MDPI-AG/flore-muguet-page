#!/usr/bin/env node
/**
 * One-shot (re-runnable) extractor: pull editable regions from HTML into
 * content/pages/*.json and annotate the HTML for Visual Editor sync.
 *
 * Usage: node scripts/extract-content.mjs
 *
 * Prefer running on pristine HTML (e.g. after regenerating thesis pages).
 * Re-running on already-annotated HTML is supported for thesis sections.
 */
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, '..');
const contentDir = path.join(root, 'content/pages');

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

function matchAttr(html, attrName, attrValue) {
  const re = new RegExp(
    `<meta\\s+[^>]*${attrName}=["']${attrValue}["'][^>]*content=["']([^"']*)["']`,
    'i'
  );
  const m = html.match(re);
  if (m) return m[1];
  const re2 = new RegExp(
    `<meta\\s+[^>]*content=["']([^"']*)["'][^>]*${attrName}=["']${attrValue}["']`,
    'i'
  );
  const m2 = html.match(re2);
  return m2 ? m2[1] : '';
}

function matchTitle(html) {
  const m = html.match(/<title>([^<]*)<\/title>/i);
  return m ? m[1] : '';
}

function extractTaggedInner(html, openPattern, closeTag) {
  const open = html.match(openPattern);
  if (!open) return null;
  const start = open.index + open[0].length;
  const end = html.indexOf(closeTag, start);
  if (end === -1) return null;
  return {
    before: html.slice(0, open.index),
    openTag: open[0],
    inner: html.slice(start, end),
    closeTag,
    after: html.slice(end + closeTag.length),
    fullStart: open.index,
    fullEnd: end + closeTag.length,
  };
}

function stripMarkers(inner) {
  return inner
    .replace(/<!--sb:\w+-->/g, '')
    .replace(/<!--\/sb:\w+-->/g, '')
    .trim();
}

function writeJson(filePath, data) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  fs.writeFileSync(filePath, `${JSON.stringify(data, null, 2)}\n`);
}

function extractThesisLanding() {
  const htmlFile = 'fr/these/index.html';
  const contentFile = 'content/pages/these.json';
  const objectId = contentFile;
  const htmlPath = path.join(root, htmlFile);
  let html = fs.readFileSync(htmlPath, 'utf8');

  const title = matchTitle(html);
  const description = matchAttr(html, 'name', 'description');

  const kickerMatch = html.match(
    /<p class="thesis-kicker"[^>]*>([^<]*)<\/p>/
  );
  const headingMatch = html.match(
    /<header class="thesis-hero"[^>]*>[\s\S]*?<h1[^>]*>([^<]*)<\/h1>/
  );
  const metaMatch = html.match(/<p class="thesis-meta"[^>]*>([\s\S]*?)<\/p>/);
  const licenseMatch = html.match(
    /<p class="thesis-license"[^>]*>([\s\S]*?)<\/p>/
  );

  const abstractSection = extractTaggedInner(
    html,
    /<section class="thesis-abstract"[^>]*>/,
    '</section>'
  );
  if (!abstractSection) throw new Error('thesis abstract missing');

  const absInner = stripMarkers(abstractSection.inner);
  const pFr = absInner.match(/<p(?![^>]*lang)[^>]*>([\s\S]*?)<\/p>/);
  const pEn = absInner.match(/<p[^>]*lang="en"[^>]*>([\s\S]*?)<\/p>/);
  const h2Fr = absInner.match(/<h2(?![^>]*lang)[^>]*>([\s\S]*?)<\/h2>/);
  const h2En = absInner.match(/<h2[^>]*lang="en"[^>]*>([\s\S]*?)<\/h2>/);

  const tocSection = extractTaggedInner(
    html,
    /<section class="thesis-toc"[^>]*>/,
    '</section>'
  );
  if (!tocSection) throw new Error('thesis toc missing');
  const tocList = stripMarkers(tocSection.inner).match(
    /<ol class="thesis-toc__list"[^>]*>([\s\S]*?)<\/ol>/
  );
  const tocHtml = tocList ? tocList[1].trim() : '';
  const tocHeadingMatch = stripMarkers(tocSection.inner).match(/<h2[^>]*>([\s\S]*?)<\/h2>/);

  const content = {
    type: 'ThesisLanding',
    title,
    description,
    slug: 'these',
    urlPath: '/fr/these/',
    kicker: kickerMatch ? kickerMatch[1] : '',
    heading: headingMatch ? headingMatch[1] : '',
    meta: metaMatch ? stripMarkers(metaMatch[1]) : '',
    license: licenseMatch ? stripMarkers(licenseMatch[1]) : '',
    abstractHeadingFr: h2Fr ? stripMarkers(h2Fr[1]) : 'Résumé',
    abstractFr: pFr ? pFr[1].trim() : '',
    abstractHeadingEn: h2En ? stripMarkers(h2En[1]) : 'Abstract',
    abstractEn: pEn ? pEn[1].trim() : '',
    tocHeading: tocHeadingMatch ? stripMarkers(tocHeadingMatch[1]) : 'Table des matières',
    toc: tocHtml,
  };

  writeJson(path.join(root, contentFile), content);

  html = html.replace(
    /<header class="thesis-hero"[^>]*>/,
    `<header class="thesis-hero" data-sb-object-id="${objectId}">`
  );

  html = html.replace(
    /<p class="thesis-kicker"[^>]*>[^<]*<\/p>/,
    `<p class="thesis-kicker" data-sb-field-path="kicker">${content.kicker}</p>`
  );
  html = html.replace(
    /(<header class="thesis-hero"[^>]*>[\s\S]*?)<h1[^>]*>[^<]*<\/h1>/,
    `$1<h1 data-sb-field-path="heading">${content.heading}</h1>`
  );
  html = html.replace(
    /<p class="thesis-meta"[^>]*>[\s\S]*?<\/p>/,
    `<p class="thesis-meta" data-sb-field-path="meta"><!--sb:meta-->${content.meta}<!--/sb:meta--></p>`
  );
  html = html.replace(
    /<p class="thesis-license"[^>]*>[\s\S]*?<\/p>/,
    `<p class="thesis-license" data-sb-field-path="license"><!--sb:license-->${content.license}<!--/sb:license--></p>`
  );

  const newAbstract = `
        <section class="thesis-abstract" aria-label="Résumé" data-sb-object-id="${objectId}">
          <h2 data-sb-field-path="abstractHeadingFr">${content.abstractHeadingFr}</h2>
          <div data-sb-field-path="abstractFr"><!--sb:abstractFr-->
            <p>${content.abstractFr}</p>
          <!--/sb:abstractFr--></div>
          <h2 lang="en" data-sb-field-path="abstractHeadingEn">${content.abstractHeadingEn}</h2>
          <div data-sb-field-path="abstractEn"><!--sb:abstractEn-->
            <p lang="en">${content.abstractEn}</p>
          <!--/sb:abstractEn--></div>
        </section>`;

  html = html.replace(/<section class="thesis-abstract"[\s\S]*?<\/section>/, newAbstract);

  const newToc = `
        <section class="thesis-toc" aria-label="Table des matières" data-sb-object-id="${objectId}">
          <h2 data-sb-field-path="tocHeading">${content.tocHeading}</h2>
          <ol class="thesis-toc__list" data-sb-field-path="toc"><!--sb:toc-->
            ${content.toc}
          <!--/sb:toc--></ol>
        </section>`;

  html = html.replace(/<section class="thesis-toc"[\s\S]*?<\/section>/, newToc);

  fs.writeFileSync(htmlPath, html);
  console.log(`Extracted ${contentFile} ← ${htmlFile}`);
}

function extractThesisSection({ slug, htmlFile }) {
  const contentFile = `content/pages/these-${slug}.json`;
  const objectId = contentFile;
  const htmlPath = path.join(root, htmlFile);
  let html = fs.readFileSync(htmlPath, 'utf8');

  const title = matchTitle(html);
  const description = matchAttr(html, 'name', 'description');
  const headingMatch = html.match(
    /<header class="thesis-section-header"[^>]*>\s*<h1[^>]*>([^<]*)<\/h1>/
  );
  const heading = headingMatch ? headingMatch[1] : '';

  let pageToc = '';
  const tocNav = extractTaggedInner(
    html,
    /<nav class="thesis-page-toc"[^>]*>/,
    '</nav>'
  );
  if (tocNav) {
    const ol = stripMarkers(tocNav.inner).match(/<ol[^>]*>([\s\S]*?)<\/ol>/);
    pageToc = ol ? ol[1].trim() : '';
  }

  const article = extractTaggedInner(
    html,
    /<article class="thesis-content"[^>]*>/,
    '</article>'
  );
  if (!article) throw new Error(`Missing thesis-content in ${htmlFile}`);
  // Footnotes live inside <article class="thesis-content"> in the generated HTML.
  const body = stripMarkers(article.inner);

  const content = {
    type: 'ThesisPage',
    title,
    description,
    slug: `these-${slug}`,
    urlPath: `/fr/these/${slug}/`,
    heading,
    pageToc,
    body,
  };

  writeJson(path.join(root, contentFile), content);

  html = html.replace(
    /<header class="thesis-section-header"[^>]*>\s*<h1[^>]*>[^<]*<\/h1>/,
    `<header class="thesis-section-header" data-sb-object-id="${objectId}">
          <h1 data-sb-field-path="heading">${heading}</h1>`
  );

  if (tocNav) {
    const tocBlock = `<nav class="thesis-page-toc" aria-label="Contenu de cette partie" data-sb-object-id="${objectId}">
          <h2>Dans cette partie</h2>
          <ol data-sb-field-path="pageToc"><!--sb:pageToc-->
            ${pageToc}
          <!--/sb:pageToc--></ol>
        </nav>`;
    html = html.replace(/<nav class="thesis-page-toc"[\s\S]*?<\/nav>/, tocBlock);
  }

  const annotatedArticle = `<article class="thesis-content" data-sb-object-id="${objectId}" data-sb-field-path="body"><!--sb:body-->
          ${body}
          <!--/sb:body--></article>`;
  html = html.replace(/<article class="thesis-content"[\s\S]*?<\/article>/, annotatedArticle);

  fs.writeFileSync(htmlPath, html);
  console.log(`Extracted ${contentFile} ← ${htmlFile}`);
}

function main() {
  fs.mkdirSync(contentDir, { recursive: true });
  extractThesisLanding();
  for (const section of THESIS_SECTIONS) {
    extractThesisSection(section);
  }
  console.log('Done. Run npm run build to verify sync.');
}

main();
