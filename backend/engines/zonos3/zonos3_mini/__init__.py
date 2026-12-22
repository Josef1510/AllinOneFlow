"""ZONOS3-Mini (Zyphra), the transformers port, vendored from Zyphra/ZONOS3-Mini-hf.

The model repo ships this code as ``trust_remote_code``; AllinOneFlow imports
this pinned copy instead, so nothing fetched at load time is executed.

Source: https://huggingface.co/Zyphra/ZONOS3-Mini-hf at revision
e39d30df560125d9c434acd5cb0e83e4c2d64e0d (the revision pinned in
``engines/zonos3/constants.py``). Synced from the MIT-licensed Voicebox
vendor copy (github.com/jamiepine/voicebox, backend/vendor/zonos3_mini) at
the same revision.

Licences: see NOTICE and licenses/ in this directory (MIT code with
Apache-2.0 and BSD-2-Clause parts). The weights are Apache-2.0.
"""

from .configuration_zonos3 import Zonos3MiniConfig
from .modeling_zonos3 import Zonos3MiniForTextToSpeech

__all__ = ["Zonos3MiniConfig", "Zonos3MiniForTextToSpeech"]
