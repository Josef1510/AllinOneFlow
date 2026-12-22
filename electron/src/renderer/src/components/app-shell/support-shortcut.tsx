import { GithubStar } from './github-star';

/** AllinOneFlow is 100% free: the header keeps only the source-code star. */
export function SupportShortcut() {
  return (
    <div className="flex shrink-0 items-center gap-1.5">
      <GithubStar />
    </div>
  );
}
