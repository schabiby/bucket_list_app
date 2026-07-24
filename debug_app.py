# debug_app.py
from dotenv import load_dotenv
import os
from supabase import create_client

load_dotenv()

SUPABASE_URL = os.environ.get('SUPABASE_URL')
SUPABASE_KEY = os.environ.get('SUPABASE_KEY')
SHARED_USER_ID = os.environ.get('SHARED_USER_ID')

print("=" * 60)
print("🔍 DEBUGGING BUCKET LIST APP")
print("=" * 60)

print(f"\n📋 Configuration:")
print(f"  SHARED_USER_ID: {SHARED_USER_ID}")

if not SHARED_USER_ID:
    print("  ❌ SHARED_USER_ID is not set in .env!")
    exit(1)

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# 1. Check all items
print("\n📊 1. Checking ALL items in bucket_items:")
response = supabase.table('bucket_items').select('*').execute()
if response.data:
    print(f"   Found {len(response.data)} total items:")
    for item in response.data:
        print(f"   - {item['title']} | user_id: {item.get('user_id', 'None')[:8] if item.get('user_id') else 'None'} | completed: {item['completed']}")
else:
    print("   No items found in bucket_items")

# 2. Check items for shared user
print(f"\n📊 2. Checking items for shared user ({SHARED_USER_ID[:8]}...):")
response = supabase.table('bucket_items')\
    .select('*')\
    .eq('user_id', SHARED_USER_ID)\
    .execute()
if response.data:
    print(f"   Found {len(response.data)} items for shared user:")
    for item in response.data:
        print(f"   - {item['title']} | completed: {item['completed']}")
else:
    print("   ❌ No items found for shared user!")

# 3. Try to add a test item
print("\n📊 3. Testing insert permission:")
try:
    test_data = {
        'title': 'TEST ITEM - DELETE ME',
        'description': 'This is a test item',
        'user_id': SHARED_USER_ID,
        'created_by': 'debug_script',
        'completed': False,
        'created_at': '2024-01-01T00:00:00Z'
    }
    response = supabase.table('bucket_items').insert(test_data).execute()
    print("   ✅ Insert successful!")
    print(f"   New item ID: {response.data[0]['id'] if response.data else 'Unknown'}")
    
    # Delete the test item
    if response.data:
        supabase.table('bucket_items').delete().eq('id', response.data[0]['id']).execute()
        print("   ✅ Test item deleted")
except Exception as e:
    print(f"   ❌ Insert failed: {e}")

print("\n" + "=" * 60)