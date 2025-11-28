from app.crud import create_user, get_user, delete_user, create_post, list_posts_by_user, update_user

if __name__ == "__main__":
    uid = create_user("Alice", "alice@example.com", 30)
    pid = create_post(uid, "Hello!", title="First")
    print(get_user(uid))
    print([p.id for p in list_posts_by_user(uid)])
    print(update_user(uid, email="new@mail.com"))
    print(delete_user(uid))  # удалит и связанные Post