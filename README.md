# Does Browsing Longer Mean Buying More?

An individual Streamlit data story using the cleaned dataset and statistical results from our IDS 702 course project.

[Download the two-page PDF summary](docs/browsing-to-buying-brief.pdf).

## Run locally

Use Python 3.11 or newer. From this project folder:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Streamlit prints the local address. On Windows use `.venv\Scripts\activate` in Command Prompt. The app includes aggregated tables and model estimates. Running it does not require access to the source repository or session-level records.

## Verify the results

Download our project's [cleaned CSV](https://github.com/tientle/ids-702-final-project/blob/main/data/online_shoppers_cleaned.csv) (Git blob ID `9a2bdcda315ccddf46e7504a2cebec4157f954b2`). Run the following from this folder:

```sh
Rscript analysis/reproduce.R /path/to/online_shoppers_cleaned.csv
```

The script verifies the visitor-group comparison tests, odds estimates and uncertainty ranges, model fit comparisons, and sensitivity checks against our team's saved diagnostics. It regenerates the aggregated cohort and time-band inputs. The latest version of the analysis is pending review by our team.

## Deploy

In the individual [stats_storytelling_contest repository](https://github.com/ThomasXu2026/stats_storytelling_contest), place the contents of this folder on the intended branch. Keep `app.py`, `model_story.html`, `requirements.txt`, `.streamlit/config.toml`, and `analysis/` together. Leave the local `.venv/` outside version control.

In [Streamlit Community Cloud](https://share.streamlit.io/), create an app from that repository and branch, with `app.py` as the entry point. After it starts, try the measure toggle, time-band selector, model scroll and adjusted-odds controls on the deployed URL. [Deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app)
