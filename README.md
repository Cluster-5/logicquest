# LogicQuest

**Gamified Interactive Python Learning Platform**

LogicQuest is an interactive learning platform designed to improve programming and logical thinking through coding challenges, step-by-step code visualization, and gamification.

## Project Modules

- Frontend Development
- Backend Development
- Database Management
- Python Execution Engine
- Code Visualizer
- Gamification Service
- AI Tutor (Future Development)

## Technology Stack

- Frontend: React, TypeScript
- Backend: Python, FastAPI
- Database: PostgreSQL
- Code Editor: Monaco Editor
- Code Execution: Isolated Python Environment
- Version Control: Git and GitHub

## Organization

TechNova0-7

## Project Status

Under Development
## Backend: Python Execution Visualizer

The `backend/` folder contains the FastAPI service that runs student code in an
isolated Docker sandbox and returns a step-by-step execution trace for the
visualizer. Setup and tests: [`backend/README.md`](backend/README.md).
API and trace schema: [`backend/docs/VISUALIZER.md`](backend/docs/VISUALIZER.md).
