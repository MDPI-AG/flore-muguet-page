import {
  defineStackbitConfig,
  DocumentStringLikeFieldNonLocalized,
  SiteMapEntry,
} from '@stackbit/types';
import { GitContentSource } from '@stackbit/cms-git';

const biographyFields = [
  { name: 'title', type: 'string' as const, required: true, label: 'Page title (SEO)' },
  { name: 'description', type: 'string' as const, required: true, label: 'Meta description' },
  { name: 'slug', type: 'slug' as const, required: true, label: 'URL slug' },
  {
    name: 'lang',
    type: 'enum' as const,
    required: true,
    label: 'Language',
    options: [
      { label: 'English', value: 'en' },
      { label: 'Français', value: 'fr' },
    ],
  },
  { name: 'heading', type: 'string' as const, required: true, label: 'Section heading' },
  { name: 'portraitAlt', type: 'string' as const, required: true, label: 'Portrait alt text' },
  { name: 'body', type: 'html' as const, required: true, label: 'Biography text' },
  { name: 'cvFrLabel', type: 'string' as const, required: true, label: 'CV (FR) link label' },
  { name: 'cvEnLabel', type: 'string' as const, required: true, label: 'CV (EN) link label' },
];

const thesisPageFields = [
  { name: 'title', type: 'string' as const, required: true, label: 'Page title (SEO)' },
  { name: 'description', type: 'string' as const, required: true, label: 'Meta description' },
  { name: 'slug', type: 'slug' as const, required: true, label: 'Content slug' },
  { name: 'urlPath', type: 'string' as const, required: true, label: 'URL path' },
  { name: 'heading', type: 'string' as const, required: true, label: 'Page heading' },
  { name: 'pageToc', type: 'html' as const, label: 'In-page table of contents' },
  { name: 'body', type: 'html' as const, required: true, label: 'Chapter body (includes footnotes)' },
];

const thesisLandingFields = [
  { name: 'title', type: 'string' as const, required: true, label: 'Page title (SEO)' },
  { name: 'description', type: 'string' as const, required: true, label: 'Meta description' },
  { name: 'slug', type: 'slug' as const, required: true, label: 'Content slug' },
  { name: 'urlPath', type: 'string' as const, required: true, label: 'URL path' },
  { name: 'kicker', type: 'string' as const, required: true, label: 'Kicker' },
  { name: 'heading', type: 'string' as const, required: true, label: 'Thesis title' },
  { name: 'meta', type: 'html' as const, required: true, label: 'Meta line (author, date, HAL)' },
  { name: 'license', type: 'html' as const, required: true, label: 'License note' },
  { name: 'abstractHeadingFr', type: 'string' as const, required: true, label: 'Résumé heading' },
  { name: 'abstractFr', type: 'html' as const, required: true, label: 'Résumé (FR)' },
  { name: 'abstractHeadingEn', type: 'string' as const, required: true, label: 'Abstract heading' },
  { name: 'abstractEn', type: 'html' as const, required: true, label: 'Abstract (EN)' },
  { name: 'tocHeading', type: 'string' as const, required: true, label: 'TOC heading' },
  { name: 'toc', type: 'html' as const, required: true, label: 'Table of contents' },
];

function fieldValue(document: { fields: Record<string, unknown> }, name: string): string {
  return (document.fields[name] as DocumentStringLikeFieldNonLocalized)?.value ?? '';
}

export default defineStackbitConfig({
  stackbitVersion: '~0.6.0',
  nodeVersion: '18',
  ssgName: 'custom',
  devCommand: 'npm run dev -- --port {PORT}',
  experimental: {
    ssg: {
      name: 'static-html',
      logPatterns: {
        up: ['Serving at'],
      },
    },
  },
  postInstallCommand: 'npm install',
  contentSources: [
    new GitContentSource({
      rootPath: __dirname,
      contentDirs: ['content/pages'],
      models: [
        {
          name: 'BiographyPage',
          type: 'page',
          label: 'Biography page',
          labelField: 'title',
          hideContent: true,
          urlPath: '/{slug}',
          filePath: 'content/pages/{slug}.json',
          fields: biographyFields,
        },
        {
          name: 'ThesisLanding',
          type: 'page',
          label: 'Thesis landing',
          labelField: 'heading',
          hideContent: true,
          singleInstance: true,
          urlPath: '/fr/these/',
          filePath: 'content/pages/these.json',
          fields: thesisLandingFields,
        },
        {
          name: 'ThesisPage',
          type: 'page',
          label: 'Thesis section',
          labelField: 'heading',
          hideContent: true,
          urlPath: '/fr/these/',
          filePath: 'content/pages/{slug}.json',
          fields: thesisPageFields,
        },
      ],
      assetsConfig: {
        referenceType: 'static',
        staticDir: 'assets',
        uploadDir: 'uploads',
        publicPath: '/assets',
      },
    }),
  ],
  siteMap: ({ documents }): SiteMapEntry[] => {
    const pageModels = new Set(['BiographyPage', 'ThesisLanding', 'ThesisPage']);
    return documents
      .filter((document) => pageModels.has(document.modelName))
      .map((document) => {
        if (document.modelName === 'BiographyPage') {
          let slug = fieldValue(document, 'slug').replace(/^\/+/, '');
          const urlPath = !slug || slug === 'index' ? '/' : `/${slug}/`;
          return {
            stableId: document.id,
            urlPath,
            document,
            isHomePage: urlPath === '/',
          };
        }

        const urlPath = fieldValue(document, 'urlPath') || '/fr/these/';
        return {
          stableId: document.id,
          urlPath,
          document,
          isHomePage: false,
        };
      });
  },
});
