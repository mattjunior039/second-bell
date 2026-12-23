# Second Bell

Second Bell is a student idea for a real estate investment trust (REIT). It would buy or lease closed public schools, rent them to a childcare center and other community tenants, and let neighbors own shares. **It is not an offer to sell shares.**

This repository holds the study behind the idea and the page that shows it.

## What the study found

- 1,423 regular public schools closed between 2020 and 2024 and had no school operating there afterward.
- 397 of them are in places short of childcare: more than 3 children under 6 for each licensed space nearby.
- 119 of the 397 could stand on their own **on paper**. That number depends heavily on our assumptions. It falls to 0 if a school costs $5 million and rises to 256 if it costs $1 million.
- The federal list does not say which buildings are empty. We looked up 50, and only 3 were empty. We then searched owners' own lists and found 21 that are vacant, surplus or for sale or lease (`leads.csv`).

## What is here

| File | What it is |
|---|---|
| `RULES.md` | The rules, written before the study was run, and every change since |
| `study/` | The study, in Python |
| `docs/` | The page |
| `checks.csv`, `leads.csv` | Buildings looked up by hand, with a source for each |
| `tests/` | Tests for the study and the page |

## Run it

You need [uv](https://docs.astral.sh/uv/) and Node. First save the "2008-2022 (Data File)" from the [Labor Department's childcare price page](https://www.dol.gov/agencies/wb/topics/featured-childcare) as `data/raw/NDCP2022.xlsx`. The other files download themselves.

```bash
py() { uv run --python 3.13 --with pandas --with "scipy>=1.16" --with openpyxl python "$@"; }
py -m study.fetch     # download the public data
py -m study.run       # run the study
py -m study.leads     # answer the questions for the vacant buildings
./t.sh && node --test tests/
python3 -m http.server 8123 -d docs
```

The page lists where each number comes from and what could be wrong with it.
