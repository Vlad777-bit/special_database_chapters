# repo.py
from __future__ import annotations
from datetime import datetime, timedelta
import random, string
from typing import Iterable, Optional, List, Dict, Any
from pymongo import MongoClient, ASCENDING, DESCENDING

class UsersRepo:
    def __init__(self, uri="mongodb://localhost:27017", db="shopdb", coll="users"):
        self.client = MongoClient(uri)
        self.db = self.client[db]
        self.coll = self.db[coll]

    # --- инфраструктура ---
    def create_indexes(self) -> None:
        self.coll.create_index([("profile.email", ASCENDING)], name="email_uq", unique=True)
        self.coll.create_index([("profile.address.city", ASCENDING)], name="city_idx")
        self.coll.create_index([("orders.order_date", DESCENDING)], name="order_date_desc")
        self.coll.create_index([("orders.items.sku", ASCENDING)], name="sku_idx")
        self.coll.create_index([("profile.address.city", ASCENDING), ("orders.order_date", DESCENDING)],
                               name="city_date_idx")

    # --- наполнение (демо) ---
    def seed(self, n=100) -> None:
        self.coll.delete_many({})
        cities = ["Zurich", "Geneva", "Basel", "Bern", "Lausanne"]
        skus = ["SKU-AAA", "SKU-BBB", "SKU-CCC", "SKU-DDD", "SKU-EEE"]

        def rnd_name():
            a = "".join(random.choices(string.ascii_letters, k=6))
            b = "".join(random.choices(string.ascii_letters, k=7))
            return f"{a.title()} {b.title()}"

        docs = []
        now = datetime.utcnow()
        for i in range(n):
            orders = []
            for _ in range(random.randint(1, 5)):
                items = []
                for _ in range(random.randint(1, 4)):
                    items.append({
                        "sku": random.choice(skus),
                        "qty": random.randint(1, 5),
                        "price": round(random.uniform(5, 150), 2)
                    })
                orders.append({
                    "order_id": f"ORD-{i}-{random.randint(1000,9999)}",
                    "order_date": now - timedelta(days=random.randint(0, 180)),
                    "status": random.choice(["paid", "shipped", "cancelled"]),
                    "items": items
                })
            docs.append({
                "profile": {
                    "name": rnd_name(),
                    "email": f"user{i}@example.com",
                    "age": random.randint(18, 70),
                    "address": {"city": random.choice(cities), "zip": f"{random.randint(1000,9999)}", "street": "Main 1"},
                    "last_login": now - timedelta(days=random.randint(0, 90))
                },
                "orders": orders
            })
        self.coll.insert_many(docs)

    # --- методы, специфичные для коллекции ---
    def get_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        return self.coll.find_one({"profile.email": email}, {"_id": 0})

    def users_in_city(self, city: str, limit=20) -> List[Dict[str, Any]]:
        # covered-like: проецируем только индексируемые поля (если нужно — больше)
        cursor = self.coll.find({"profile.address.city": city},
                                {"_id": 0, "profile.name": 1, "profile.email": 1}) \
                          .sort([("profile.address.city", ASCENDING)]) \
                          .limit(limit) \
                          .hint("city_idx")  # при спорных планах можно подсказать индекс
        return list(cursor)

    def add_order(self, email: str, order_doc: Dict[str, Any]) -> int:
        res = self.coll.update_one({"profile.email": email}, {"$push": {"orders": order_doc}})
        return res.modified_count

    def update_email(self, old_email: str, new_email: str) -> int:
        res = self.coll.update_one({"profile.email": old_email}, {"$set": {"profile.email": new_email}})
        return res.modified_count

    def delete_user(self, email: str) -> int:
        return self.coll.delete_one({"profile.email": email}).deleted_count

    # --- аналитика (агрегации, использующие индексы на ранних стадиях) ---

    def top_skus_in_city(self, city: str, date_from: datetime, date_to: datetime, k=5):
        """
        Топ-SKU по выручке в городе за период.
        Индексы, помогающие раннему $match/$sort: city_date_idx, sku_idx.
        """
        pipeline = [
            {"$match": {
                "profile.address.city": city,
                "orders.order_date": {"$gte": date_from, "$lte": date_to}
            }},
            {"$unwind": "$orders"},
            {"$match": {"orders.order_date": {"$gte": date_from, "$lte": date_to}}},
            {"$unwind": "$orders.items"},
            {"$group": {
                "_id": "$orders.items.sku",
                "revenue": {"$sum": {"$multiply": ["$orders.items.qty", "$orders.items.price"]}},
                "qty": {"$sum": "$orders.items.qty"}
            }},
            {"$sort": {"revenue": -1}},
            {"$limit": k}
        ]
        # Важно: индекс реально задействуется на первом $match (и может поддержать $sort,
        # если оно перед $unwind/$group и согласовано с индексовым порядком). :contentReference[oaicite:6]{index=6}
        return list(self.coll.aggregate(pipeline, hint="city_date_idx"))

    def monthly_revenue_by_city(self, city: str, months=6):
        """
        Помесячная выручка по городу за последние N месяцев.
        """
        since = datetime.utcnow() - timedelta(days=30*months)
        pipeline = [
            {"$match": {
                "profile.address.city": city,
                "orders.order_date": {"$gte": since}
            }},
            {"$unwind": "$orders"},
            {"$match": {"orders.order_date": {"$gte": since}}},
            {"$unwind": "$orders.items"},
            {"$group": {
                "_id": {
                    "y": {"$year": "$orders.order_date"},
                    "m": {"$month": "$orders.order_date"}
                },
                "revenue": {"$sum": {"$multiply": ["$orders.items.qty", "$orders.items.price"]}}
            }},
            {"$sort": {"_id.y": 1, "_id.m": 1}}
        ]
        return list(self.coll.aggregate(pipeline, hint="city_date_idx"))

    def active_users_since(self, dt: datetime, limit=50):
        """
        Активные пользователи с последним логином после dt.
        Индекс можно добавить на profile.last_login при необходимости отчётов.
        """
        self.coll.create_index([("profile.last_login", DESCENDING)], name="last_login_idx")
        cursor = (self.coll.find({"profile.last_login": {"$gte": dt}},
                                 {"_id": 0, "profile.name": 1, "profile.email": 1, "profile.last_login": 1})
                           .sort([("profile.last_login", DESCENDING)])
                           .limit(limit)
                           .hint("last_login_idx"))
        return list(cursor)

    # диагностика плана
    def explain_top_skus(self, city: str, date_from: datetime, date_to: datetime):
        pipeline = [
            {"$match": {
                "profile.address.city": city,
                "orders.order_date": {"$gte": date_from, "$lte": date_to}
            }},
            {"$sort": {"profile.address.city": 1, "orders.order_date": -1}},
            {"$limit": 1}
        ]
        # explain для агрегации: смотрим, что действительно используется (SBE/Classic)
        return self.coll.aggregate(pipeline, hint="city_date_idx").explain()
