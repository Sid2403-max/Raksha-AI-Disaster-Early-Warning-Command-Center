# 🛡️ Raksha AI (रक्षा AI)
### Hyperlocal Disaster Early-Warning & Response Copilot

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.3-61DAFB?style=flat&logo=react&logoColor=black)](https://react.dev/)
[![Gemini 1.5](https://img.shields.io/badge/Google_Gemini-1.5_Flash-8E75B2?style=flat&logo=google&logoColor=white)](https://ai.google.dev/)
[![Vite](https://img.shields.io/badge/Vite-5.4-646CFF?style=flat&logo=vite&logoColor=white)](https://vitejs.dev/)
[![Leaflet](https://img.shields.io/badge/Leaflet-1.9-199900?style=flat&logo=leaflet&logoColor=white)](https://leafletjs.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **"Transforming raw district-level meteorological data into actionable, village-level advisories in regional Indian languages — powered by multimodal AI and crowdsourced computer vision."**

---

## 📌 Problem Statement

In India, flood, heatwave, and cyclone warnings from agencies like IMD (India Meteorological Department) and CWC (Central Water Commission) are typically issued at broad district levels, days in advance, in bureaucratic English. 

By the time a vulnerable village or slum cluster learns what specific actions to take (e.g., *"the river is rising at 0.7m/day, your sector must evacuate to high ground by 4 PM"*), it is often too late. 

**The bottleneck is not data availability—it is the translation gap from raw forecast data to personalized, localized, and actionable citizen instructions.**

---

## 💡 The Solution: Raksha AI

Raksha AI bridges this gap through three core technical modules:

1. **Risk Fusion Agent**: Merges real-time weather forecasts (Open-Meteo) with live river gauge metrics (CWC) and uses **Gemini** to synthesize natural, vernacular risk briefs (**English, Hindi, Marathi**) with time-bound survival checklists.
2. **CV Damage & Flood-Depth Estimator**: A citizen reporting module that analyzes uploaded ground photos via **Gemini 1.5 Flash Vision**, estimating floodwater depth (using visual cues like submerged vehicle axles and door frames) and assigning severity scores (0–10).
3. **Live Command Center & Alert Hub**: A real-time digital twin dashboard with interactive risk zone mapping, active shelter routing (Haversine formula), and instant WebSocket alert broadcasting.

---

## 🏛️ System Architecture

```mermaid
graph TD
    A[Open-Meteo API / Live Weather] --> D[Risk Fusion Agent]
    B[CWC River Gauges] --> D
    C[Citizen Field Photo] --> E[CV Damage Estimator\nGemini 1.5 Flash Vision]
    
    D -->|Gemini 1.5 Text\nMultilingual Briefs| F[Alert Engine & Zone Hub]
    E -->|Severity Score & Depth Estimate| F
    
    F -->|WebSocket / REST| G[React Command Center]
    
    subgraph Frontend Dashboard
        G --> H[Leaflet Risk Map]
        G --> I[Live Alert Feed]
        G --> J[Multilingual Brief Drawer]
        G --> K[Shelter Locator]
    end
```

---

## ✨ Key Features

- **🌐 Hyperlocal Multilingual Generation**: Context-aware risk advisories in **English**, **हिन्दी (Hindi)**, and **मराठी (Marathi)** tailored for rural and suburban communities.
- **👁️ Multimodal Visual Damage Assessment**: Instant damage classification (`flooding`, `structural_damage`, `urban_waterlogging`), water depth estimation, and evacuation triggers from a single uploaded photo.
- **🗺️ Interactive Risk Map & Digital Twin**: Dark-mode Command Center map showing pulsing risk zones color-coded by severity (Low 🟢, Moderate 🟡, High 🟠, Critical 🔴).
- **🏕️ Offline-Ready Shelter Routing**: Instant identification of nearest relief camps (NDMA-seeded locations with capacity and contact numbers) computed client-side.
- **⚡ Real-Time WebSocket Alerts**: Zero-delay push notifications to the dashboard whenever new official bulletins or crowdsourced field reports arrive.

---

## 🛠️ Tech Stack

| Domain | Technology | Purpose |
|---|---|---|
| **Backend Framework** | FastAPI (Python 3.11+) | Asynchronous REST endpoints & WebSocket server |
| **Generative AI** | Google Gemini 1.5 Flash | Multilingual translation, reasoning, and visual damage heuristics |
| **Weather Feed** | Open-Meteo API | Free, keyless live precipitation, wind, and temperature forecasts |
| **Frontend Framework** | React 18 + Vite | Fast, responsive Single Page Application |
| **Mapping & Geospatial** | Leaflet.js + CartoDB Dark Matter | Interactive map visualization and shelter coordinate tracking |
| **Styling & Design System** | Vanilla CSS + CSS Variables | High-contrast Command Center aesthetic with glassmorphism |

---

## 🚀 Quick Start & Installation

### Prerequisites
- **Python 3.10+**
- **Node.js 18+** & **npm**
- **Google Gemini API Key** ([Get one here](https://aistudio.google.com/))

---

### 1. Clone & Setup Repository
```bash
git clone https://github.com/Sid2403-max/Raksha-AI-Disaster-Early-Warning-Command-Center.git
cd Raksha-AI-Disaster-Early-Warning-Command-Center
```

---

### 2. Backend Setup
```bash
cd backend

# Install Python dependencies
pip install -r requirements.txt

# Create .env file and add your Gemini API Key
cp .env.example .env
# Edit .env and paste:
# GEMINI_API_KEY="your_api_key_here"

# Start FastAPI server
python -m uvicorn main:app --reload --port 8000
```
> The API will be available at **`http://localhost:8000`** (Interactive Docs: `http://localhost:8000/docs`).

---

### 3. Frontend Setup
```bash
cd ../frontend

# Install dependencies
npm install

# Start Vite development server
npm run dev
```
> The Command Center will be running at **`http://localhost:5173`**.

---

## 📡 API Reference Summary

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Server status and Gemini API connectivity check |
| `GET` | `/api/zones` | List all active monitored disaster zones |
| `GET` | `/api/zones/{zone_id}` | Detailed risk profile of a specific zone |
| `GET` | `/api/risk/{zone_id}/refresh` | Trigger Gemini Risk Fusion update for a zone |
| `POST` | `/api/cv-assess` | Upload image for Gemini Vision damage assessment |
| `GET` | `/api/shelters` | Get relief shelters (optionally sorted by `lat`/`lon` distance) |
| `GET` | `/api/metrics` | Summary metrics for the Command Center header |
| `WS` | `/ws/alerts` | Real-time WebSocket connection for live alert broadcasts |

---

## 📂 Project Structure

```
OOSC/
├── backend/
│   ├── main.py                     # FastAPI application & route registration
│   ├── requirements.txt            # Python dependencies
│   ├── .env.example                # Environment variable template
│   ├── agents/
│   │   ├── risk_fusion.py          # Weather fetch + Gemini multilingual brief generator
│   │   ├── cv_estimator.py         # Gemini Vision image damage assessment
│   │   └── alert_engine.py         # In-memory store & WebSocket broadcast engine
│   └── data/
│       ├── mock_cwc.json           # River gauge readings & danger levels
│       └── shelters.json           # Relief camp database with capacities
│
├── frontend/
│   ├── index.html                  # HTML entry point with fonts & Leaflet styling
│   ├── vite.config.js              # Vite server & proxy configuration
│   ├── package.json                # Frontend package dependencies
│   └── src/
│       ├── main.jsx                # React DOM render entry point
│       ├── index.css               # Command Center design system & tokens
│       ├── App.jsx                 # Root application state & WebSocket listeners
│       ├── App.css                 # Main app layout styles
│       └── components/
│           ├── MetricsBar.jsx      # Top strip with animated counters
│           ├── RiskMap.jsx         # Leaflet map with pulsing risk markers
│           ├── AlertFeed.jsx       # Real-time alert list with filter chips
│           ├── CVUploader.jsx      # Image dropzone & circular severity gauge
│           └── RiskBriefPanel.jsx  # Multilingual brief drawer & river gauge bar
│
└── README.md
```

---

## 🎯 2-Minute Demo / Pitch Flow

1. **The Brief (0:00 - 0:30)**:
   - Present the core thesis: *Indian disaster warnings are district-wide and bureaucratic. Raksha AI makes them village-level, vernacular, and actionable.*
2. **Command Center Map (0:30 - 1:00)**:
   - Show the dark command center map with live zones across Assam, Bihar, Odisha, and Maharashtra.
   - Click on the **Brahmaputra Valley** zone. Toggle between **English**, **हिन्दी**, and **मराठी**. Show the river gauge at **101.5% danger level** and point out the checklist.
3. **Live AI Computer Vision Report (1:00 - 1:45)**:
   - Click **"Report Field Damage"** in the sidebar.
   - Drop a flooded street photo and hit **"Assess with Gemini Vision"**.
   - Show Gemini Vision extracting severity score (e.g. `7.8/10`), depth (`~65cm`), and auto-generating a crowdsourced alert pin on the map and feed via WebSockets.
4. **Shelter Routing & Closing (1:45 - 2:00)**:
   - Demonstrate nearest relief camp locator with capacity and emergency contacts.

---

## 🔮 Roadmap

- [ ] **SMS / WhatsApp Fallback (Twilio / Gupshup)**: Automated fallback broadcasts for regions with intermittent 2G/no internet access.
- [ ] **Offline-First PWA / Flutter App**: Local SQLite caching and sync-on-reconnect capabilities.
- [ ] **Drone Imagery Integration**: Batch aerial image ingestion for post-cyclone infrastructure surveys.
- [ ] **Audio Broadcasts**: Text-to-Speech (TTS) voice alerts in local dialects for non-literate residents.

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
