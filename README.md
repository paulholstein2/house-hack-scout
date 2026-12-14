# House Hack Scout

Scores 2 to 4 unit properties in Erie County as FHA house hacks. Deal records in,
scored results and a short digest out. The engine makes no network calls.

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
pytest
python -m scout score --input examples/sample_deals.json --config config.yaml --out results/
```

Every assumption lives in `config.yaml`.

## Conventions

- `unit_beds.value` is a list with one entry per unit. If only the total is known,
  give it as a single integer (for example `7`).
- `unit_rents.value` is a list in the same unit order. The owner's unit may be `null`
  on a duplex; 3 and 4 units need every rent for the self-sufficiency test.
- The owner takes the unit with the fewest beds. Ties go to a unit with no rent,
  then to the lowest rent.
- Rents are haircut in the conservative pass unless `src` is `listing` or `public_record`.
- A property gets Buffalo tax fallbacks when the city in its address is Buffalo.
- Deals that cannot be scored are reported as skipped, with the reason.
