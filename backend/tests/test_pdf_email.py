from unittest.mock import patch


def test_consolidated_summary_and_pdf_generation(client, admin_headers):
    samples = [
        {"nome": "Maria Silva", "mes": "Março", "ano": "2026", "saiu_no_campo": True, "estudos": 2, "modalidade": "Publicador"},
        {"nome": "Pedro Lima", "mes": "Março", "ano": "2026", "saiu_no_campo": False, "estudos": 0, "modalidade": "Publicador"},
        {"nome": "Lúcia Santos", "mes": "Março", "ano": "2026", "saiu_no_campo": True, "estudos": 3, "modalidade": "Pioneiro Auxiliar", "horas": "15:45"},
        {"nome": "Marcos Alves", "mes": "Março", "ano": "2026", "saiu_no_campo": True, "estudos": 5, "modalidade": "Pioneiro Regular", "horas": "50:30"},
        {"nome": "Raquel Nunes", "mes": "Março", "ano": "2026", "saiu_no_campo": True, "estudos": 6, "modalidade": "Missionário em Campo", "horas": "100:00"},
    ]
    for s in samples:
        assert client.post("/api/relatorios", json=s).status_code == 201

    summary_res = client.get("/api/admin/reports/summary?mes=Março&ano=2026", headers=admin_headers)
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert summary["total_geral_usuarios"] == 5
    assert summary["total_geral_saiu_no_campo"] == 4
    assert summary["total_geral_estudos"] == 16
    assert summary["total_geral_horas"] == "166:15"

    pdf_res = client.get("/api/admin/reports/pdf?mes=Março&ano=2026", headers=admin_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")


def test_send_consolidated_email_attaches_pdf(client, admin_headers):
    client.post(
        "/api/relatorios",
        json={
            "nome": "Paulo Mendes",
            "mes": "Março",
            "ano": "2026",
            "saiu_no_campo": True,
            "estudos": 1,
            "modalidade": "Pioneiro Regular",
            "horas": "51:00",
        },
    )

    sent_messages = []

    def fake_smtp(msg):
        sent_messages.append(msg)

    with patch("app.services.email_service._send_smtp_message", side_effect=fake_smtp):
        res = client.post(
            "/api/admin/reports/send-email",
            headers=admin_headers,
            json={"mes": "Março", "ano": "2026"},
        )

    assert res.status_code == 200
    log = res.json()
    assert log["status"] == "sent"
    assert "admin@example.com" in log["recipients"]
    assert len(sent_messages) == 1

    attachments = list(sent_messages[0].iter_attachments())
    assert len(attachments) == 1
    assert attachments[0].get_content_type() == "application/pdf"
    assert attachments[0].get_payload(decode=True).startswith(b"%PDF")


def test_pdf_sections_have_distinct_sober_colors():
    from app.constants import MODALIDADES
    from app.services.pdf_service import SECTION_THEMES

    headers = [SECTION_THEMES[m].header_bg for m in MODALIDADES]
    assert len(headers) == len(set(headers))
