
from app import create_app


def test_strona_logowania():
    app = create_app()
    app.config["TESTING"] = True

    client = app.test_client()
    response = client.get("/login")

    assert response.status_code == 200
    assert "Logowanie do StoreFlow" in response.get_data(
        as_text=True
    )


def test_lista_produktow():
    app = create_app()
    app.config["TESTING"] = True

    client = app.test_client()
    response = client.get("/products-demo")

    assert response.status_code == 200
    assert "Lista produktów" in response.get_data(
        as_text=True
    )
    assert "3,99 zł" in response.get_data(
        as_text=True
    )
