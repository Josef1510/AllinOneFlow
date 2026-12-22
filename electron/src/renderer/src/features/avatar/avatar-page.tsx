import { useCallback, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { DownloadIcon, LoaderCircleIcon, ScanFaceIcon } from 'lucide-react';
import { WorkspaceHeader } from '@/components/app-shell/workspace-header';
import { Button } from '@/components/ui/button';
import { ApiError, apiFetch, apiJson, describeError } from '@/lib/api/client';
import { saveLocalFile } from '@/lib/local-export';
import { createObjectUrl, revokeObjectUrl } from '@/lib/audio/object-url';

type Variant = 'coreml' | 'cuda' | 'directml' | 'cpu';
type Speed = 'realtime' | 'gpu' | 'slow';

interface Plan {
  variant: Variant;
  speed: Speed;
  gpu: { name: string; vendor: string; vram_gb: number } | null;
  os: string;
  machine: string;
}

interface InstallState {
  status: string;
  stage: string | null;
  message: string | null;
  log: string[];
}

interface TtsEngine {
  id: string;
  display_name: string;
  preset_voices: string[];
  default_voice?: string | null;
}

interface AvatarStatus {
  plan: Plan;
  installed: boolean;
  installing: boolean;
  install: InstallState;
  engines: TtsEngine[];
}

interface AvatarJob {
  id: string;
  status: 'queued' | 'rendering' | 'done' | 'error';
  stage: string | null;
  error: string | null;
  result?: { backend?: string; ms_per_frame?: number } | null;
  video_url?: string;
  narration?: { engine: string; duration_s: number } | null;
}

const LANGUAGES: [string, string][] = [
  ['tr', 'Türkçe'],
  ['en', 'English'],
  ['de', 'Deutsch'],
  ['fr', 'Français'],
  ['es', 'Español'],
  ['ar', 'العربية'],
];
const EMOTIONS = ['happy', 'sad', 'angry', 'surprised', 'neutral'] as const;
const INSTALL_STAGES = new Set(['starting', 'venv', 'packages', 'runtime', 'probe', 'done']);

export function AvatarPage() {
  const { t } = useTranslation();
  const [status, setStatus] = useState<AvatarStatus | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [photo, setPhoto] = useState<File | null>(null);
  const [audio, setAudio] = useState<File | null>(null);
  const [text, setText] = useState('');
  const [engine, setEngine] = useState('');
  const [language, setLanguage] = useState('tr');
  const [voice, setVoice] = useState('');
  const [emotion, setEmotion] = useState('');
  const [job, setJob] = useState<AvatarJob | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [videoUrl, setVideoUrl] = useState('');
  const [videoBlob, setVideoBlob] = useState<Blob | null>(null);
  const [saving, setSaving] = useState(false);
  const videoFetched = useRef<string | null>(null);

  const loadStatus = useCallback(async () => {
    try {
      const next = await apiJson<AvatarStatus>('/avatar/status');
      setStatus(next);
      setLoadError(null);
    } catch (err) {
      setLoadError(describeError(err));
    }
  }, []);

  useEffect(() => {
    void loadStatus();
  }, [loadStatus]);

  // Poll while an install runs.
  const busyInstalling = Boolean(status?.installing || status?.install.status === 'installing');
  useEffect(() => {
    if (!busyInstalling) return;
    const timer = window.setInterval(() => void loadStatus(), 2000);
    return () => window.clearInterval(timer);
  }, [busyInstalling, loadStatus]);

  // Pick a sensible default engine once the list arrives.
  useEffect(() => {
    if (!status || engine) return;
    const withVoices = status.engines.filter((item) => item.preset_voices.length > 0);
    const preferred =
      withVoices.find((item) => item.id === 'pockettts') ??
      withVoices.find((item) => item.id === 'piper') ??
      withVoices[0] ??
      status.engines[0];
    if (preferred) setEngine(preferred.id);
  }, [status, engine]);

  const selectedEngine = status?.engines.find((item) => item.id === engine) ?? null;
  useEffect(() => {
    if (!selectedEngine) return;
    setVoice(selectedEngine.default_voice ?? selectedEngine.preset_voices[0] ?? '');
  }, [selectedEngine]);

  // Poll the active render job.
  const activeJobId = job && (job.status === 'queued' || job.status === 'rendering') ? job.id : null;
  useEffect(() => {
    if (!activeJobId) return;
    const timer = window.setInterval(async () => {
      try {
        setJob(await apiJson<AvatarJob>('/avatar/jobs/' + activeJobId));
      } catch (err) {
        setActionError(describeError(err));
        window.clearInterval(timer);
      }
    }, 1500);
    return () => window.clearInterval(timer);
  }, [activeJobId]);

  // Fetch the finished MP4 once.
  useEffect(() => {
    if (!job || job.status !== 'done' || !job.video_url || videoFetched.current === job.id) return;
    videoFetched.current = job.id;
    void (async () => {
      try {
        const response = await apiFetch(job.video_url!);
        const blob = await response.blob();
        setVideoBlob(blob);
        setVideoUrl(createObjectUrl(blob) ?? '');
      } catch (err) {
        setActionError(describeError(err));
      }
    })();
  }, [job]);

  useEffect(() => {
    return () => {
      revokeObjectUrl(videoUrl);
    };
  }, [videoUrl]);

  const install = async () => {
    setActionError(null);
    try {
      await apiJson('/avatar/install', { method: 'POST' });
      await loadStatus();
    } catch (err) {
      setActionError(describeError(err));
    }
  };

  const render = async () => {
    if (!photo || submitting) return;
    if (!audio && !text.trim()) return;
    setSubmitting(true);
    setActionError(null);
    setJob(null);
    setVideoBlob(null);
    setVideoUrl('');
    videoFetched.current = null;
    try {
      const body = new FormData();
      body.append('photo', photo);
      if (audio) body.append('audio', audio);
      else body.append('text', text.trim());
      if (engine) body.append('engine', engine);
      if (language) body.append('language', language);
      if (voice) body.append('preset_voice', voice);
      if (emotion) body.append('emotion', emotion);
      setJob(await apiJson<AvatarJob>('/avatar/render', { method: 'POST', body }));
    } catch (err) {
      setActionError(
        err instanceof ApiError && err.status === 409 ? t('avatar.install_needed') : describeError(err),
      );
    } finally {
      setSubmitting(false);
    }
  };

  const save = async () => {
    if (!videoBlob || saving) return;
    setSaving(true);
    setActionError(null);
    try {
      await saveLocalFile(videoBlob, 'avatar.mp4');
    } catch (err) {
      setActionError(describeError(err));
    } finally {
      setSaving(false);
    }
  };

  const plan = status?.plan;
  const stageKey = (value: string | null) =>
    value && INSTALL_STAGES.has(value) ? 'avatar.stage_' + value : 'avatar.stage_starting';
  const jobStageKey = (value: string | null) =>
    value === 'narration'
      ? 'avatar.stage_narration'
      : value === 'rendering'
        ? 'avatar.stage_rendering'
        : 'avatar.stage_queued';

  return (
    <div className="flex h-full min-h-0 flex-col">
      <WorkspaceHeader>
        <ScanFaceIcon className="size-4" aria-hidden="true" />
        <h1>{t('avatar.title')}</h1>
      </WorkspaceHeader>
      <section className="@container studio-scrollbar min-h-0 min-w-0 flex-1 overflow-y-auto px-4 py-5 lg:px-7 lg:py-7">
        <div className="mx-auto max-w-3xl space-y-5">
          <p className="text-sm text-muted-foreground">{t('avatar.subtitle')}</p>

          {loadError && (
            <div className="rounded-xl border border-destructive/40 bg-destructive/5 p-4 text-sm">
              <p className="font-medium">{t('avatar.error_title')}</p>
              <p className="mt-1 text-muted-foreground">{loadError}</p>
              <Button variant="outline" size="sm" className="mt-3" onClick={() => void loadStatus()}>
                {t('avatar.retry')}
              </Button>
            </div>
          )}

          {plan && (
            <div className="rounded-xl border border-border/60 bg-card p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-semibold">{t('avatar.hardware')}</h2>
                <span className="rounded-full bg-muted px-2.5 py-0.5 text-xs text-muted-foreground">
                  {t('avatar.ready')}
                </span>
              </div>
              <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
                <dt className="text-muted-foreground">{t('avatar.runtime')}</dt>
                <dd>{t('avatar.variant_' + plan.variant)}</dd>
                <dt className="text-muted-foreground">{t('avatar.gpu')}</dt>
                <dd>{plan.gpu ? `${plan.gpu.name}${plan.gpu.vram_gb ? ` · ${plan.gpu.vram_gb} GB` : ''}` : t('avatar.gpu_none')}</dd>
                <dt className="text-muted-foreground">{t('avatar.speed')}</dt>
                <dd>{t('avatar.speed_' + plan.speed)}</dd>
              </dl>
            </div>
          )}

          {status && !status.installed && (
            <div className="rounded-xl border border-border/60 bg-card p-4">
              <h2 className="text-sm font-semibold">{t('avatar.install_title')}</h2>
              <p className="mt-1 text-sm text-muted-foreground">
                {t('avatar.install_desc', { runtime: plan ? t('avatar.variant_' + plan.variant) : '' })}
              </p>
              {busyInstalling ? (
                <div className="mt-3 space-y-2">
                  <p className="flex items-center gap-2 text-sm">
                    <LoaderCircleIcon className="size-4 animate-spin" aria-hidden="true" />
                    {t('avatar.installing')} · {t(stageKey(status.install.stage))}
                  </p>
                  {status.install.log.length > 0 && (
                    <pre className="max-h-40 overflow-auto whitespace-pre-wrap rounded-lg bg-muted/50 p-2 text-xs">
                      {status.install.log.slice(-6).join('\n')}
                    </pre>
                  )}
                </div>
              ) : (
                <Button className="mt-3" onClick={() => void install()}>
                  {t('avatar.install_button')}
                </Button>
              )}
              {status.install.status === 'error' && status.install.message && (
                <p className="mt-3 text-sm text-destructive">{status.install.message}</p>
              )}
            </div>
          )}

          {status?.installed && (
            <div className="space-y-4 rounded-xl border border-border/60 bg-card p-4">
              <div>
                <label className="text-sm font-medium" htmlFor="avatar-photo">
                  {t('avatar.photo')}
                </label>
                <input
                  id="avatar-photo"
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  className="mt-1 block w-full text-sm"
                  onChange={(event) => setPhoto(event.target.files?.[0] ?? null)}
                />
                <p className="mt-1 text-xs text-muted-foreground">{t('avatar.photo_hint')}</p>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <label className="flex flex-col gap-1 text-sm">
                  <span className="font-medium">{t('avatar.engine')}</span>
                  <select
                    className="h-9 rounded-md border border-input bg-background px-2 text-sm"
                    value={engine}
                    onChange={(event) => setEngine(event.target.value)}
                  >
                    {status.engines.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.display_name}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="flex flex-col gap-1 text-sm">
                  <span className="font-medium">{t('avatar.language')}</span>
                  <select
                    className="h-9 rounded-md border border-input bg-background px-2 text-sm"
                    value={language}
                    onChange={(event) => setLanguage(event.target.value)}
                  >
                    {LANGUAGES.map(([code, label]) => (
                      <option key={code} value={code}>
                        {label}
                      </option>
                    ))}
                  </select>
                </label>
                {selectedEngine && selectedEngine.preset_voices.length > 0 && (
                  <label className="flex flex-col gap-1 text-sm">
                    <span className="font-medium">{t('avatar.voice')}</span>
                    <select
                      className="h-9 rounded-md border border-input bg-background px-2 text-sm"
                      value={voice}
                      onChange={(event) => setVoice(event.target.value)}
                    >
                      {selectedEngine.preset_voices.map((item) => (
                        <option key={item} value={item}>
                          {item}
                        </option>
                      ))}
                    </select>
                  </label>
                )}
                <label className="flex flex-col gap-1 text-sm">
                  <span className="font-medium">{t('avatar.emotion')}</span>
                  <select
                    className="h-9 rounded-md border border-input bg-background px-2 text-sm"
                    value={emotion}
                    onChange={(event) => setEmotion(event.target.value)}
                  >
                    <option value="">{t('avatar.emotion_none')}</option>
                    {EMOTIONS.map((item) => (
                      <option key={item} value={item}>
                        {t('avatar.emotion_' + item)}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <div>
                <label className="text-sm font-medium" htmlFor="avatar-text">
                  {t('avatar.text_label')}
                </label>
                <textarea
                  id="avatar-text"
                  className="mt-1 min-h-24 w-full rounded-md border border-input bg-background p-2 text-sm"
                  placeholder={t('avatar.text_placeholder')}
                  maxLength={4000}
                  value={text}
                  disabled={Boolean(audio)}
                  onChange={(event) => setText(event.target.value)}
                />
              </div>

              <div>
                <label className="text-sm font-medium" htmlFor="avatar-audio">
                  {t('avatar.audio_label')}
                </label>
                <input
                  id="avatar-audio"
                  type="file"
                  accept="audio/wav,audio/mpeg,audio/mp4,audio/flac,audio/ogg"
                  className="mt-1 block w-full text-sm"
                  onChange={(event) => setAudio(event.target.files?.[0] ?? null)}
                />
                <p className="mt-1 text-xs text-muted-foreground">{t('avatar.audio_hint')}</p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <Button
                  onClick={() => void render()}
                  disabled={submitting || !photo || (!audio && !text.trim()) || activeJobId !== null}
                >
                  {submitting || activeJobId ? t('avatar.rendering') : t('avatar.render')}
                </Button>
                {job && job.status === 'error' && (
                  <span className="text-sm text-destructive">{job.error || t('avatar.error_title')}</span>
                )}
              </div>

              {actionError && <p className="text-sm text-destructive">{actionError}</p>}

              {job && (job.status === 'queued' || job.status === 'rendering') && (
                <p className="flex items-center gap-2 text-sm text-muted-foreground">
                  <LoaderCircleIcon className="size-4 animate-spin" aria-hidden="true" />
                  {t(jobStageKey(job.stage))}
                </p>
              )}

              {job?.status === 'done' && (
                <div className="space-y-3">
                  {videoUrl ? (
                    <>
                      <video
                        key={videoUrl}
                        src={videoUrl}
                        controls
                        playsInline
                        className="w-full max-w-md rounded-lg border border-border/60"
                      />
                      <div className="flex flex-wrap items-center gap-2">
                        <Button variant="outline" size="sm" onClick={() => void save()} disabled={saving}>
                          <DownloadIcon aria-hidden="true" />
                          {t('avatar.save')}
                        </Button>
                        {job.result?.ms_per_frame != null && (
                          <span className="text-xs text-muted-foreground">
                            {Math.round(Number(job.result.ms_per_frame))} ms · {job.result.backend}
                          </span>
                        )}
                      </div>
                    </>
                  ) : (
                    <p className="flex items-center gap-2 text-sm text-muted-foreground">
                      <LoaderCircleIcon className="size-4 animate-spin" aria-hidden="true" />
                      {t('avatar.loading_video')}
                    </p>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
