from pathlib import Path
import pandas as pd
from ontology.jsonld_graph import JsonLdGraph
from core.materials import Support, Catalyst
from core.experiments import (
    datapoints_for_property,
    PROP_OVERPOTENTIAL,
    PROP_ECSA,
    LSVResult,
)
from core.analysis import results_to_dataframe


def main():
    # 1) Load the ontology JSON-LD
    ontology_path = Path("ontology/hydrogen_abox.jsonld")
    g = JsonLdGraph.from_file(ontology_path)

    # 2) DEBUG: print how many overpotential and ECSA datapoints we have
    eta_dps = datapoints_for_property(g, PROP_OVERPOTENTIAL)
    ecsa_dps = datapoints_for_property(g, PROP_ECSA)

    print(f"Found {len(eta_dps)} Overpotential datapoints")
    print(f"Found {len(ecsa_dps)} ECSA datapoints")

    # 3) Define ONE example catalyst (later you can load many from CSV)
    sup = Support(
        id="sup_nb_tio2_5",
        name="Nb-doped TiO2 (5 at.%)",
        base_material="TiO2",
        doping_element="Nb",
        doping_level_at_percent=5.0,
    )
    cat = Catalyst(
        id="cat_ir_nb_tio2_5",
        name="Ir/Nb-TiO2 (5 at.%)",
        support=sup,
        ir_loading_mg_cm2=0.05,
        ir_particle_size_nm=2.0,
        ir_dispersion_descriptor="high",
    )

    # 4) For now, just take the FIRST available datapoint of each type
    # (later, you'll map specific datapoint IRIs to specific catalysts)
    eta_val = eta_dps[0].quantity.numeric_value if eta_dps and eta_dps[0].quantity else None
    ecsa_val = ecsa_dps[0].quantity.numeric_value if ecsa_dps and ecsa_dps[0].quantity else None

    result = LSVResult(
        catalyst=cat,
        overpotential_mV=eta_val,
        ecsa_cm2_per_mgIr=ecsa_val,
    )

    # 5) Put into DataFrame and print
    df = results_to_dataframe([result])
    print(df)
    df.to_csv("data/raw_data.csv", index=False)
    



if __name__ == "__main__":
    main()
