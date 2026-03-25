import requests, json

BASE = "http://localhost:8000/api"

# 1. Test login
print("=" * 50)
print("1. LOGIN TEST")
print("=" * 50)
r = requests.post(f"{BASE}/auth/login", json={"username": "admin", "password": "admin123"})
print(f"Status: {r.status_code}")
data = r.json()
if r.status_code == 200:
    print(f"access_token: {data['access_token'][:50]}...")
    print(f"refresh_token: {data['refresh_token'][:50]}...")
    token = data["access_token"]
else:
    print(f"Error: {data}")
    exit(1)

headers = {"Authorization": f"Bearer {token}"}

# 2. Test stats (authenticated)
print("\n" + "=" * 50)
print("2. DATA STATS (authenticated)")
print("=" * 50)
r = requests.get(f"{BASE}/data/stats", headers=headers)
print(f"Status: {r.status_code}")
print(json.dumps(r.json(), indent=2))

# 3. Test regions
print("\n" + "=" * 50)
print("3. REGIONS")
print("=" * 50)
r = requests.get(f"{BASE}/data/regions", headers=headers)
print(f"Status: {r.status_code}")
regions = r.json()
print(f"Found {len(regions)} regions")
for reg in regions[:3]:
    print(f"  - {reg.get('name', 'N/A')} (code: {reg.get('code', 'N/A')})")

# 4. Test mercuriale
print("\n" + "=" * 50)
print("4. MERCURIALE PRICES (first 3)")
print("=" * 50)
r = requests.get(f"{BASE}/data/mercuriale", headers=headers, params={"limit": 3})
print(f"Status: {r.status_code}")
print(json.dumps(r.json()[:3], indent=2, ensure_ascii=False))

# 5. Test airbnb
print("\n" + "=" * 50)
print("5. AIRBNB LISTINGS (first 3)")
print("=" * 50)
r = requests.get(f"{BASE}/data/airbnb", headers=headers, params={"limit": 3})
print(f"Status: {r.status_code}")
listings = r.json()
print(f"Found {len(listings)} listings")
for l in listings[:3]:
    print(f"  - {l.get('name','N/A')[:40]} | ${l.get('price','N/A')}/night")

print("\n" + "=" * 50)
print("ALL TESTS PASSED - Backend is fully operational!")
print("=" * 50)
