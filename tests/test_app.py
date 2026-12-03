from app import create_app

def test_home_page_status_code():
    app = create_app()
    client = app.test_client()
    response = client.get("/api/health")
    assert response.status_code == 200