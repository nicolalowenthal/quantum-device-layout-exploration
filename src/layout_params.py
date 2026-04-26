from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Mapping


@dataclass(frozen=True)
class LayoutParams:
    """Validated parameter set for a single layout candidate.

    All geometric quantities are expressed in micrometres.
    The class is intentionally small and explicit so the rest of the project can
    operate on named attributes instead of loosely typed dictionaries.
    """

    pad_width: float
    pad_height: float
    pad_gap: float
    resonator_length: float
    cpw_width: float
    cpw_gap: float
    coupler_gap: float
    feedline_gap: float
    min_spacing: float
    min_width: float
    substrate_epsilon_r: float = 11.45
    coupling_finger_length: float = 80.0
    fabrication_bias_sigma: float = 1.5
    robustness_trials: int = 24

    def __post_init__(self) -> None:
        positive_fields = {
            'pad_width': self.pad_width,
            'pad_height': self.pad_height,
            'pad_gap': self.pad_gap,
            'resonator_length': self.resonator_length,
            'cpw_width': self.cpw_width,
            'cpw_gap': self.cpw_gap,
            'coupler_gap': self.coupler_gap,
            'feedline_gap': self.feedline_gap,
            'min_spacing': self.min_spacing,
            'min_width': self.min_width,
            'substrate_epsilon_r': self.substrate_epsilon_r,
            'coupling_finger_length': self.coupling_finger_length,
            'fabrication_bias_sigma': self.fabrication_bias_sigma,
        }
        for name, value in positive_fields.items():
            if value <= 0:
                raise ValueError(f'{name} must be positive, got {value!r}')
        if self.robustness_trials <= 0:
            raise ValueError('robustness_trials must be positive')

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> 'LayoutParams':
        return cls(
            pad_width=float(data['pad_width']),
            pad_height=float(data['pad_height']),
            pad_gap=float(data['pad_gap']),
            resonator_length=float(data['resonator_length']),
            cpw_width=float(data['cpw_width']),
            cpw_gap=float(data['cpw_gap']),
            coupler_gap=float(data['coupler_gap']),
            feedline_gap=float(data['feedline_gap']),
            min_spacing=float(data['min_spacing']),
            min_width=float(data['min_width']),
            substrate_epsilon_r=float(data.get('substrate_epsilon_r', 11.45)),
            coupling_finger_length=float(data.get('coupling_finger_length', 80.0)),
            fabrication_bias_sigma=float(data.get('fabrication_bias_sigma', 1.5)),
            robustness_trials=int(data.get('robustness_trials', 24)),
        )

    def to_dict(self) -> dict[str, float | int]:
        return asdict(self)
