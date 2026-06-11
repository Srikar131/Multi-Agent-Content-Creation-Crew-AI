# 📝 Atelier — Agentic Content Studio

**A team of AI agents that research a topic, write an article, critique their own work, and rewrite it until it's good enough — all while you watch it happen live. It can also run on a schedule and save every result to Excel.**

---

## Table of contents

1. [What is this project?](#1-what-is-this-project)
2. [The goal](#2-the-goal)
3. [What it actually does](#3-what-it-actually-does)
4. [How it works (in plain English)](#4-how-it-works-in-plain-english)
5. [What already exists — and why this is different](#5-what-already-exists--and-why-this-is-different)
6. [Tech stack](#6-tech-stack)
7. [Project structure](#7-project-structure)
8. [Installation (step by step)](#8-installation-step-by-step)
9. [Running the app](#9-running-the-app)
10. [How to use it](#10-how-to-use-it)
11. [The Excel log explained](#11-the-excel-log-explained)
12. [Configuration & tuning](#12-configuration--tuning)
13. [Honest limitations](#13-honest-limitations)
14. [Troubleshooting](#14-troubleshooting)

---

## 1. What is this project?

**Atelier** is a small web application where **three AI agents work together like a real editorial team** to produce a polished, ~600-word article on any topic you give them:

- 🔍 **The Researcher** gathers facts and key points (and can search the web).
- ✍️ **The Writer** turns that research into an engaging article in the tone you choose.
- 🧐 **The Editor** grades the article against a quality checklist and — if it isn't good enough — **sends it back to the Writer with notes to fix.** This back-and-forth repeats until the article passes or hits a set limit.

You interact with it through a clean web page. You type a topic, pick a tone, and press a button. You then **watch the agents think and hand work to each other in real time**, and at the end you get a finished article you can download.

It also has a second mode: **scheduling.** You can tell it "write about this topic every hour, 5 times" and walk away — it will run on its own and **save every article it produces into an Excel file automatically.**

---

## 2. The goal

The goal is **not** simply "write an article." Any chatbot can do that in one go.

The real goal is to demonstrate something a single chatbot reply *cannot* do:

> **A system of specialized AI agents that divide the work, critique each other, and improve their own output until it meets a quality standard — automatically, transparently, and on a schedule.**

In short, this project shows the difference between **"AI that generates text"** and **"AI that runs a process and holds itself to a bar."** The article is just the example used to prove the idea.

---

## 3. What it actually does

The app has **two modes**, shown as two tabs:

### 🅰️ Studio (instant generation)
- Enter a **topic** and pick a **tone** (Professional, Conversational, Witty, Inspirational, or Technical).
- Press **Run the crew**.
- Watch a **live activity feed**: which agent is working, what tool it's calling, what score the Editor gives, and each revision round as it happens.
- See an **animated pipeline** of the three agents lighting up as work flows between them.
- Get the **final article** with:
  - a generated **title** and **SEO meta description**,
  - a **quality score** (0–100) and a breakdown across 5 dimensions,
  - **metrics**: word count, readability score, reading time, and how many revision rounds it took,
  - a **Download** button to save it as a Markdown (`.md`) file.

### 🅱️ Scheduler (automatic, recurring generation)
- Enter a topic, a tone, **how often** to run (every 1 / 5 / 15 / 30 minutes, hourly, every 6 hours, or daily), and **how many times** to run.
- The app runs the full agent crew on that schedule, **with fresh research each time.**
- Every finished article is **saved into an Excel workbook automatically.**
- A live panel shows your active schedules, their progress, and a history of recent runs.
- One click **downloads the Excel log.**

---

## 4. How it works (in plain English)

```
        You type a topic + tone
                  │
                  ▼
  ┌───────────────────────────────┐
  │ 🔍 RESEARCHER                  │   gathers 8–12 key points
  │    (can search the web)        │   about the topic
  └───────────────┬───────────────┘
                  ▼
  ┌───────────────────────────────┐
  │ ✍️  WRITER                     │   writes a ~600-word article
  │    writes from the research    │   in your chosen tone
  └───────────────┬───────────────┘
                  ▼
  ┌───────────────────────────────┐
  │ 🧐 EDITOR                      │   scores it 0–100 on a rubric
  │    scores + gives feedback     │   (clarity, engagement,
  └───────────────┬───────────────┘    structure, tone, accuracy)
                  │
        Is the score good enough? ──── YES ──► ✅ Publish the article
                  │
                  NO
                  │
                  ▼
        Writer revises using the
        Editor's feedback, then the
        Editor scores it again ───────────────► (loop, up to a limit)
```

This **"score → send back → rewrite → score again" loop** is the heart of the project. It's why the output improves instead of being a one-shot guess. The whole process is streamed to your browser so you can see every step.

---

## 5. What already exists — and why this is different

There are many ways to get an AI to write an article. Here's how Atelier compares:

| | A regular chatbot (ChatGPT / Gemini / etc.) | Paid AI writing tools (Jasper, Copy.ai, etc.) | **Atelier (this project)** |
|---|---|---|---|
| **How it writes** | One single response | Templates + one generation | **Multiple agents collaborating** |
| **Self-correction** | ❌ No — you must ask it to redo it | ❌ Mostly no | ✅ **The Editor scores and sends work back automatically** |
| **Quality gate** | ❌ None | ❌ None | ✅ **Won't "settle" until it clears a score bar** |
| **See the process** | ❌ Hidden | ❌ Hidden | ✅ **Live, step-by-step view of each agent** |
| **Objective metrics** | ❌ No | ⚠️ Sometimes | ✅ **Readability, word count, scores, rounds** |
| **Scheduling** | ❌ No | ⚠️ Limited / paid | ✅ **Run on a timer with fresh research each time** |
| **Auto-save to Excel** | ❌ No | ❌ No | ✅ **Every run logged to a spreadsheet** |
| **Open & customizable** | ❌ Closed | ❌ Closed/paid | ✅ **Full code, change anything** |
| **Runs on your machine** | ❌ Cloud only | ❌ Cloud only | ✅ **Local — you control it** |

**The key difference in one line:** other tools *generate* text; **Atelier runs a transparent, self-improving team of agents and keeps a record of its work.**

---

## 6. Tech stack

| Part | Technology |
|------|-----------|
| **AI agents** | [CrewAI](https://github.com/crewAIInc/crewAI) (multi-agent framework) |
| **Language model** | OpenAI **gpt-4o-mini** |
| **Web search tool** | DuckDuckGo (`ddgs`) |
| **Backend / server** | [FastAPI](https://fastapi.tiangolo.com/) + WebSockets (`uvicorn`) |
| **Scheduling** | APScheduler (in-memory) |
| **Excel logging** | openpyxl |
| **Frontend** | Plain HTML, CSS, and JavaScript — no framework, no build step |

The user interface is **hand-built** (no website templates), in a clean, dark "editorial" style with smooth motion graphics and **no AI-generic gradient look**.

---

## 7. Project structure

```
Multi-Agent Content Creation Crew/
├── main.py             # The web server: serves the UI, streams live runs, scheduling API
├── orchestrator.py     # The core logic: research → write → review ↔ revise loop
├── agents.py           # The three agents (Researcher, Writer, Editor)
├── tools.py            # The web-search tool
├── models.py           # The Editor's structured score sheet (schema)
├── metrics.py          # Readability / word-count calculations
├── job_scheduler.py    # The scheduling engine (session-only)
├── storage.py          # Saves results into the Excel file
├── requirements.txt    # The list of things to install
├── .env                # Your secret API key lives here (you create this)
└── static/             # The web page
    ├── index.html      # Page layout
    ├── styles.css      # Styling and animations
    └── app.js          # Buttons, live updates, scheduling
```

---

## 8. Installation (step by step)

You need **Python 3.10 or newer** installed, and an **OpenAI API key** (get one from <https://platform.openai.com/api-keys>).

### Step 1 — Open the project folder
Open a terminal **inside the project folder** (the folder that contains `main.py`).

### Step 2 — Create a virtual environment
This keeps the project's packages separate from the rest of your computer.

```bash
python -m venv .venv
```

### Step 3 — Activate the virtual environment

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
source .venv/bin/activate
```

> 💡 If Windows blocks the activation with a script-policy error, run this once, then try again:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
> ```

### Step 4 — Install the requirements
```bash
pip install -r requirements.txt
```
*(This downloads several packages and may take a few minutes the first time.)*

### Step 5 — Add your OpenAI API key
Create a file named **`.env`** in the project folder with this single line (paste your real key):

```
OPENAI_API_KEY=sk-your-key-here
```

That's it — the app reads the key from this file automatically.

> 🔒 **Keep your key private.** Never share the `.env` file or commit it anywhere public.

---

## 9. Running the app

With the virtual environment still active, start the server:

```bash
uvicorn main:app --reload
```

You'll see a line like `Uvicorn running on http://127.0.0.1:8000`.

Now open your web browser and go to:

### 👉 http://127.0.0.1:8000

To stop the app, press **Ctrl + C** in the terminal.

> ℹ️ Scheduling only works **while the server is running.** That's by design — this app is meant to run on your own computer, not a 24/7 cloud server. Your Excel log is saved either way.

---

## 10. How to use it

### Generate an article right now (Studio tab)
1. Make sure you're on the **Studio** tab.
2. Type a **topic** (e.g. *"The benefits of morning sunlight for sleep"*).
3. Choose a **tone**.
4. Click **Run the crew** and watch the agents work.
5. When it finishes, read the final article and click **Download** to save it.

### Schedule automatic articles (Scheduler tab)
1. Click the **Scheduler** tab.
2. Type a **topic** and pick a **tone**.
3. Choose **how often** it should run and **how many times**.
4. Click **Schedule it**.
5. Watch the progress in the **Active schedules** panel.
6. Click **Download Excel log** anytime to open all generated content.

> ⚠️ **Each run uses OpenAI credits** (a full crew of 3 agents + revisions). A schedule of 10 runs = 10 articles' worth of usage. Start small while testing — the "Every 1 minute" option is great for seeing it work quickly.

---

## 11. The Excel log explained

Scheduled runs are saved to **`content_log.xlsx`** (created automatically in the project folder). It has **two simple sheets**:

### Sheet 1 — `Schedules` (what you asked for)
One row per schedule, updated as it runs:

| Schedule ID | Topic | Tone | Interval | Total Runs | Completed | Status | Created | Last Run | Next Run |
|---|---|---|---|---|---|---|---|---|---|

### Sheet 2 — `Generated Content` (what was produced)
One row per finished article:

| Run # | Date / Time | Schedule ID | Topic | Tone | Title | Score | Rounds | Words | Readability | Meta Description | Article |
|---|---|---|---|---|---|---|---|---|---|---|---|

The **Schedule ID** column links the two sheets, so even if you schedule many topics at once, you can always tell which article came from which schedule.

> 💡 Keep the Excel file **closed** while schedules are running. If it's open, your computer locks the file and that run's result can't be saved (the app warns you instead of crashing — just close the file).

---

## 12. Configuration & tuning

Open [`orchestrator.py`](orchestrator.py) and find this line:

```python
def run_studio(topic, tone, emit, quality_bar=85, max_revisions=2):
```

- **`quality_bar`** — the minimum score (0–100) the Editor must give before the article is accepted. Raise it for stricter quality, lower it for faster/cheaper runs.
- **`max_revisions`** — how many times the Writer is allowed to rewrite. With the default `2`, the Editor reviews up to **3 times** before publishing the best version it has.

Schedule timing options and the safety cap on total runs live in [`job_scheduler.py`](job_scheduler.py).

---

## 13. Honest limitations

This project is a clear, working demonstration of agent collaboration — but it's good to know its boundaries:

- **It writes ~600-word articles.** It's not built for tweets, full books, code, or math problems.
- **"Accuracy" is judged by the AI itself**, not fact-checked against trusted sources — so always review important facts before publishing.
- **Web search returns short snippets**, not full web pages, so it's great for general framing but not for precise, up-to-the-second numbers.
- **gpt-4o-mini is a small, fast model** — excellent for everyday writing, but less reliable on deeply technical or highly contested subjects.
- **Scheduling runs only while the app is open** on your computer (this is intentional — no cloud required).

---

## 14. Troubleshooting

| Problem | Fix |
|---|---|
| **"OPENAI_API_KEY is not set"** | Make sure the `.env` file exists in the project folder and contains your real key. Restart the server. |
| **PowerShell won't activate the venv** | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again. |
| **The page looks broken after an update** | Hard-refresh the browser: **Ctrl + F5** (clears the cached styles). |
| **A scheduled run didn't save to Excel** | The Excel file was probably open. Close it; the next run will save normally. |
| **Web search says "unavailable"** | No problem — the Researcher will simply rely on the model's own knowledge for that run. |
| **A run is slow** | A full run includes multiple AI steps plus revision rounds; ~1–2 minutes is normal. |

---

### In one sentence

> **Atelier is a local, open, self-correcting team of AI writers that researches, drafts, critiques, and improves its own articles — live, measurable, and on your schedule.**
