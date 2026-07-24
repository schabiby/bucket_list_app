# get_user_ids_debug.py
from dotenv import load_dotenv
import os
from supabase import create_client

load_dotenv()

SUPABASE_URL = os.environ.get('SUPABASE_URL')
SUPABASE_KEY = os.environ.get('SUPABASE_KEY')

print("=" * 60)
print("🔍 DEBUGGING USER FETCH")
print("=" * 60)

# Check if environment variables are loaded
print(f"\n📋 Environment Check:")
print(f"  SUPABASE_URL: {'✅ Found' if SUPABASE_URL else '❌ Not found'}")
print(f"  SUPABASE_KEY: {'✅ Found' if SUPABASE_KEY else '❌ Not found'}")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("\n❌ Missing environment variables! Check your .env file.")
    exit(1)

try:
    print("\n🔄 Connecting to Supabase...")
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    print("✅ Connected to Supabase")
    
    # Try to get users from public.users table
    print("\n📊 Fetching users from public.users table...")
    response = supabase.table('users').select('*').execute()
    
    print(f"\n📊 Response received:")
    print(f"  Type: {type(response)}")
    print(f"  Has data: {hasattr(response, 'data')}")
    
    if hasattr(response, 'data'):
        print(f"  Data length: {len(response.data) if response.data else 0}")
        print(f"  Data: {response.data}")
    
    if response.data and len(response.data) > 0:
        print(f"\n✅ Found {len(response.data)} user(s):\n")
        for user in response.data:
            print(f"  👤 Username: {user['username']}")
            print(f"  📧 Email: {user.get('email', 'N/A')}")
            print(f"  🆔 User ID: {user['id']}")
            print("-" * 40)
        
        # Suggest using the first user
        first_user = response.data[0]
        print(f"\n💡 To use the first user as shared user, add this to your .env:")
        print(f"SHARED_USER_ID={first_user['id']}")
    else:
        print("\n⚠️ No users found in public.users table")
        print("\nThis could mean:")
        print("  1. No users have been created yet")
        print("  2. Users exist in auth.users but not in public.users")
        print("\n📝 Solutions:")
        print("  1. Check if users exist in Supabase Dashboard → Authentication → Users")
        print("  2. If users exist in auth but not in public.users, run this SQL:")
        print("")
        print("  -- Copy users from auth to public.users")
        print("  INSERT INTO public.users (id, username, email)")
        print("  SELECT ")
        print("    au.id,")
        print("    COALESCE(au.raw_user_meta_data->>'username', au.email),")
        print("    au.email")
        print("  FROM auth.users au")
        print("  LEFT JOIN public.users pu ON au.id = pu.id")
        print("  WHERE pu.id IS NULL;")
        print("")
        print("  3. Or create a user manually in the dashboard:")
        print("     Authentication → Users → Add User")
        
except Exception as e:
    print(f"\n❌ Error: {e}")
    print(f"Error type: {type(e)}")
    
    # Try to get more details about the error
    if hasattr(e, 'message'):
        print(f"Error message: {e.message}")
    if hasattr(e, 'code'):
        print(f"Error code: {e.code}")