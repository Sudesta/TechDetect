# TechDetect

TechDetect is a small Turkish-language technical issue triage app. A React interface collects device and symptom details, then a FastAPI service uses a scikit-learn classifier to suggest a likely issue category. Predictions are guidance, not a confirmed diagnosis.

## Project structure

- `frontend/` — React 19 and Vite application.
- `backend/main.py` — FastAPI health and prediction endpoints.
- `backend/datasets/sorun_verisi.csv` — validated training data for the five TechDetect diagnostic classes.
- `backend/train_model.py` — data validation, stratified cross-validation comparison, and model training.
- `backend/model.joblib`, `backend/sutunlar.joblib` — model artifacts loaded by the API.
- `backend/model_metrics.json` — model comparison, cross-validation metrics, and confusion matrices generated during training.

## Local development

Use Python 3.10+ and Node.js 20.19+ (or 22.12+).

### Backend

From the project root, create and activate a virtual environment, then install dependencies:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r backend\requirements.txt
```

Train the model when changing the dataset or dependencies. The script validates and deduplicates exact duplicate rows, compares five classifiers using the same stratified five-fold out-of-fold predictions, writes accuracy, macro precision/recall/F1, per-class metrics, and confusion matrices, then fits the selected pipeline on all clean records:

```powershell
py backend\train_model.py
```

Start the API:

```powershell
py -m uvicorn backend.main:app --reload
```

The API is available at `http://127.0.0.1:8000`; interactive API docs are at `/docs` and readiness is reported at `/health`.

### Frontend

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open the Vite address, normally `http://localhost:5173`. The dev server proxies `/predict` and `/health` to `http://127.0.0.1:8000`.

## Configuration

- `TECHDETECT_API_URL` — backend target used by the Vite development proxy. Defaults to `http://127.0.0.1:8000`.
- `VITE_API_URL` — optional public API base URL for the built frontend. Leave unset when a reverse proxy serves the API on the same origin.
- `TECHDETECT_CORS_ORIGINS` — comma-separated browser origins permitted by the API. Defaults to `http://localhost:5173,http://127.0.0.1:5173`.

For a deployment, set the allowed frontend origins explicitly and serve the frontend and API behind HTTPS. Do not use `*` for credentialed CORS. The app does not currently use cookies or authenticated sessions.

## Model and limitations

The active dataset has 100 records across five categories (18–23 per category), with no missing values, exact duplicates, or conflicting labels for identical inputs. The former `backend/sorun_verisi.csv` path is absent, so there is no separate old CSV copy to merge or compare record-by-record. The current file uses the same eight-column schema expected by the existing app/model. The other files in `backend/datasets/` describe ticket topics, customer support cases, or motherboard telemetry; their targets and feature meanings do not match these five diagnostic classes, so they are intentionally excluded.

### Dataset compatibility audit

All five files currently present in `backend/datasets/` are CSVs. Their decisions below are based on their contents, not filenames:

