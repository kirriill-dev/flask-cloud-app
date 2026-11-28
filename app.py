import os
from datetime import datetime
from flask import Flask, request, redirect, url_for, render_template_string
from pymongo import MongoClient
from bson.objectid import ObjectId

app = Flask(__name__)

# Підключення до віддаленої бази даних MongoDB Atlas через змінну середовища
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
client = MongoClient(MONGO_URI)
db = client["cloud_web_app"]          # Назва бази даних
requests_col = db["user_requests"]    # Колекція для збереження даних користувачів

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Хмарний клієнт-серверний застосунок (Flask + MongoDB)</title>
    <style>
        body { font-family: 'Segoe UI', sans-serif; background: #f0f2f5; margin: 0; padding: 30px; color: #333; }
        .container { max-width: 850px; margin: auto; background: #fff; padding: 25px 35px; border-radius: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.08); }
        h1 { color: #1a237e; margin-bottom: 5px; }
        p.subtitle { color: #666; margin-top: 0; margin-bottom: 25px; }
        form { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin-bottom: 30px; }
        input, select, textarea { padding: 10px; border: 1px solid #ccc; border-radius: 6px; font-size: 15px; width: 100%; box-sizing: border-box; }
        textarea, button { grid-column: span 2; }
        button { background: #1a237e; color: #fff; border: none; padding: 12px; font-size: 16px; border-radius: 6px; cursor: pointer; }
        button:hover { background: #303f9f; }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; }
        th, td { padding: 12px; border-bottom: 1px solid #e0e0e0; text-align: left; font-size: 14px; }
        th { background: #f5f7fa; color: #1a237e; }
        .badge { padding: 4px 8px; border-radius: 4px; font-weight: 600; font-size: 12px; }
        .new { background: #fff3cd; color: #856404; }
        .done { background: #d4edda; color: #155724; }
        .actions a { text-decoration: none; margin-right: 10px; font-weight: 600; }
        .btn-done { color: #2e7d32; }
        .btn-del { color: #c62828; }
    </style>
</head>
<body>
<div class="container">
    <h1>Система обробки звернень користувачів</h1>
    <p class="subtitle">Клієнт-серверний застосунок на Flask + MongoDB Atlas (Хмарний хостинг Render)</p>

    <form action="/add" method="POST">
        <input type="text" name="username" placeholder="Ваше ім'я" required>
        <input type="email" name="email" placeholder="Ваш Email" required>
        <select name="category">
            <option value="Технічна підтримка">Технічна підтримка</option>
            <option value="Консультація">Консультація</option>
            <option value="Пропозиція">Пропозиція</option>
        </select>
        <input type="text" name="subject" placeholder="Тема звернення" required>
        <textarea name="message" rows="3" placeholder="Текст повідомлення..." required></textarea>
        <button type="submit">Надіслати та зберегти в БД</button>
    </form>

    <h2>Збережені записи в MongoDB Atlas ({{ items|length }})</h2>
    <table>
        <thead>
            <tr>
                <th>Користувач</th>
                <th>Категорія / Тема</th>
                <th>Повідомлення</th>
                <th>Статус</th>
                <th>Дії</th>
            </tr>
        </thead>
        <tbody>
            {% for item in items %}
            <tr>
                <td><strong>{{ item.username }}</strong><br><small>{{ item.email }}</small></td>
                <td><em>{{ item.category }}</em><br>{{ item.subject }}</td>
                <td>{{ item.message }}<br><small style="color:#888">{{ item.created_at }}</small></td>
                <td>
                    {% if item.status == 'Нова' %}
                        <span class="badge new">{{ item.status }}</span>
                    {% else %}
                        <span class="badge done">{{ item.status }}</span>
                    {% endif %}
                </td>
                <td class="actions">
                    <a class="btn-done" href="/process/{{ item._id }}">✔ Обробити</a>
                    <a class="btn-del" href="/delete/{{ item._id }}">✖ Видалити</a>
                </td>
            </tr>
            {% else %}
            <tr><td colspan="5" style="text-align:center; color:#888;">База даних порожня. Додайте перший запис вище.</td></tr>
            {% endfor %}
        </tbody>
    </table>
</div>
</body>
</html>
"""

@app.route("/")
def index():
    items = list(requests_col.find().sort("_id", -1))
    return render_template_string(HTML_TEMPLATE, items=items)

@app.route("/add", methods=["POST"])
def add_request():
    # Серверна обробка та валідація вхідних даних користувача
    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip().lower()
    category = request.form.get("category", "Загальне")
    subject = request.form.get("subject", "").strip()
    message = request.form.get("message", "").strip()

    if username and email and message:
        record = {
            "username": username,
            "email": email,
            "category": category,
            "subject": subject,
            "message": message,
            "status": "Нова",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        requests_col.insert_one(record)
    return redirect(url_for("index"))

@app.route("/process/<item_id>")
def process_request(item_id):
    requests_col.update_one({"_id": ObjectId(item_id)}, {"$set": {"status": "Оброблено"}})
    return redirect(url_for("index"))

@app.route("/delete/<item_id>")
def delete_request(item_id):
    requests_col.delete_one({"_id": ObjectId(item_id)})
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
