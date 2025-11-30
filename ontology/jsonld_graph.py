# ontology/jsonld_graph.py
from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Dict, List, Optional


class JsonLdGraph:
    """
    Minimal helper around hydrogen_abox.jsonld.

    Assumes the file is a JSON array of nodes:
    [
      { "@id": "...", "@type": [...], ... },
      ...
    ]
    """

    def __init__(self, nodes: List[Dict[str, Any]]):
        self.nodes = nodes
        self.by_id: Dict[str, Dict[str, Any]] = {
            n["@id"]: n for n in nodes if "@id" in n
        }

    @classmethod
    def from_file(cls, path: Path) -> "JsonLdGraph":
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        if isinstance(data, list):
            nodes = data
        elif isinstance(data, dict) and "@graph" in data:
            nodes = data["@graph"]
        else:
            raise ValueError("Unexpected JSON-LD structure")

        return cls(nodes)

    def get(self, iri: str) -> Optional[Dict[str, Any]]:
        return self.by_id.get(iri)

    def all_of_type(self, type_iri: str) -> List[Dict[str, Any]]:
        """Return all nodes that have @type including type_iri."""
        out: List[Dict[str, Any]] = []
        for n in self.nodes:
            types = n.get("@type", [])
            if type_iri in types:
                out.append(n)
        return out
