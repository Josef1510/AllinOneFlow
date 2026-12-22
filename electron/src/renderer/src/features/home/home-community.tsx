import { Link } from '@tanstack/react-router';
import { ArrowUpRightIcon } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { GitHubIcon, InstagramIcon, TelegramIcon } from '@/components/brand-icons';
import { ExternalLink } from '@/components/external-link';
import { studioCat } from '@/lib/brand';
import { INSTAGRAM_URL, REPO_URL, TELEGRAM_URL } from '@shared/utils/contactLinks';

export function HomeCommunity() {
  const { t } = useTranslation();
  return (
    <div className="home-community">
      <Link to="/settings/support" className="home-community-support">
        <img src={studioCat} alt="" width={72} height={72} loading="lazy" />
        <span>{t('support.tab_support')}</span>
        <ArrowUpRightIcon aria-hidden="true" className="size-4" />
      </Link>
      <div className="min-w-0">
        <div className="home-community-contacts">
          {[
            { href: REPO_URL, label: t('support.sourceCode'), icon: GitHubIcon },
            { href: INSTAGRAM_URL, label: t('contact.instagram'), icon: InstagramIcon },
            { href: TELEGRAM_URL, label: t('contact.telegram'), icon: TelegramIcon },
          ].map(({ href, label, icon: Icon }) => (
            <ExternalLink
              key={href}
              href={href}
              variant="ghost"
              showIcon={false}
              className="home-community-contact"
            >
              <Icon aria-hidden="true" data-slot="contact-icon" className="size-4 shrink-0" />
              {label}
            </ExternalLink>
          ))}
        </div>
      </div>
    </div>
  );
}
