import { LightbulbIcon, ShieldCheckIcon, StarIcon } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { InstagramIcon, TelegramIcon } from '@/components/brand-icons';
import { brandIcon, studioCat } from '@/lib/brand';
import { ReportBug } from '@/components/report-bug';
import { ExternalLink } from '@/components/external-link';
import {
  INSTAGRAM_URL,
  ISSUES_URL,
  REPO_URL,
  SECURITY_URL,
  TELEGRAM_URL,
} from '@shared/utils/contactLinks';
import './support-settings.css';

export function SupportSettings() {
  const { t } = useTranslation();
  const channels = [
    ['contact.instagram', INSTAGRAM_URL, InstagramIcon],
    ['contact.telegram', TELEGRAM_URL, TelegramIcon],
    ['contact.feature_cta', ISSUES_URL, LightbulbIcon],
    ['support.star_github', REPO_URL, StarIcon],
    ['contact.security_cta', SECURITY_URL, ShieldCheckIcon],
  ] as const;

  return (
    <div className="support-studio">
      <header className="support-intro">
        <div>
          <div className="mb-2 flex items-center gap-2 text-sm font-semibold">
            <img src={brandIcon} alt="" width={22} height={22} />
            {t('app.name')}
          </div>
          <h2>{t('donate.title')}</h2>
          <div className="mt-2 flex flex-wrap gap-x-4">
            <ExternalLink
              href={REPO_URL + '/blob/main/.github/CONTRIBUTING.md'}
              variant="link"
              className="px-0"
            >
              {t('support.contributing')}
            </ExternalLink>
            <ExternalLink href={REPO_URL + '/blob/main/LICENSE'} variant="link" className="px-0">
              AGPL-3.0
            </ExternalLink>
          </div>
        </div>
        <img className="support-cat" src={studioCat} alt="" width={128} height={128} />
      </header>

      <section className="support-contact" aria-labelledby="support-contact-heading">
        <div className="support-section-heading">
          <h2 id="support-contact-heading">{t('contact.channels_label')}</h2>
        </div>
        <div className="support-channel-grid">
          <ReportBug variant="ghost" />
          {channels.map(([label, href, Icon]) => (
            <ExternalLink key={href} href={href} variant="ghost" showIcon={false}>
              <Icon aria-hidden="true" />
              <span>{t(label)}</span>
            </ExternalLink>
          ))}
        </div>
      </section>
    </div>
  );
}
