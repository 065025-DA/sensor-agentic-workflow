# Put the dataset here

1. Open https://www.kaggle.com/datasets/jishnukoliyadan/vibration-analysis-on-rotating-shaft
2. Sign in, click **Download** (zip).
3. Unzip and copy **only the evaluation files** into this folder:

```
data/raw/0E.csv   (no unbalance - the healthy baseline)
data/raw/1E.csv
data/raw/2E.csv
data/raw/3E.csv
data/raw/4E.csv   (strongest unbalance)
```

The development files (0D-4D) are ~107 minutes each and not needed.

These CSVs are ignored by git (too large for GitHub). Every team member downloads them once.

Original source: Fraunhofer IIS/EAS, https://fordatis.fraunhofer.de/handle/fordatis/151 (CC BY 4.0).
