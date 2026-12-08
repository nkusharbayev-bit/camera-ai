import httpx
import numpy as np

from server.discovery import discover, onvif_streams

FRAME = np.full((10, 10, 3), 100, np.uint8)


def test_brand_pattern_and_channel_count():
    # a Dahua-like recorder with 3 cameras: only its URL style answers
    def probe(url):
        if "cam/realmonitor?channel=" in url and "subtype=1" in url:
            ch = int(url.split("channel=")[1].split("&")[0])
            return FRAME if ch <= 3 else None
        return None
    f = discover("1.2.3.4", "admin", "p@ss", probe=probe, onvif=lambda *a, **k: [])
    assert f.method == "Dahua / Imou" and [c for c, _ in f.channels] == [1, 2, 3]
    assert f.channels[0][1] == "rtsp://admin:p%40ss@1.2.3.4:554/cam/realmonitor?channel=1&subtype=1"


def test_onvif_preferred_when_available():
    f = discover("shop.ddns.net", "u", "p", probe=lambda u: FRAME,
                 onvif=lambda *a, **k: ["rtsp://u:p@shop.ddns.net:554/a", "rtsp://u:p@shop.ddns.net:554/b"])
    assert f.method == "ONVIF" and len(f.channels) == 2


def test_nothing_found():
    assert discover("1.2.3.4", "a", "b", probe=lambda u: None, onvif=lambda *a, **k: []).method == "none"


def test_onvif_soap_parsing_picks_sub_stream_and_public_host():
    def handler(req):
        body = req.content.decode()
        if "GetCapabilities" in body:
            return httpx.Response(200, text="<env><tt:Media><tt:XAddr>http://192.168.1.64/onvif/Media</tt:XAddr></tt:Media></env>")
        if "GetProfiles" in body:
            return httpx.Response(200, text=(
                '<trt:Profiles token="main1"><tt:VideoSourceConfiguration><tt:SourceToken>v1</tt:SourceToken>'
                '</tt:VideoSourceConfiguration><tt:Width>1920</tt:Width><tt:Height>1080</tt:Height></trt:Profiles>'
                '<trt:Profiles token="sub1"><tt:VideoSourceConfiguration><tt:SourceToken>v1</tt:SourceToken>'
                '</tt:VideoSourceConfiguration><tt:Width>640</tt:Width><tt:Height>360</tt:Height></trt:Profiles>'))
        if "GetStreamUri" in body:
            assert "sub1" in body
            return httpx.Response(200, text="<tt:Uri>rtsp://192.168.1.64:554/Streaming/Channels/102?a=1&amp;b=2</tt:Uri>")
        return httpx.Response(404)
    urls = onvif_streams("85.1.2.3", "admin", "pw", ports=[80],
                         client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert urls == ["rtsp://admin:pw@85.1.2.3:554/Streaming/Channels/102?a=1&b=2"]
