# ♠️ Texas Hold'em Poker Agent & Situational Habit Trainer

A conversational poker coach and situational habit trainer built with Google Cloud ADK (Agent Development Kit), Agent Runtime, and Vertex AI. It helps poker players test decision habits under targeted positional scenarios, compute pot odds & win equity, and analyze play style leaks in real-time.

![Texas Hold'em Trainer Demo](demo.gif)

---

## 🌟 Key Features

- **🎮 Top-Down Graphic Poker Table**: Oval felt graphic displaying pot size, community board cards, player chip bets, and hero hole cards.
- **🎯 Targeted Positional Practice**: Practice decisions in Button (BTN), Small Blind (SB), Big Blind (BB), Cutoff (CO), or UTG across Preflop, Flop, Turn, and River streets.
- **⚡ Immediate GTO Decision Evaluation**: Instant feedback upon pressing **Fold**, **Call**, or **Raise** classifying your move as `✅ CORRECT DECISION` or `❌ INCORRECT / LEAK`.
- **💥 Realistic Opponent Actions**: Evaluates decisions against diverse opponent plays including C-Bets, Checks, **Check-Raises**, and **3-Bet Re-Raises**.
- **🧮 Quick Analysis Tools**:
  - **Equity & Pot Odds**: Calculates exact required equity % based on pot size and opponent bet.
  - **Strategy Tip**: Multi-bullet positional guidance for your specific holding and street.
- **📊 Session Performance Report**: Tracks tested situation counts, fold/call/raise distribution percentages, and complete hand decision logs.

---

## ☁️ Google Cloud Stack & Architecture

This project leverages the full suite of Google Cloud AI and infrastructure tools:

| Google Cloud Tool | Description & Usage in Project |
| :--- | :--- |
| **Vertex AI Memory Bank** | Persists player tendencies (fold-to-3bet, aggressive/passive metrics) across user sessions. |
| **Google Cloud Firestore** | Stores session hand histories, player profile data, and bankroll tracking. |
| **Google Cloud Storage (GCS)** | Hosts strategy manuals, reference documents, and media assets in `poker-agent-media`. |
| **Vertex AI RAG Engine** | Grounded document retrieval on `docs/poker_strategy_guide.txt` for strategy advice. |
| **Imagen Image Generation** | Generates visual hand recap graphics and table state visual overviews. |
| **A2UI (Agent User Interface)** | Emits structured UI cards and surface updates rendered natively by the frontend. |
| **Agent Runtime / Reasoning Engine** | Serverless agent hosting over A2A (Agent-to-Agent) protocol on Vertex AI. |
| **Cloud Run** | Hosts the containerized FastAPI web proxy and interactive Hold'em UI. |

---

## 🚀 Local Quickstart

### 1. Clone & Setup Environment
```bash
git clone https://github.com/your-username/poker-agent.git
cd poker-agent
uv sync
```

### 2. Configure Environment Variables
```bash
export AGENT_ENGINE_RESOURCE_NAME="projects/<PROJECT_ID>/locations/us-east1/reasoningEngines/<ENGINE_ID>"
export AGENT_DIRECTORY="app"
```

### 3. Launch Web Trainer
```bash
uv run python frontend/main.py
```
Open **[http://localhost:8080](http://localhost:8080)** in your browser.

---

## 🚢 Deployment to Cloud Run

Deploy the web frontend to Cloud Run and grant required IAM permissions:

```bash
# 1. Deploy Frontend Service
gcloud run deploy poker-agent-frontend \
  --source ./frontend \
  --region us-east1 \
  --allow-unauthenticated \
  --set-env-vars AGENT_ENGINE_RESOURCE_NAME="$AGENT_ENGINE_RESOURCE_NAME",AGENT_DIRECTORY="app"

# 2. Grant Vertex AI Access to Cloud Run Service Account
SERVICE_ACCOUNT=$(gcloud run services describe poker-agent-frontend --region us-east1 --format="value(serviceAccountEmail)")
gcloud projects add-iam-policy-binding $(gcloud config get-value project) \
  --member="serviceAccount:$SERVICE_ACCOUNT" \
  --role="roles/aiplatform.user"
```

---

## 📜 License

Distributed under the Apache 2.0 License. See `LICENSE` for details.
