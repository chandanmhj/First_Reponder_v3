<h1 align="center">First Responder</h1>

Explore an emergency guidance assistant with first aid scenarios and nutrition tracking in one interface.

<p align="center">
  Step-by-step emergency guidance, grounded in published first aid and BCLS guidelines. Built as my final-year engineering project.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/React-61DAFB?logo=react&logoColor=black" alt="React">
  <img src="https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white" alt="TypeScript">
  <img src="https://img.shields.io/badge/Tailwind%20CSS-06B6D4?logo=tailwindcss&logoColor=white" alt="Tailwind CSS">
  <img src="https://img.shields.io/badge/Supabase-3FCF8E?logo=supabase&logoColor=white" alt="Supabase">
  <img src="https://img.shields.io/badge/Groq-F55036" alt="Groq">
</p>

<!-- Add a screenshot of the chat screen here:
<p align="center"><img src="./assets/chat.png" alt="First Responder chat" width="800"></p>
-->

> [!IMPORTANT]
> First Responder is a research and learning project. It is not a replacement for professional medical care. In an emergency, call your local emergency number first.

## Contents

- [About](#about)
- [Features](#features)
- [How it works](#how-it-works)
- [Tech stack](#tech-stack)
- [Data sources](#data-sources)
- [Project structure](#project-structure)
- [Running it locally](#running-it-locally)
- [Evaluation](#evaluation)
- [Author](#author)

## About

When someone collapses or gets hurt, most people don't know what to do next, and searching the web for it wastes time. First Responder asks what happened, then walks the user through the right steps one at a time, using guideline text instead of a model's guess.

It is for two kinds of users: people with no training (bystanders, or the patient helping themselves) and certified first responders. The wording changes depending on which one you are.

## Features

- **Guideline-grounded chat.** Answers come from retrieved guideline text (RAG), split into steps for each emergency scenario.
- **Two user roles.** Common users get simple words. Certified first responders get clinical wording, with a confirmation before clinical steps.
- **One step at a time.** After each step you get a **Next** button and a quick reply if the step didn't work.
- **Photos in chat.** Send a photo with a message, for example a bite or sting. The app says how confident it is and always advises a hospital visit.
- **Hands-free voice mode.** It listens, speaks, and decides on its own when to send your message.
- **Hospital suggestions.** Nearby hospitals are suggested based on the type of emergency.
- **Handover report.** Once help arrives, a time-stamped summary of what happened is generated for the responders.
- **Accounts.** Sign in with email or Google, with hCaptcha to keep bots out.

## How it works

```mermaid
flowchart LR
    U[User] --> F[React frontend]
    F --> B[FastAPI backend]
    B --> R[Retrieval over guideline chunks]
    R --> L[Groq LLM]
    L --> B
    B --> S[(Supabase)]
    S --- B
    B --> F
```

1. The user picks a role and describes the emergency (text, voice, or a photo).
2. The backend retrieves the most relevant guideline chunks for that scenario.
3. The model builds a short, step-by-step answer from those chunks.
4. Steps are shown one at a time, with an image or video for the step if one exists.
5. Chats, media and reports are stored in Supabase.

## Tech stack

| Part | Tool |
| :--- | :--- |
| Frontend | React, Vite, TypeScript, Tailwind CSS |
| Backend | FastAPI (Python) |
| LLM | Groq |
| Vector store | pgvector (Supabase) |
| Auth, database, media storage | Supabase |
| Captcha | hCaptcha |
| Hosting | Render (backend), Netlify (frontend) |

## Data sources

The guidance is based on two published sources:

- The JeevaRaksha BCLS handbook, used with the author's permission.
- The IFRC International First Aid, Resuscitation and Education Guidelines 2025.

Where the two disagree, the handbook is followed. This project is non-commercial.

## Project structure

| Folder | What it holds |
| :--- | :--- |
| [`backend/`](./backend) | FastAPI app, RAG pipeline, hospital routing, handover report |
| [`frontend/`](./frontend) | React app: landing page, auth pages, chat |
| [`evaluation/`](./evaluation) | Notebooks that test the RAG system |
| [`docs/`](./docs) | Project documentation |

## Running it locally

**Prerequisites:** Python 3.10+, Node.js 18+, a Supabase project, a Groq API key, and an hCaptcha site key.

```bash
git clone https://github.com/chandanmhj/first_reponder_v2_updated.git
cd first_reponder_v2_updated
```

<details>
<summary><b>Step-by-step</b></summary>

<br>

**1. Environment variables**

Copy `.env.example` to `.env` in both the backend and the frontend, and fill in your own keys.

**2. Backend**

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

**3. Frontend**

```bash
cd frontend
npm install
npm run dev
```

</details>

> [!TIP]
> If the chat returns nothing, check that the guideline data has been loaded into Supabase and that your Groq key is set.

## Evaluation

The RAG system is the core of this project, so it is tested on its own. The notebooks in `evaluation/` compare each retrieval and model variant and save their charts to the docs folder.

<!-- Add your real results here once you have them, for example a small table:
| Variant | Metric | Score |
| :--- | :--- | :--- |
-->

## Author

**Chandan MHJ**

[![GitHub](https://img.shields.io/badge/GitHub-chandanmhj-181717?logo=github&logoColor=white)](https://github.com/chandanmhj)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-chandanmhj-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/chandanmhj)
[![Website](https://img.shields.io/badge/Website-chandanmhj.in-000000?logo=googlechrome&logoColor=white)](https://chandanmhj.in)
