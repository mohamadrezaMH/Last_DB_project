from flask import Flask, render_template, request, redirect, session, jsonify, url_for
from pymongo import MongoClient
from bson import ObjectId
import bcrypt
import logging
import math
from collections import defaultdict
from functools import wraps
from datetime import datetime


app = Flask(__name__)
app.secret_key = 'movie_recommendation_secret_key_2024'
app.logger.setLevel(logging.DEBUG)

# اتصال به MongoDB
client = MongoClient('mongodb://localhost:27017/')
db = client['movieDB']
movies_collection = db['movies']
users_collection = db['users']

# ایجاد ایندکس برای کاربران
users_collection.create_index('username', unique=True)

# دکوراتور برای صفحاتی که نیاز به لاگین دارند
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

# تابع کمکی برای هش کردن رمز عبور
def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

# تابع کمکی برای بررسی رمز عبور
def check_password(hashed_password, user_password):
    return bcrypt.checkpw(user_password.encode('utf-8'), hashed_password)


###############
# افزودن فیلترهای Jinja2
@app.template_filter('format_number')
def format_number(value):
    try:
        return "{:,}".format(int(value))
    except (ValueError, TypeError):
        return value

@app.template_filter('truncate')
def truncate(text, length=100):
    if text and len(text) > length:
        return text[:length] + '...'
    return text or ''

@app.template_filter('default')
def default(value, default_value='N/A'):
    return value if value is not None else default_value

# افزودن فیلتر min به Jinja2
@app.template_filter('min')
def min_filter(value, limit=100):
    return min(value, limit)

##########


# ---------- مسیرهای اصلی ----------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = users_collection.find_one({'username': username})
        
        if user and check_password(user['password'], password):
            session['user_id'] = str(user['_id'])
            session['username'] = username
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        
        return render_template('login.html', error='نام کاربری یا رمز عبور نادرست')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        if password != confirm_password:
            return render_template('register.html', error='رمز عبور و تأیید آن مطابقت ندارند')
        
        if users_collection.find_one({'username': username}):
            return render_template('register.html', error='نام کاربری قبلاً استفاده شده')
        
        hashed_pw = hash_password(password)
        user_id = users_collection.insert_one({
            'username': username,
            'password': hashed_pw,
            'watched_movies': [],
            'created_at': datetime.now()
        }).inserted_id
        
        session['user_id'] = str(user_id)
        session['username'] = username
        return redirect(url_for('dashboard'))
    
    return render_template('register.html')

@app.route('/dashboard')
@login_required
def dashboard():
    user = users_collection.find_one({'_id': ObjectId(session['user_id'])})
    watched_ids = user['watched_movies']
    
    # گرفتن اطلاعات کامل فیلم‌های دیده شده
    watched_movies = list(movies_collection.find({
        '_id': {'$in': watched_ids}
    }).limit(20))
    
    # گرفتن آمار برای نمایش
    stats = {
        'total_watched': len(watched_ids),
        'recent_watched': watched_movies[:5] if watched_movies else []
    }
    
    return render_template('dashboard.html', 
                          username=session['username'],
                          watched_movies=watched_movies,
                          stats=stats)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# ---------- API Endpoints ----------
@app.route('/api/add_watched', methods=['POST'])
@login_required
def add_watched():
    try:
        # بررسی وجود movie_id در درخواست
        if 'movie_id' not in request.json:
            return jsonify({'error': 'شناسه فیلم ارسال نشده است'}), 400
        
        movie_id_str = request.json['movie_id']
        
        # بررسی معتبر بودن شناسه فیلم
        if not movie_id_str or not ObjectId.is_valid(movie_id_str):
            return jsonify({'error': 'شناسه فیلم معتبر نیست'}), 400
        
        movie_id = ObjectId(movie_id_str)
        
        # بررسی وجود فیلم در دیتابیس
        movie = movies_collection.find_one({'_id': movie_id})
        if not movie:
            return jsonify({'error': 'فیلم یافت نشد'}), 404
        
        # به‌روزرسانی لیست کاربر
        result = users_collection.update_one(
            {'_id': ObjectId(session['user_id'])},
            {'$addToSet': {'watched_movies': movie_id}}
        )
        
        return jsonify({
            'status': 'success', 
            'modified_count': result.modified_count,
            'movie_title': movie.get('title', 'نامشخص')
        })
        
    except Exception as e:
        app.logger.error(f"خطا در افزودن فیلم: {str(e)}")
        return jsonify({'error': 'خطای داخلی سرور'}), 500

