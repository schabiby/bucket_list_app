# check_items.py
from dotenv import load_dotenv
import os
from supabase import create_client

load_dotenv()

SUPABASE_URL = os.environ.get('SUPABASE_URL')
SUPABASE_KEY = os.environ.get('SUPABASE_KEY')
SHARED_USER_ID = os.environ.get('SHARED_USER_ID')

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("=" * 60)
print("📊 CHECKING ALL BUCKET ITEMS")
print("=" * 60)

# Get ALL items (no filter)
response = supabase.table('bucket_items').select('*').execute()

if response.data and len(response.data) > 0:
    print(f"\n📝 Found {len(response.data)} total items:\n")
    for item in response.data:
        print(f"  📌 {item['title']}")
        print(f"     ID: {item['id'][:8]}...")
        print(f"     User ID: {item['user_id'][:8] if item.get('user_id') else 'None'}")
        print(f"     Completed: {item['completed']}")
        print(f"     Created by: {item.get('created_by', 'N/A')}")
        print("-" * 40)
    
    # Count items by user_id
    user_counts = {}
    for item in response.data:
        user_id = item.get('user_id', 'None')
        user_counts[user_id] = user_counts.get(user_id, 0) + 1
    
    print(f"\n📊 Items by user_id:")
    for user_id, count in user_counts.items():
        if user_id == SHARED_USER_ID:
            print(f"  ✅ Shared user ({user_id[:8]}...): {count} items")
        else:
            print(f"  ⚠️ Other user ({user_id[:8] if user_id != 'None' else 'None'}...): {count} items")
else:
    print("\n⚠️ No items found in bucket_items table")