# core/experiments.py
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional

from pathlib import Path

from ontology.jsonld_graph import JsonLdGraph
from core.materials import Catalyst


H2 = "https://w3id.org/h2kg/hydrogen-ontology#"
QUDT = "http://qudt.org/schema/qudt/"

DATAPOINT_TYPE = H2 + "DataPoint"
PROP_OVERPOTENTIAL = H2 + "Overpotential"
PROP_ECSA = H2 + "ElectrochemicallyActiveSurfaceArea"


@dataclass
class QuantityValue:
    iri: str
    numeric_value: Optional[float]
    quantity_kind: Optional[str]
    unit: Optional[str]


@dataclass
class DataPoint:
    iri: str
    property_iri: str
    quantity: QuantityValue
    normalized_to: Optional[str] = None


@dataclass
class LSVResult:
    catalyst: Catalyst
    overpotential_mV: Optional[float]
    ecsa_cm2_per_mgIr: Optional[float]


def _first(node: dict, pred: str):
    vals = node.get(pred, [])
    return vals[0] if vals else None


def _quantity_from_graph(g: JsonLdGraph, iri: str) -> QuantityValue:
    node = g.get(iri)
    if node is None:
        raise KeyError(f"QuantityValue {iri} not found")

    num = _first(node, QUDT + "numericValue")
    qkind = _first(node, QUDT + "quantityKind")
    unit = _first(node, QUDT + "unit")

    num_val = num.get("@value") if num else None

    return QuantityValue(
        iri=iri,
        numeric_value=float(num_val) if num_val is not None else None,
        quantity_kind=qkind["@id"] if isinstance(qkind, dict) else None,
        unit=unit["@id"] if isinstance(unit, dict) else None,
    )


def datapoints_for_property(g: JsonLdGraph, property_iri: str) -> List[DataPoint]:
    dps = g.all_of_type(DATAPOINT_TYPE)
    out: List[DataPoint] = []
    for n in dps:
        prop = _first(n, H2 + "ofProperty")
        if not prop or prop.get("@id") != property_iri:
            continue

        qv = _first(n, H2 + "hasQuantityValue")
        norm = _first(n, H2 + "normalizedTo")

        qv_obj = _quantity_from_graph(g, qv["@id"]) if qv else None

        out.append(
            DataPoint(
                iri=n["@id"],
                property_iri=property_iri,
                quantity=qv_obj,
                normalized_to=norm["@id"] if isinstance(norm, dict) else None,
            )
        )
    return out
