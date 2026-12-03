# -*- coding: utf-8 -*-
"""
MON101 GALAXY PARCEL
แอปวัดพื้นที่และเปรียบเทียบรูปทรงแปลงแบบคร่าว ๆ
หมายเหตุ: เส้นแดงเป็นเส้นอ้างอิงที่ผู้ใช้สร้าง/ปรับจากภาพดาวเทียม ไม่ใช่แนวเขตโฉนด
"""
from pathlib import Path
import json
import math
import streamlit as st
import folium
from folium.plugins import Draw, LocateControl, Fullscreen
from streamlit_folium import st_folium

APP_DIR = Path(__file__).resolve().parent
LOGO = APP_DIR / "logo1.jpg"

st.set_page_config(
    page_title="MON101 GALAXY PARCEL",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------- Style ----------
st.markdown("""
<style>
:root { color-scheme: dark; }
.stApp { background: radial-gradient(circle at 20% 0%, #152b40 0, #07111d 42%, #050910 100%); color:#edf6ff; }
.block-container {padding-top:1rem; padding-bottom:1rem; max-width:1600px;}
h1,h2,h3 {color:#eaf6ff !important;}
div[data-testid="stMetric"] {background:#101f30;border:1px solid #29445e;padding:12px;border-radius:12px;}
.stButton>button {border-radius:10px;font-weight:700;}
.small-note {color:#9db4c9;font-size:0.9rem;}
</style>
""", unsafe_allow_html=True)

if "measured" not in st.session_state:
    st.session_state.measured = None
if "reference" not in st.session_state:
    st.session_state.reference = None
if "last_page" not in st.session_state:
    st.session_state.last_page = "🛰️ วัดพื้นที่แปลงนา"

def feature_area_m2(feature):
    """Approximate polygon area using spherical coordinates."""
    try:
        geom = feature.get("geometry", {})
        if geom.get("type") != "Polygon":
            return 0.0
        ring = geom.get("coordinates", [[]])[0]
        if len(ring) < 4:
            return 0.0
        radius = 6378137.0
        total = 0.0
        for i in range(len(ring)-1):
            lon1, lat1 = map(math.radians, ring[i][:2])
            lon2, lat2 = map(math.radians, ring[i+1][:2])
            total += (lon2-lon1) * (2 + math.sin(lat1) + math.sin(lat2))
        return abs(total * radius * radius / 2.0)
    except Exception:
        return 0.0

def rai_text(m2):
    rai = int(m2 // 1600)
    rem = m2 - rai * 1600
    ngan = int(rem // 400)
    wah = (rem - ngan * 400) / 4
    return f"{rai} ไร่ {ngan} งาน {wah:.1f} ตร.ว."

def extract_polygons(drawings):
    if not drawings:
        return None
    if isinstance(drawings, dict) and drawings.get("type") == "FeatureCollection":
        feats = drawings.get("features", [])
    elif isinstance(drawings, list):
        feats = drawings
    else:
        feats = []
    polys = [f for f in feats if isinstance(f, dict) and f.get("geometry", {}).get("type") == "Polygon"]
    if not polys:
        return None
    # เก็บ polygon ล่าสุด เพื่อให้การวัดหนึ่งครั้งมีขอบเขตหลักหนึ่งชุด
    return polys[-1]

def build_map(center=(13.7563, 100.5018), zoom=17, mode="measure"):
    m = folium.Map(
        location=center, zoom_start=zoom, control_scale=True,
        tiles=None, prefer_canvas=True
    )
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics",
        name="ภาพดาวเทียม", overlay=False, control=True
    ).add_to(m)
    folium.TileLayer("OpenStreetMap", name="แผนที่ถนน", overlay=False, control=True).add_to(m)
    LocateControl(position="topleft", strings={"title": "ตำแหน่งปัจจุบัน"}).add_to(m)
    Fullscreen(position="topright").add_to(m)

    # แสดงขอบเขตที่บันทึกไว้บนหน้าเปรียบเทียบ
    if mode == "compare":
        if st.session_state.reference:
            folium.GeoJson(
                st.session_state.reference,
                name="เส้นแดงอ้างอิง (ปรับเอง)",
                style_function=lambda x: {"color": "#ff3030", "weight": 4, "fillColor": "#ff3030", "fillOpacity": 0.10}
            ).add_to(m)
        if st.session_state.measured:
            folium.GeoJson(
                st.session_state.measured,
                name="ขอบเขตที่วัดเอง (ฟ้า)",
                style_function=lambda x: {"color": "#00d9ff", "weight": 4, "fillColor": "#00d9ff", "fillOpacity": 0.12}
            ).add_to(m)

    # วาด polygon ในหน้าที่เลือก; วาดสีแดงสำหรับเส้นอ้างอิง สีฟ้าสำหรับแปลงที่วัด
    if mode in ("measure", "reference"):
        color = "#00d9ff" if mode == "measure" else "#ff3030"
        Draw(
            export=False,
            position="topleft",
            draw_options={
                "polyline": False, "rectangle": False, "circle": False,
                "circlemarker": False, "marker": False,
                "polygon": {"allowIntersection": False,
                            "shapeOptions": {"color": color, "weight": 4, "fillOpacity": 0.12}}
            },
            edit_options={"edit": True, "remove": True}
        ).add_to(m)

    folium.LayerControl(collapsed=True).add_to(m)
    return m

def show_saved_summary(label, feature):
    if feature:
        area = feature_area_m2(feature)
        st.metric(label, f"{area:,.1f} ตร.ม.")
        st.caption(rai_text(area))
    else:
        st.info("ยังไม่มีขอบเขตที่บันทึกไว้")

# ---------- Header ----------
c1, c2 = st.columns([1, 5])
with c1:
    if LOGO.exists():
        st.image(str(LOGO), use_container_width=True)
    else:
        st.markdown("## 🛰️")
with c2:
    st.markdown("# MON101 GALAXY PARCEL")
    st.caption("วัดพื้นที่ • เส้นอ้างอิง • เปรียบเทียบรูปทรงแปลง")

pages = [
    "🛰️ วัดพื้นที่แปลงนา",
    "🔴 เส้นแดงอ้างอิง",
    "🧭 เปรียบเทียบรูปทรง",
    "📖 คู่มือการใช้งาน",
]
page = st.radio("เมนูหลัก", pages, horizontal=True, label_visibility="collapsed")

if page == "🛰️ วัดพื้นที่แปลงนา":
    st.subheader("วัดพื้นที่แปลงของเรา")
    st.markdown('<div class="small-note">แตะเครื่องมือรูปหลายเหลี่ยมบนแผนที่ แล้วแตะจุดรอบแปลงให้ครบ จากนั้นดับเบิลคลิกจุดสุดท้ายเพื่อปิดรูป</div>', unsafe_allow_html=True)
    m = build_map(mode="measure")
    result = st_folium(m, height=610, width=None, key="map_measure",
                       returned_objects=["all_drawings", "last_active_drawing"])
    drawings = result.get("all_drawings") or []
    latest = extract_polygons(drawings)
    if latest:
        st.session_state.measured = latest
        st.success("รับขอบเขตที่วาดแล้ว — บันทึกไว้ในเซสชันนี้")
    col1, col2, col3 = st.columns(3)
    with col1:
        show_saved_summary("พื้นที่แปลงที่วัด", st.session_state.measured)
    with col2:
        if st.button("ล้างขอบเขตที่วัด", use_container_width=True):
            st.session_state.measured = None
            st.rerun()
    with col3:
        if st.session_state.measured:
            st.download_button("ดาวน์โหลดขอบเขต GeoJSON",
                data=json.dumps(st.session_state.measured, ensure_ascii=False),
                file_name="mon101_measured.geojson", mime="application/geo+json",
                use_container_width=True)

elif page == "🔴 เส้นแดงอ้างอิง":
    st.subheader("สร้างเส้นแดงอ้างอิงจากภาพดาวเทียม")
    st.warning("เส้นแดงในหน้านี้เป็นแนวอ้างอิงคร่าว ๆ ที่วาดตามคันนา ถนน หรือขอบพื้นที่ที่มองเห็น ไม่ใช่เส้นเขตโฉนด และแอปไม่สามารถรู้แนวแบ่งแปลงจากภาพดาวเทียมได้เองอย่างน่าเชื่อถือ")
    st.markdown("ใช้เครื่องมือรูปหลายเหลี่ยมบนแผนที่วาดแนวแปลงที่ต้องการเป็นสีแดง สามารถซูมเข้าเพื่อวางจุดให้ละเอียดขึ้นได้")
    m = build_map(mode="reference")
    result = st_folium(m, height=610, width=None, key="map_reference",
                       returned_objects=["all_drawings", "last_active_drawing"])
    drawings = result.get("all_drawings") or []
    latest = extract_polygons(drawings)
    if latest:
        st.session_state.reference = latest
        st.success("บันทึกเส้นแดงอ้างอิงแล้ว")
    col1, col2 = st.columns(2)
    with col1:
        show_saved_summary("พื้นที่ของเส้นแดงอ้างอิง", st.session_state.reference)
    with col2:
        if st.button("ล้างเส้นแดงอ้างอิง", use_container_width=True):
            st.session_state.reference = None
            st.rerun()
    if st.session_state.reference:
        st.download_button("ดาวน์โหลดเส้นแดง GeoJSON",
            data=json.dumps(st.session_state.reference, ensure_ascii=False),
            file_name="mon101_reference.geojson", mime="application/geo+json")

elif page == "🧭 เปรียบเทียบรูปทรง":
    st.subheader("เปรียบเทียบขอบเขตสองชุด")
    st.markdown("สีแดง = เส้นอ้างอิงที่วาดไว้  |  สีฟ้า = แปลงที่วัดเอง")
    if not st.session_state.measured or not st.session_state.reference:
        st.info("ต้องมีทั้งขอบเขตสีฟ้าและเส้นแดงก่อน จึงจะแสดงการซ้อนทับได้")
    else:
        m = build_map(mode="compare")
        st_folium(m, height=650, width=None, key="map_compare", returned_objects=[])
        a = feature_area_m2(st.session_state.measured)
        b = feature_area_m2(st.session_state.reference)
        c1, c2, c3 = st.columns(3)
        c1.metric("พื้นที่วัดเอง (ฟ้า)", f"{a:,.1f} ตร.ม.")
        c2.metric("พื้นที่อ้างอิง (แดง)", f"{b:,.1f} ตร.ม.")
        diff = abs(a-b)
        c3.metric("ผลต่างพื้นที่", f"{diff:,.1f} ตร.ม.")
        if max(a, b) > 0:
            similarity = max(0, 100 * (1 - diff / max(a, b)))
            st.progress(int(similarity))
            st.caption(f"ความใกล้เคียงด้านขนาดพื้นที่ประมาณ {similarity:.1f}% — ค่านี้เทียบเฉพาะขนาด ไม่ใช่คะแนนความตรงกันของรูปทรง")
        st.info("ให้ดูแนวเส้นสีแดงและสีฟ้าที่ซ้อนกันบนแผนที่เป็นหลัก หากต้องการเทียบตำแหน่งจริง ต้องวาดทั้งสองชุดบนตำแหน่งเดียวกันและซูมระดับใกล้เคียงกัน")
        combined = {"type":"FeatureCollection","features":[st.session_state.reference, st.session_state.measured]}
        st.download_button("ดาวน์โหลดข้อมูลเปรียบเทียบ",
            data=json.dumps(combined, ensure_ascii=False),
            file_name="mon101_compare.geojson", mime="application/geo+json")

else:
    st.subheader("คู่มือการใช้งาน")
    st.markdown("""
    **1. วัดพื้นที่แปลงนา**
    - เปิดหน้าแผนที่ดาวเทียมและซูมไปยังแปลงของคุณ
    - เลือกเครื่องมือรูปหลายเหลี่ยม (Polygon) แล้วแตะรอบขอบแปลง
    - ดับเบิลคลิกจุดสุดท้ายเพื่อปิดรูป
    - พื้นที่จะแสดงเป็นตารางเมตรและไร่-งาน-ตารางวา

    **2. ทำเส้นแดงอ้างอิง**
    - เปิดหน้าเส้นแดงอ้างอิง
    - วาดรูปตามแนวคันนา ถนน หรือขอบพื้นที่ที่มองเห็นบนภาพ
    - เส้นนี้เป็นข้อมูลอ้างอิงที่ผู้ใช้กำหนด ไม่ได้ถูกตรวจจับอัตโนมัติ

    **3. เปรียบเทียบ**
    - เปิดหน้าเปรียบเทียบเพื่อดูเส้นแดงและเส้นฟ้าซ้อนกัน
    - ควรวาดทั้งสองชุดบนตำแหน่งเดียวกัน

    **ข้อจำกัดสำคัญ**
    - แอปนี้ไม่มีฐานข้อมูลแนวเขตที่ดิน และไม่ยืนยันเจ้าของหรือเลขโฉนด
    - ภาพดาวเทียมทั่วไปไม่ได้บอกแนวเขตกรรมสิทธิ์อย่างแน่นอน
    - ข้อมูลที่วาดเก็บในเซสชันของ Streamlit เท่านั้น หากปิด/รีสตาร์ตแอปอาจหาย ควรดาวน์โหลด GeoJSON เก็บไว้
    """)
st.markdown("---")
st.caption("MON101 GALAXY PARCEL • เครื่องมือช่วยวัดและเปรียบเทียบเบื้องต้นเท่านั้น")
