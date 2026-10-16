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
    return documents
      .filter((document) => document.modelName === 'BiographyPage')
      .map((document) => {
        const slug = fieldValue(document, 'slug').replace(/^\/+/, '');
        const urlPath = !slug || slug === 'index' ? '/' : `/${slug}/`;
        return {
          stableId: document.id,
          urlPath,
          document,
          isHomePage: urlPath === '/',
        };
      });
  },
});
