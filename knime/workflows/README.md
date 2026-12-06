# Exported KNIME workflows

After building the three workflows (docs/13_KNIME_BUILD_GUIDE.md), export each one from KNIME
(right-click in the Space Explorer -> Export) into this folder:

- `01_feature_engine.knwf`
- `02_analysis_engine.knwf`
- `03_model_training.knwf`

Teammates import them with File / Menu -> Import workflow, into a folder named `sensor_project`
in their LOCAL space, then set the CSV Reader/Writer paths to their own `knime_io` folder if it differs.
