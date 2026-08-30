import os
import json
import joblib
import pandas as pd
import numpy as np
import lightgbm as lgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, confusion_matrix, classification_report
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder

# Configuration
DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../kaggle_data'))
MODEL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), 'models'))
os.makedirs(MODEL_DIR, exist_ok=True)

MODEL_PATH = os.path.join(MODEL_DIR, 'vigil_triage_model.joblib')
METADATA_PATH = os.path.join(MODEL_DIR, 'model_metadata.json')
CARD_PATH = os.path.join(MODEL_DIR, '../MODEL_CARD.md')

TARGET = 'triage_acuity'
LEAKAGE_FEATURES = ['disposition', 'ed_los_hours']
ID_FEATURES = ['patient_id', 'site_id', 'triage_nurse_id']

# Features to use (available at triage)
NUMERICAL_FEATURES = [
    'age', 'num_prior_ed_visits_12m', 'num_prior_admissions_12m',
    'num_active_medications', 'num_comorbidities', 'systolic_bp', 'diastolic_bp',
    'mean_arterial_pressure', 'pulse_pressure', 'heart_rate', 'respiratory_rate',
    'temperature_c', 'spo2', 'gcs_total', 'pain_score', 'weight_kg', 'height_cm',
    'bmi', 'shock_index', 'news2_score'
]

CATEGORICAL_FEATURES = [
    'arrival_mode', 'arrival_hour', 'arrival_day', 'arrival_month',
    'arrival_season', 'shift', 'age_group', 'sex', 'language',
    'insurance_type', 'transport_origin', 'pain_location',
    'mental_status_triage', 'chief_complaint_system'
]

def load_data():
    train_df = pd.read_csv(os.path.join(DATA_DIR, 'train.csv'))
    return train_df

def feature_engineering(df):
    df = df.copy()
    df['hypoxia_flag'] = (df['spo2'] < 92).astype(int)
    df['tachycardia_flag'] = (df['heart_rate'] > 100).astype(int)
    df['fever_flag'] = (df['temperature_c'] > 38.0).astype(int)
    df['hypotension_flag'] = (df['systolic_bp'] < 90).astype(int)
    df['high_pain_flag'] = (df['pain_score'] >= 8).astype(int)
    df['altered_mental_flag'] = (~df['mental_status_triage'].isin(['Alert', 'alert', np.nan])).astype(int)
    return df

def build_pipeline():
    numeric_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='median')),
        ('scaler', StandardScaler())
    ])

    categorical_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='constant', fill_value='missing')),
        ('onehot', OneHotEncoder(handle_unknown='ignore', sparse_output=False))
    ])
    
    eng_features = ['hypoxia_flag', 'tachycardia_flag', 'fever_flag', 'hypotension_flag', 'high_pain_flag', 'altered_mental_flag']
    all_num = NUMERICAL_FEATURES + eng_features

    preprocessor = ColumnTransformer(
        transformers=[
            ('num', numeric_transformer, all_num),
            ('cat', categorical_transformer, CATEGORICAL_FEATURES)
        ])

    return preprocessor, all_num, eng_features

