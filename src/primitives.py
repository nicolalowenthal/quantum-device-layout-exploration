from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Rect:
    """Axis-aligned rectangle used by the layout exploration pipeline.

    Parameters
    ----------
    name:
        Human-readable identifier.
    kind:
        Semantic group used for plotting and export (pad, trace, marker, keepout).
    x, y:
        Lower-left corner in micrometres.
    w, h:
        Width and height in micrometres.
    net:
        Optional connectivity label. Shapes on the same net may touch or overlap.
    checked:
        When False, the shape is ignored by geometric rule checks.
    """

    name: str
    kind: str
    x: float
    y: float
    w: float
    h: float
    net: str | None = None
    checked: bool = True

    def __post_init__(self) -> None:
        if self.w <= 0 or self.h <= 0:
            raise ValueError(f"Rectangle {self.name!r} must have strictly positive size")

    @property
    def x2(self) -> float:
        return self.x + self.w

    @property
    def y2(self) -> float:
        return self.y + self.h

    @property
    def area(self) -> float:
        return self.w * self.h

    @property
    def centre_x(self) -> float:
        return self.x + 0.5 * self.w

    @property
    def centre_y(self) -> float:
        return self.y + 0.5 * self.h

    def to_dict(self) -> dict[str, float | str | bool | None]:
        return asdict(self)