| Dataset | Shape and target | Compatibility and data notes | Decision |
| --- | --- | --- | --- |
| `sorun_verisi.csv` | 100 × 8; target `sorun_kategorisi` with `DNS`, `Donanim`, `Surucu_yazilim`, `Tarayici`, `Wifi_modem` | Seven inputs exactly match the API and question values; RAM is numeric 22–98. No missing values, exact duplicates, or conflicting labels for identical feature rows. `ses_yok` appears only four times, so that symptom is weakly represented. | Use as the sole training source for the questionnaire model. |
| `all_tickets_processed_improved_v3.csv` | 47,837 × 2; target `Topic_group` with eight IT topic groups | Text field `Document` is not collected by the questionnaire. Labels such as `Hardware`, `HR Support`, `Access`, and `Storage` are ticket-routing topics, not the five diagnostic classes. No missing or duplicate records; class counts are imbalanced. | Keep separate; possible ticket-topic NLP task after source/license review. |
| `customer_support_tickets.csv` | 8,469 × 17; fields include `Ticket Type`, `Ticket Status`, `Ticket Priority`, and customer satisfaction | `Technical issue` is only a broad partial overlap with TechDetect labels. Names and emails are personal data; each of `Resolution`, `Time to Resolution`, and satisfaction has 5,700 missing values, and first-response time has 2,819. Ticket outcomes are not questionnaire inputs. | Exclude from this classifier. Consider a distinct support-analytics task only after defining the target and removing personal data. |
| `IT Support Ticket Data.csv` | 29,651 × 5 including `Unnamed: 0`; fields `Body`, `Department`, `Priority`, `Tags` | Body text is absent from the questionnaire. One body is missing; 4,595 repeated body rows exist, and repeated bodies have inconsistent `Department` labels in 9 groups, `Priority` in 7 groups, and `Tags` in 166 groups. These labels do not match the TechDetect taxonomy. | Do not merge. A separate text-routing task would first need duplicate/label conflict resolution. |
| `Laptop_Motherboard_Health_Monitoring_Dataset.csv` | 2,000 × 8; target `ProblemDetected` with `No Problem`, `Disk Failure`, `Power Issue`, `Overheating`, `Memory Leak` | `RAMUsage` is the only sensor feature conceptually close to the RAM slider; `CPUUsage`, `Temperature`, `Voltage`, `DiskUsage`, and `FanSpeed` are not user answers. Its target is a different taxonomy. A five-fold Random Forest reached 0.206 accuracy, the same as a most-frequent baseline; the numeric class summaries show little separation. `ModelName` contains 1,999 mostly unique generated-looking combinations, which also warrants source validation. | Do not use for TechDetect. A separate sensor model is not justified by the current signal or feature collection. |

No Kaggle rows were merged, transformed, or used to retrain the classifier. The question bank and API schema were left unchanged because no added dataset provides both compatible input features and matching target labels. `backend/train_model.py` reads only `backend/datasets/sorun_verisi.csv`, validates its exact schema and allowed values, fits preprocessing within each CV fold, and writes the model metrics/artifacts. The existing model was not retrained because neither its training data nor its feature structure changed.

The training pipeline compares Decision Tree, Random Forest, Extra Trees, Gradient Boosting, and Logistic Regression with preprocessing fitted inside each fold. On the current data and fixed five-fold split, Logistic Regression was selected by pooled out-of-fold macro F1 (0.748; accuracy 0.750, macro precision 0.762, macro recall 0.752). Its fold macro-F1 standard deviation was 0.120, showing substantial variation. The previous pipeline's depth-4 Decision Tree baseline, re-evaluated on this data using the same leakage-safe folds, scored macro F1 0.720 and accuracy 0.720. The measured gain is modest and uncertain with only 100 records; no independent external test set is available. Review the full per-class metrics, fold variation, and confusion matrices in `backend/model_metrics.json`.

The question bank now groups and clarifies all seven existing input questions/options without inventing new model fields or answer labels. A tested branch that skipped the browser question for non-web symptoms reduced macro F1 from 0.748 to 0.727, so it was not adopted; the browser prompt now explains when “not tried / not applicable” is appropriate. Any genuinely new model feature needs labeled examples before it can be used.

The model supports `predict_proba`, but probabilities are not automatically trustworthy. Training evaluates raw, sigmoid-calibrated, and isotonic-calibrated probabilities with nested stratified cross-validation: each outer test fold is excluded from both fitting and calibration, and calibration itself uses inner folds. The report includes multiclass Brier score, Log Loss, top-label ECE, and five-bin reliability curves by class. A percentage is enabled only with at least 200 validation examples, at least 5% Brier improvement over raw probabilities, lower Log Loss, and top-label ECE at or below 0.10. The current 100-record dataset fails this gate: raw probabilities have Brier 0.4291, Log Loss 0.8838, and ECE 0.1731; sigmoid calibration worsens all three, while isotonic calibration's Log Loss rises to 2.4794. The UI therefore shows a warning, no confidence percentage, and unweighted alternative class rankings. These are uncertainty safeguards, not a claim that the underlying diagnosis is reliable.

When a future dataset meets the calibration gate, the API exposes calibrated class probabilities and warns below the configured 60% threshold. The result screen also shows additive contributions to the predicted class score when the raw Logistic Regression model is active; these are score explanations, not causal effects. It gives conservative category-specific troubleshooting steps. Collect a larger, representative dataset and perform external validation before relying on the model operationally.

Joblib model files are Python-version and scikit-learn-version sensitive. Retrain artifacts after installing or upgrading dependencies; only load artifacts from trusted sources.
