# Genie One workshop

A hands-on storyline for business users: one working day with Genie One, from finding data to scheduling a report.
Every prompt has a copy button, every step has "what you should see", and progress is saved in the browser.

Page: https://koritadenada.github.io/genie-one-workshop/

## Structure

| Path | What |
|---|---|
| `src/index_template.html` | The page: styles, chapters, prompts and answers (edit here) |
| `assets/` | Icon sprite, Databricks and Genie logos (inlined at build) |
| `docs/` | The built site served by GitHub Pages, plus `planned_port_calls.csv` for the upload exercise |
| `build.py` | Inlines assets, sets the workspace link, checks for placeholders, em-dashes and emojis |

## Build

```bash
python3 build.py "https://<workspace-host>/one?o=<workspace-id>"
```

The expected answers come from mock data (seed 42) and only match a workspace that runs the same mock data.
