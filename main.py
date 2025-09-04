from typing import Dict, Iterable
import pytest
from typing import Generator
import requests


TIMEOUT = 10


def _assert_post_schema(post: Dict) -> None:
    expected_keys = {"userId", "id", "title", "body"}
    assert isinstance(post, dict), "Ответ должен быть объектом (dict)"
    missing = expected_keys - set(post.keys())
    assert not missing, f"В ответе отсутствуют ключи: {missing}"
    assert isinstance(post["userId"], int), "userId должен быть int"
    assert isinstance(post["id"], int), "id должен быть int"
    assert isinstance(post["title"], str) and post["title"], "title должен быть непустой строкой"
    assert isinstance(post["body"], str) and post["body"], "body должен быть непустой строкой"


class TestPosts:
    def test_get_posts_list(self, http, posts_url):
        resp = http.get(posts_url, timeout=TIMEOUT)
        assert resp.status_code == 200, "Ожидался статус-код 200"
        data = resp.json()

        assert isinstance(data, list), "Ответ должен быть списком"
        assert len(data) == 100, "Ожидалось 100 элементов в списке"
        for item in data[:5]:
            _assert_post_schema(item)

    @pytest.mark.parametrize("post_id", [1, 50, 100])
    def test_get_post_by_id(self, http, posts_url, post_id):
        resp = http.get(f"{posts_url}/{post_id}", timeout=TIMEOUT)
        assert resp.status_code == 200, f"Ожидался статус-код 200 для id={post_id}"
        data = resp.json()
        _assert_post_schema(data)
        assert data["id"] == post_id, "В поле id должен вернуться запрошенный идентификатор"

    @pytest.mark.parametrize(
        "payload",
        [
            {"userId": 1, "title": "foo", "body": "bar"},
            {"userId": 123, "title": "Мой заголовок", "body": "Текст поста"},
            {"userId": 7, "title": "t" * 50, "body": "a" * 200},
        ],
        ids=["latin-simple", "cyrillic", "long-texts"],
    )
    def test_create_post(self, http, posts_url, payload):
        resp = http.post(posts_url, json=payload, timeout=TIMEOUT)
        assert resp.status_code in (200, 201), "Ожидался статус-код 200 или 201"
        data = resp.json()

        for k in ("userId", "title", "body"):
            assert data.get(k) == payload[k], f"Поле {k} должно совпадать с переданным"
        assert "id" in data and isinstance(data["id"], int), "Ожидается числовое поле id в ответе"

    @pytest.mark.parametrize(
        "post_id, update",
        [
            (1, {"userId": 1, "title": "апдейт", "body": "новый текст"}),
            (42, {"userId": 10, "title": "ещё апдейт", "body": "новый текст2"}),
        ],
        ids=["update-1", "update-42"],
    )
    def test_update_post_put(self, http, posts_url, post_id, update):
        body = {"id": post_id, **update}
        resp = http.put(f"{posts_url}/{post_id}", json=body, timeout=TIMEOUT)
        assert resp.status_code == 200, "Ожидался статус-код 200"
        data = resp.json()

        _assert_post_schema(data)
        assert data["id"] == post_id, "В ответе должен сохраниться тот же id"
        for k, v in update.items():
            assert data.get(k) == v, f"Поле {k} должно быть обновлено"

    def test_delete_post(self, http, posts_url):
        resp = http.delete(f"{posts_url}/1", timeout=TIMEOUT)
        assert resp.status_code in (200, 204), "Ожидался статус-код 200 или 204"
        text = (resp.text or "").strip()
        assert text in ("", "{}", "null"), "Ожидалось пустое тело или пустой объект"


    def test_404_for_nonexistent_resource(self, http, base_url):
        resp = http.get(f"{base_url}/postz", timeout=TIMEOUT)
        assert resp.status_code == 404, "Ожидался статус-код 404 для несуществующего эндпоинта"



# ----------------------------------------------------------------------------------------



BASE_URL = "https://jsonplaceholder.typicode.com"
POSTS_ENDPOINT = "/posts"


@pytest.fixture(scope="session")
def base_url() -> str:
    return BASE_URL


@pytest.fixture(scope="session")
def posts_url(base_url: str) -> str:
    return f"{base_url}{POSTS_ENDPOINT}"


@pytest.fixture(scope="class")
def http() -> Generator[requests.Session, None, None]:
    session = requests.Session()
    session.headers.update(
        {
            "Accept": "application/json; charset=UTF-8",
            "Content-Type": "application/json; charset=UTF-8",
        }
    )
    try:
        yield session
    finally:
        session.close()