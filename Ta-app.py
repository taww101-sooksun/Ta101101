from pathlib import Path
import json
import math

import streamlit as st
import folium
from folium.plugins import Draw, Fullscreen
from streamlit_folium import st_folium


# ============================================================
# MON101 GALAXY PARCEL
# วัดพื้นที่ + วาดเส้นอ้างอิง + เปรียบเทียบรูปทรง
# ไม่ต้องใช้ API Key
# ============================================================

APP_DIR = Path(__file__).resolve().parent
LOGO_PATH = APP_DIR / "logo1.jpg"

st.set_page_config(
    page_title="MON101 GALAXY PARCEL",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------- THEME --------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Kanit:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Kanit', sans-serif; }
    .stApp {
        background:
          radial-gradient(circle at 15% 5%, rgba(0,190,255,.13), transparent 28%),
          radial-gradient(circle at 90% 15%, rgba(130,55,255,.12), transparent 30%),
          linear-gradient(145deg, #07111e 0%, #0b1728 55%, #10152a 100%);
        color: #eaf5ff;
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #081321, #101b30);
        border-right: 1px solid rgba(0,220,255,.25);
    }
    h1, h2, h3 { color: #e9f8ff !important; }
    .hero {
        padding: 16px 20px; border: 1px solid rgba(0,220,255,.35);
        border-radius: 18px; margin-bottom: 14px;
        background: linear-gradient(110deg, rgba(0,180,255,.13), rgba(125,65,255,.12));
        box-shadow: 0 0 22px rgba(0,180,255,.08);
    }
    .hint {
        padding: 12px 15px; border-radius: 12px;
        background: rgba(0,170,220,.09);
        border: 1px solid rgba(0,210,255,.25);
        color: #d7efff; margin: 8px 0 14px 0;
    }
    .metricbox {
        background: rgba(9,25,44,.88); border: 1px solid rgba(0,200,255,.25);
        border-radius: 14px; padding: 12px 14px; text-align: center;
    }
    .metricnum { font-size: 1.45rem; font-weight: 700; color: #48ddff; }
    .metriclabel { color: #a9c5dc; font-size: .88rem; }
    div.stButton > button {
        border-radius: 10px; border: 1px solid #22cfff;
        background: linear-gradient(100deg, #087eae, #4a3ca5);
        color: white; font-weight: 600;
    }
    div.stButton > button:hover { border-color: #fff; color: white; }
    </style>
    """,
    unsafe_allow_html=True,
)

# -------------------- SESSION DATA --------------------
if "measured_features" not in st.session_state:
    st.session_state.measured_features = []
if "reference_features" not in st.session_state:
    st.session_state.reference_features = []

DEFAULT_LAT = 13.7563
DEFAULT_LON = 100.5018


# -------------------- GEOMETRY HELPERS --------------------
def normalize_features(value):
    """รับข้อมูลจาก streamlit-folium แล้วแปลงเป็นรายการ GeoJSON Feature"""
    if value is None:
        return None
    if isinstance(value, dict):
        if value.get("type") == "FeatureCollection":
            return value.get("features", [])
        if value.get("type") == "Feature":
            return [value]
        return None
    if isinstance(value, list):
        return [x for x in value if isinstance(x, dict) and x.get("type") == "Feature"]
    return None


def coords_from_geometry(geometry):
    if not isinstance(geometry, dict):
        return []
    gtype = geometry.get("type")
    coords = geometry.get("coordinates", [])
    if gtype == "Polygon":
        return coords[0] if coords else []
    if gtype == "MultiPolygon":
        return coords[0][0] if coords and coords[0] else []
    return []


def ring_area_m2(ring):
    """คำนวณพื้นที่วงแหวนโดยประมาณบนทรงกลม (หน่วยตารางเมตร)"""
    if not ring or len(ring) < 3:
        return 0.0
    radius = 6378137.0
    total = 0.0
    for i in range(len(ring)):
        lon1, lat1 = ring[i][0], ring[i][1]
        lon2, lat2 = ring[(i + 1) % len(ring)][0], ring[(i + 1) % len(ring)][1]
        total += math.radians(lon2 - lon1) * (
            2 + math.sin(math.radians(lat1)) + math.sin(math.radians(lat2))
        )
    return abs(total * radius * radius / 2.0)


def feature_area_m2(feature):
    geom = feature.get("geometry", {})
    gtype = geom.get("type")
    coords = geom.get("coordinates", [])
    if gtype == "Polygon":
        if not coords:
            return 0.0
        area = ring_area_m2(coords[0])
        for hole in coords[1:]:
            area -= ring_area_m2(hole)
        return max(0.0, area)
    if gtype == "MultiPolygon":
        total = 0.0
        for polygon in coords:
            if polygon:
                total += ring_area_m2(polygon[0])
                for hole in polygon[1:]:
                    total -= ring_area_m2(hole)
        return max(0.0, total)
    return 0.0


def meters_to_rai(area):
    rai = int(area // 1600)
    remaining = area - rai * 1600
    ngan = int(remaining // 400)
    wah = (remaining - ngan * 400) / 4
    return rai, ngan, wah


def format_area(area):
    rai, ngan, wah = meters_to_rai(area)
    return f"{rai} ไร่ {ngan} งาน {wah:.1f} ตร.วา"


def haversine_m(a, b):
    lon1, lat1 = a[0], a[1]
    lon2, lat2 = b[0], b[1]
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    x = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(x)))


def feature_perimeter_m(feature):
    ring = coords_from_geometry(feature.get("geometry", {}))
    if len(ring) < 2:
        return 0.0
    return sum(haversine_m(ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring)))


def total_area(features):
    return sum(feature_area_m2(f) for f in features)


def map_center(features):
    points = []
    for feature in features:
        geom = feature.get("geometry", {})
        gtype = geom.get("type")
        coords = geom.get("coordinates", [])
        if gtype == "Polygon" and coords:
            points.extend(coords[0])
        elif gtype == "MultiPolygon":
            for poly in coords:
                if poly:
                    points.extend(poly[0])
    if points:
        return (
            sum(p[1] for p in points) / len(points),
            sum(p[0] for p in points) / len(points),
        )
    return DEFAULT_LAT, DEFAULT_LON


def feature_collection(features):
    return {"type": "FeatureCollection", "features": features}


def add_feature_layer(map_obj, features, color, fill_color, name):
    if not features:
        return
    fg = folium.FeatureGroup(name=name, show=True)
    folium.GeoJson(
        feature_collection(features),
        name=name,
        style_function=lambda _x: {
            "color": color,
            "weight": 3,
            "opacity": 1,
            "fillColor": fill_color,
            "fillOpacity": 0.13,
        },
        highlight_function=lambda _x: {"weight": 5, "color": "#ffffff"},
    ).add_to(fg)
    fg.add_to(map_obj)


def make_map(center, zoom=18, measured=None, reference=None, draw_mode="measure"):
    m = folium.Map(
        location=center,
        zoom_start=zoom,
        tiles=None,
        control_scale=True,
        prefer_canvas=True,
    )
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics, and the GIS User Community",
        name="ภาพดาวเทียม",
        overlay=False,
        control=True,
    ).add_to(m)
    folium.TileLayer(
        "OpenStreetMap",
        name="แผนที่ถนน",
        overlay=False,
        control=True,
    ).add_to(m)

    if measured:
        add_feature_layer(m, measured, "#00eaff", "#00bfff", "พื้นที่ที่วัดเอง")
    if reference:
        add_feature_layer(m, reference, "#ff3030", "#ff3030", "เส้นอ้างอิงสีแดง")

    if draw_mode == "measure":
        Draw(
            export=False,
            position="topleft",
            draw_options={
                "polyline": False,
                "polygon": {
                    "allowIntersection": False,
                    "showArea": True,
                    "shapeOptions": {"color": "#00eaff", "weight": 3, "fillColor": "#00bfff"},
                },
                "rectangle": False,
                "circle": False,
                "circlemarker": False,
                "marker": False,
            },
            edit_options={"edit": True, "remove": True},
        ).add_to(m)
    elif draw_mode == "reference":
        Draw(
            export=False,
            position="topleft",
            draw_options={
                "polyline": {"shapeOptions": {"color": "#ff3030", "weight": 4}},
                "polygon": {
                    "allowIntersection": False,
                    "showArea": True,
                    "shapeOptions": {"color": "#ff3030", "weight": 3, "fillColor": "#ff3030"},
                },
                "rectangle": False,
                "circle": False,
                "circlemarker": False,
                "marker": False,
            },
            edit_options={"edit": True, "remove": True},
        ).add_to(m)
    Fullscreen(position="topright").add_to(m)
    folium.LayerControl(collapsed=True).add_to(m)
    return m


def capture_map(map_key, features_key, center, draw_mode, measured=None, reference=None):
    fmap = make_map(
        center=center,
        measured=measured,
        reference=reference,
        draw_mode=draw_mode,
    )
    result = st_folium(
        fmap,
        height=610,
        use_container_width=True,
        returned_objects=["all_drawings"],
        key=map_key,
    )
    incoming = normalize_features(result.get("all_drawings") if result else None)
    # streamlit-folium returns None before map interaction; do not overwrite saved geometry.
    if incoming:
        st.session_state[features_key] = incoming


def show_download(features, filename):
    if features:
        data = json.dumps(feature_collection(features), ensure_ascii=False, indent=2)
        st.download_button(
            "⬇️ ดาวน์โหลดข้อมูลสำรอง GeoJSON",
            data=data.encode("utf-8"),
            file_name=filename,
            mime="application/geo+json",
            use_container_width=True,
        )


def show_area_summary(features):
    area = total_area(features)
    perimeter = sum(feature_perimeter_m(f) for f in features)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            f'<div class="metricbox"><div class="metricnum">{len(features)}</div><div class="metriclabel">รูปแปลงที่บันทึก</div></div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f'<div class="metricbox"><div class="metricnum">{format_area(area)}</div><div class="metriclabel">พื้นที่รวมโดยประมาณ</div></div>',
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f'<div class="metricbox"><div class="metricnum">{perimeter:,.1f} ม.</div><div class="metriclabel">ความยาวรอบรูปโดยประมาณ</div></div>',
            unsafe_allow_html=True,
        )


# -------------------- HEADER --------------------
with st.sidebar:
    if LOGO_PATH.exists():
        st.image(str(LOGO_PATH), use_container_width=True)
    st.markdown("## 🛰️ MON101")
    st.caption("GALAXY PARCEL • LAND SHAPE TOOL")
    page = st.radio(
        "เลือกหน้าทำงาน",
        ["📐 วัดพื้นที่", "🔴 เส้นแดงอ้างอิง", "🧭 เปรียบเทียบรูปทรง"],
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown("### 📍 จุดเริ่มต้นแผนที่")
    start_lat = st.number_input("ละติจูด", value=DEFAULT_LAT, format="%.6f")
    start_lon = st.number_input("ลองจิจูด", value=DEFAULT_LON, format="%.6f")
    st.caption("แผนที่จะเปิดบริเวณกรุงเทพฯ เป็นค่าเริ่มต้น สามารถเลื่อนและซูมไปยังที่ดินของคุณได้")


st.markdown(
    """
    <div class="hero">
      <h1 style="margin:0;">🛰️ MON101 GALAXY PARCEL</h1>
      <div style="color:#9edfff;">SATELLITE • PARCEL MEASUREMENT • SHAPE COMPARISON</div>
    </div>
    """,
    unsafe_allow_html=True,
)

center_default = (float(start_lat), float(start_lon))

# -------------------- PAGE 1: MEASURE --------------------
if page == "📐 วัดพื้นที่":
    st.subheader("📐 วัดขอบเขตแปลงของคุณ")
    st.markdown(
        '<div class="hint">วิธีใช้: ซูมไปยังที่ดิน → กดเครื่องมือรูปหลายเหลี่ยมบนแผนที่ → แตะตามมุมแปลงทีละจุด → ดับเบิลแตะจุดสุดท้ายเพื่อปิดรูปแปลง</div>',
        unsafe_allow_html=True,
    )
    capture_map(
        "measure_map",
        "measured_features",
        map_center(st.session_state.measured_features) if st.session_state.measured_features else center_default,
        "measure",
        measured=st.session_state.measured_features,
    )
    show_area_summary(st.session_state.measured_features)
    col1, col2 = st.columns([1, 1])
    with col1:
        show_download(st.session_state.measured_features, "mon101_measured_parcels.geojson")
    with col2:
        if st.button("🗑️ ล้างพื้นที่ที่วัดทั้งหมด", use_container_width=True):
            st.session_state.measured_features = []
            st.rerun()
    st.caption("พื้นที่คำนวณจากพิกัดบนแผนที่ เป็นค่าประมาณสำหรับใช้อ้างอิง ไม่ใช่ผลรังวัดทางกฎหมาย")


# -------------------- PAGE 2: RED REFERENCE --------------------
elif page == "🔴 เส้นแดงอ้างอิง":
    st.subheader("🔴 วาดแนวแบ่งแปลงอ้างอิง")
    st.markdown(
        """
        <div class="hint">
        หน้านี้ใช้วาดเส้นสีแดงตามแนวคันนา ถนน ร่องสวน หรือขอบแปลงที่มองเห็นบนภาพดาวเทียม
        โดยแยกจากหน้าวัดพื้นที่ เพื่อไม่ให้เส้นอ้างอิงปะปนกับรูปแปลงของคุณ
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.warning(
        "ข้อจำกัด: แอปเวอร์ชันนี้ยังไม่สามารถรู้แนวแบ่งที่ดินจากภาพดาวเทียมโดยอัตโนมัติ "
        "คุณต้องลากเส้นแดงตามร่องรอยที่มองเห็นเอง เส้นนี้เป็นเพียงแนวอ้างอิง ไม่ใช่แนวเขตโฉนด"
    )
    capture_map(
        "reference_map",
        "reference_features",
        map_center(st.session_state.reference_features) if st.session_state.reference_features else center_default,
        "reference",
        reference=st.session_state.reference_features,
    )
    st.markdown(f"**จำนวนแนว/รูปอ้างอิงที่วาดไว้:** {len(st.session_state.reference_features)}")
    col1, col2 = st.columns(2)
    with col1:
        show_download(st.session_state.reference_features, "mon101_red_reference.geojson")
    with col2:
        if st.button("🗑️ ล้างเส้นแดงทั้งหมด", use_container_width=True):
            st.session_state.reference_features = []
            st.rerun()


# -------------------- PAGE 3: COMPARE --------------------
else:
    st.subheader("🧭 เปรียบเทียบรูปทรงแปลง")
    st.markdown(
        '<div class="hint">สีฟ้า = ขอบเขตที่คุณวัดเอง • สีแดง = แนวอ้างอิงที่คุณวาดไว้ เลื่อนและซูมดูว่ารูปทรงทั้งสองใกล้เคียงกันหรือไม่</div>',
        unsafe_allow_html=True,
    )
    measured = st.session_state.measured_features
    reference = st.session_state.reference_features
    if not measured:
        st.info("ยังไม่มีพื้นที่ที่วัดไว้ กรุณาไปวาดในหน้า 📐 วัดพื้นที่ ก่อนครับ")
    if not reference:
        st.info("ยังไม่มีเส้นแดงอ้างอิง กรุณาไปวาดในหน้า 🔴 เส้นแดงอ้างอิง ก่อนครับ")

    combined = measured + reference
    center = map_center(combined) if combined else center_default
    compare_map = make_map(
        center=center,
        measured=measured,
        reference=reference,
        draw_mode="none",
    )
    st_folium(
        compare_map,
        height=650,
        use_container_width=True,
        returned_objects=[],
        key="compare_map",
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("พื้นที่วัดเอง", format_area(total_area(measured)))
    with c2:
        st.metric("พื้นที่รูปอ้างอิง", format_area(total_area(reference)))
    with c3:
        if measured and reference and total_area(reference) > 0:
            diff = abs(total_area(measured) - total_area(reference))
            st.metric("ผลต่างพื้นที่", f"{diff:,.1f} ตร.ม.")
        else:
            st.metric("ผลต่างพื้นที่", "—")

    st.caption(
        "การเทียบพื้นที่เป็นเพียงตัวช่วยดูความใกล้เคียงของรูปทรงและขนาด "
        "ไม่สามารถยืนยันกรรมสิทธิ์หรือแนวเขตตามกฎหมายได้"
    )


st.divider()
st.caption(
    "MON101 GALAXY PARCEL • ใช้ภาพดาวเทียม Esri ผ่านอินเทอร์เน็ต • "
    "ข้อมูลที่วาดเก็บใน session ของเบราว์เซอร์ขณะใช้งาน ควรดาวน์โหลด GeoJSON สำรองก่อนปิดหน้าแอป")
    
