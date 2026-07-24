from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_cors import CORS
from supabase import create_client, Client
from datetime import datetime
import os
import uuid
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'your-secret-key-here-change-in-production')
CORS(app)

# Supabase Configuration
SUPABASE_URL = os.environ.get('SUPABASE_URL')
SUPABASE_KEY = os.environ.get('SUPABASE_KEY')  # This is the anon/public key
SUPABASE_SERVICE_KEY = os.environ.get('SUPABASE_SERVICE_KEY')  # Service role key for admin operations

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in .env file")

# Initialize Supabase client
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# For admin operations (like creating users), use service key if available
supabase_admin = None
if SUPABASE_SERVICE_KEY:
    supabase_admin = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Pre-defined users (will be created in Supabase)
PREDEFINED_USERS = {
    'alice': 'alice123',
    'bob': 'bob123',
    'charlie': 'charlie123'
}

class User:
    """User class compatible with Flask-Login"""
    def __init__(self, id, username, email=None):
        self.id = id
        self.username = username
        self.email = email or f"{username}@example.com"
        self.is_active = True
        self.is_authenticated = True
        self.is_anonymous = False
    
    def get_id(self):
        return str(self.id)

@login_manager.user_loader
def load_user(user_id):
    try:
        # Get user from Supabase
        response = supabase.table('users').select('*').eq('id', user_id).execute()
        if response.data and len(response.data) > 0:
            user_data = response.data[0]
            return User(user_data['id'], user_data['username'])
        return None
    except Exception as e:
        print(f"Error loading user: {e}")
        return None

def init_users():
    """Initialize predefined users in Supabase"""
    for username, password in PREDEFINED_USERS.items():
        try:
            # Check if user exists in our users table
            response = supabase.table('users').select('*').eq('username', username).execute()
            
            if not response.data or len(response.data) == 0:
                # Create user in Supabase Auth
                if supabase_admin:
                    # Use admin client to create user
                    auth_response = supabase_admin.auth.admin.create_user({
                        'email': f"{username}@example.com",
                        'password': password,
                        'email_confirm': True,
                        'user_metadata': {'username': username}
                    })
                    
                    if auth_response.user:
                        user_id = auth_response.user.id
                        # Add to our users table
                        supabase.table('users').insert({
                            'id': user_id,
                            'username': username
                        }).execute()
                        print(f"✅ Created user: {username}")
                else:
                    print(f"⚠️ No service key, user {username} needs to be created manually in Supabase")
        except Exception as e:
            print(f"Error creating user {username}: {e}")

def get_user_by_username(username):
    """Get user by username from Supabase"""
    try:
        response = supabase.table('users').select('*').eq('username', username).execute()
        if response.data and len(response.data) > 0:
            return response.data[0]
        return None
    except Exception as e:
        print(f"Error getting user: {e}")
        return None

def verify_supabase_password(email, password):
    """Verify user credentials with Supabase Auth"""
    try:
        # Try to sign in with Supabase Auth
        response = supabase.auth.sign_in_with_password({
            'email': email,
            'password': password
        })
        return response.user
    except Exception as e:
        print(f"Auth error: {e}")
        return None

@app.route('/')
@login_required
def index():
    try:
        # Get items for current user
        response = supabase.table('bucket_items')\
            .select('*')\
            .eq('user_id', current_user.id)\
            .order('created_at', desc=True)\
            .execute()
        
        items = response.data if response.data else []
        return render_template('index_supabase.html', items=items)
    except Exception as e:
        flash(f'Error loading items: {e}', 'error')
        return render_template('index_supabase.html', items=[])

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Get user from database
        user_data = get_user_by_username(username)
        
        if user_data:
            # Verify password with Supabase Auth
            email = f"{username}@example.com"  # We're using this convention
            auth_user = verify_supabase_password(email, password)
            
            if auth_user:
                # Create Flask-Login user
                user = User(user_data['id'], user_data['username'])
                login_user(user)
                return redirect(url_for('index'))
            else:
                flash('Invalid username or password', 'error')
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    # Sign out from Supabase
    try:
        supabase.auth.sign_out()
    except:
        pass
    logout_user()
    return redirect(url_for('login'))

