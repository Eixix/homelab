import Link from '@docusaurus/Link';
import Layout from '@theme/Layout';
import styles from './index.module.css';

const links = [
  {
    title: 'Container',
    href: '/docs/containers',
    description: 'Aufgabe und weiterführende Anleitungen für jeden Container im Compose-Stack.',
  },
  {
    title: 'Backups',
    href: '/docs/backup',
    description: 'Encrypted homelab backups, scheduling, storage-array sync, and restore outline.',
  },
  {
    title: 'Digital Legacy',
    href: '/docs/digital-legacy',
    description: 'Emergency plan, Bitwarden Emergency Access, and technical points of contact.',
  },
  {
    title: 'Storage Array',
    href: '/docs/storage-array-zfs',
    description: 'ZFS pool review, hardening options, scrub cadence, and alerting notes.',
  },
  {
    title: 'Network Isolation',
    href: '/docs/network-isolation',
    description: 'Current Docker network boundaries and the target per-stack hardening model.',
  },
  {
    title: 'Onboarding',
    href: '/docs/presentations/homelab-onboarding',
    description: 'Deutschsprachige Marp-Schulung fuer neue Homelab-Nutzer mit leichtem Corporate-Augenzwinkern.',
  },
];

export default function Home() {
  return (
    <Layout title="Homelab Docs" description="Homelab runbooks and architecture decisions">
      <main className={styles.main}>
        <section className={styles.hero}>
          <p className={styles.eyebrow}>Homelab</p>
          <h1>Operations notes without the archeology.</h1>
          <p className={styles.lede}>
            Runbooks, backup paths, and infrastructure decisions collected in one internal place.
          </p>
        </section>
        <section className={styles.grid}>
          {links.map((link) => (
            <Link className={styles.card} to={link.href} key={link.href}>
              <span>{link.title}</span>
              <p>{link.description}</p>
            </Link>
          ))}
        </section>
      </main>
    </Layout>
  );
}
