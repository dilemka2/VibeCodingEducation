# VibeCoding Education V4

Двомовна освітня платформа: 8 модулів із практикою, 15 запитань анонімного опитування про звички розробки (без оцінок), профіль за відповідями, інтерактивна аналітика й дослідницький маршрут.

## Локальний запуск (Windows / PyCharm)
Відкрийте внутрішню папку `vibecoding-education`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --reload --no-access-log
```

Відкрийте http://127.0.0.1:8000. Docker не потрібен. База SQLite створюється автоматично (`data/education-v4.db`). Старі результати не змішуються з новою анкетою. Потрібен доступ до постійного сховища при хмарному розгортанні.

## Перевірка
`python -m pip install -r requirements-dev.txt`, `python -m pytest -q`, `node --check static/app.js`. Docker: `docker compose up --build`. Старі API тестування збережено для сумісності; новий інтерфейс використовує окремі survey API. Методика: `docs/RESEARCH.md`.
