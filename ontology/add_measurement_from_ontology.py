from pathlib import Path
import json
import pandas as pd

H2 = "https://w3id.org/h2kg/hydrogen-ontology#"
QUDT = "http://qudt.org/schema/qudt/"
SKOS = "http://www.w3.org/2004/02/skos/core#"

ONTOLOGY_PATH = Path("ontology/hydrogen_abox.jsonld")
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

RAW_DATA_CSV = DATA_DIR / "raw_data.csv"


def load_jsonld(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def first(node, pred):
    vals = node.get(pred, [])
    if isinstance(vals, dict):
        vals = [vals]
    return vals[0] if vals else None


def get_ids(node, pred):
    vals = node.get(pred, [])
    if isinstance(vals, dict):
        vals = [vals]
    ids = []
    for v in vals:
        if isinstance(v, dict) and "@id" in v:
            ids.append(v["@id"])
    return ids


def get_label(node):
    lab = first(node, SKOS + "prefLabel")
    if lab:
        return lab.get("@value")
    return node["@id"].split("#")[-1]


def slugify(label):
    """Convert a human-readable label into a safe column name."""
    s = label.strip()
    for ch in [" ", "/", "(", ")", ",", "-", ":", "[", "]"]:
        s = s.replace(ch, "_")
    while "__" in s:
        s = s.replace("__", "_")
    return s.strip("_")


def unit_short_from_qudt(unit_iri):
    """Return a short textual form of a QUDT unit IRI for prompts."""
    if not unit_iri:
        return ""
    frag = unit_iri.split("#")[-1]
    mapping = {
        "MilliV-PER-SEC": "mV/s",
        "MOL-PER-L": "mol/L",
        "REV-PER-MIN": "rpm",
        "PERCENT": "%",
        "K": "K",
        "V": "V",
        "HZ": "Hz",
    }
    return mapping.get(frag, frag)


def build_measurement_schema(nodes, by_id):
    """
    Build a schema:
    { meas_label: {"id": meas_id, "params": [param_nodes]} }
    """
    measurements = {}
    for n in nodes:
        if H2 + "Measurement" not in n.get("@type", []):
            continue
        meas_id = n["@id"]
        meas_label = get_label(n)
        param_ids = get_ids(n, H2 + "hasParameter")
        param_nodes = [by_id[pid] for pid in param_ids if pid in by_id]
        measurements[meas_label] = {
            "id": meas_id,
            "params": param_nodes,
        }
    return measurements


def build_all_param_columns(measurements):
    """Union of all parameter labels → CSV column names."""
    labels = set()
    for m in measurements.values():
        for p in m["params"]:
            labels.add(get_label(p))
    columns = [f"param__{slugify(lab)}" for lab in sorted(labels)]
    return columns


def ensure_csv_columns(df, needed_cols):
    """
    Ensure DF has all 'needed_cols'. Preserve existing columns,
    but order them with needed_cols first.
    """
    for col in needed_cols:
        if col not in df.columns:
            df[col] = ""
    ordered = []
    for c in needed_cols:
        if c in df.columns and c not in ordered:
            ordered.append(c)
    for c in df.columns:
        if c not in ordered:
            ordered.append(c)
    return df[ordered]


def main():
    # --- Load ontology ---
    if not ONTOLOGY_PATH.exists():
        raise FileNotFoundError(f"Ontology file not found: {ONTOLOGY_PATH}")

    nodes = load_jsonld(ONTOLOGY_PATH)
    by_id = {n["@id"]: n for n in nodes if "@id" in n}

    # --- Build measurement schema ---
    meas_schema = build_measurement_schema(nodes, by_id)
    if not meas_schema:
        print("No measurement types found in ontology.")
        return

    # --- Show user measurement types ---
    print("Available measurement types from ontology:\n")
    meas_labels = sorted(meas_schema.keys())
    for i, lab in enumerate(meas_labels, start=1):
        print(f"{i}: {lab}")
    print()

    choice = input("Select a measurement type (enter number): ").strip()
    try:
        idx = int(choice) - 1
        meas_label = meas_labels[idx]
    except (ValueError, IndexError):
        print("Invalid choice, exiting.")
        return

    meas_info = meas_schema[meas_label]
    meas_id_in_ontology = meas_info["id"]
    params = meas_info["params"]

    print(f"\nYou selected: {meas_label}")
    print(f"Ontology ID: {meas_id_in_ontology}\n")

    # --- Define CSV columns ---
    core_cols = ["MeasurementID", "MeasurementType", "MeasurementOntologyID"]
    all_param_cols = build_all_param_columns(meas_schema)
    all_columns = core_cols + all_param_cols

    # --- Load or create raw_data.csv ---
    if RAW_DATA_CSV.exists():
        df = pd.read_csv(RAW_DATA_CSV)
        print(f"\nLoaded existing {RAW_DATA_CSV}")
        df = ensure_csv_columns(df, all_columns)
    else:
        print(f"\nCreating new {RAW_DATA_CSV}")
        df = pd.DataFrame(columns=all_columns)

    # --- Build new row ---
    new_row = {col: "" for col in df.columns}

    print("\nPlease enter measurement metadata:")
    meas_instance_id = input("  MeasurementID (e.g. LSV-001): ").strip()
    new_row["MeasurementID"] = meas_instance_id
    new_row["MeasurementType"] = meas_label
    new_row["MeasurementOntologyID"] = meas_id_in_ontology

    # --- Ask user all parameters for THIS measurement type ---
    print("\nNow enter parameter values for this measurement:")
    for pnode in params:
        plabel = get_label(pnode)

        # Find unit from QuantityValue (if present)
        qv_ref = first(pnode, H2 + "hasQuantityValue")
        qv = by_id.get(qv_ref["@id"]) if qv_ref else None

        unit_iri = None
        if qv:
            unit_node = first(qv, QUDT + "unit")
            if isinstance(unit_node, dict):
                unit_iri = unit_node.get("@id")

        unit_short = unit_short_from_qudt(unit_iri)
        colname = f"param__{slugify(plabel)}"

        # Safety: if for some reason this column was not in the union, create it
        if colname not in df.columns:
            df[colname] = ""
        if colname not in new_row:
            new_row[colname] = ""

        prompt = f"  {plabel}"
        if unit_short:
            prompt += f" [{unit_short}]"
        prompt += ": "

        value = input(prompt).strip()
        new_row[colname] = value

    # --- Append row and save ---
    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    df.to_csv(RAW_DATA_CSV, index=False)
    print(f"\nAppended new row for {meas_label} to {RAW_DATA_CSV}")


if __name__ == "__main__":
    main()
