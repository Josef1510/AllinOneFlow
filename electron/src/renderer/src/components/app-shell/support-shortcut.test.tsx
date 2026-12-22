import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';

vi.mock('./github-star', () => ({ GithubStar: () => <span>github-star</span> }));

import { SupportShortcut } from './support-shortcut';

afterEach(() => cleanup());

it('shows only the source-code star and no Pro upsell', () => {
  render(<SupportShortcut />);
  expect(screen.getByText('github-star')).toBeTruthy();
  expect(screen.queryByText('supportPlans.pro')).toBeNull();
});
