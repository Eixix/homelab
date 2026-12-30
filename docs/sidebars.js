// @ts-check

const category = (label, items) => ({type: 'category', label, items});
const services = (label, names) => category(label, names.map(name => 'containers/' + name));

/** @type {import('@docusaurus/plugin-content-docs').SidebarsConfig} */
const sidebars = {
  homelabSidebar: [
    'start',
    category('Türklingel und Telefonie', [
      'containers/go2rtc',
      'asterisk-ivr',
      'containers/doorbell-sip',
      'containers/doorbell-webhook',
      'containers/asterisk',
      'containers/asterisk-status',
    ]),
    category('Betrieb und Sicherheit', [
      'backup',
      'storage-array-zfs',
      'digital-legacy',
      'network-isolation',
      'anti-bot',
      'traefik-access-logs',
      'service-template',
    ]),
    {
      ...category('Dienste', [
        services('Haus und Alltag', ['homeassistant', 'evcc', 'kitchenowlfront', 'kitchenowlback', 'actual-server', 'breadventures', 'pizza', 'zahldeineschuldenan']),
        services('Medien und Dokumente', ['immich_server', 'immich_machine_learning', 'immich_postgres', 'immich_redis', 'kavita', 'paperless-web', 'paperless-db', 'paperless-broker']),
        services('Netzwerk und Zugriff', ['adguardhome', 'traefik', 'step-ca', 'cloudflare-ddns', 'vaultwarden', 'error-pages']),
        services('Monitoring', ['grafana', 'alloy', 'loki', 'beszel', 'beszel-agent', 'monitoring-permissions']),
        services('Web und Automatisierung', ['homepage', 'docs', 'n8n', 'shlink', 'shlink-web', 'shlink-database']),
        services('Anubis', ['anubis-birthday', 'anubis-flag-quiz', 'anubis-mtg-hand-oracle', 'anubis-tournament', 'anubis-zahldeineschuldenan']),
      ]),
      link: {type: 'generated-index', slug: '/containers'},
    },
    'presentations/homelab-onboarding',
  ],
};

export default sidebars;
