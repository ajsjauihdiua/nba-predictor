# NBA Win Predictor

An end-to-end AI system that predicts NBA game outcomes using machine learning.

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  React Frontend │────▶│  C# .NET 8 API   │────▶│  Python ML API  │
│   (port 3000)   │     │   (port 5001)    │     │   (port 5050)   │
└─────────────────┘     └──────────────────┘     └─────────────────┘
                                                         │
                                                   XGBoost Model
                                                   NBA API Data
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| ML Model | Python, XGBoost, scikit-learn, nba_api |
| Backend API | C# .NET 8 Web API, Swagger |
| Frontend | ReactJS, Vite, Recharts |
| Data Source | NBA Stats API (nba_api) |

## Features

- **Real NBA data** — fetches team stats from the official NBA Stats API
- **10-game rolling averages** — uses recent form, not season-long stats
- **Rest day analysis** — accounts for back-to-back fatigue
- **Time-series CV** — prevents data leakage in model validation
- **Interactive UI** — enter custom stats and get live predictions
- **Feature importance chart** — explains what drives the model

## Quick Start

### Step 1 — Train the ML model

```bash
cd ml
pip install -r requirements.txt
python train_model.py    # fetches NBA data + trains XGBoost (~2 min)
python api.py            # starts Flask service on port 5050
```

### Step 2 — Start the C# API

```bash
cd backend/NbaPredictorAPI
dotnet run               # starts on port 5001, Swagger at http://localhost:5001
```

### Step 3 — Start the React frontend

```bash
cd frontend
npm install
npm run dev              # opens at http://localhost:3000
```

## Project Structure

```
nba-predictor/
├── ml/
│   ├── data_collector.py     # NBA API data fetching
│   ├── feature_engineer.py   # Rolling stats, rest days
│   ├── train_model.py        # XGBoost training + evaluation
│   ├── api.py                # Flask prediction service
│   └── model/                # Saved model files (after training)
│
├── backend/NbaPredictorAPI/
│   ├── Controllers/          # REST endpoints
│   ├── Services/             # MlService, TeamService
│   ├── Models/               # DTOs
│   └── Program.cs            # DI setup, Swagger
│
└── frontend/src/
    ├── pages/                # Dashboard, Predictions, Teams, ModelStats
    ├── components/           # Navbar, GameCard
    └── services/api.js       # Axios client
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/predictions` | Predict a single game |
| POST | `/api/predictions/batch` | Predict multiple games |
| GET | `/api/predictions/sample` | Sample BOS vs LAL prediction |
| GET | `/api/teams` | All teams with stats |
| GET | `/api/teams/standings/{conf}` | Standings by conference |
| GET | `/api/model/metadata` | Model accuracy & feature importances |
| GET | `/api/model/health` | Service health check |

## Model Details

- **Algorithm**: XGBoost Classifier
- **Validation**: 5-fold time-series cross-validation (no data leakage)
- **Features**: 10-game rolling PTS, FG%, 3P%, REB, AST, TOV, win rate for both teams + rest day advantage
- **Typical accuracy**: ~63–67% (consistent with published sports prediction benchmarks)

## Resume Highlights

- Microservices architecture: ML model as a separate service consumed by C# API
- End-to-end ML pipeline: data collection → feature engineering → model training → serving
- Time-series cross-validation preventing data leakage
- RESTful API design with Swagger documentation
- React dashboard with real-time predictions and data visualization
