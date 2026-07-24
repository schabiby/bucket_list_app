# app.py - Complete version with all routes
import os
from datetime import datetime
from dotenv import load_dotenv
from flask import Flask, render_template, redirect, url_for, flash, request, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_cors import CORS
from supabase import create_client, Client
import re
import traceback

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'your-secret-key-here')
app.config['PERMANENT_SESSION_LIFETIME'] = 3600
CORS(app)

# Supabase Configuration
SUPABASE_URL = os.environ.get('SUPABASE_URL')
SUPABASE_KEY = os.environ.get('SUPABASE_KEY')
SUPABASE_SERVICE_KEY = os.environ.get('SUPABASE_SERVICE_KEY')
SHARED_USER_ID = os.environ.get('SHARED_USER_ID')

print("=" * 60)
print("🚀 STARTING BUCKET LIST APP")
print("=" * 60)
print(f"📋 Configuration:")
print(f"  SUPABASE_URL: {SUPABASE_URL}")
print(f"  SUPABASE_KEY: {'✅ Set' if SUPABASE_KEY else '❌ Missing'}")
print(f"  SUPABASE_SERVICE_KEY: {'✅ Set' if SUPABASE_SERVICE_KEY else '❌ Missing'}")
print(f"  SHARED_USER_ID: {SHARED_USER_ID}")
print("=" * 60)

if not SHARED_USER_ID:
    print("⚠️ WARNING: SHARED_USER_ID is not set in .env file!")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
supabase_admin = None
if SUPABASE_SERVICE_KEY:
    supabase_admin = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
    print("✅ Admin client initialized")

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

class User:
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
        response = supabase.table('users').select('*').eq('id', user_id).execute()
        if response.data and len(response.data) > 0:
            user_data = response.data[0]
            return User(user_data['id'], user_data['username'], user_data.get('email'))
        return None
    except Exception as e:
        print(f"Error loading user: {e}")
        return None

def is_valid_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def is_valid_password(password):
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    if not re.search(r'[0-9]', password):
        return False, "Password must contain at least one number"
    return True, "Password is valid"

def get_client():
    """Get the appropriate client (admin if available)"""
    return supabase_admin if supabase_admin else supabase

