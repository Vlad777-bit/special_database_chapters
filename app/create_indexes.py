# create_indexes.py
from pymongo import MongoClient, ASCENDING, DESCENDING
client = MongoClient("mongodb://localhost:27017")
db = client["shopdb"]
coll = db["users"]

# --- основные индексы ---c
# 1) По почте для быстрых точечных запросов + уникальность логически корректна
coll.create_index([("profile.email", ASCENDING)], name="email_uq", unique=True)

# 2) Частая фильтрация/аналитика по городу
coll.create_index([("profile.address.city", ASCENDING)], name="city_idx")

# 3) По дате заказа (вложенное поле в массиве orders) — это multikey индекс
coll.create_index([("orders.order_date", DESCENDING)], name="order_date_desc")

# 4) По SKU в позициях (массив в массиве) — тоже multikey
coll.create_index([("orders.items.sku", ASCENDING)], name="sku_idx")

# 5) Составной индекс для типичного отчёта: город + дата заказа → матч + сорт
coll.create_index(
    [("profile.address.city", ASCENDING), ("orders.order_date", DESCENDING)],
    name="city_date_idx"
)

print(list(coll.list_indexes()))
