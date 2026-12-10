"""Read-only Advangrid client for the Hornbeak Streamlit dashboard."""
import concurrent.futures
import csv
from datetime import datetime, timedelta, timezone
from http.client import HTTPException
import json
import math
import re
import threading
import time
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

API_PREFIX = "/api/v1.25f"
METRICS = {
    "gridlink": {"temp": 1001, "humidity": 1004},
    "gridmate": {"temp": 3001, "humidity": 3002},
    "fuse": {"temp": 6003, "humidity": 6002},
    "generic": {"temp": 8002, "humidity": 8003},
}


class SettingsError(ValueError):
    pass


class AdvangridError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def checked_settings(raw):
    base, token = raw.get("base"), raw.get("token")
    if not isinstance(base, str) or not isinstance(token, str):
        raise SettingsError("Ievadi pilnu API adresi un Advangrid atslēgu.")
    base = base.strip().rstrip("/")
    token = token.strip()
    try:
        url = urlsplit(base)
        if (url.scheme != "https" or not url.hostname or url.username is not None or url.password is not None
                or url.query or url.fragment or not re.fullmatch(r"[A-Za-z0-9.:-]+", url.netloc)
                or url.path not in ("", API_PREFIX) or url.port not in (None, 443)):
            raise ValueError()
    except ValueError:
        raise SettingsError("Ievadi Advangrid apstiprināto HTTPS servera adresi vai pilno adresi ar /api/v1.25f.") from None
    if not re.fullmatch(r"adv01\.[A-Za-z0-9._~+\-/=]{1,2048}", token):
        raise SettingsError("API atslēgai jāsākas ar adv01. Kopē tikai atslēgu, bez vārda Token.")
    return {"base": f"https://{url.netloc.lower()}{API_PREFIX}", "token": token}


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")


def device_locations(folder):
    source = folder / "Merijumi-2026-11-23--2026-11-29.csv"
    if not source.is_file():
        raise FileNotFoundError("Komplektā trūkst sākotnējā mērījumu CSV faila.")
    with source.open(encoding="utf-8-sig", newline="") as file:
        return {int(row["device_id"]): row["location"].removesuffix("(temp)").strip()
                for row in csv.DictReader(file)}


