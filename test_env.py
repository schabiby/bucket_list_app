# test_env.py
from dotenv import load_dotenv
import os

load_dotenv()

print("🔍 Checking environment variables...")
print("=" * 50)

required_vars = [
    'SUPABASE_URL',
    'SUPABASE_KEY', 
    'SUPABASE_SERVICE_KEY',
    'DATABASE_URL',
    'SECRET_KEY'
]

all_ok = True
for var in required_vars:
    value = os.environ.get(var)
    if value:
        # Hide sensitive parts for security
        if var in ['SUPABASE_KEY', 'SUPABASE_SERVICE_KEY', 'SECRET_KEY']:
            display = f"{value[:10]}...{value[-5:]}"
        else:
            display = value[:30] + "..." if len(value) > 30 else value
        print(f"✅ {var}: {display}")
    else:
        print(f"❌ {var}: NOT SET")
        all_ok = False

print("=" * 50)
if all_ok:
    print("🎉 All environment variables are set correctly!")
else:
    print("⚠️ Some variables are missing. Please add them to .env")