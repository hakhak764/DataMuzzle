"""The one-minute demo page: rules-only masking, nothing sent anywhere."""
from fastapi.testclient import TestClient

from demo.playground.app import EXAMPLES, MAX_CHARS, app

client = TestClient(app)


def test_page_loads_with_examples():
    r = client.get("/")
    assert r.status_code == 200 and "DataMuzzle playground" in r.text
    assert "Sarah Okonkwo" in r.text and "libya-file-ar" in r.text and "Left visible" in r.text


def test_every_example_is_masked():
    for text in EXAMPLES:
        j = client.post("/api/redact", json={"text": text}).json()
        assert j["found"], text
        for f in j["found"]:
            assert f["value"] not in j["masked"]


def test_english_example_output():
    j = client.post("/api/redact", json={"text": EXAMPLES[0]}).json()
    assert j["masked"] == ("Support ticket #8812: customer [PER_1] says her Visa card [CARD_1] was charged twice for $1,240. "
                           "Please refund to [IBAN_1] and reply to [EMAIL_1].")


def test_clean_text_and_limits():
    assert client.post("/api/redact", json={"text": "The meeting is at 10 tomorrow."}).json()["found"] == []
    assert client.post("/api/redact", json={"text": ""}).status_code == 422
    assert client.post("/api/redact", json={"text": "a" * (MAX_CHARS + 1)}).status_code == 422


def test_page_escapes_script_end_in_examples():
    assert "</script></body>" in client.get("/").text
    assert client.get("/").text.count("</script>") == 1


def test_favicon():
    r = client.get("/favicon.png")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png" and r.content[:4] == b"\x89PNG"