class Advangrid:
    def __init__(self, config):
        self.base = config["base"]
        self.token = config["token"]
        self.opener = build_opener(NoRedirect())
        self.deadline = time.monotonic() + 38

    def request(self, path, body=None):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise AdvangridError("Advangrid atbilde kavējas. Mēģini vēlreiz.")
        headers = {"Authorization": f"Token {self.token}", "Accept": "application/json"}
        payload = None
        if body is not None:
            payload = encode(body)
            headers["Content-Type"] = "application/json"
        try:
            with self.opener.open(Request(self.base + path, data=payload, headers=headers),
                                  timeout=min(remaining, 8)) as response:
                raw = response.read(16 * 1024 * 1024 + 1)
                if len(raw) > 16 * 1024 * 1024:
                    raise AdvangridError("Advangrid atbilde pārsniedz pieejamo apjomu.")
                return json.loads(raw)
        except HTTPError as error:
            error.close()
            if error.code in (401, 403):
                raise AdvangridError("Advangrid nepieņēma atslēgu vai tai trūkst lasīšanas atļaujas.") from None
            if error.code == 404 or 300 <= error.code < 400:
                raise AdvangridError("Advangrid API adrese neatbild. Pārbaudi to pie Advangrid.") from None
            raise AdvangridError(f"Advangrid pašlaik nevar atbildēt (HTTP {error.code}).") from None
        except (OSError, ValueError, HTTPException):
            raise AdvangridError("Advangrid nav sasniedzams. Pārbaudi internetu un API adresi.") from None

    def measurements(self, devices, metric_ids, start, end):
        stamp = lambda value: value.strftime("%Y-%m-%dT%H:%M:%SZ")
        query_id = self.request("/measurements", {"type": "timeseries", "device_ids": devices,
                                "metric_ids": metric_ids, "time_from": stamp(start),
                                "time_to": stamp(end), "quality_filter": "ok"})["query_id"]
        path = "/queries/" + quote(query_id, safe="")
        while True:
            state = self.request(path + "/status").get("state")
            if state == "done":
                result = self.request(path + "/result")
                if result["state"] != "done" or not isinstance(result["measurements"], list):
                    raise AdvangridError("Advangrid neatgrieza pabeigtus mērījumus.")
                return result["measurements"]
            if state not in ("preparing", "running"):
                raise AdvangridError("Advangrid nepabeidza mērījumu pieprasījumu.")
            time.sleep(1)

    def latest(self, locations):
        end = datetime.now(timezone.utc).replace(microsecond=0)
        start = end - timedelta(hours=24)
        start_ms, end_ms = (round(value.timestamp() * 1000) for value in (start, end))
        devices = {device["device_id"]: device.get("device_type") for device in self.request("/devices")["devices"]}
        groups = {}
        values = {device_id: {} for device_id in locations}

        def discover(device_id):
            metrics = self.request(f"/devices/{device_id}/metrics")["metrics"]
            preferred = METRICS.get(str(devices[device_id]).lower(), {})
            result = {}
            for field, unit in (("temp", "°C"), ("humidity", "%")):
                ids = {family[field] for family in METRICS.values()}
                candidates = [m for m in metrics if m.get("metric_id") in ids and m.get("data_type") == "GAUGE"
                              and m.get("unit") == unit and m.get("is_phased") is False
                              and len(m.get("available_channels") or []) <= 1]
                chosen = next((m for m in candidates if m["metric_id"] == preferred.get(field)),
                              candidates[0] if len(candidates) == 1 else None)
                if chosen is not None:
                    result[chosen["metric_id"], (chosen.get("available_channels") or [""])[0]] = field
            return device_id, result

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            sensors = dict(pool.map(discover, (device for device in locations if device in devices)))
            for device, metrics in sensors.items():
                key = tuple(sorted(metric for metric, _ in metrics))
                if key:
                    groups.setdefault(key, []).append(device)
            jobs = [pool.submit(self.measurements, devices[offset:offset+5], ids, start, end)
                    for ids, devices in groups.items() for offset in range(0, len(devices), 5)]
            for job in concurrent.futures.as_completed(jobs):
                for sample in job.result():
                    device = sample.get("device_id")
                    if device not in sensors or sample.get("phase") != "" or sample.get("quality_status") != "ok":
                        continue
                    field = sensors[device].get((sample.get("metric_id"), sample.get("channel")))
                    value = sample.get("val_rate")
                    if field is None or type(value) not in (float, int) or not math.isfinite(value):
                        continue
                    if field == "humidity" and not 0 <= value <= 100:
                        continue
                    try:
                        stamp = datetime.fromisoformat(sample["measurement_time"].replace("Z", "+00:00"))
                        if stamp.tzinfo is None:
                            continue
                        millis = round(stamp.timestamp() * 1000)
                    except (KeyError, TypeError, ValueError, OverflowError, AttributeError):
                        continue
                    if start_ms <= millis <= end_ms:
                        values[device].setdefault(millis, {"time": millis, "temp": None, "humidity": None})[field] = value
        return {"state": "ready", "start": start_ms, "end": end_ms, "checkedAt": round(time.time() * 1000),
                "sensors": [{"location": name, "rows": [rows[t] for t in sorted(rows)],
                             "available": bool(sensors.get(device))}
                            for device, name in locations.items() for rows in (values[device],)]}


class LiveReadings:
    def __init__(self, base, token, locations):
        self.config = checked_settings({"base": base, "token": token})
        self.locations = locations
        self.lock = threading.Lock()
        self.expires = 0
        self.last_good = None
        self.current = None

    def read(self):
        with self.lock:
            if self.current and time.monotonic() < self.expires:
                return self.current
            try:
                self.current = Advangrid(self.config).latest(self.locations)
                self.last_good = self.current
                self.expires = time.monotonic() + 300
            except (AdvangridError, OSError, KeyError, TypeError, ValueError, AttributeError) as error:
                message = str(error) if isinstance(error, AdvangridError) else "Advangrid atbildes formāts nav atpazīts."
                self.current = {**(self.last_good or empty_readings(self.locations)),
                                "state": "unavailable", "message": message}
                self.expires = time.monotonic() + 30
            return self.current


def empty_readings(locations):
    return {"state": "unconfigured", "sensors": [{"location": name, "rows": [], "available": False}
                                                 for name in locations.values()]}
