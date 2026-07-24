# check_database.py
from dotenv import load_dotenv
import os
from supabase import create_client

load_dotenv()

SUPABASE_URL = os.environ.get('SUPABASE_URL')
SUPABASE_KEY = os.environ.get('SUPABASE_KEY')
SHARED_USER_ID = os.environ.get('SHARED_USER_ID')

print("=" * 60)
print("🔍 CHECKING DATABASE STATE")
print("=" * 60)

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# 1. Check all items
print("\n📊 ALL ITEMS IN bucket_items:")
response = supabase.table('bucket_items').select('*').execute()
if response.data:
    print(f"   Found {len(response.data)} total items:")
    for item in response.data:
        print(f"   - ID: {item['id'][:8]}...")
        print(f"     Title: {item['title']}")
        print(f"     User ID: {item.get('user_id', 'None')}")
        print(f"     Completed: {item['completed']}")
        print(f"     Created by: {item.get('created_by', 'None')}")
        print("-" * 40)
else:
    print("   ❌ No items found in bucket_items")

# 2. Check items for shared user
print(f"\n📊 ITEMS FOR SHARED USER ({SHARED_USER_ID[:8] if SHARED_USER_ID else 'None'}...):")
if SHARED_USER_ID:
    response = supabase.table('bucket_items')\
        .select('*')\
        .eq('user_id', SHARED_USER_ID)\
        .execute()
    if response.data:
        print(f"   Found {len(response.data)} items:")
        for item in response.data:
            print(f"   - {item['title']} (Completed: {item['completed']})")
    else:
        print("   ❌ No items found for shared user")

# 3. Check RLS status
print("\n🔐 RLS STATUS:")
try:
    # Try to insert a test item
    test_data = {
        'title': 'TEST_ITEM_CHECK',
        'description': 'Testing insert',
        'user_id': SHARED_USER_ID if SHARED_USER_ID else '00000000-0000-0000-0000-000000000000',
        'created_by': 'test',
        'completed': False,
        'created_at': '2024-01-01T00:00:00Z'
    }
    response = supabase.table('bucket_items').insert(test_data).execute()
    if response.data:
        print("   ✅ Insert works!")
        # Clean up
        supabase.table('bucket_items').delete().eq('id', response.data[0]['id']).execute()
        print("   ✅ Delete works!")
    else:
        print("   ❌ Insert failed")
except Exception as e:
    print(f"   ❌ Error: {e}")