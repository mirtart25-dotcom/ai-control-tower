#!/bin/bash
cd "$(dirname "$0")"
source venv/bin/activate
echo "Запуск AI Control Tower..."
streamlit run app.py --server.address 0.0.0.0 --server.port 8501 --server.headless true
