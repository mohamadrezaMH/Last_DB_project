# Flask API برای سامانه پیشنهاد فیلم (MongoDB)

## اجرا
1) نصب پیش‌نیازها:
```bash
python -m venv venv
source venv/bin/activate  # یا در ویندوز: venv\Scripts\activate
pip install -r requirements.txt
```
2) تنظیم متغیرها (اختیاری):
```
export MONGO_URI="mongodb://127.0.0.1:27017"
export DB_NAME="movieDB"
export SECRET="CHANGE_THIS_SECRET"
```
3) اجرای سرور:
```
python app.py
```

## مسیرها (Endpoints)
- POST /api/register
- POST /api/login
- GET  /api/search?q=...
- POST /api/users/seen   (Authorization: Bearer <token>)
- DELETE /api/users/seen/<movie_id>  (Authorization)
- GET  /api/users/me     (Authorization)
- GET  /api/users/recommendations    (Authorization)

