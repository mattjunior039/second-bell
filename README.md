# Second Bell

Second Bell is a student idea for a real estate investment trust (REIT). It would buy or lease closed public schools, rent them to a childcare center and other community tenants, and let neighbors own shares. **Student project. Not an offer to sell shares.**

This repository holds the study behind the idea and the page that shows it. See the page at **https://mattjunior039.github.io/second-bell/**.

## What the study found

- 1,417 regular public schools were listed as closed between 2020 and 2024, with no school operating there in 2024.
- 396 of them are listed in places short of childcare, on paper: more than 3 children under 6 for each licensed space nearby.
- 118 of the 396 could stand on their own **on paper**. That number depends heavily on our assumptions. It falls to 0 if a school costs $5 million and rises to 255 if it costs $1 million.
- The federal list does not say which buildings are empty. We looked up 50, and only 3 were empty. We then searched owners' own lists, sale listings and news reports, and found 20 that are vacant, surplus or for sale or lease (`leads.csv`).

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
