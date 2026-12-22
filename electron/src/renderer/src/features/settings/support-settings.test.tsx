import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
const mock = vi.hoisted(() => ({ open: vi.fn().mockResolvedValue(undefined), navigate: vi.fn() }));
vi.mock('@/components/bridge', () => ({
  getBridge: () => ({ files: { openExternal: mock.open } }),
}));
vi.mock('react-i18next', async (importOriginal) => ({
  ...(await importOriginal<typeof import('react-i18next')>()),
  useTranslation: () => ({ t: (key: string) => key }),
}));
vi.mock('@tanstack/react-router', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@tanstack/react-router')>()),
  useSearch: () => ({}),
  useNavigate: () => mock.navigate,
}));
import { SupportSettings } from './support-settings';
import {
  INSTAGRAM_URL,
  ISSUES_URL,
  REPO_URL,
  SECURITY_URL,
  TELEGRAM_URL,
} from '@shared/utils/contactLinks';
afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

it('links support to Instagram, Telegram and GitHub, never to a payment page', () => {
  render(<SupportSettings />);
  expect(screen.getByRole('link', { name: 'support.contributing' })).toHaveAttribute(
    'href',
    REPO_URL + '/blob/main/.github/CONTRIBUTING.md',
  );
  expect(screen.getByRole('link', { name: 'AGPL-3.0' })).toHaveAttribute(
    'href',
    REPO_URL + '/blob/main/LICENSE',
  );
  for (const [name, href] of [
    ['contact.instagram', INSTAGRAM_URL],
    ['contact.telegram', TELEGRAM_URL],
    ['contact.feature_cta', ISSUES_URL],
    ['support.star_github', REPO_URL],
    ['contact.security_cta', SECURITY_URL],
  ] as const) {
    expect(screen.getByRole('link', { name })).toHaveAttribute('href', href);
  }
  expect(screen.queryByRole('link', { name: /PayPal|Ko-fi|GitHub Sponsors/ })).toBeNull();
  expect(mock.open).not.toHaveBeenCalled();
});
