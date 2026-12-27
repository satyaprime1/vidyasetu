# VidyaSetu – Offline-First AI Learning Companion

Learning that continues, even when the internet doesn't.

## About
VidyaSetu is a lightweight Progressive Web App
designed to help regional-language students
continue learning during internet interruptions.

## Core Features
- Offline Learning Vault
- Local Progress Tracking
- Conflict-Safe Synchronization
- Telugu AI Learning Assistant
- Learning Insights Dashboard

## Technology Stack
- Frontend: React, Vite, Tailwind CSS
- Offline: PWA, Service Worker, IndexedDB
- Backend: Python, Flask, SQLite
- AI: Google Gemini

## Team: HEXO ELITE
- Satya Harsha Yadavalli
- Boga Sai Charan
- Nihitha Vennapusa
- Sai Harshini Eemani

## Project Status
Unified full-stack application (merged frontend + backend + AI engine + textbook catalog).

## Running Full-Stack
```powershell
.\start-fullstack.ps1
```
- Frontend: http://localhost:5176
- Backend API: http://127.0.0.1:5000/api/health
- Demo Login: `ananya` / `vidyasetu123`

## Running Tests
- Frontend: `npm test`
- Build: `npm run build`
- Backend: `cd backend; ..\.venv\Scripts\python.exe -m unittest discover -s tests`