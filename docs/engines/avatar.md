# Avatar (photo + narration → talking-head video)

The **Avatar** page turns one frontal photo and a narration into a lip-synced
talking-head MP4. It runs fully on your computer: no account, no cloud key and
no per-render limit.

## Engine and licence

- Engine: [Ampixa talkinghead](https://github.com/Ampixa/talkinghead)
  (Apache-2.0, code and weights), a small student of Ant Group's Ditto.
- Model weights: [`ampixa/talkinghead`](https://huggingface.co/ampixa/talkinghead)
  on Hugging Face (~169 MB for the real-time set, ~248 MB for the full set).
  They download once on first use into the Hugging Face cache.
- Pinned revision: `7200e67e3522fb4875bd64d3024d58872ad36445`.
- The engine runs in its own virtual environment under
  `DATA_DIR/engines/avatar`; the main app environment is never changed.
- Weights are trained for English and Nepali. Other languages (for example
  Turkish) still drive the mouth with the speech, but the lip-sync accuracy
  for them has not been measured upstream.

## Runtime chosen per computer

The **Install** button writes the fastest build the machine can actually run.
Detection runs before install and is shown on the page (GPU, renderer,
expected speed):

| Machine | Renderer | First install size | Speed |
| --- | --- | --- | --- |
| Apple Silicon (macOS arm64) | Core ML | ~170 MB + Python packages | Real time (about 37–40 ms/frame) |
| NVIDIA GPU (Windows / Linux) | PyTorch CUDA (TensorRT when you install it) | ~2–3 GB (CUDA PyTorch) | Fast (GPU) |
| Windows with a GPU (AMD, Intel or NVIDIA, DirectX 12) | ONNX Runtime **DirectML** | ~170 MB + packages + 24 MB DirectML runtime | Fast: measured 36–39 ms/frame on an AMD Radeon RX 9060 XT (real time); 113–123 ms/frame on an RTX 3050 Ti laptop upstream |
| Anything else | PyTorch on CPU (full renderer) | ~1 GB | Slow: about 2 s/frame upstream; an 8.6 s clip took 23 minutes |

The variant is picked automatically. You can force one with
`OMNIVOICE_AVATAR_VARIANT=coreml|cuda|directml|cpu` before starting the app.

Notes:

- DirectML is the Windows GPU path for AMD and Intel cards. The upstream
  project qualified it on one Windows laptop; on other DX12 cards it is
  requested explicitly (`onnx-directml`) and falls back to CPU if it fails.
- If a GPU install fails, the page stays usable: set the env var to `cpu` and
  install again.
- The install probe runs the renderer once with random data so the page knows
  the chosen path really works before it reports "installed".

## How a render works

1. You choose a photo (JPG, PNG or WebP, one person facing the camera, mouth
   closed) and either type narration text or attach an audio clip
   (WAV, MP3, M4A, FLAC, OGG).
2. Text narration is synthesized by the app's own TTS engines (the same list as
   Settings → Models → TTS, for example PocketTTS for Turkish). Voice, language
   and an optional expression (`happy`, `sad`, `angry`, `surprised`, `neutral`)
   can be picked on the page.
3. A sidecar process runs the lip-sync model and writes an MP4 (H.264 + AAC,
   25 fps) into the job folder. The page polls the job and shows the result
   with a Save button.

The engine is not installed with the app itself: the page shows the detected
hardware and one **Install** button, like the other sidecar engines.

## Speed

- One sidecar process stays warm between renders (`--serve` mode). It keeps
  the loaded renderer and up to two registered faces in memory, keyed by the
  photo's content. The second render with the same photo skips the start-up
  and face setup: measured 4.2 s/frame loop and 5.1 s total for a 3.4 s clip
  on an AMD Radeon RX 9060 XT (DirectML), against about 10 s for the first
  version that started a new process per render.
- Hardware detection and the TTS engine list are cached (hardware: for the
  process lifetime; engine list: 30 s). `/avatar/status` answers in about
  20 ms after the first call instead of about 2 s.
- The GPT-SoVITS reachability check in the shared engine list is cached for
  10 s, so other pages that list engines also stop paying its 2 s timeout.
- Each job's `result` carries `ms_per_frame`, `total_s` and the engine's own
  timings (`audio_motion_s`, `render_s`, `reused_avatar`).
- A failed first upload leaves no empty job folder: all fields are checked
  before the folder is created.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/avatar/status` | Detected plan (variant, GPU, speed), install state, available TTS engines |
| POST | `/avatar/install` | Start (or report) the one-click install for this machine |
| POST | `/avatar/render` | Multipart: `photo` + (`text` or `audio`), optional `engine`, `language`, `preset_voice`, `emotion`, `head_motion`, `gestures`, `seed`. Returns a job |
| GET | `/avatar/jobs/{id}` | Job state: `queued`, `rendering` (`stage`: `narration` / `rendering`), `done`, `error` |
| GET | `/avatar/jobs/{id}/video` | The finished MP4 |

## Limits and tips

- Photo: up to 25 MB. Audio: up to 100 MB. Text: up to 4000 characters.
- One render runs at a time per app process.
- Use a sharp, front-facing photo with the mouth closed; profiles, coverings
  and heavily stylised faces may fail with "no usable frontal face found".
- The output carries the engine's metadata comment that marks it as
  AI-generated video. Do not use it to make real people say things they did
  not say.
- Timeout for a render: `OMNIVOICE_AVATAR_TIMEOUT_S` (default 7200 s).
- Uninstall by deleting `DATA_DIR/engines/avatar` (and the cached weights
  under the Hugging Face cache if you want the disk space back).

## Troubleshooting

- *"renderer probe failed"*: the GPU path did not work on this machine. Set
  `OMNIVOICE_AVATAR_VARIANT=cpu`, restart, and install again.
- *"no usable frontal face found"*: use another photo.
- *"avatar engine is not installed"*: click Install on the Avatar page.
- *TTS engine refuses the language*: pick a language the selected engine
  supports (for example Turkish on PocketTTS or Piper) or attach an audio clip
  made elsewhere.
