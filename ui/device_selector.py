"""ui/device_selector.py — ACB/MCCB + OEM + Model selector UI"""
import streamlit as st
from core.models import ProtectiveDevice, DeviceType
from core.constants import OEM_MODELS, OEM_TRIP_UNITS, ACB_CURRENT_RATINGS, MCCB_CURRENT_RATINGS
from engine.oem_profiles import has_zsi


def render_device_selector(node_id: str, existing: ProtectiveDevice | None = None) -> ProtectiveDevice | None:
    oems = list(OEM_MODELS.keys())

    col1, col2 = st.columns(2)
    with col1:
        dtype_str = st.radio(
            "Device Type", ["ACB","MCCB","MCB"],
            index=0 if not existing else ["ACB","MCCB","MCB"].index(existing.device_type.value),
            horizontal=True, key=f"dtype_{node_id}"
        )
    with col2:
        make = st.selectbox(
            "Manufacturer", oems,
            index=oems.index(existing.make) if existing and existing.make in oems else 0,
            key=f"make_{node_id}"
        )

    # Filter models by device type and make
    models = OEM_MODELS.get(make, {}).get(dtype_str, [])
    if not models:
        models = ["Generic"]

    model_idx = 0
    if existing and existing.model in models:
        model_idx = models.index(existing.model)

    model = st.selectbox("Model", models, index=model_idx, key=f"model_{node_id}")

    # Trip units
    trip_units = OEM_TRIP_UNITS.get(make, {}).get(model, ["Electronic ETU"])
    tu_idx = 0
    if existing and existing.trip_unit in trip_units:
        tu_idx = trip_units.index(existing.trip_unit)
    trip_unit = st.selectbox("Trip Unit", trip_units, index=tu_idx, key=f"tu_{node_id}")

    # Current ratings
    col3, col4 = st.columns(2)
    with col3:
        if dtype_str == "ACB":
            ratings = ACB_CURRENT_RATINGS
        elif dtype_str == "MCB":
            ratings = [6,10,16,20,25,32,40,50,63]
        else:
            ratings = MCCB_CURRENT_RATINGS

        default_In = existing.rated_current_In if existing else ratings[len(ratings)//2]
        In_options = [r for r in ratings]
        In_idx = In_options.index(default_In) if default_In in In_options else 0
        In = st.selectbox("Rated Current In (A)", In_options, index=In_idx, key=f"In_{node_id}")

    with col4:
        Icu_default = existing.Icu if existing else (65.0 if dtype_str == "ACB" else 36.0)
        Icu = st.number_input("Breaking Capacity Icu (kA)", value=Icu_default, step=5.0, key=f"icu_{node_id}")

    col5, col6 = st.columns(2)
    with col5:
        Icw_default = existing.Icw if existing else (Icu if dtype_str == "ACB" else 0)
        if dtype_str == "ACB":
            Icw = st.number_input("Short-time Withstand Icw (kA)", value=Icw_default, step=5.0, key=f"icw_{node_id}")
        else:
            Icw = 0.0
            st.info("Icw: N/A (MCCB/MCB)")
    with col6:
        zsi_avail = has_zsi(make, trip_unit)
        st.metric("ZSI Available", "✅ Yes" if zsi_avail else "❌ No")

    # Summary card
    with st.container(border=True):
        st.markdown(f"""
**Device Summary**
- **Type:** {dtype_str} | **Make:** {make} | **Model:** {model}
- **Trip Unit:** {trip_unit}
- **In:** {In}A | **Icu:** {Icu}kA{f' | **Icw:** {Icw}kA' if Icw else ''}
- **ZSI:** {'✅' if zsi_avail else '❌'}
        """)

    if st.button("💾 Save Device", key=f"save_dev_{node_id}"):
        dev = ProtectiveDevice(
            device_type=DeviceType(dtype_str),
            make=make, model=model, trip_unit=trip_unit,
            rated_current_In=float(In), Icu=Icu, Icw=Icw if Icw else Icu,
            has_ZSI=zsi_avail
        )
        return dev
    return None