def train_and_evaluate():
    print("Loading data...")
    df = load_data()
    
    print("Feature engineering...")
    df = feature_engineering(df)
    
    # Exclude leakage
    drop_cols = LEAKAGE_FEATURES + ID_FEATURES
    X = df.drop(columns=[TARGET] + [c for c in drop_cols if c in df.columns])
    y = df[TARGET] - 1 # LightGBM expects 0-indexed targets for multiclass
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    preprocessor, all_num, eng_features = build_pipeline()
    
    print("Preprocessing...")
    X_train_prep = preprocessor.fit_transform(X_train)
    X_test_prep = preprocessor.transform(X_test)
    
    cat_feature_names = preprocessor.named_transformers_['cat'].named_steps['onehot'].get_feature_names_out(CATEGORICAL_FEATURES)
    feature_names = all_num + list(cat_feature_names)
    
    print("Training LightGBM...")
    model = lgb.LGBMClassifier(
        n_estimators=100,
        learning_rate=0.1,
        random_state=42,
        class_weight='balanced',
        n_jobs=-1
    )
    model.fit(X_train_prep, y_train)
    
    print("Evaluating...")
    y_pred = model.predict(X_test_prep)
    y_prob = model.predict_proba(X_test_prep)
    
    acc = accuracy_score(y_test, y_pred)
    bacc = balanced_accuracy_score(y_test, y_pred)
    macro_f1 = f1_score(y_test, y_pred, average='macro')
    
    report = classification_report(y_test, y_pred, output_dict=True)
    level_1_recall = report['0']['recall'] if '0' in report else 0
    level_2_recall = report['1']['recall'] if '1' in report else 0
    
    true_1_2_mask = (y_test == 0) | (y_test == 1)
    pred_1_2_mask = (y_pred == 0) | (y_pred == 1)
    combined_1_2_recall = sum(true_1_2_mask & pred_1_2_mask) / sum(true_1_2_mask) if sum(true_1_2_mask) > 0 else 0
    
    undertriage = np.sum(y_pred > y_test) / len(y_test)
    
    metrics = {
        'accuracy': acc,
        'balanced_accuracy': bacc,
        'macro_f1': macro_f1,
        'level_1_recall': level_1_recall,
        'level_2_recall': level_2_recall,
        'combined_1_2_recall': combined_1_2_recall,
        'undertriage_error_rate': undertriage
    }
    
    print(metrics)
    
    full_pipeline = Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('classifier', model)
    ])
    
    joblib.dump(full_pipeline, MODEL_PATH)
    print(f"Model saved to {MODEL_PATH}")
    
    metadata = {
        'version': '1.0',
        'dataset': 'kaggle_emergency_triage',
        'training_rows': len(X_train),
        'features': feature_names,
        'excluded_leakage': LEAKAGE_FEATURES,
        'engineered_features': eng_features,
        'metrics': metrics,
        'random_seed': 42
    }
    with open(METADATA_PATH, 'w') as f:
        json.dump(metadata, f, indent=2)
        
    write_model_card(metrics, len(X_train))

def write_model_card(metrics, num_rows):
    card = f"""# MODEL CARD: Vigil Triage Model

**Purpose**: Prototype machine-learning model trained on public emergency-triage data. Not clinically validated and not intended for real patient care.

**Dataset**: Kaggle Emergency Triage Dataset (`train.csv`)
- **Training Rows**: {num_rows}
- **Target**: `triage_acuity` (Levels 1-5)

**Excluded Leakage Features**: `disposition`, `ed_los_hours`
**Engineered Features**: `hypoxia_flag`, `tachycardia_flag`, `fever_flag`, `hypotension_flag`, `high_pain_flag`, `altered_mental_flag`

**Model**: LightGBM Multiclass Classifier
**Validation**: 80/20 Stratified Split

### Metrics
- **Accuracy**: {metrics['accuracy']:.4f}
- **Macro F1**: {metrics['macro_f1']:.4f}
- **Level 1 Recall**: {metrics['level_1_recall']:.4f}
- **Level 2 Recall**: {metrics['level_2_recall']:.4f}
- **Level 1-2 Combined Recall**: {metrics['combined_1_2_recall']:.4f}
- **Undertriage-like Error Rate**: {metrics['undertriage_error_rate']:.4f}

### Limitations & Intended Use
This is a prototype model. It should only be used as a demonstration inside the Vigil system. It has not been clinically validated, may contain biases present in the synthetic Kaggle dataset, and is absolutely prohibited for use in any real clinical context.
"""
    with open(CARD_PATH, 'w') as f:
        f.write(card)

if __name__ == '__main__':
    train_and_evaluate()
