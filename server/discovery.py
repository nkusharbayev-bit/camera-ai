"""Automatic camera discovery: the owner gives only address + login + password; we find out what the
recorder (NVR/DVR) or camera speaks and how many channels it has.

Order of attempts:
1. ONVIF (the open standard most brands implement): ask the device for its stream URLs.
2. Known RTSP URL patterns of popular brands sold in Uzbekistan (Hikvision, Dahua/Imou, Uniview,
   XMEye/iCSee, TVT, Reolink, TP-Link ...), sub stream first (cheaper to analyse).
Then the channels are counted (1, 2, 3 ... until two in a row fail).
"""
from __future__ import annotations

import base64
import hashlib
import logging
import os
import re
import secrets
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Optional
from urllib.parse import quote, urlsplit, urlunsplit

import cv2
import httpx
import numpy as np

log = logging.getLogger(__name__)

# brand -> RTSP path template ({ch} = channel number). Sub stream first where the brand has one.
RTSP_PATTERNS: list[tuple[str, str]] = [
    ("Hikvision", "/Streaming/Channels/{ch}02"),
    ("Dahua / Imou", "/cam/realmonitor?channel={ch}&subtype=1"),
    ("Uniview", "/unicast/c{ch}/s1/live"),
    ("XMEye / iCSee", "/user={user}&password={password}&channel={ch}&stream=1.sdp?real_stream"),
    ("TVT", "/chID={ch}&streamType=sub&linkType=tcp"),
    ("Reolink", "/h264Preview_{ch2}_sub"),
    ("TP-Link VIGI / Tapo", "/stream2"),
    ("Hikvision (main)", "/Streaming/Channels/{ch}01"),
    ("Dahua (main)", "/cam/realmonitor?channel={ch}&subtype=0"),
    ("Generic", "/live/ch{ch0}"),
    ("Generic", "/ch{ch}/sub"),
    ("Generic", "/"),
]
SINGLE_CHANNEL = {"TP-Link VIGI / Tapo", "Generic"}   # patterns without a channel number
ONVIF_PORTS = [80, 8000, 8080, 8899, 2020, 5000]


@dataclass
class Found:
    method: str                      # "ONVIF" or the brand pattern name
    channels: list[tuple[int, str]] = field(default_factory=list)   # (channel no, rtsp url)
    frames: dict[int, np.ndarray] = field(default_factory=dict)


def _fill(template: str, ch: int, user: str, password: str) -> str:
    return template.format(ch=ch, ch0=ch - 1, ch2=f"{ch:02d}", user=quote(user, safe=""),
                           password=quote(password, safe=""))


def rtsp_url(host: str, port: int, user: str, password: str, path: str) -> str:
    cred = f"{quote(user, safe='')}:{quote(password, safe='')}@" if user else ""
    return f"rtsp://{cred}{host}:{port}{path}"


def probe_rtsp(url: str, timeout: float = 6.0) -> Optional[np.ndarray]:
    """One frame from the URL, or None. TCP transport, bounded open/read time."""
    os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp|stimeout;5000000")
    from .sources import _grab_with_timeout
    return _grab_with_timeout(url, timeout)


# ------------------------------------------------------------------ ONVIF (minimal SOAP client)
def _wsse(user: str, password: str) -> str:
    nonce = secrets.token_bytes(16)
    created = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    digest = base64.b64encode(hashlib.sha1(nonce + created.encode() + password.encode()).digest()).decode()
    return ("<s:Header><Security s:mustUnderstand='1' xmlns='http://docs.oasis-open.org/wss/2004/01/"
            "oasis-200401-wss-wssecurity-secext-1.0.xsd'><UsernameToken>"
            f"<Username>{user}</Username><Password Type='http://docs.oasis-open.org/wss/2004/01/"
            f"oasis-200401-wss-username-token-profile-1.0#PasswordDigest'>{digest}</Password>"
            f"<Nonce EncodingType='http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-soap-message-security-1.0"
            f"#Base64Binary'>{base64.b64encode(nonce).decode()}</Nonce>"
            f"<Created xmlns='http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd'>"
            f"{created}</Created></UsernameToken></Security></s:Header>")


def _soap(client: httpx.Client, url: str, body: str, user: str, password: str) -> str:
    env = ("<?xml version='1.0' encoding='UTF-8'?><s:Envelope xmlns:s='http://www.w3.org/2003/05/soap-envelope' "
           "xmlns:trt='http://www.onvif.org/ver10/media/wsdl' xmlns:tds='http://www.onvif.org/ver10/device/wsdl' "
           "xmlns:tt='http://www.onvif.org/ver10/schema'>" + _wsse(user, password) + f"<s:Body>{body}</s:Body></s:Envelope>")
    r = client.post(url, content=env, headers={"Content-Type": "application/soap+xml; charset=utf-8"})
    r.raise_for_status()
    return r.text


