from __future__ import annotations

from xml.etree.ElementTree import Element as XmlElement

class _DrawingElement: ...

class Drawing:
    def __init__(
        self,
        filename: str = ...,
        size: tuple[str, str] = ...,
        **extra: object,
    ) -> None: ...
    def set_metadata(self, element: XmlElement) -> None: ...
    def rect(
        self,
        *,
        insert: tuple[float, float],
        size: tuple[float, float],
        **attributes: object,
    ) -> _DrawingElement: ...
    def text(
        self,
        text: str,
        *,
        insert: tuple[float, float],
        **attributes: object,
    ) -> _DrawingElement: ...
    def line(
        self,
        *,
        start: tuple[float, float],
        end: tuple[float, float],
        **attributes: object,
    ) -> _DrawingElement: ...
    def add(self, element: _DrawingElement) -> None: ...
    def tostring(self) -> str: ...
