import app as app_module


def test_admin_route_requires_admin_role():
    client = app_module.app.test_client()

    with app_module.app.app_context():
        app_module.db.drop_all()
        app_module.db.create_all()
        app_module.db.session.add(
            app_module.User(
                fullname="Normal User",
                email="user@example.com",
                password="secret",
                role="user",
            )
        )
        app_module.db.session.add(
            app_module.User(
                fullname="Admin User",
                email="admin@example.com",
                password="secret",
                role="admin",
            )
        )
        app_module.db.session.commit()

    response = client.get('/admin')
    assert response.status_code in (302, 403)

    login_response = client.post(
        '/login',
        data={'email': 'admin@example.com', 'password': 'secret'},
        follow_redirects=False,
    )
    assert login_response.status_code in (302, 200)

    admin_response = client.get('/admin', follow_redirects=False)
    assert admin_response.status_code == 200
