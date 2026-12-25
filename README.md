# Football Analytics

A full-stack football analytics platform focused on La Liga, combining statistical analysis, machine learning and interactive data visualization.

The application provides historical match analysis, team comparisons, upcoming match predictions and model performance tracking.

## Features

- Historical La Liga data from the 2020/21 season onwards.
- League standings and season statistics.
- Individual team analysis and performance trends.
- Head-to-head team comparisons.
- Advanced match statistics, including expected goals (xG).
- Match calendar and individual match analysis.
- Win, draw and loss probability predictions.
- Exact score predictions using Poisson regression.
- Historical prediction tracking and performance evaluation.
- Incremental data synchronization with external APIs.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, JavaScript, Vite |
| Data visualization | Recharts |
| Backend | Python, FastAPI, Uvicorn |
| Database | SQLite |
| Data processing | Pandas, NumPy |
| Machine Learning | Scikit-learn, SciPy, XGBoost |
| Testing | Pytest |
| Version control | Git, GitHub |

## Architecture

```mermaid
flowchart TD
    A[Football Data Sources] --> B[Data Collection]
    B --> C[Cleaning and Validation]
    C --> D[(SQLite Database)]
    C --> E[Feature Engineering]
    E --> F[Machine Learning Models]
    F --> G[Match Predictions]
    G --> D
    D --> H[FastAPI Backend]
    H --> I[React Frontend]
    D --> J[Model Performance Evaluation]
    J --> H
```

## Dataset

The initial dataset contains:

- 2,280 historical matches across six completed seasons.
- 172 completed matches from the 2026/27 season.
- 208 upcoming fixtures.
- 31 unique teams.

Data is collected from multiple sources and normalized into a relational database.

Historical results, advanced statistics and expected goals are validated before being integrated.

## Machine Learning

### Feature Engineering

The predictive models use 30 pre-match features, including:

- Elo ratings.
- Recent team performance.
- Average goals scored and conceded.
- Win rates.
- Recent points per match.
- Home and away performance.
- Rest days.
- Differences between team statistics.

Features are calculated chronologically using information available before each match to prevent data leakage.

### Match Outcome Prediction

A multiclass logistic regression model estimates the probability of:

- Home victory.
- Draw.
- Away victory.

### Exact Score Prediction

Two Poisson regression models estimate the expected number of goals for the home and away teams.

These estimates are used to calculate:

- Most probable exact score.
- Alternative score probabilities.
- Both teams to score probability.
- Probability of three or more goals.

### Model Evaluation

The models were evaluated using chronological dataset splits.

| Split | Seasons | Matches |
|---|---|---:|
| Training | 2020/21 – 2023/24 | 1,520 |
| Validation | 2024/25 | 380 |
| Test | 2025/26 | 380 |

After validation, the selected models were retrained using the training and validation seasons before final testing.

#### Match Outcome Prediction Results

| Model | Accuracy | Log Loss |
|---|---:|---:|
| Baseline | 48.95% | 1.0508 |
| Logistic Regression | 52.11% | 0.9770 |
| Poisson Regression | 52.11% | 0.9784 |

#### Exact Score Prediction Results

| Model | Exact Score Accuracy | Score Log Loss |
|---|---:|---:|
| Baseline | 15.26% | 2.8694 |
| Poisson Regression | 14.74% | 2.7891 |
| Dixon-Coles correction | 13.42% | 2.7894 |

The production system uses logistic regression for match outcomes
and Poisson regression for score probabilities.

Dixon-Coles and models incorporating additional advanced statistics
were evaluated experimentally but were not selected for production.

The models provide probabilistic estimates, not guaranteed match outcomes.

## Prediction Tracking

Predictions are stored in SQLite with their generation timestamps and model versions.

Once a match is completed, the system can evaluate:

- Match outcome accuracy.
- Exact score accuracy.
- Log loss.
- Prediction history.

Only eligible predictions generated before the match date are included in prospective performance evaluation.

## Project Structure

```text
football-analytics/
├── frontend/
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── package-lock.json
├── src/
│   ├── api.py
│   ├── database_queries.py
│   ├── feature_engineering.py
│   ├── elo.py
│   ├── predict_upcoming.py
│   ├── prediction_store.py
│   ├── score_predictions.py
│   ├── sync_current_season.py
│   └── sync_advanced_stats.py
├── sql/
│   └── schema.sql
├── scripts/
│   └── update.cmd
├── tests/
├── requirements.txt
├── .gitignore
└── README.md
```

Generated data, database files, trained models, logs and API credentials
are intentionally excluded from version control.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/ivanescobarpleite/football-analytics.git
cd football-analytics
```

### 2. Create the Python environment

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Configure the API key

Create a `.env` file in the project root:

```env
STRIKERAPI_API_KEY=your_api_key
```

Never commit API keys to version control.

### 4. Install frontend dependencies

```powershell
cd frontend
npm.cmd ci
cd ..
```

### 5. Prepare local data and models

The project includes scripts for data collection, validation, database
creation, feature engineering and model training.

A complete local dataset and trained model artifacts must be prepared
before running the prediction pipeline.

The full fresh-clone data bootstrap is currently a multi-stage process
and is not yet automated into a single installation command.

## Running the Application

Open two separate terminals.

### Backend

From the project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn src.api:app --reload
```

API:

http://127.0.0.1:8000

Interactive API documentation:

http://127.0.0.1:8000/docs

### Frontend

```powershell
cd frontend
npm.cmd run dev
```

Application:

http://localhost:5173

## API Endpoints

| Endpoint | Description |
|---|---|
| `GET /health` | API health check |
| `GET /teams` | Available teams |
| `GET /standings` | League standings |
| `GET /teams/{id}/summary` | Team statistics |
| `GET /teams/{id}/advanced` | Advanced team statistics |
| `GET /matches` | Match calendar and results |
| `GET /matches/{id}` | Individual match analysis |
| `GET /predictions` | Upcoming match predictions |
| `GET /predictions/performance` | Model performance tracking |

## Data Updates

The update pipeline synchronizes current-season results, downloads missing
advanced statistics and generates upcoming match predictions.

On Windows, with the local environment configured:

```powershell
.\scripts\update.cmd
```

Automatic scheduling is planned after validation on newly completed fixtures.

## Tests

Run the Python unit tests:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Frontend code checks:

```powershell
cd frontend
npm.cmd run lint
npm.cmd run build
```

## Data Sources

- [OpenFootball](https://github.com/openfootball/football.json)
- [Football-Data.co.uk](https://www.football-data.co.uk/)
- Understat-derived xG data
- 11footy
- [StrikerAPI](https://strikerapi.com/)

Data sources have different terms and licensing requirements.
Third-party datasets and club crests are not distributed as part of this repository.

The production machine learning models use historical OpenFootball
results. Additional StrikerAPI results are used for current predictions.

Football Analytics is an independent project and is not affiliated
with La Liga or any football club.

## Roadmap

- [x] Historical data ingestion and validation
- [x] SQLite database
- [x] REST API
- [x] Feature engineering and Elo ratings
- [x] Match outcome prediction
- [x] Exact score prediction
- [x] Interactive analytics dashboard
- [x] Team comparison
- [x] Match calendar and individual analysis
- [x] Model performance tracking
- [x] Incremental data synchronization
- [ ] Fully automated data bootstrap
- [ ] Scheduled production updates
- [ ] Cloud deployment
- [ ] Prospective model evaluation

## Author

**Iván Escobar Pleite**

Computer Engineering student at the University of Málaga.

Personal project exploring software engineering, football analytics,
data engineering and machine learning.