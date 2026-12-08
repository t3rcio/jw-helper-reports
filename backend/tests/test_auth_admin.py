def test_backoffice_requires_authentication(client):
    res = client.get("/api/admin/relatorios")
    assert res.status_code == 401


def test_paginated_grid_and_filters(client, admin_headers):
    entries = [
        {"nome": "Ana Clara", "mes": "Março", "ano": "2026", "saiu_no_campo": True, "estudos": 1, "modalidade": "Publicador"},
        {"nome": "Bruno Costa", "mes": "Março", "ano": "2026", "saiu_no_campo": True, "estudos": 3, "modalidade": "Pioneiro Auxiliar", "horas": "30:00"},
        {"nome": "Carlos Dias", "mes": "Fevereiro", "ano": "2026", "saiu_no_campo": False, "estudos": 0, "modalidade": "Publicador"},
    ]
    for item in entries:
        assert client.post("/api/relatorios", json=item).status_code == 201

    # Filtro por mês + paginação
    res = client.get("/api/admin/relatorios?mes=Março&ano=2026&page=1&page_size=1", headers=admin_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 2
    assert body["total_pages"] == 2
    assert len(body["items"]) == 1

    # Busca por nome
    res_search = client.get("/api/admin/relatorios?nome=bruno", headers=admin_headers)
    assert res_search.status_code == 200
    assert res_search.json()["total"] == 1
    assert res_search.json()["items"][0]["nome"] == "Bruno Costa"


def test_create_and_manage_admin(client, admin_headers):
    res = client.post(
        "/api/admin/admins",
        headers=admin_headers,
        json={
            "nome": "Secretário Teste",
            "username": "secretario",
            "email": "secretario@example.com",
            "password": "password123",
            "receive_reports": True,
        },
    )
    assert res.status_code == 201
    new_id = res.json()["id"]

    # Novo admin consegue fazer login
    login_res = client.post(
        "/api/auth/login",
        json={"username": "secretario", "password": "password123"},
    )
    assert login_res.status_code == 200

    # Atualizar preferência de e-mail
    patch_res = client.patch(
        f"/api/admin/admins/{new_id}",
        headers=admin_headers,
        json={"receive_reports": False},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["receive_reports"] is False
