# core/analysis.py
from __future__ import annotations
from typing import List, Dict, Any
import pandas as pd

from core.materials import Catalyst
from core.experiments import LSVResult


def results_to_dataframe(results: List[LSVResult]) -> pd.DataFrame:
    rows: List[Dict[str, Any]] = []
    for r in results:
        c = r.catalyst
        s = c.support
        rows.append(
            {
                "catalyst_id": c.id,
                "catalyst_name": c.name,
                "support_base": s.base_material,
                "doping_element": s.doping_element,
                "doping_level_at_percent": s.doping_level_at_percent,
                "ir_particle_size_nm": c.ir_particle_size_nm,
                "ir_dispersion_descriptor": c.ir_dispersion_descriptor,
                "overpotential_mV": r.overpotential_mV,
                "ecsa_cm2_per_mgIr": r.ecsa_cm2_per_mgIr,
            }
        )
    return pd.DataFrame(rows)
