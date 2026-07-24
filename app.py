from flask import Flask, render_template, redirect, url_for, flash, request, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from database import db, User, BucketItem
from datetime import datetime
import os
import psycopg2

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'your-secret-key-here-change-in-production')

# Database Configuration - Supports both PostgreSQL and SQLite
DATABASE_URL = os.environ.get('DATABASE_URL')

if DATABASE_URL and DATABASE_URL.startswith('postgresql://'):
    # PostgreSQL (Production)
    app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'pool_size': 10,
        'pool_recycle': 300,
        'pool_pre_ping': True,
    }
else:
    # SQLite (Development fallback)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///bucket_list.db'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Pre-defined users (username: password)
PREDEFINED_USERS = {
    'alice': 'alice123',
    'bob': 'bob123',
    'charlie': 'charlie123'
}

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def init_users():
    """Initialize predefined users if they don't exist"""
    for username, password in PREDEFINED_USERS.items():
        user = User.query.filter_by(username=username).first()
        if not user:
            hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
            new_user = User(username=username, password=hashed_password)
            db.session.add(new_user)
    db.session.commit()

@app.route('/')
@login_required
def index():
    items = BucketItem.query.filter_by(user_id=current_user.id).order_by(BucketItem.created_at.desc()).all()
    return render_template('index.html', items=items)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/add', methods=['POST'])
@login_required
def add_item():
    title = request.form.get('title')
    description = request.form.get('description', '')
    
    if title:
        item = BucketItem(title=title, description=description, user_id=current_user.id)
        db.session.add(item)
        db.session.commit()
        flash('Item added successfully!', 'success')
    else:
        flash('Title is required!', 'error')
    
    return redirect(url_for('index'))

@app.route('/complete/<int:item_id>', methods=['POST'])
@login_required
def complete_item(item_id):
    item = BucketItem.query.get_or_404(item_id)
    if item.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    item.completed = not item.completed
    item.completed_at = datetime.utcnow() if item.completed else None
    db.session.commit()
    
    return jsonify({
        'success': True,
        'completed': item.completed,
        'completed_at': item.completed_at.strftime('%Y-%m-%d %H:%M') if item.completed_at else None
    })

@app.route('/delete/<int:item_id>', methods=['POST'])
@login_required
def delete_item(item_id):
    item = BucketItem.query.get_or_404(item_id)
    if item.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    db.session.delete(item)
    db.session.commit()
    return jsonify({'success': True})

@app.route('/edit/<int:item_id>', methods=['POST'])
@login_required
def edit_item(item_id):
    item = BucketItem.query.get_or_404(item_id)
    if item.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    title = request.form.get('title')
    description = request.form.get('description', '')
    
    if title:
        item.title = title
        item.description = description
        db.session.commit()
        flash('Item updated successfully!', 'success')
    else:
        flash('Title is required!', 'error')
    
    return redirect(url_for('index'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        init_users()
    
    # For production, use a proper WSGI server
    if os.environ.get('FLASK_ENV') == 'production':
        # Use Gunicorn in production
        pass
    else:
        app.run(debug=True, host='0.0.0.0', port=5000)