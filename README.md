# SenseFit — sensor selector for washing-machine suspension health

Streamlit app: the engineer sets design limits, the app sweeps the Egypt/China sensor
database (accelerometers, ToF, capacitive, inductive, LVDT, Hall, encoders), ranks the
sensors that pass, and produces a commercial study (CAPEX, OPEX/unit, total cost,
break-even) with a recommendation, runner-up and risks.

Run locally:

    pip install -r requirements.txt
    streamlit run app.py

Data: `data/sensor_market_candidates.csv` and `data/sweep_ranges.csv` (source tables),
`data/sensor_specs.csv` (numeric values parsed from the source; prices marked
`estimate` are planning assumptions where the source says n/s).
