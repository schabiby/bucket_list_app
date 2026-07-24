# migrate_items.py
from dotenv import load_dotenv
import os
from supabase import create_client
from datetime import datetime

load_dotenv()

SUPABASE_URL = os.environ.get('SUPABASE_URL')
SUPABASE_KEY = os.environ.get('SUPABASE_KEY')
SUPABASE_SERVICE_KEY = os.environ.get('SUPABASE_SERVICE_KEY')
SHARED_USER_ID = os.environ.get('SHARED_USER_ID')

if not SHARED_USER_ID:
    print("❌ SHARED_USER_ID not set in .env")
    exit(1)

print("=" * 60)
print("🔄 MIGRATING ITEMS TO SHARED USER")
print("=" * 60)

# Use admin client if available (bypasses RLS)
supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
if SUPABASE_SERVICE_KEY:
    supabase_client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
    print("✅ Using admin client (bypasses RLS)")

# Get all items
print(f"\n📊 Fetching all items...")
response = supabase_client.table('bucket_items').select('*').execute()

if not response.data or len(response.data) == 0:
    print("⚠️ No items found to migrate")
    exit(0)

items = response.data
print(f"📝 Found {len(items)} items")

# Count how many need migration
items_to_migrate = [item for item in items if item.get('user_id') != SHARED_USER_ID]
print(f"🔄 {len(items_to_migrate)} items need to be migrated")

if len(items_to_migrate) == 0:
    print("✅ All items already belong to shared user!")
    print(f"   Shared User ID: {SHARED_USER_ID}")
    exit(0)

# Migrate items one by one
print("\n🔄 Migrating items...")
success_count = 0
error_count = 0

for item in items_to_migrate:
    try:
        # Update the item to use shared user ID
        update_data = {
            'user_id': SHARED_USER_ID
        }
        
        # If created_by is not set, try to get from username or email
        if not item.get('created_by'):
            # Try to get user info
            try:
                user_response = supabase_client.table('users')\
                    .select('username')\
                    .eq('id', item.get('user_id'))\
                    .execute()
                if user_response.data and len(user_response.data) > 0:
                    update_data['created_by'] = user_response.data[0]['username']
                else:
                    update_data['created_by'] = 'previous_user'
            except:
                update_data['created_by'] = 'previous_user'
        
        # Update the item
        result = supabase_client.table('bucket_items')\
            .update(update_data)\
            .eq('id', item['id'])\
            .execute()
        
        success_count += 1
        print(f"  ✅ Migrated: {item['title']}")
        
    except Exception as e:
        error_count += 1
        print(f"  ❌ Error migrating {item['title']}: {e}")

print(f"\n📊 Migration Complete!")
print(f"  ✅ Successfully migrated: {success_count} items")
if error_count > 0:
    print(f"  ❌ Failed: {error_count} items")

# Verify the migration
print(f"\n🔍 Verifying migration...")
verify_response = supabase_client.table('bucket_items')\
    .select('*')\
    .eq('user_id', SHARED_USER_ID)\
    .execute()

print(f"✅ Now {len(verify_response.data)} items belong to shared user")

# Show some migrated items
if verify_response.data:
    print(f"\n📋 Sample of migrated items:")
    for item in verify_response.data[:5]:
        print(f"  - {item['title']} (Created by: {item.get('created_by', 'N/A')})")