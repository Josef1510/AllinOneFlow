# AllinOneFlow — License Notice

## Abbreviation

AGPL-3.0-only

## Notice

AllinOneFlow is a fork of **VoiceStudio**, Copyright 2024-present Palash Debnath
and VoiceStudio contributors. Modifications for AllinOneFlow are Copyright
2026 AllinOneFlow contributors. See [`MODIFICATIONS.md`](MODIFICATIONS.md) for
the list of changes.

AllinOneFlow is **free and open-source software, licensed under the GNU Affero
General Public License, Version 3 (AGPL-3.0-only)**. You are free to use, copy,
modify, and redistribute it, including commercial and internal business use.

Because this is the **Affero** GPL, one additional obligation applies: if you
modify AllinOneFlow and make that modified version available to others over a
network, you must also offer those users the complete corresponding source code
of your modified version under these same AGPL-3.0 terms. See the full text in
[`LICENSE`](LICENSE).

AllinOneFlow has **no paid tier and no commercial dual license**. The upstream
project's commercial license and Pro features are not part of this fork and are
not offered by AllinOneFlow.

Model weights, tokenizers, and other third-party assets retain their own terms;
this application license does not grant or summarize rights under those
separate terms.

### Scope

These terms cover the AllinOneFlow application — the Electron desktop and web
app (`electron/`), its native desktop helper (`native/`), the FastAPI backend
(`backend/`), the unified command package (`cli/`), and supporting build /
packaging files (`scripts/`, `deploy/`, `.github/`). Electron components adapted
from T3 Code keep their MIT notice in `electron/T3CODE-LICENSE.txt`.

The bundled `omnivoice/` Python package — the underlying TTS model by Han Zhu —
is **separately licensed under Apache License 2.0** by its upstream authors and
is not relicensed here. Apache License 2.0 is compatible with, and may be
combined under, the GNU AGPL-3.0. See `pyproject.toml`.

Downloaded model weights are not relicensed by AllinOneFlow. The default
`k2-fsa/OmniVoice` model card identifies its code as Apache-2.0 and pretrained
weights as CC-BY-NC. Its `audio_tokenizer/LICENSE` contains separate Boson
Higgs Audio 2 and Meta Llama community terms. Check each model's license in the
Model Manager before commercial use.

The maintained About panel displays selected model credits and required literal
Higgs Audio and Llama attribution text. See [model credit sources](docs/model-credits.md)
for evidence and remaining gaps.

The [model licence records](backend/config/model_licenses.json) distinguish
inspected non-commercial terms from unreviewed upstream metadata. A false
commercial-use flag includes unresolved review; it is not a claim that every
listed model forbids commercial use.

Third-party dependencies retain their own licenses. See `bun.lock`, `uv.lock`,
and `native/desktop-bridge/Cargo.lock` for the resolved set.

### Reference

The full canonical text of the GNU Affero General Public License, Version 3 is
reproduced verbatim in [`LICENSE`](LICENSE). The authoritative copy lives at
<https://www.gnu.org/licenses/agpl-3.0.txt>.
