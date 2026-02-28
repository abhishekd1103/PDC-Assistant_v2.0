"""ui/results_panel.py — LSIG recommendation display per path"""
import streamlit as st
from core.models import Route, LSIGSettings, EquipmentType
from engine.oem_profiles import get_tolerance


def render_results(route: Route, results: dict):
    if not results:
        st.info("No results yet. Run coordination analysis first.")
        return

    st.markdown("## ⚡ Coordination Results")

    has_failures = any(
        r.get("settings") and not r["settings"].constraints_passed
        for r in results.values()
    )
    if has_failures:
        st.error("🔴 One or more devices have CONSTRAINT VIOLATIONS — review RED flags below")
    else:
        st.success("✅ All devices passed constraint checks")

    for node in route.nodes:
        res = results.get(node.id)
        if not res:
            continue

        eq     = node.equipment
        s: LSIGSettings = res.get("settings")
        flags  = res.get("flags", [])
        calc   = res.get("calc_log", [])
        sel    = res.get("selectivity", [])
        cable  = res.get("cable_data")

        eq_type_str = eq.equipment_type.value if eq else "Unknown"
        dev         = eq.protective_device if eq else None

        # ── Node Header ────────────────────────────────────────────────
        color_map = {
            "Transformer": "🔵", "Generator": "🟢", "UPS": "🩵",
            "Motor": "🟠", "Cable": "⚫", "Static Load": "🟣", "Panel/Busbar": "🟤"
        }
        icon = color_map.get(eq_type_str, "⚪")
        with st.expander(
            f"{icon} **{node.name}** | Level {node.level} | {eq_type_str}"
            + (f" — {eq.params.get('kva','') or eq.params.get('kW','')} {'kVA' if 'kva' in eq.params else 'kW' if 'kW' in eq.params else ''}" if eq else ""),
            expanded=(node.level <= 1 or bool(flags))
        ):
            # Device info
            if dev:
                st.markdown(
                    f"**Device:** {dev.make} {dev.model} | {dev.trip_unit} | "
                    f"In={dev.rated_current_In:.0f}A | Icu={dev.Icu}kA"
                    + (f" | Icw={dev.Icw}kA" if dev.device_type.value == "ACB" else "")
                )

            # Cable data
            if cable:
                c1, c2, c3 = st.columns(3)
                c1.metric("Z_cable (mΩ)", f"{cable['Z_cable_ohm']*1000:.2f}")
                c2.metric("Isc end (kA)", f"{cable['Isc_end_A']/1000:.2f}")
                c3.metric("t_max cable (ms)", f"{cable['t_max_cable_s']*1000:.0f}")

            # LSIG Settings table
            if s:
                _render_lsig_table(s, dev)

            # Flags
            if flags:
                st.markdown("**Engineering Flags:**")
                for f in flags:
                    if f.startswith("🔴"):
                        st.error(f)
                    elif f.startswith("🟡"):
                        st.warning(f)
                    elif f.startswith("🔵"):
                        st.info(f)
                    else:
                        st.success(f)

            # Calculation log
            if calc:
                with st.expander("📋 Calculation Log"):
                    for line in calc:
                        st.code(line, language=None)

            # Selectivity report
            if sel:
                with st.expander("🔗 Selectivity Analysis (with downstream)"):
                    for line in sel:
                        if "✅" in line:
                            st.success(line)
                        elif "❌" in line:
                            st.error(line)
                        elif "⚠️" in line or "🟡" in line:
                            st.warning(line)
                        elif "🔵" in line:
                            st.info(line)
                        elif "━━━" in line:
                            st.markdown(f"**{line.replace('━━━','').strip()}**")
                        else:
                            st.markdown(f"  {line}")


def _render_lsig_table(s: LSIGSettings, dev):
    st.markdown("#### LSIG Recommended Settings")

    In = dev.rated_current_In if dev else 1.0
    make = dev.make if dev else ""
    tu   = dev.trip_unit if dev else ""

    # Build tolerance strings
    def tol_str(val, param, In=In):
        t = get_tolerance(make, tu, param)
        low  = val * (1 - t)
        high = val * (1 + t)
        return f"±{t*100:.0f}% → {low:.0f}–{high:.0f}A"

    def tol_t_str(val_s, param):
        t = get_tolerance(make, tu, param)
        return f"±{t*100:.0f}% → {val_s*(1-t)*1000:.0f}–{val_s*(1+t)*1000:.0f}ms"

    cols = st.columns(4)

    with cols[0]:
        st.markdown("**🟦 L — Long-Time**")
        st.metric("Ir (A)", f"{s.Ir:.0f}")
        st.caption(f"{s.Ir_mult:.2f}×In")
        st.metric("tr (s)", f"{s.tr:.0f}")
        st.caption(f"I²t = {s.I2t_mode}")
        if In > 0:
            st.caption(tol_str(s.Ir, "Ir"))

    with cols[1]:
        st.markdown("**🟩 S — Short-Time**")
        st.metric("Isd (A)", f"{s.Isd:.0f}")
        st.caption(f"{s.Isd_mult:.2f}×In")
        st.metric("tsd (ms)", f"{s.tsd*1000:.0f}")
        if In > 0:
            st.caption(tol_str(s.Isd, "Isd"))
            st.caption(tol_t_str(s.tsd, "tsd"))

    with cols[2]:
        st.markdown("**🟥 I — Instantaneous**")
        if s.Ii == "OFF" or s.Ii_mult == "OFF":
            st.metric("Ii", "OFF")
            st.caption("Disabled (Rule P-1)")
        else:
            st.metric("Ii (A)", f"{s.Ii:.0f}")
            st.caption(f"{s.Ii_mult:.2f}×In")

    with cols[3]:
        st.markdown("**🟨 G — Ground Fault**")
        st.metric("Ig (A)", f"{s.Ig:.0f}")
        st.caption(f"{s.Ig_mult:.2f}×In")
        st.metric("tg (ms)", f"{s.tg*1000:.0f}")
        if In > 0:
            st.caption(tol_str(s.Ig, "Ig"))
