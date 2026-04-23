# Laminar

Fluid dynamics for personal budgeting.

Laminar models your cash flow as a fluid — with Reynolds numbers, vortices,
boundary layers, and viscosity. No external dependencies, just Python stdlib.

## Install

```bash
pip install -e .
```

## Usage

```bash
laminar transactions.csv
```

CSV format:
```csv
date,amount,category,description
2024-01-01,1000,income,paycheck
2024-01-02,-50,food,lunch
```

## Programmatic usage

```python
from laminar import parse_csv, FlowAnalysis, ascii_streamlines, generate_recommendations

txns = parse_csv("transactions.csv")
analysis = FlowAnalysis(txns)
print(analysis.reynolds, analysis.flow_regime)
print(ascii_streamlines(txns, analysis.reynolds, analysis.flow_regime,
                        analysis.vortices, analysis.viscosity))
for rec in generate_recommendations(analysis):
    print(rec)
```

## Test

```bash
python3 -m pytest tests/ -q
```
