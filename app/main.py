# main.py
from datetime import datetime, timedelta
from app.repo import UsersRepo

r = UsersRepo()
r.create_indexes()
r.seed(100)

print("One by email:", r.get_by_email("user0@example.com"))
print("Users in Zurich:", r.users_in_city("Zurich", limit=3))

now = datetime.utcnow()
print("Top SKUs:", r.top_skus_in_city("Zurich", now - timedelta(days=90), now))
print("Monthly revenue:", r.monthly_revenue_by_city("Zurich", months=6))
print("Active users:", r.active_users_since(now - timedelta(days=14), limit=5))

