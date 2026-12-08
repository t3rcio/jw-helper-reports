def test_health_check(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_submit_publicador_defaults_hours_to_zero(client):
    res = client.post(
        "/api/relatorios",
        json={
            "nome": "Maria da Silva",
            "mes": "Março",
            "ano": "2026",
            "saiu_no_campo": True,
            "estudos": 2,
            "modalidade": "Publicador",
            "horas": "15:30",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["nome"] == "Maria da Silva"
    assert data["mes"] == "Março"
    assert data["ano"] == "2026"
    assert data["saiu_no_campo"] is True
    assert data["estudos"] == 2
    assert data["modalidade"] == "Publicador"
    assert data["horas"] == "00:00"


def test_submit_pioneiro_keeps_hours(client):
    res = client.post(
        "/api/relatorios",
        json={
            "nome": "João Pedro Souza",
            "mes": "janeiro",
            "ano": "2026",
            "saiu_no_campo": True,
            "modalidade": "Pioneiro Regular",
            "horas": "52:30",
            "estudos": 4,
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["mes"] == "Janeiro"
    assert data["horas"] == "52:30"
    assert data["modalidade"] == "Pioneiro Regular"


def test_submit_optional_fields_default_cleanly(client):
    res = client.post(
        "/api/relatorios",
        json={
            "nome": "Ana Oliveira",
            "mes": "Abril",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["saiu_no_campo"] is False
    assert data["estudos"] == 0
    assert data["horas"] == "00:00"
    assert data["modalidade"] == "Publicador"


def test_submit_requires_surname(client):
    res = client.post(
        "/api/relatorios",
        json={
            "nome": "Maria",
            "mes": "Maio",
        },
    )
    assert res.status_code == 422


def test_submit_rejects_invalid_month(client):
    res = client.post(
        "/api/relatorios",
        json={
            "nome": "Carlos Alberto",
            "mes": "MesInvalido",
        },
    )
    assert res.status_code == 422


def test_submit_rejects_removed_profiles(client):
    for mod in ("Pioneiro Especial", "Missionário em Campo"):
        res = client.post(
            "/api/relatorios",
            json={
                "nome": "Carlos Alberto",
                "mes": "Maio",
                "modalidade": mod,
            },
        )
        assert res.status_code == 422