# ============================================
# AUTHENTICATION ROUTES
# ============================================

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        if not email or not password:
            flash('Please enter both email and password', 'error')
            return render_template('login.html')
        
        try:
            # Authenticate with Supabase
            response = supabase.auth.sign_in_with_password({
                'email': email,
                'password': password
            })
            
            if response and response.user:
                user_id = response.user.id
                username = response.user.user_metadata.get('username', email.split('@')[0])
                
                # Check if user exists in users table
                user_response = supabase.table('users')\
                    .select('*')\
                    .eq('id', user_id)\
                    .execute()
                
                if user_response.data and len(user_response.data) > 0:
                    user_data = user_response.data[0]
                    user = User(user_data['id'], user_data['username'], user_data.get('email'))
                    login_user(user, remember=True)
                    flash(f'Welcome back, {user.username}!', 'success')
                    return redirect(url_for('index'))
                else:
                    # Create user entry
                    try:
                        supabase.table('users').insert({
                            'id': user_id,
                            'username': username,
                            'email': email,
                            'created_at': datetime.utcnow().isoformat()
                        }).execute()
                        user = User(user_id, username, email)
                        login_user(user, remember=True)
                        flash('Welcome to the shared bucket list!', 'success')
                        return redirect(url_for('index'))
                    except Exception as e:
                        flash(f'Error setting up account: {e}', 'error')
            else:
                flash('Invalid email or password', 'error')
        except Exception as e:
            error_msg = str(e)
            if 'Invalid login credentials' in error_msg:
                flash('Invalid email or password', 'error')
            else:
                flash(f'Login error: {error_msg}', 'error')
    
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if not all([username, email, password, confirm_password]):
            flash('All fields are required', 'error')
            return render_template('signup.html')
        
        if not is_valid_email(email):
            flash('Please enter a valid email address', 'error')
            return render_template('signup.html')
        
        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('signup.html')
        
        is_valid, message = is_valid_password(password)
        if not is_valid:
            flash(message, 'error')
            return render_template('signup.html')
        
        try:
            # Check if username already exists
            user_check = supabase.table('users')\
                .select('*')\
                .eq('username', username)\
                .execute()
            
            if user_check.data and len(user_check.data) > 0:
                flash('Username already taken. Please choose another.', 'error')
                return render_template('signup.html')
            
            # Create user
            print(f"Creating user: {username} ({email})")
            auth_response = supabase.auth.sign_up({
                'email': email,
                'password': password,
                'options': {
                    'data': {
                        'username': username,
                        'full_name': username
                    }
                }
            })
            
            if auth_response and hasattr(auth_response, 'user') and auth_response.user:
                user_id = auth_response.user.id
                
                # Add user to users table
                try:
                    if supabase_admin:
                        supabase_admin.table('users').insert({
                            'id': user_id,
                            'username': username,
                            'email': email,
                            'created_at': datetime.utcnow().isoformat()
                        }).execute()
                    else:
                        supabase.table('users').insert({
                            'id': user_id,
                            'username': username,
                            'email': email,
                            'created_at': datetime.utcnow().isoformat()
                        }).execute()
                    
                    flash('Account created successfully! Welcome to the shared bucket list!', 'success')
                    return redirect(url_for('login'))
                except Exception as e:
                    print(f"Error adding to users table: {e}")
                    flash('Account created! Please login to join the shared bucket list.', 'success')
                    return redirect(url_for('login'))
            else:
                flash('Failed to create account. Please try again.', 'error')
                
        except Exception as e:
            error_msg = str(e)
            print(f"Signup error: {error_msg}")
            
            if 'User already registered' in error_msg:
                flash('This email is already registered. Please login.', 'warning')
            else:
                flash(f'Error creating account: {error_msg}', 'error')
    
    return render_template('signup.html')

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        
        if not email:
            flash('Please enter your email address', 'error')
            return render_template('forgot_password.html')
        
        if not is_valid_email(email):
            flash('Please enter a valid email address', 'error')
            return render_template('forgot_password.html')
        
        try:
            supabase.auth.reset_password_for_email(email)
            flash('If an account exists with this email, you will receive a password reset link.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            flash('If an account exists with this email, you will receive a password reset link.', 'success')
            return redirect(url_for('login'))
    
    return render_template('forgot_password.html')

@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    token = request.args.get('token')
    if not token:
        flash('Invalid or missing reset token. Please request a new password reset.', 'error')
        return redirect(url_for('forgot_password'))
    
    if request.method == 'POST':
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        if not new_password or not confirm_password:
            flash('All fields are required', 'error')
            return render_template('reset_password.html', token=token)
        
        if new_password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('reset_password.html', token=token)
        
        is_valid, message = is_valid_password(new_password)
        if not is_valid:
            flash(message, 'error')
            return render_template('reset_password.html', token=token)
        
        try:
            supabase.auth.update_user({'password': new_password})
            flash('Password has been reset successfully! Please login with your new password.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            flash(f'Error resetting password: {str(e)}', 'error')
    
    return render_template('reset_password.html', token=token)

@app.route('/logout')
@login_required
def logout():
    try:
        supabase.auth.sign_out()
    except:
        pass
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

# ============================================
# BUCKET LIST ROUTES
# ============================================

@app.route('/')
@login_required
def index():
    try:
        print(f"\n📊 [INDEX] Fetching items for user: {current_user.username}")
        
        if not SHARED_USER_ID:
            flash('Shared user not configured.', 'error')
            return render_template('index.html', items=[])
        
        client = get_client()
        print(f"   Using client: {'admin' if supabase_admin else 'regular'}")
        print(f"   Shared user ID: {SHARED_USER_ID}")
        
        response = client.table('bucket_items')\
            .select('*')\
            .eq('user_id', SHARED_USER_ID)\
            .order('created_at', desc=True)\
            .execute()
        
        items = response.data if response.data else []
        print(f"   ✅ Found {len(items)} items")
        for item in items:
            print(f"      - {item['title']} (Completed: {item['completed']})")
        
        return render_template('index.html', items=items)
        
    except Exception as e:
        print(f"❌ [INDEX] Error: {e}")
        traceback.print_exc()
        flash(f'Error loading items: {str(e)}', 'error')
        return render_template('index.html', items=[])

@app.route('/add', methods=['POST'])
@login_required
def add_item():
    title = request.form.get('title')
    description = request.form.get('description', '')
    
    print(f"\n📝 [ADD] User: {current_user.username}")
    print(f"   Title: {title}")
    print(f"   Description: {description}")
    
    if not SHARED_USER_ID:
        flash('Shared user not configured.', 'error')
        return redirect(url_for('index'))
    
    if not title:
        flash('Title is required!', 'error')
        return redirect(url_for('index'))
    
    try:
        data = {
            'title': title,
            'description': description,
            'user_id': SHARED_USER_ID,
            'created_by': current_user.username,
            'completed': False,
            'created_at': datetime.utcnow().isoformat()
        }
        
        print(f"   Data to insert: {data}")
        
        client = get_client()
        response = client.table('bucket_items').insert(data).execute()
        
        print(f"   Response: {response}")
        
        if response.data:
            print(f"   ✅ Item added successfully: {response.data[0]['id']}")
            flash('Item added to the shared bucket list!', 'success')
        else:
            print(f"   ⚠️ Item added but no response data")
            flash('Item added successfully!', 'success')
            
    except Exception as e:
        print(f"❌ [ADD] Error: {e}")
        traceback.print_exc()
        flash(f'Error adding item: {str(e)}', 'error')
    
    return redirect(url_for('index'))

@app.route('/complete/<string:item_id>', methods=['POST'])
@login_required
def complete_item(item_id):
    print(f"\n🔄 [COMPLETE] User: {current_user.username}")
    print(f"   Item ID: {item_id}")
    
    try:
        client = get_client()
        
        # Get current status
        response = client.table('bucket_items')\
            .select('completed')\
            .eq('id', item_id)\
            .execute()
        
        print(f"   Current item: {response.data}")
        
        if not response.data or len(response.data) == 0:
            print(f"   ❌ Item not found: {item_id}")
            return jsonify({'error': 'Item not found'}), 404
        
        current_status = response.data[0]['completed']
        new_status = not current_status
        
        update_data = {
            'completed': new_status,
            'completed_at': datetime.utcnow().isoformat() if new_status else None,
            'completed_by': current_user.username if new_status else None
        }
        
        print(f"   Updating: {current_status} → {new_status}")
        print(f"   Data: {update_data}")
        
        result = client.table('bucket_items')\
            .update(update_data)\
            .eq('id', item_id)\
            .execute()
        
        print(f"   Result: {result.data}")
        print(f"   ✅ Item {item_id} updated")
        
        return jsonify({
            'success': True,
            'completed': new_status,
            'completed_at': datetime.utcnow().strftime('%Y-%m-%d %H:%M') if new_status else None,
            'completed_by': current_user.username if new_status else None
        })
        
    except Exception as e:
        print(f"❌ [COMPLETE] Error: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/delete/<string:item_id>', methods=['POST'])
@login_required
def delete_item(item_id):
    print(f"\n🗑️ [DELETE] User: {current_user.username}")
    print(f"   Item ID: {item_id}")
    
    try:
        client = get_client()
        
        # First check if item exists
        check = client.table('bucket_items')\
            .select('id')\
            .eq('id', item_id)\
            .execute()
        
        if not check.data or len(check.data) == 0:
            print(f"   ❌ Item not found: {item_id}")
            return jsonify({'error': 'Item not found'}), 404
        
        # Delete the item
        result = client.table('bucket_items')\
            .delete()\
            .eq('id', item_id)\
            .execute()
        
        print(f"   ✅ Item {item_id} deleted")
        return jsonify({'success': True})
        
    except Exception as e:
        print(f"❌ [DELETE] Error: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/edit/<string:item_id>', methods=['POST'])
@login_required
def edit_item(item_id):
    title = request.form.get('title')
    description = request.form.get('description', '')
    
    print(f"\n✏️ [EDIT] User: {current_user.username}")
    print(f"   Item ID: {item_id}")
    print(f"   New Title: {title}")
    
    if not title:
        flash('Title is required!', 'error')
        return redirect(url_for('index'))
    
    try:
        client = get_client()
        
        update_data = {
            'title': title,
            'description': description,
            'updated_at': datetime.utcnow().isoformat(),
            'updated_by': current_user.username
        }
        
        print(f"   Update data: {update_data}")
        
        result = client.table('bucket_items')\
            .update(update_data)\
            .eq('id', item_id)\
            .execute()
        
        print(f"   Result: {result.data}")
        print(f"   ✅ Item {item_id} updated")
        flash('Item updated successfully!', 'success')
        
    except Exception as e:
        print(f"❌ [EDIT] Error: {e}")
        traceback.print_exc()
        flash(f'Error updating item: {str(e)}', 'error')
    
    return redirect(url_for('index'))

# ============================================
# API ENDPOINTS FOR MOBILE
# ============================================

@app.route('/api/items', methods=['GET'])
@login_required
def api_get_items():
    try:
        client = get_client()
        response = client.table('bucket_items')\
            .select('*')\
            .eq('user_id', SHARED_USER_ID)\
            .order('created_at', desc=True)\
            .execute()
        return jsonify(response.data if response.data else [])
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
            'user_id': SHARED_USER_ID,
            'created_by': current_user.username,
            'completed': False,
            'created_at': datetime.utcnow().isoformat()
        }
        client = get_client()
        response = client.table('bucket_items').insert(item_data).execute()
        return jsonify(response.data[0] if response.data else {}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)