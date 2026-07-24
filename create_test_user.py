from dotenv import load_dotenv
import os
from supabase import create_client
import time

load_dotenv()

SUPABASE_URL = os.environ.get('SUPABASE_URL')
SUPABASE_SERVICE_KEY = os.environ.get('SUPABASE_SERVICE_KEY')

if not SUPABASE_SERVICE_KEY:
    print("❌ SUPABASE_SERVICE_KEY not found in .env")
    exit(1)

print("🔑 Creating admin client...")
supabase_admin = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

try:
    # Try to create a test user
    print("📝 Creating test user...")
    response = supabase_admin.auth.admin.create_user({
        'email': 'testuser@example.com',
        'password': 'Test123456',
        'email_confirm': True,
        'user_metadata': {
            'username': 'testuser',
            'full_name': 'Test User'
        }
    })
    
    print(f"Response type: {type(response)}")
    print(f"Response: {response}")
    
    # Try to get the user ID from different possible response structures
    user_id = None
    if hasattr(response, 'user'):
        user_id = response.user.id
        print(f"✅ User created with ID: {user_id}")
    elif isinstance(response, dict) and 'user' in response:
        user_id = response['user']['id']
        print(f"✅ User created with ID: {user_id}")
    elif hasattr(response, 'id'):
        user_id = response.id
        print(f"✅ User created with ID: {user_id}")
    else:
        print("⚠️ Could not extract user ID from response")
        print(f"Response: {response}")
        
except Exception as e:
    print(f"❌ Error: {e}")
    print("\nThis could mean:")
    print("1. The service key doesn't have admin permissions")
    print("2. The user already exists")
    print("3. The email confirmation is causing issues")