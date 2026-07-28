from musicclean.services.protocol import decode_event, encode_event


def test_protocol_round_trip_with_chinese_text() -> None:
    encoded = encode_event("stage", message="正在分离人声", progress=35)
    assert decode_event(encoded) == {"kind": "stage", "message": "正在分离人声", "progress": 35}


def test_protocol_ignores_regular_log_lines() -> None:
    assert decode_event("INFO model loaded") is None
    assert decode_event("MUSICCLEAN_EVENT not-json") is None
