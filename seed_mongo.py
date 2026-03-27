from datetime import datetime, timedelta
import random
import string
from pymongo import MongoClient

def random_string(n=8):
    return ''.join(random.choices(string.ascii_letters, k=n))

def generate_doc(i: int):
    # Пример набора «значимых» полей разных типов:
    # строки, числа, даты/время, булевы, вложенные объекты и массивы
    created_at = datetime.utcnow() - timedelta(days=random.randint(0, 365))
    score = round(random.uniform(0, 100), 2)
    return {
        "index": i,                                   # число (int)
        "name": f"{random_string()} {random_string()}",# строка
        "age": random.randint(18, 70),                 # число (int)
        "score": score,                                # число (float)
        "is_active": random.choice([True, False]),     # bool
        "created_at": created_at,                      # дата/время
        "tags": random.sample(["alpha", "beta", "gamma", "delta", "omega"], k=random.randint(1,3)),  # массив строк
        "address": {                                   # вложенный документ
            "city": random.choice(["Berlin", "Paris", "Zurich", "Madrid", "Warsaw"]),
            "zip": f"{random.randint(10000, 99999)}"
        }
    }

def main():
    # Подключение к локальной MongoDB (Docker-compose публикует порт 27017)
    client = MongoClient("mongodb://localhost:27017")
    db = client["testdb"]
    coll = db["people"]

    # Очистим коллекцию для воспроизводимости
    coll.delete_many({})

    # Генерируем и вставляем ~100 документов
    docs = [generate_doc(i) for i in range(1, 101)]
    result = coll.insert_many(docs)

    # Метаданные коллекции + пример документа
    count = coll.count_documents({})
    sample = coll.find_one({}, {"_id": 0})  # без _id для компактности
    print(f"Total docs: {count}")
    print("Sample doc:", sample)

if __name__ == "__main__":
    main()

