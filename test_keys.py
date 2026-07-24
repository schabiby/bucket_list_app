from dotenv import load_dotenv
import os
from supabase import create_client

load_dotenv()

print("=" * 50)
print("🔑 TESTING SUPABASE KEYS")
print("=" * 50)

SUPABASE_URL = os.environ.get('SUPABASE_URL')
SUPABASE_KEY = os.environ.get('SUPABASE_KEY')
SUPABASE_SERVICE_KEY = os.environ.get('SUPABASE_SERVICE_KEY')

print(f"\nSUPABASE_URL: {SUPABASE_URL}")
print(f"SUPABASE_KEY (anon): {SUPABASE_KEY[:20]}... (length: {len(SUPABASE_KEY) if SUPABASE_KEY else 0})")
print(f"SUPABASE_SERVICE_KEY: {SUPABASE_SERVICE_KEY[:20]}... (length: {len(SUPABASE_SERVICE_KEY) if SUPABASE_SERVICE_KEY else 0})")

if not SUPABASE_SERVICE_KEY:
    print("\n❌ ERROR: SUPABASE_SERVICE_KEY is not set in .env file!")
    exit(1)

# Try to create admin client
try:
    supabase_admin = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
    print("\n✅ Admin client created successfully")
    
    # Try to list users (test admin permissions)
    response = supabase_admin.auth.admin.list_users()
    print(f"✅ Successfully connected to Supabase Admin API")
    
    # Check the response structure
    if hasattr(response, 'users'):
        print(f"Total users in auth: {len(response.users)}")
    elif isinstance(response, dict) and 'users' in response:
        print(f"Total users in auth: {len(response['users'])}")
    elif isinstance(response, list):
        print(f"Total users in auth: {len(response)}")
    else:
        print(f"Response type: {type(response)}")
        print(f"Response: {response}")
    
except Exception as e:
    print(f"\n❌ Error with admin client: {e}")
    print("\nBut this doesn't mean the key is invalid - the API might have changed.")