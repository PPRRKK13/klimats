from pathlib import Path

import streamlit as st
from streamlit.components.v1 import declare_component
from streamlit.errors import StreamlitSecretNotFoundError

from advangrid import LiveReadings, SettingsError, device_locations, empty_readings


ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="Hornbeak Baltic · Klimata monitorings", layout="wide")
dashboard = declare_component("hornbeak_dashboard", path=ROOT / "frontend")


@st.cache_resource(max_entries=3, show_spinner=False)
def advangrid_reader(base, token):
    return LiveReadings(base, token, device_locations(ROOT))


def settings():
    try:
        return st.secrets.get("ADVANGRID_API_BASE_URL"), st.secrets.get("ADVANGRID_API_TOKEN")
    except StreamlitSecretNotFoundError:
        return None, None


def live_state(base, token):
    if base and token:
        try:
            return advangrid_reader(base, token).read()
        except SettingsError as error:
            notice = str(error)
    else:
        notice = "Advangrid pieslēgums vēl nav iestatīts. Pievieno adresi un atslēgu Streamlit Secrets."
    return {**empty_readings(device_locations(ROOT)), "message": notice}


@st.fragment(run_every="5m")
def show_dashboard(base, token):
    dashboard(readings=live_state(base, token), key="hornbeak-frontend")


show_dashboard(*settings())
