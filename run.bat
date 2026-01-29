@echo off
echo ==================================
echo Instagram ^& Website Analyzer API
echo ==================================
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo 📦 Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo 📥 Installing dependencies...
pip install -q -r requirements.txt

REM Run the application
echo 🚀 Starting API on port 4999...
echo.
echo API will be available at:
echo   - http://localhost:4999
echo   - http://localhost:4999/docs (Swagger UI)
echo.

cd app
python main.py