@app.route('/add', methods=['POST'])
@login_required
def add_item():
    title = request.form.get('title')
    description = request.form.get('description', '')
    
    if title:
        try:
            # Insert item into Supabase
            data = {
                'title': title,
                'description': description,
                'user_id': current_user.id,
                'completed': False,
                'created_at': datetime.utcnow().isoformat()
            }
            response = supabase.table('bucket_items').insert(data).execute()
            flash('Item added successfully!', 'success')
        except Exception as e:
            flash(f'Error adding item: {e}', 'error')
    else:
        flash('Title is required!', 'error')
    
    return redirect(url_for('index'))

@app.route('/complete/<string:item_id>', methods=['POST'])
@login_required
def complete_item(item_id):
    try:
        # Get current item status
        response = supabase.table('bucket_items')\
            .select('completed')\
            .eq('id', item_id)\
            .eq('user_id', current_user.id)\
            .execute()
        
        if response.data and len(response.data) > 0:
            current_status = response.data[0]['completed']
            new_status = not current_status
            
            # Update item
            update_data = {
                'completed': new_status,
                'completed_at': datetime.utcnow().isoformat() if new_status else None
            }
            supabase.table('bucket_items')\
                .update(update_data)\
                .eq('id', item_id)\
                .eq('user_id', current_user.id)\
                .execute()
            
            return jsonify({
                'success': True,
                'completed': new_status,
                'completed_at': datetime.utcnow().strftime('%Y-%m-%d %H:%M') if new_status else None
            })
        
        return jsonify({'error': 'Item not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/delete/<string:item_id>', methods=['POST'])
@login_required
def delete_item(item_id):
    try:
        # Delete item
        supabase.table('bucket_items')\
            .delete()\
            .eq('id', item_id)\
            .eq('user_id', current_user.id)\
            .execute()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/edit/<string:item_id>', methods=['POST'])
@login_required
def edit_item(item_id):
    title = request.form.get('title')
    description = request.form.get('description', '')
    
    if title:
        try:
            # Update item
            update_data = {
                'title': title,
                'description': description
            }
            supabase.table('bucket_items')\
                .update(update_data)\
                .eq('id', item_id)\
                .eq('user_id', current_user.id)\
                .execute()
            
            flash('Item updated successfully!', 'success')
        except Exception as e:
            flash(f'Error updating item: {e}', 'error')
    else:
        flash('Title is required!', 'error')
    
    return redirect(url_for('index'))

# API Endpoints for Mobile
@app.route('/api/items', methods=['GET'])
@login_required
def api_get_items():
    try:
        response = supabase.table('bucket_items')\
            .select('*')\
            .eq('user_id', current_user.id)\
            .order('created_at', desc=True)\
            .execute()
        
        items = response.data if response.data else []
        return jsonify(items)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/items', methods=['POST'])
@login_required
def api_add_item():
    data = request.json
    try:
        item_data = {
            'title': data['title'],
            'description': data.get('description', ''),
            'user_id': current_user.id,
            'completed': False,
            'created_at': datetime.utcnow().isoformat()
        }
        response = supabase.table('bucket_items').insert(item_data).execute()
        return jsonify(response.data[0] if response.data else {}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/items/<string:item_id>', methods=['PUT'])
@login_required
def api_update_item(item_id):
    data = request.json
    try:
        update_data = {}
        if 'title' in data:
            update_data['title'] = data['title']
        if 'description' in data:
            update_data['description'] = data['description']
        if 'completed' in data:
            update_data['completed'] = data['completed']
            if data['completed']:
                update_data['completed_at'] = datetime.utcnow().isoformat()
            else:
                update_data['completed_at'] = None
        
        response = supabase.table('bucket_items')\
            .update(update_data)\
            .eq('id', item_id)\
            .eq('user_id', current_user.id)\
            .execute()
        
        return jsonify(response.data[0] if response.data else {})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/items/<string:item_id>', methods=['DELETE'])
@login_required
def api_delete_item_api(item_id):
    try:
        supabase.table('bucket_items')\
            .delete()\
            .eq('id', item_id)\
            .eq('user_id', current_user.id)\
            .execute()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    with app.app_context():
        # Initialize users
        init_users()
    
    app.run(debug=True, host='0.0.0.0', port=5000)