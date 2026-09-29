import json

import app as app_module


def test_digitally_signed_hash_verifies():
    from digital_signature import generate_key_pair, sign_document_hash, verify_document_signature

    private_key, public_key = generate_key_pair()
    signature = sign_document_hash("hash-123", private_key)

    assert verify_document_signature("hash-123", signature, public_key) is True
    assert verify_document_signature("hash-456", signature, public_key) is False


def test_api_register_and_login():
    client = app_module.app.test_client()

    with app_module.app.app_context():
        app_module.db.drop_all()
        app_module.db.create_all()

    register_response = client.post(
        "/api/register",
        json={
            "fullname": "Test User",
            "email": "api@example.com",
            "password": "secret",
            "role": "user",
        },
    )

    assert register_response.status_code == 201
    payload = json.loads(register_response.data)
    assert payload["email"] == "api@example.com"

    login_response = client.post(
        "/api/login",
        json={"email": "api@example.com", "password": "secret"},
    )

    assert login_response.status_code == 200
    login_payload = json.loads(login_response.data)
    assert "token" in login_payload
