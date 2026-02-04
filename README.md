# Smart Queue Management System

A FastAPI-based queue system with intelligent wait time prediction using moving averages.

## Features
- Real-time queue management
- Dynamic wait time prediction based on historical data
- Moving average algorithm (last 10 services)
- RESTful API endpoints

## Setup
```bash
pip install fastapi uvicorn sqlalchemy pydantic
python main.py