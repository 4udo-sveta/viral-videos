#!/usr/bin/env bash
# Запуск Streamlit-интерфейса (этапы сводки → бриф → сценарий → генерация)
cd "$(dirname "$0")"
if [ ! -d "venv" ]; then
  echo "Создай venv: python3 -m venv venv && ./venv/bin/pip install -r requirements.txt"
  exit 1
fi
exec ./venv/bin/streamlit run app.py "$@"
