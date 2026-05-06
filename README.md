# DAA - Sorting Algorithm Game Lab 🎮

A gamified educational platform built to teach sorting algorithms through interactive challenges, real-time feedback, and dynamic voice narration. Instead of just passively watching bars sort themselves, users participate in the algorithms manually to deeply understand the mechanics.

## ✨ Features
* **4 Interactive Game Modes:**
  * 🎥 Learn Mode: Watch and listen to the voice tutor explain the logic step-by-step.
  * 🧠 Challenge Mode: Perform the sorts manually by selecting bars to compare and swap.
  * ⚡ Time Attack: Complete the sorts before the timer runs out!
  * 🧩 Puzzle Mode: Finish off an array that is only partially sorted.
* **5 Supported Algorithms:**
  * Bubble Sort, Selection Sort, Insertion Sort, Merge Sort, Quick Sort.
* **Voice Tutor Engine:**
  * Leverages browser Web Speech API for smart contextual feedback and guidance.
* **Real-time Leaderboard:**
  * Tracks high scores locally with accuracy algorithms based on correct choices.

## 🛠 Tech Stack
* **Backend:** Python + FastAPI + WebSockets
* **Frontend:** Vanilla HTML/CSS/JavaScript + Glassmorphism UI
* **Realtime Communication:** FastAPI WebSocket integration

## 🚀 How to Run locally

1. **Install Python dependencies:**
   Make sure you have Python 3 installed. Then install the requirements:
   ```bash
   pip install -r requirements.txt
   ```

2. **Start the server:**
   Run the batch file to instantly start the server:
   ```bash
   start.bat
   ```
   Or manually run:
   ```bash
   cd backend
   python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

3. **Play the Game:**
   Open your browser to [http://localhost:8000/static/index.html](http://localhost:8000/static/index.html).
