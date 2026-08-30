# MODEL CARD: Vigil Triage Model

**Purpose**: Prototype machine-learning model trained on public emergency-triage data. Not clinically validated and not intended for real patient care.

**Dataset**: Kaggle Emergency Triage Dataset (`train.csv`)
- **Training Rows**: 64000
- **Target**: `triage_acuity` (Levels 1-5)

**Excluded Leakage Features**: `disposition`, `ed_los_hours`
**Engineered Features**: `hypoxia_flag`, `tachycardia_flag`, `fever_flag`, `hypotension_flag`, `high_pain_flag`, `altered_mental_flag`

**Model**: LightGBM Multiclass Classifier
**Validation**: 80/20 Stratified Split

### Metrics
- **Accuracy**: 0.8433
- **Macro F1**: 0.8620
- **Level 1 Recall**: 0.9394
- **Level 2 Recall**: 0.9688
- **Level 1-2 Combined Recall**: 0.9868
- **Undertriage-like Error Rate**: 0.1061

### Limitations & Intended Use
This is a prototype model. It should only be used as a demonstration inside the Vigil system. It has not been clinically validated, may contain biases present in the synthetic Kaggle dataset, and is absolutely prohibited for use in any real clinical context.