@app.route('/api/remove_watched', methods=['POST'])
@login_required
def remove_watched():
    try:
        # بررسی وجود movie_id در درخواست
        if 'movie_id' not in request.json:
            return jsonify({'error': 'شناسه فیلم ارسال نشده است'}), 400
        
        movie_id_str = request.json['movie_id']
        
        # بررسی معتبر بودن شناسه فیلم
        if not movie_id_str or not ObjectId.is_valid(movie_id_str):
            return jsonify({'error': 'شناسه فیلم معتبر نیست'}), 400
        
        movie_id = ObjectId(movie_id_str)
        
        # به‌روزرسانی لیست کاربر
        result = users_collection.update_one(
            {'_id': ObjectId(session['user_id'])},
            {'$pull': {'watched_movies': movie_id}}
        )
        
        return jsonify({
            'status': 'success', 
            'modified_count': result.modified_count
        })
        
    except Exception as e:
        app.logger.error(f"خطا در حذف فیلم: {str(e)}")
        return jsonify({'error': 'خطای داخلی سرور'}), 500



@app.route('/api/search', methods=['GET'])
def search_movies():
    try:
        query = request.args.get('q', '')
        if not query or len(query) < 2:
            return jsonify([])
        
        # جستجو با متن
        results = list(movies_collection.find(
            {'$text': {'$search': query}},
            {'title': 1, 'release_year': 1, '_id': 1, 'genres': 1}
        ).limit(10))
        
        # اگر نتیجه‌ای پیدا نشد، جستجوی partial انجام بده
        if not results:
            regex_pattern = f'.*{query}.*'
            results = list(movies_collection.find(
                {'title': {'$regex': regex_pattern, '$options': 'i'}},
                {'title': 1, 'release_year': 1, '_id': 1, 'genres': 1}
            ).limit(10))
        
        # تبدیل ObjectId به رشته برای JSON
        for movie in results:
            movie['_id'] = str(movie['_id'])
        
        return jsonify(results)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ---------- سیستم پیشنهاد فیلم ----------
@app.route('/recommendations')
@login_required
def recommendations():
    try:
        user = users_collection.find_one({'_id': ObjectId(session['user_id'])})
        watched_ids = user['watched_movies']
        
        if not watched_ids:
            return render_template('recommendations.html', 
                                 recommendations=[],
                                 message="هیچ فیلمی تماشا نکرده‌اید. لطفاً ابتدا چند فیلم به لیست خود اضافه کنید.")
        
        # محاسبه وزن‌ها بر اساس فیلم‌های دیده شده
        genre_weights = defaultdict(int)
        director_weights = defaultdict(int)
        actor_weights = defaultdict(int)
        
        watched_movies = movies_collection.find({'_id': {'$in': watched_ids}})
        
        for movie in watched_movies:
            for genre in movie.get('genres', []):
                genre_weights[genre] += 1
            for director in movie.get('directors', []):
                director_weights[director] += 1
            for actor in movie.get('cast', []):
                actor_weights[actor] += 1
        
        # خط لوله تجمیع برای پیشنهادات
        pipeline = [
            {'$match': {'_id': {'$nin': watched_ids}}},
            {'$addFields': {
                'genre_score': {
                    '$sum': {
                        '$map': {
                            'input': '$genres',
                            'as': 'g',
                            'in': {'$ifNull': [genre_weights.get('$$g', 0), 0]}
                        }
                    }
                },
                'director_score': {
                    '$sum': {
                        '$map': {
                            'input': '$directors',
                            'as': 'd',
                            'in': {'$ifNull': [director_weights.get('$$d', 0), 0]}
                        }
                    }
                },
                'actor_score': {
                    '$sum': {
                        '$map': {
                            'input': '$cast',
                            'as': 'a',
                            'in': {'$ifNull': [actor_weights.get('$$a', 0), 0]}
                        }
                    }
                }
            }},
            # {'$addFields': {
            #     'total_score': {
            #         '$add': [
            #             {'$multiply': ['$genre_score', 0.4]},
            #             {'$multiply': ['$director_score', 0.25]},
            #             {'$multiply': ['$actor_score', 0.15]},
            #             {'$divide': ['$rating', 20]},
            #             {'$divide': [{'$log10': '$votes'}, 100]}
            #         ]
            #     }
            # }},
            {'$addFields': {
        'total_score': {
            '$add': [
                {'$multiply': ['$genre_score', 0.4]},
                {'$multiply': ['$director_score', 0.25]},
                {'$multiply': ['$actor_score', 0.15]},
                {'$divide': ['$rating', 20]},
                {'$divide': [
                    {'$log10': {'$max': [{'$ifNull': ['$votes', 1]}, 1]}}, 
                    100
                ]}
            ]
        }
    }},
            {'$sort': {'total_score': -1}},
            {'$limit': 20},
            {'$project': {
                'title': 1,
                'genres': 1,
                'directors': 1,
                'cast': 1,
                'rating': 1,
                'votes': 1,
                'release_year': 1,
                'total_score': 1,
                'description': 1
            }}
        ]
        
        recommendations = list(movies_collection.aggregate(pipeline))
        
        return render_template('recommendations.html', 
                             recommendations=recommendations,
                             username=session['username'])
    
    except Exception as e:
        app.logger.error(f"Error in recommendations: {e}")
        return render_template('recommendations.html', 
                             recommendations=[],
                             message="خطایی در تولید پیشنهادات رخ داده است.")

