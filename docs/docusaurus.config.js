// @ts-check
import {themes as prismThemes} from 'prism-react-renderer';

/** @type {import('@docusaurus/types').Config} */
const config = {
  title: 'Homelab Docs',
  tagline: 'Runbooks, infrastructure, and operating decisions',
  url: 'https://docs.home',
  baseUrl: '/',
  organizationName: 'Eixix',
  projectName: 'homelab',
  onBrokenLinks: 'throw',
  i18n: {
    defaultLocale: 'de',
    locales: ['de', 'en'],
  },
  presets: [
    [
      'classic',
      /** @type {import('@docusaurus/preset-classic').Options} */
      ({
        docs: {
          path: '.',
          routeBasePath: 'docs',
          sidebarPath: './sidebars.js',
          exclude: [
            'node_modules/**',
            'src/**',
            'static/**',
            'build/**',
            'i18n/**',
            '.docusaurus/**',
          ],
        },
        blog: false,
        theme: {
          customCss: './src/css/custom.css',
        },
      }),
    ],
  ],
  themeConfig:
    /** @type {import('@docusaurus/preset-classic').ThemeConfig} */
    ({
      colorMode: {
        defaultMode: 'dark',
        respectPrefersColorScheme: true,
      },
      navbar: {
        title: 'Homelab Docs',
        items: [
          {
            type: 'docSidebar',
            sidebarId: 'homelabSidebar',
            position: 'left',
            label: 'Handbuch',
          },
          {type: 'localeDropdown', position: 'right'},
          {
            href: 'https://github.com/Eixix/homelab',
            label: 'GitHub',
            position: 'right',
          },
        ],
      },
      footer: {
        style: 'dark',

      },
      prism: {
        theme: prismThemes.github,
        darkTheme: prismThemes.dracula,
      },
    }),
};

export default config;
