# Script khởi chạy nhanh cả Backend (FastAPI) và Frontend (React + Vite)
Write-Host "Dang khoi dong He thong Phan loai Giao thong (CLIP + Apriori)..." -ForegroundColor Cyan

$rootDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# Khởi động Backend ở cửa sổ mới
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$rootDir'; uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload"

# Khởi động Frontend ở cửa sổ mới
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$rootDir\frontend'; npm run dev"

Write-Host "Backend API : http://127.0.0.1:8000/docs" -ForegroundColor Green
Write-Host "Frontend UI : http://localhost:5173" -ForegroundColor Green