# ---------- کوئری‌های مدیریتی ----------
@app.route('/admin/queries')
@login_required
def admin_queries():
    try:
        # کوئری 1: تخصص کارگردان در ژانر
        director_genre_query = list(movies_collection.aggregate([
            {'$unwind': '$directors'},
            {'$unwind': '$genres'},
            {'$group': {
                '_id': {'director': '$directors', 'genre': '$genres'},
                'count': {'$sum': 1}
            }},
            {'$sort': {'count': -1}},
            {'$group': {
                '_id': '$_id.director',
                'top_genre': {'$first': '$_id.genre'},
                'genre_count': {'$first': '$count'},
                'total_films': {'$sum': '$count'}
            }},
            {'$addFields': {
                'percentage': {'$multiply': [
                    {'$divide': ['$genre_count', '$total_films']}, 
                    100
                ]}
            }},
            {'$match': {'percentage': {'$gt': 70}}},
            {'$sort': {'percentage': -1}},
            {'$limit': 10}
        ]))
        
        # کوئری 2: شبکه همکاری بازیگر
        actor_network_query = list(movies_collection.aggregate([
            {'$match': {'cast': 'Henry Robert'}},
            {'$unwind': '$cast'},
            {'$match': {'cast': {'$ne': 'Henry Robert'}}},
            {'$group': {
                '_id': '$cast',
                'collaboration_count': {'$sum': 1},
                'avg_rating': {'$avg': {'$ifNull': ['$rating', 0]}}
            }},
            {'$sort': {'collaboration_count': -1}},
            {'$limit': 10}
        ]))
        
        # کوئری 3: جدول زمانی محبوبیت ژانر
        genre_timeline_query = list(movies_collection.aggregate([
            {'$addFields': {
                'decade': {
                    '$subtract': [
                        '$release_year',
                        {'$mod': ['$release_year', 10]}
                    ]
                }
            }},
            {'$unwind': '$genres'},
            {'$group': {
                '_id': {'decade': '$decade', 'genre': '$genres'},
                'count': {'$sum': 1},
                'avg_rating': {'$avg': {'$ifNull': ['$rating', 0]}}
            }},
            {'$sort': {'_id.decade': 1, 'count': -1}},
            {'$group': {
                '_id': '$_id.decade',
                'top_genre': {'$first': '$_id.genre'},
                'top_count': {'$first': '$count'},
                'genres': {'$push': {
                    'genre': '$_id.genre',
                    'count': '$count',
                    'avg_rating': '$avg_rating'
                }}
            }},
            {'$sort': {'_id': 1}}
        ]))
        
        # کوئری 4: همکاری بازیگر-کارگردان
        actor_director_query = list(movies_collection.aggregate([
            {'$unwind': '$directors'},
            {'$unwind': '$cast'},
            {'$group': {
                '_id': {'director': '$directors', 'actor': '$cast'},
                'collaboration_count': {'$sum': 1},
                'avg_rating': {'$avg': {'$ifNull': ['$rating', 0]}}
            }},
            {'$match': {'collaboration_count': {'$gt': 2}}},
            {'$sort': {'avg_rating': -1}},
            {'$limit': 10}
        ]))
        
        # اطلاعات دیباگ
        debug_info = {
            'total_movies': movies_collection.count_documents({}),
            'total_directors': len(movies_collection.distinct('directors')),
            'total_actors': len(movies_collection.distinct('cast')),
            # 'target_actor': target_actor,
            'director_query_count': len(director_genre_query),
            'actor_query_count': len(actor_network_query)
        }
        
        
        return render_template('admin_queries.html',
                               director_genre=director_genre_query,
                               actor_network=actor_network_query,
                               genre_timeline=genre_timeline_query,
                               actor_director=actor_director_query)
    
    except Exception as e:
        app.logger.error(f"Error in admin queries: {e}")
        return render_template('admin_queries.html', 
                               error="خطایی در اجرای کوئری‌ها رخ داده است.")

# ---------- اجرای برنامه ----------
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)