import pkgutil

if not hasattr(pkgutil, "ImpImporter"):
    # blackboxprotobuf transitively imports deprecated pkgutil.ImpImporter on Python 3.12
    class _ImpImporter:  # pragma: no cover
        pass

    pkgutil.ImpImporter = _ImpImporter

from app.automation.XianyuAutoAsync import XianyuLive


def _new_auto():
    obj = XianyuLive.__new__(XianyuLive)
    obj.cookie_id = "c1"
    return obj


def test_resolve_reply_item_id_prefers_link_item_id_from_message_text():
    auto = _new_auto()

    message_data = {"k": "v"}
    send_message = "看看这个商品 https://www.goofish.com/item?itemId=9876543210123"

    resolved = auto._resolve_reply_item_id(message_data, send_message, "1034706174225")

    assert resolved == "9876543210123"


def test_extract_item_id_from_text_supports_id_query_param():
    auto = _new_auto()

    send_message = "这个行吗 https://2.taobao.com/item.htm?id=1122334455667"

    resolved = auto._extract_item_id_from_text(send_message)

    assert resolved == "1122334455667"
