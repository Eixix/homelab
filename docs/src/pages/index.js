import Link from '@docusaurus/Link';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import Layout from '@theme/Layout';
import styles from './index.module.css';

const sections = [
  ['containers/go2rtc', 'Türklingel', 'Doorbell', 'Kamerabild, Gegensprechen und Klingelruf prüfen.', 'Check video, two-way audio and calls.'],
  ['asterisk-ivr', 'Telefonie', 'Telephony', 'Vodafone-Anschlüsse und Telefonmenüs verwalten.', 'Manage Vodafone lines and phone menus.'],
  ['backup', 'Sicherung und Wiederherstellung', 'Backup and restore', 'Archive prüfen und Daten wiederherstellen.', 'Verify archives and restore data.'],
  ['containers', 'Dienste', 'Services', 'Container nach Aufgaben durchsuchen.', 'Browse containers by function.'],
  ['network-isolation', 'Netzwerk', 'Networking', 'Interne Netze und externe Zugänge nachvollziehen.', 'Review internal networks and external access.'],
  ['digital-legacy', 'Notfallzugang', 'Emergency access', 'Zuständigkeiten und Zugriff auf den Passworttresor.', 'Find contacts and request vault access.'],
];

export default function Home() {
  const {i18n} = useDocusaurusContext();
  const english = i18n.currentLocale === 'en';
  const title = english ? 'Homelab handbook' : 'Homelab-Handbuch';
  return (
    <Layout title={title}>
      <main className={styles.main}>
        <h1>{title}</h1>
        <section className={styles.grid}>
          {sections.map(([path, german, englishTitle, description, englishDescription]) => (
            <Link className={styles.card} to={'/docs/' + path} key={path}>
              <span>{english ? englishTitle : german}</span>
              <p>{english ? englishDescription : description}</p>
            </Link>
          ))}
        </section>
      </main>
    </Layout>
  );
}
