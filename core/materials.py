# core/materials.py
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, Dict


@dataclass
class Support:
    """
    TiO2-based support, with optional doping information.
    """
    id: str
    name: str                  # e.g. "Nb-doped TiO2 (5 at.%)"
    base_material: str         # e.g. "TiO2"
    doping_element: Optional[str] = None   # e.g. "Nb", "N"
    doping_level_at_percent: Optional[float] = None
    extra: Dict[str, object] = None


@dataclass
class Catalyst:
    """
    Ir / IrO2 catalyst on a support.
    """
    id: str
    name: str
    support: Support
    ir_loading_mg_cm2: float
    ir_particle_size_nm: Optional[float] = None
    ir_dispersion_descriptor: Optional[str] = None  # "high", "medium", "low"
    notes: Optional[str] = None
