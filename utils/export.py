"""utils/export.py — CSV/text export of results"""
import csv, io


def results_to_csv(route, results: dict) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Node","Level","Equipment","Device","In(A)","Ir(A)","Ir_mult","tr(s)","Isd(A)","Isd_mult","tsd(ms)","Ii","Ig(A)","tg(ms)","Flags"])
    for node in route.nodes:
        res = results.get(node.id, {})
        s   = res.get("settings")
        eq  = node.equipment
        dev = eq.protective_device if eq else None
        flags_str = " | ".join(res.get("flags",[]))
        if s and dev:
            writer.writerow([
                node.name, node.level,
                eq.equipment_type.value if eq else "",
                f"{dev.make} {dev.model}" if dev else "",
                dev.rated_current_In if dev else "",
                f"{s.Ir:.1f}", f"{s.Ir_mult:.2f}", f"{s.tr:.0f}",
                f"{s.Isd:.1f}", f"{s.Isd_mult:.2f}", f"{s.tsd*1000:.0f}",
                str(s.Ii), f"{s.Ig:.1f}", f"{s.tg*1000:.0f}",
                flags_str
            ])
        else:
            writer.writerow([node.name, node.level, "", "", "", "", "", "", "", "", "", "", "", "", flags_str])
    return output.getvalue()
