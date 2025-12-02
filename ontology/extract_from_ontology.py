from pathlib import Path
import json
import pandas as pd

H2 = "https://w3id.org/h2kg/hydrogen-ontology#"
QUDT = "http://qudt.org/schema/qudt/"
SKOS = "http://www.w3.org/2004/02/skos/core#"

def load_jsonld(path: Path):
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    # your file is a list of nodes
    return data

def first(node, pred):
    vals = node.get(pred, [])
    # if JSON-LD is compacted as a dict, normalize to list
    if isinstance(vals, dict):
        vals = [vals]
    return vals[0] if vals else None

def get_ids(node, pred):
    """Return list of @id values for given predicate."""
    vals = node.get(pred, [])
    if isinstance(vals, dict):
        vals = [vals]
    ids = []
    for v in vals:
        if isinstance(v, dict) and "@id" in v:
            ids.append(v["@id"])
    return ids

def main():
    ontology_path = Path("ontology/hydrogen_abox.jsonld")
    nodes = load_jsonld(ontology_path)

    by_id = {n["@id"]: n for n in nodes if "@id" in n}

    # ---------- PARAMETERS TABLE ----------
    param_rows = []
    for n in nodes:
        if H2 + "Parameter" not in n.get("@type", []):
            continue

        param_id = n["@id"]
        label_node = first(n, SKOS + "prefLabel")
        label = label_node.get("@value") if label_node else param_id.split("#")[-1]

        qv_ref = first(n, H2 + "hasQuantityValue")
        qv = by_id.get(qv_ref["@id"]) if qv_ref else None

        if qv:
            num_node = first(qv, QUDT + "numericValue")
            num_val = num_node.get("@value") if num_node else None
            qkind_node = first(qv, QUDT + "quantityKind")
            unit_node = first(qv, QUDT + "unit")
            qkind = qkind_node["@id"] if isinstance(qkind_node, dict) else None
            unit = unit_node["@id"] if isinstance(unit_node, dict) else None
        else:
            num_val = qkind = unit = None

        param_rows.append({
            "param_id": param_id,
            "param_label": label,
            "numeric_value": float(num_val) if num_val is not None else None,
            "quantity_kind": qkind,
            "unit": unit,
        })

    df_params = pd.DataFrame(param_rows)
    Path("data").mkdir(exist_ok=True)
    df_params.to_csv("data/ontology_parameters.csv", index=False)
    print("Saved parameter table to data/ontology_parameters.csv")

    # ---------- DATAPOINTS / PROPERTIES TABLE ----------
    dp_rows = []
    for n in nodes:
        if H2 + "DataPoint" not in n.get("@type", []):
            continue

        dp_id = n["@id"]
        prop_ref = first(n, H2 + "ofProperty")
        prop_id = prop_ref["@id"] if prop_ref else None

        prop_node = by_id.get(prop_id) if prop_id else None
        prop_label_node = first(prop_node, SKOS + "prefLabel") if prop_node else None
        prop_label = prop_label_node.get("@value") if prop_label_node else None

        qv_ref = first(n, H2 + "hasQuantityValue")
        qv = by_id.get(qv_ref["@id"]) if qv_ref else None

        if qv:
            num_node = first(qv, QUDT + "numericValue")
            num_val = num_node.get("@value") if num_node else None
            qkind_node = first(qv, QUDT + "quantityKind")
            unit_node = first(qv, QUDT + "unit")
            qkind = qkind_node["@id"] if isinstance(qkind_node, dict) else None
            unit = unit_node["@id"] if isinstance(unit_node, dict) else None
        else:
            num_val = qkind = unit = None

        norm_ref = first(n, H2 + "normalizedTo")
        normalized_to = norm_ref["@id"] if norm_ref else None

        dp_rows.append({
            "datapoint_id": dp_id,
            "property_id": prop_id,
            "property_label": prop_label,
            "numeric_value": float(num_val) if num_val is not None else None,
            "quantity_kind": qkind,
            "unit": unit,
            "normalized_to": normalized_to,
        })

    df_dp = pd.DataFrame(dp_rows)
    df_dp.to_csv("data/ontology_datapoints.csv", index=False)
    print("Saved datapoints table to data/ontology_datapoints.csv")

    # ---------- MEASUREMENT SCHEMA TABLE ----------
    meas_rows = []
    for n in nodes:
        # we want individuals of type h2:Measurement (not the owl:Class)
        if H2 + "Measurement" not in n.get("@type", []):
            continue

        meas_id = n["@id"]
        meas_label_node = first(n, SKOS + "prefLabel")
        meas_label = meas_label_node.get("@value") if meas_label_node else meas_id.split("#")[-1]

        # parameters used by this measurement type
        param_ids = get_ids(n, H2 + "hasParameter")
        for pid in param_ids:
            pnode = by_id.get(pid)
            plabel_node = first(pnode, SKOS + "prefLabel") if pnode else None
            plabel = plabel_node.get("@value") if plabel_node else pid.split("#")[-1]
            meas_rows.append({
                "measurement_id": meas_id,
                "measurement_label": meas_label,
                "role": "parameter",
                "entity_id": pid,
                "entity_label": plabel,
            })

        # properties measured by this measurement type
        prop_ids = get_ids(n, H2 + "measures")
        for prid in prop_ids:
            pnode = by_id.get(prid)
            plabel_node = first(pnode, SKOS + "prefLabel") if pnode else None
            plabel = plabel_node.get("@value") if plabel_node else prid.split("#")[-1]
            meas_rows.append({
                "measurement_id": meas_id,
                "measurement_label": meas_label,
                "role": "property",
                "entity_id": prid,
                "entity_label": plabel,
            })

    df_meas = pd.DataFrame(meas_rows)
    df_meas.to_csv("data/ontology_measurement_schema.csv", index=False)
    print("Saved measurement schema to data/ontology_measurement_schema.csv")


if __name__ == "__main__":
    Path("data").mkdir(exist_ok=True)
    main()

