from __future__ import annotations

from typing import Literal

import numpy as np
from numpy.typing import NDArray

class SoundFileError(Exception): ...

class _SoundFileInfo:
    frames: int
    channels: int
    format: str | None

def info(file: str, verbose: bool = ...) -> _SoundFileInfo: ...
def read(
    file: str,
    *,
    dtype: Literal["float32"],
    always_2d: bool = ...,
) -> tuple[NDArray[np.float32], int]: ...
