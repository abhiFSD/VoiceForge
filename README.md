# 🎙️ VoiceForge

> Talk to AI. Naturally. Real-time voice assistant with sub-second latency — speak, AI thinks, AI responds in voice.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React_18-TypeScript-61DAFB?logo=react&logoColor=white)
![WebSocket](https://img.shields.io/badge/WebSocket-Full_Duplex-FF6600)
![Whisper](https://img.shields.io/badge/Whisper-STT-74aa9c?logo=openai&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini_Flash-LLM-4285F4?logo=google&logoColor=white)
![TailwindCSS](https://img.shields.io/badge/TailwindCSS-06B6D4?logo=tailwindcss&logoColor=white)

---

## How It Works

```mermaid
sequenceDiagram
    participant B as Browser (Mic)
    participant W as WebSocket
    participant S as Whisper STT
    participant L as Gemini Flash
    participant T as Edge TTS
    participant SP as Browser (Speaker)

    B->>W: Audio chunks (WebM/opus)
    W->>S: Convert → WAV
    S->>W: Transcription + confidence
    W->>B: {"type": "transcription", "text": "..."}
    W->>L: User message + history
    L->>L: Function calls (time, math, weather)
    L->>W: AI response
    W->>B: {"type": "ai_response", "text": "..."}
    W->>T: Text → Speech
    T->>W: MP3 audio bytes
    W->>SP: Audio chunks (streaming)
    W->>B: {"type": "audio_complete", "total_latency_ms": 1200}
```

---

## Architecture

```mermaid
graph TB
    subgraph Frontend
        A[React + TypeScript] --> B[WebSocket Hook]
        A --> C[Audio Recorder Hook]
        A --> D[Audio Player Hook]
        B <-->|Full Duplex| E
    end

    subgraph Backend
        E[FastAPI WebSocket] --> F[Connection Manager]
        F --> G[Audio Pipeline]
        G --> H[Whisper STT<br/>Local inference]
        G --> I[Gemini Flash<br/>Function calling]
        G --> J[Edge TTS<br/>Voice synthesis]
        I --> K[Tools]
        K --> K1[🕐 get_current_time]
        K --> K2[🧮 calculate]
        K --> K3[🌤️ get_weather]
    end

    subgraph State
        L[Memory Service<br/>Sliding window]
        M[Session Manager<br/>Voice + language config]
    end

    F --> L
    F --> M
```

---

## Features

### 🎤 Real-Time Voice Pipeline
| Stage | Technology | Latency |
|-------|-----------|---------|
| **Speech-to-Text** | OpenAI Whisper (local) | ~200-400ms |
| **AI Reasoning** | Google Gemini Flash | ~300-600ms |
| **Text-to-Speech** | Microsoft Edge TTS | ~200-400ms |
| **Total Round-Trip** | End-to-end | **< 1.5 seconds** |

### 🤖 AI with Function Calling
The AI isn't just a chatbot — it can take actions:
- **`get_current_time(timezone)`** — "What time is it in Tokyo?"
- **`calculate(expression)`** — "What's the square root of 144?"
- **`get_weather(city)`** — "How's the weather in Mumbai?"

Gemini executes tools mid-conversation and incorporates results naturally.

### 🎨 Visual Interface
- **Animated Voice Orb** — 4 states with distinct animations:
  - 🔵 **Idle** — Subtle indigo pulse
  - 🔷 **Listening** — Expanding ring ripples, reactive to mic volume
  - 🟣 **Thinking** — Rotating conic gradient
  - 🟢 **Speaking** — Wave bars, emerald glow
- **Live Transcript** — Real-time conversation thread with timestamps
- **Waveform Visualizer** — Canvas-based audio waveform from mic input
- **Latency Dashboard** — STT/LLM/TTS breakdown with color-coded bars

### 🗣️ Multiple Voices
| Voice | Language | Gender |
|-------|----------|--------|
| en-US-GuyNeural | English (US) | Male |
| en-US-AriaNeural | English (US) | Female |
| en-GB-RyanNeural | English (UK) | Male |
| hi-IN-MadhurNeural | Hindi | Male |
| hi-IN-SwaraNeural | Hindi | Female |

### 💾 Conversation Memory
- Sliding window (last 20 messages) per session
- Automatic session cleanup (1hr TTL)
- History-aware responses — AI remembers the full conversation

---

## Tech Stack

### Backend (Python)
| Component | Technology |
|-----------|-----------|
| Framework | FastAPI + WebSockets |
| STT | OpenAI Whisper (local inference) |
| LLM | Google Gemini 2.0 Flash |
| TTS | Microsoft Edge TTS |
| Audio | pydub + ffmpeg (WebM→WAV) |
| Validation | Pydantic v2 |
| Config | pydantic-settings |
| Logging | Loguru |
| Testing | pytest + pytest-asyncio (97 tests) |
| Container | Docker (multi-stage, non-root) |

### Frontend (TypeScript)
| Component | Technology |
|-----------|-----------|
| Framework | React 18 + TypeScript |
| Build | Vite |
| Styling | TailwindCSS |
| Routing | React Router v6 |
| Audio | Web Audio API + MediaRecorder |
| Real-time | Native WebSocket |
| Icons | Lucide React |

---

## WebSocket Protocol

### Client → Server
```json
{"type": "start_recording"}
{"type": "audio_chunk", "data": "<base64 webm>", "format": "webm"}
{"type": "stop_recording"}
{"type": "config", "voice": "en-US-GuyNeural", "language": "en"}
{"type": "clear_history"}
```

### Server → Client
```json
{"type": "status", "state": "listening", "message": "..."}
{"type": "transcription", "text": "hello", "confidence": 0.95, "latency_ms": 230}
{"type": "ai_response", "text": "Hi there!", "latency_ms": 450, "tool_calls": [...]}
{"type": "audio_chunk", "data": "<base64 mp3>", "chunk_index": 0, "total_chunks": 3}
{"type": "audio_complete", "total_latency_ms": 1200}
{"type": "error", "message": "...", "code": "STT_ERROR"}
```

---

## Quick Start

### Backend

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env   # Add your Gemini API key

# Start server
uvicorn main:app --reload --port 8000
```

**Requirements:** Python 3.11+, ffmpeg installed, Gemini API key

### Frontend

```bash
cd frontend
npm install
npm run dev   # → http://localhost:5173
```

### Docker

```bash
cd backend
docker build -t voiceforge-api .
docker run -p 8000:8000 --env-file .env voiceforge-api
```

---

## REST API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Service health + model status |
| GET | `/api/voices` | Available TTS voices |
| GET | `/api/conversation/{id}` | Conversation history |
| DELETE | `/api/conversation/{id}` | Clear conversation |
| GET | `/api/stats` | Usage statistics |
| WS | `/ws/voice/{session_id}` | Voice pipeline (full-duplex) |

---

## Project Structure

```
├── backend/                       # Python + FastAPI
│   ├── main.py                    # App + WebSocket pipeline + REST
│   ├── config.py                  # Pydantic-settings config
│   ├── services/
│   │   ├── stt_service.py         # Whisper transcription
│   │   ├── llm_service.py         # Gemini Flash + function calling
│   │   ├── tts_service.py         # Edge TTS synthesis
│   │   └── memory_service.py      # Conversation memory
│   ├── models/schemas.py          # Pydantic v2 message schemas
│   ├── utils/
│   │   ├── audio.py               # WebM→WAV, silence detection, chunking
│   │   └── logger.py              # Loguru structured logging
│   ├── tests/                     # 97 pytest tests
│   ├── Dockerfile                 # Multi-stage, non-root
│   └── .env.example
│
├── frontend/                      # React + Vite + TailwindCSS
│   ├── src/
│   │   ├── pages/
│   │   │   ├── LandingPage.tsx    # Hero + features
│   │   │   └── ConversationPage.tsx # Voice interface
│   │   ├── components/
│   │   │   ├── VoiceOrb.tsx       # Animated orb (4 states)
│   │   │   ├── Transcript.tsx     # Live conversation thread
│   │   │   ├── WaveformVisualizer.tsx # Canvas audio waveform
│   │   │   ├── PushToTalkButton.tsx
│   │   │   ├── LatencyDisplay.tsx # STT/LLM/TTS breakdown
│   │   │   ├── StatusBar.tsx
│   │   │   └── SettingsPanel.tsx
│   │   ├── hooks/
│   │   │   ├── useWebSocket.ts    # WS connection + reconnect
│   │   │   ├── useAudioRecorder.ts # Mic capture + levels
│   │   │   └── useAudioPlayer.ts  # TTS playback queue
│   │   └── types/index.ts
│   └── tailwind.config.js
│
└── README.md
```

---

## Author

**Abhishek Paul**
- Portfolio: [abhishekpaul.dev](https://abhishekpaul.dev)
- GitHub: [@abhiFSD](https://github.com/abhiFSD)

## License

MIT
