# 🦷 OralGuard — AI Oral Cancer Risk Assessment

> AI-powered oral cancer risk awareness for Gen Z — XGBoost + SHAP explanations, FastAPI, React, with optional accounts for saved reports.

---

## 1. Project Overview

OralGuard estimates oral cancer risk (**Low / Medium / High**) from a 2-minute lifestyle and symptom assessment. It is trained on a Kaggle dataset combined with an own survey of 68 Indian college students, augmented to 1,500 rows. It features SHAP explainability, a radar chart risk breakdown, personalised recommendations, a downloadable PDF report, and optional accounts to save and track reports over time.

OralGuard is an **awareness tool, not a medical diagnosis**.

---

## 2. Demo Links

| | Link |
|---|---|
| 🌐 Live App | [oral-guard-ai-ruddy.vercel.app](https://oral-guard-ai-ruddy.vercel.app/) |
| ⚙️ API Docs | [oralguard-api.onrender.com/docs](https://oralguard-api.onrender.com/docs) |
| 📁 GitHub | [github.com/TechByPareek/OralGuardAI](https://github.com/TechByPareek/OralGuardAI) |

> **Note:** The backend is on Render's free tier. The first request after inactivity takes about 30 seconds to wake up.

---

## 3. Features

- **3-step assessment form** — 29 inputs covering habits, hygiene, symptoms and medical history
- **XGBoost model** — 3-class risk prediction (Low / Medium / High), tuned with Optuna
- **SHAP explainability** — shows which answers pushed the score up and which helped keep it down, one value per question
- **Radar chart** — risk breakdown across 5 health categories (Recharts)
- **PDF report** — downloadable report with charts and recommendations
- **Optional accounts** — sign up to save reports and track results over time on a personal dashboard (JWT authentication, argon2 password hashing)
- **Guest mode** — no account needed; guests store nothing
- **Privacy controls** — reports are saved only when you opt in, and you can delete a report, all reports, or your account at any time
- **Mobile responsive** — works on all screen sizes

---

## 4. Tech Stack

| Layer | Tech |
|---|---|
| ML Model | XGBoost + Optuna + SHAP + SMOTE |
| Backend | FastAPI + Pydantic + joblib |
| Auth | JWT (PyJWT) + argon2-cffi |
| Database | MongoDB Atlas (PyMongo) — used only for optional accounts and saved reports |
| Frontend | React.js + Vite + Recharts + framer-motion + jsPDF |
| Deployment | Render (backend) + Vercel (frontend) |

---

## 5. Architecture

```
User fills form (React · Vercel)
        ↓  POST /predict  (optional Bearer token)
FastAPI validates input (Pydantic)
        ↓
preprocessor.pkl → encode + scale 29 features
        ↓
xgb_model.pkl → Low / Medium / High + probability
        ↓
SHAP TreeExplainer (High-risk class) → up to 10 factors,
merged per question: up to 6 raising risk, 4 lowering it
        ↓
Recommendations engine → personalised tips
        ↓
If signed in AND "save" ticked → report stored in MongoDB Atlas
        ↓
JSON response → React renders results
        ↓
Radar chart + SHAP factor rows + PDF download
```

---

## 6. Model Performance

| Model | Accuracy | F1 | ROC-AUC |
|---|---|---|---|
| Logistic Regression | 0.98 | 0.98 | 1.00 |
| SVM | 0.95 | 0.95 | 1.00 |
| Random Forest | 0.88 | 0.88 | 0.97 |
| **XGBoost (tuned) ✓** | **0.92** | **0.92** | **0.98** |

Several models scored very high, which is a sign that the augmented data is easy to learn rather than proof of a better model. XGBoost was chosen for SHAP TreeExplainer support and its ability to capture interactions between habits and symptoms. These scores come from a held-out split of augmented data and are not clinical validation.

---

## 7. Local Setup

```bash
# Clone
git clone https://github.com/TechByPareek/OralGuardAI.git
cd OralGuardAI

# Backend
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8010

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

Set `VITE_API_URL` in `frontend/.env.local` to the backend origin:

```
VITE_API_URL=http://127.0.0.1:8010
```

The frontend falls back to the deployed OralGuard API if this variable is missing or invalid. For production, set it to your deployed API URL (no trailing slash) and allow the deployed frontend origin in the API's CORS origins.

### Optional accounts and saved reports

The API needs `JWT_SECRET` and `MONGODB_URI` for registration, sign-in and report storage. Use a long, unique secret and a MongoDB URI for a database the API can reach (for example MongoDB Atlas). `MONGODB_DB` is optional (defaults to `oralguard`), as is `JWT_EXPIRE_MINUTES` (defaults to `60`). Configure these as **backend** environment variables, not frontend `VITE_*` variables. Without them, `/predict` still works for guests and the account routes return 503.

The CORS allowlist in `api/main.py` must include every frontend origin used in development and production.

Run the explanation safety check any time you change the model or SHAP code:

```bash
python scripts/check_explanations.py
```

---

## 8. Screenshots

| Home | Assessment |
|---|---|
| ![Home](Screenshots/home.png) | ![Form](Screenshots/form.png) |

| Results 1 | Results 2 | Results 3 |
|---|---|---|
| ![Results 1](Screenshots/result%20ss%201.png) | ![Results 2](Screenshots/result%20ss%202.png) | ![Results 3](Screenshots/result%20ss%203.png) |

---

## 9. Limitations

- The training data combines a Kaggle dataset with 68 own survey responses from Indian college students, then augments it to 1,500 rows, so high scores reflect patterns in augmented data, not clinical validation
- Self-reported data may underrepresent habits like smoking or gutka use
- India-specific model — trained on Gen Z Indian college student data
- Render's free tier causes a cold start of about 30 seconds after inactivity
- Health data is sensitive: saving a report is opt-in only, and OralGuard stores no IP addresses or tracking data

---

## 10. Author

**Janhvi Pareek** — B.Tech (4th Year)
GitHub: [@TechByPareek](https://github.com/TechByPareek)
LeetCode: [Janhvi_pareek](https://leetcode.com/u/Janhvi_pareek/)

> ⚠️ **Disclaimer:** OralGuard is for awareness only and does not constitute medical diagnosis. Always consult a qualified dental professional.