def onvif_streams(host: str, user: str, password: str, ports=ONVIF_PORTS,
                  client: httpx.Client | None = None) -> list[str]:
    """RTSP URLs the device reports, one per video source, lowest resolution profile preferred."""
    client = client or httpx.Client(timeout=4, verify=False)
    for port in ports:
        dev = f"http://{host}:{port}/onvif/device_service"
        try:
            caps = _soap(client, dev, "<tds:GetCapabilities><tds:Category>Media</tds:Category></tds:GetCapabilities>",
                         user, password)
        except Exception:  # noqa: BLE001 — port closed / not ONVIF / wrong auth: try the next port
            continue
        m = re.search(r"<[^>]*Media>.*?<[^>]*XAddr>([^<]+)<", caps, re.S)
        media = m.group(1).strip() if m else dev.replace("device_service", "Media")
        try:
            profiles = _soap(client, media, "<trt:GetProfiles/>", user, password)
        except Exception:  # noqa: BLE001
            continue
        # group profiles by their video source; keep the smallest resolution of each (sub stream)
        best: dict[str, tuple[int, str]] = {}
        for prof in re.findall(r"<[^>]*Profiles\b(.*?)</[^>]*Profiles>", profiles, re.S):
            tok = re.search(r'token="([^"]+)"', prof)
            src = re.search(r"<[^>]*SourceToken>([^<]+)<", prof)
            w = re.search(r"<[^>]*Width>(\d+)<", prof)
            h = re.search(r"<[^>]*Height>(\d+)<", prof)
            if not tok:
                continue
            area = int(w.group(1)) * int(h.group(1)) if w and h else 10 ** 9
            key = src.group(1) if src else tok.group(1)
            if key not in best or area < best[key][0]:
                best[key] = (area, tok.group(1))
        urls = []
        for _, token in best.values():
            try:
                uri = _soap(client, media, "<trt:GetStreamUri><trt:StreamSetup><tt:Stream>RTP-Unicast</tt:Stream>"
                            "<tt:Transport><tt:Protocol>RTSP</tt:Protocol></tt:Transport></trt:StreamSetup>"
                            f"<trt:ProfileToken>{token}</trt:ProfileToken></trt:GetStreamUri>", user, password)
            except Exception:  # noqa: BLE001
                continue
            m = re.search(r"<[^>]*Uri>([^<]+)<", uri)
            if m:
                urls.append(_with_auth(m.group(1).strip().replace("&amp;", "&"), host, user, password))
        if urls:
            return urls
    return []


def _with_auth(url: str, public_host: str, user: str, password: str) -> str:
    """Devices report their LAN address; swap in the address we can reach and add credentials."""
    p = urlsplit(url)
    port = p.port or 554
    netloc = f"{quote(user, safe='')}:{quote(password, safe='')}@{public_host}:{port}"
    return urlunsplit((p.scheme, netloc, p.path, p.query, p.fragment))


# ------------------------------------------------------------------ discovery
def discover(host: str, user: str, password: str, rtsp_port: int = 554, max_channels: int = 16,
             probe: Callable[[str], Optional[np.ndarray]] = probe_rtsp,
             onvif: Callable[..., list[str]] = onvif_streams, progress: Callable[[str], None] | None = None) -> Found:
    say = progress or (lambda _: None)
    host = host.strip().removeprefix("http://").removeprefix("https://").removeprefix("rtsp://").strip("/")
    t0 = time.time()

    say("ONVIF standarti tekshirilmoqda...")
    urls = onvif(host, user, password)
    if urls:
        found = Found("ONVIF")
        with ThreadPoolExecutor(8) as ex:
            for i, (u, f) in enumerate(zip(urls, ex.map(probe, urls)), 1):
                if f is not None:
                    found.channels.append((i, u))
                    found.frames[i] = f
        if found.channels:
            return found

    say("Mashhur markalar sinab ko'rilmoqda...")
    for brand, tpl in RTSP_PATTERNS:
        url = rtsp_url(host, rtsp_port, user, password, _fill(tpl, 1, user, password))
        frame = probe(url)
        if frame is None:
            continue
        found = Found(brand, [(1, url)], {1: frame})
        if brand in SINGLE_CHANNEL or "{ch" not in tpl:
            return found
        say(f"{brand} usuli topildi, kanallar sanalmoqda...")
        ch, misses = 2, 0
        while ch <= max_channels and misses < 2:
            batch = list(range(ch, min(ch + 4, max_channels + 1)))
            batch_urls = [rtsp_url(host, rtsp_port, user, password, _fill(tpl, c, user, password)) for c in batch]
            with ThreadPoolExecutor(4) as ex:
                for c, u, f in zip(batch, batch_urls, ex.map(probe, batch_urls)):
                    if f is not None:
                        found.channels.append((c, u))
                        found.frames[c] = f
                        misses = 0
                    else:
                        misses += 1
            ch += len(batch)
        log.info("discover %s: %s, %d kanal, %.0f s", host, brand, len(found.channels), time.time() - t0)
        return found
    return Found("none")
