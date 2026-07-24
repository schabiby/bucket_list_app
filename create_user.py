# create_user.py
from dotenv import load_dotenv
import os
from supabase import create_client
from datetime import datetime

load_dotenv()

SUPABASE_URL = os.environ.get('SUPABASE_URL')
SUPABASE_KEY = os.environ.get('SUPABASE_KEY')
SUPABASE_SERVICE_KEY = os.environ.get('SUPABASE_SERVICE_KEY')

if not SUPABASE_URL or not SUPABASE_KEY:
    print("❌ Missing SUPABASE_URL or SUPABASE_KEY in .env")
    exit(1)

print("=" * 60)
print("👤 CREATING SHARED USER")
print("=" * 60)

# First, try to see if we already have users
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("\n📊 Checking existing users in public.users...")
try:
    response = supabase.table('users').select('*').execute()
    
    if response.data and len(response.data) > 0:
        print(f"\n✅ Found {len(response.data)} existing user(s):")
        for user in response.data:
            print(f"  - Username: {user['username']}")
            print(f"    Email: {user.get('email', 'N/A')}")
            print(f"    User ID: {user['id']}")
            print()
        
        # Use the first user
        first_user = response.data[0]
        print(f"💡 Add this to your .env file:")
        print(f"SHARED_USER_ID={first_user['id']}")
        exit(0)
except Exception as e:
    print(f"⚠️ Could not check users: {e}")

# If no users found, try to create one
print("\n📝 No users found. Creating a shared user...")

if not SUPABASE_SERVICE_KEY:
    print("\n❌ No SUPABASE_SERVICE_KEY found in .env")
    print("\nPlease create a user manually via the Supabase Dashboard:")
    print("1. Go to Authentication → Users")
    print("2. Click 'Add User'")
    print("3. Email: shared@bucketlist.com")
    print("4. Password: Shared123!")
    print("5. Click 'Create User'")
    print("6. Copy the User ID from the list")
    print("7. Add to .env: SHARED_USER_ID=your-copied-id")
    exit(1)

# Use admin client to create user
try:
    supabase_admin = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
    
    # Create user in auth
    auth_response = supabase_admin.auth.admin.create_user({
        'email': 'shared@bucketlist.com',
        'password': 'Shared123!',
        'email_confirm': True,
        'user_metadata': {
            'username': 'shared',
            'full_name': 'Shared Account'
        }
    })
    
    if auth_response and hasattr(auth_response, 'user'):
        user_id = auth_response.user.id
        print(f"✅ User created in auth.users")
        print(f"   User ID: {user_id}")
        
        # Now add to public.users table
        try:
            supabase_admin.table('users').insert({
                'id': user_id,
                'username': 'shared',
                'email': 'shared@bucketlist.com',
                'created_at': datetime.utcnow().isoformat()
            }).execute()
            print("✅ User added to public.users")
        except Exception as e:
            print(f"⚠️ Could not add to public.users: {e}")
            print("   You may need to add manually:")
            print(f"   INSERT INTO public.users (id, username, email)")
            print(f"   VALUES ('{user_id}', 'shared', 'shared@bucketlist.com');")
        
        print(f"\n💡 Add this to your .env file:")
        print(f"SHARED_USER_ID={user_id}")
        print(f"\n📝 Shared User Credentials:")
        print(f"   Email: shared@bucketlist.com")
        print(f"   Password: Shared123!")
        
    else:
        print("❌ Failed to create user in auth")
        
except Exception as e:
    print(f"❌ Error: {e}")
    print("\nPlease create the user manually:")
    print("1. Go to Supabase Dashboard → Authentication → Users")
    print("2. Click 'Add User'")
    print("3. Create user with email: shared@bucketlist.com")
    print("4. Copy the User ID")
    print("5. Add to public.users:")
    print("   INSERT INTO public.users (id, username, email)")
    print("   VALUES ('your-user-id', 'shared', 'shared@bucketlist.com');")
    print("6. Add to .env: SHARED_USER_ID=your-user-id")