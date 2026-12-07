# shared/ (small files made on the college computer)

Divisha runs KNIME 01_feature_engine on the five real files and 03_model_training, then:

    python main.py share
    git add shared && git commit -m "Add real features and model" && git push

Archit and Sana then pull and run with `--reuse-features`, so their 8 GB laptops never
process the raw 7-million-row CSVs.
