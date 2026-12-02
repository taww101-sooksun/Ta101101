import streamlit as st
import streamlit.components.v1 as components
import folium
from streamlit_folium import st_folium
from folium.plugins import Draw
from pathlib import Path
import json
import math
import base64
import mimetypes

# =====================================================
# MON101 GALAXY PARCEL
# =====================================================

APP_DIR = Path(__file__).resolve().parent
LOGO = APP_DIR / "logo1.jpg"

st.set_page_config(
    page_title="MON101 GALAXY PARCEL",
    page_icon="🌌",
    layout="wide"
)

# =====================================================
# STYLE
# =====================================================

st.markdown("""
<style>
.stApp {
    background: #050b19;
    color: #eaf7ff;
}
[data-testid="stHeader"] {
    background: transparent;
}
[data-testid="stSidebar"] {
    background: #08152b;
    border-right: 1px solid #087dba;
}
.block-container {
    padding-top: 0.5rem;
    padding-bottom: 1rem;
    max-width: 100%;
}
h1,h2,h3 {
    color: #55eaff !important;
    text-shadow: 0 0 10px #007cff;
}
.stButton button {
    background: linear-gradient(135deg,#092d58,#101b42);
    color: white;
    border: 1px solid #00dfff;
    border-radius: 10px;
    font-weight: bold;
}
.stButton button:hover {
    border-color: white;
    box-shadow: 0 0 12px #00dfff;
}
[data-testid="stMetric"] {
    background: #0b1930;
    border: 1px solid #15527e;
    border-radius: 12px;
    padding: 10px;
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# SESSION STATE
# =====================================================

defaults = {
    "my_points": [],
    "my_area": 0.0,
    "parcel_geojson": None,
    "show_my_shape": True,
    "map_center": [13.7563, 100.5018],
    "map_zoom": 17,
    "last_drawing": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# =====================================================
# HEADER
# =====================================================

if LOGO.exists():
    logo_data = base64.b64encode(
        LOGO.read_bytes()
    ).decode()

    logo_html = f"""
    <img src="data:image/jpeg;base64,{logo_data}"
    style="width:75px;height:75px;object-fit:contain;
    border-radius:50%;border:2px solid #00eaff;
    box-shadow:0 0 18px #00bfff;">
    """
else:
    logo_html = "<div style='font-size:55px'>🌌</div>"

st.markdown(f"""
<div style="
display:flex;align-items:center;gap:15px;
padding:12px;background:linear-gradient(90deg,#06152d,#102a50,#071020);
border:1px solid #12649b;border-radius:15px;margin-bottom:12px;">
{logo_html}
<div>
<div style="font-size:25px;font-weight:900;color:#65f5ff;
letter-spacing:2px;">MON101 GALAXY PARCEL</div>
<div style="color:#b4dfff;font-size:12px;">
SATELLITE • LAND MEASUREMENT • PARCEL SYSTEM
</div>
</div>
</div>
""", unsafe_allow_html=True)

# =====================================================
# AREA CALCULATION
# =====================================================

def calculate_area(points):
    if len(points) < 3:
        return 0.0

    radius = 6378137
    total = 0

    for i in range(len(points)):
        lat1, lon1 = points[i]
        lat2, lon2 = points[(i + 1) % len(points)]

        lat1 = math.radians(lat1)
        lat2 = math.radians(lat2)
        lon1 = math.radians(lon1)
        lon2 = math.radians(lon2)

        total += (lon2 - lon1) * (
            2 + math.sin(lat1) + math.sin(lat2)
        )

    return abs(total * radius * radius / 2)


def area_text(sqm):
    rai = int(sqm // 1600)
    ngan = int((sqm % 1600) // 400)
    wah = (sqm % 400) / 4

    return f"{rai} ไร่ {ngan} งาน {wah:.2f} ตารางวา"


# =====================================================
# MAP BASE
# =====================================================

def make_map(center=None, zoom=None):

    center = center or st.session_state.map_center
    zoom = zoom or st.session_state.map_zoom

    m = folium.Map(
        location=center,
        zoom_start=zoom,
        tiles=None,
        control_scale=True
    )

    folium.TileLayer(
        tiles=(
            "https://server.arcgisonline.com/"
            "ArcGIS/rest/services/World_Imagery/"
            "MapServer/tile/{z}/{y}/{x}"
        ),
        attr="Tiles © Esri",
        name="Satellite",
        overlay=False
    ).add_to(m)

    folium.TileLayer(
        "OpenStreetMap",
        name="แผนที่ถนน",
        overlay=False
    ).add_to(m)

    return m


# =====================================================
# DRAW MY AREA
# =====================================================

def draw_my_area(m):

    points = st.session_state.my_points

    if len(points) >= 3:

        folium.Polygon(
            locations=points,
            color="#00dfff",
            weight=4,
            fill=True,
            fill_color="#008cff",
            fill_opacity=0.20,
            tooltip="พื้นที่ที่เราวัดเอง"
        ).add_to(m)

    for i, point in enumerate(points):

        folium.Marker(
            point,
            tooltip=f"หมุด {i+1}",
            icon=folium.Icon(
                color="blue",
                icon="map-marker"
            )
        ).add_to(m)


# =====================================================
# DRAW RED PARCEL BOUNDARIES
# =====================================================

def draw_red_parcels(m):

    geo = st.session_state.parcel_geojson

    if geo:

        folium.GeoJson(
            geo,
            name="แนวเขตแปลงที่ดิน",
            style_function=lambda feature: {
                "color": "#ff2020",
                "weight": 2,
                "fillColor": "#ff2020",
                "fillOpacity": 0.04
            },
            tooltip=folium.GeoJsonTooltip(
                fields=[],
                aliases=[]
            ) if False else None
        ).add_to(m)

    folium.LayerControl().add_to(m)


# =====================================================
# SIDEBAR
# =====================================================

st.sidebar.markdown("## 🌌 GALAXY MENU")

page = st.sidebar.radio(
    "เลือกหน้าการทำงาน",
    [
        "🏠 หน้าหลัก",
        "🔵 วัดพื้นที่ของเรา",
        "🔴 แผนที่แนวเขตที่ดิน",
        "⚖️ เปรียบเทียบรูปทรง",
        "🎵 เครื่องเล่นเพลง",
        "💰 คำนวณค่าบริการ",
        "📖 คู่มือ"
    ]
)

# =====================================================
# HOME
# =====================================================

if page == "🏠 หน้าหลัก":

    st.title("🌌 MON101 GALAXY PARCEL")

    st.markdown("""
    ### ระบบวัดพื้นที่และเปรียบเทียบรูปแปลง

    🔵 วัดพื้นที่ของเรา

    🔴 ดูเส้นแบ่งแปลงที่ดิน

    ⚖️ เปรียบเทียบรูปทรงระหว่างพื้นที่ที่วัดกับข้อมูลแนวเขต
    """)

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "หมุดที่วัดไว้",
        len(st.session_state.my_points)
    )

    c2.metric(
        "พื้นที่ที่วัด",
        f"{st.session_state.my_area:.2f} ตร.ม."
    )

    c3.metric(
        "ข้อมูลแนวเขต",
        "พร้อมใช้งาน" if st.session_state.parcel_geojson
        else "ยังไม่ได้นำเข้า"
    )

# =====================================================
# PAGE 1: MEASUREMENT
# =====================================================

elif page == "🔵 วัดพื้นที่ของเรา":

    st.title("🔵 วัดพื้นที่ของเรา")

    st.caption(
        "แตะบนแผนที่เพื่อวาดพื้นที่ และใช้เครื่องมือแก้ไขรูปทรง"
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("↩ ล้างพื้นที่ที่วัด"):
            st.session_state.my_points = []
            st.session_state.my_area = 0
            st.rerun()

    with col2:
        if st.button("💾 บันทึกพื้นที่"):
            st.session_state.my_area = calculate_area(
                st.session_state.my_points
            )
            st.success("บันทึกพื้นที่ในเซสชันนี้แล้ว")

    with col3:
        st.metric(
            "พื้นที่",
            area_text(
                calculate_area(st.session_state.my_points)
            )
        )

    m = make_map()

    # วาดรูปทรงเดิม
    draw_my_area(m)

    # เครื่องมือวาดและแก้ไข
    Draw(
        export=True,
        draw_options={
            "polyline": False,
            "rectangle": False,
            "circle": False,
            "circlemarker": False,
            "marker": True,
            "polygon": True
        },
        edit_options={
            "edit": True,
            "remove": True
        }
    ).add_to(m)

    result = st_folium(
        m,
        height=680,
        use_container_width=True,
        key="measurement_map",
        returned_objects=[
            "last_active_drawing",
            "center",
            "zoom"
        ]
    )

    if result:

        if result.get("center"):
            st.session_state.map_center = [
                result["center"]["lat"],
                result["center"]["lng"]
            ]

        if result.get("zoom"):
            st.session_state.map_zoom = result["zoom"]

        drawing = result.get("last_active_drawing")

        if drawing and drawing != st.session_state.last_drawing:

            st.session_state.last_drawing = drawing

            geometry = drawing.get("geometry", {})
            coords = geometry.get("coordinates", [])

            if geometry.get("type") == "Polygon" and coords:

                # GeoJSON = [longitude, latitude]
                ring = coords[0]

                st.session_state.my_points = [
                    [p[1], p[0]] for p in ring[:-1]
                ]

            elif geometry.get("type") == "Point" and coords:

                st.session_state.my_points.append(
                    [coords[1], coords[0]]
                )

            st.session_state.my_area = calculate_area(
                st.session_state.my_points
            )

            st.rerun()

    sqm = calculate_area(st.session_state.my_points)

    st.session_state.my_area = sqm

    st.success(
        f"พื้นที่ปัจจุบัน: {area_text(sqm)}"
    )

    if len(st.session_state.my_points) >= 3:

        export_data = {
            "type": "Feature",
            "properties": {
                "name": "MON101 พื้นที่ที่วัดเอง",
                "area_sqm": sqm
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [[
                    [p[1], p[0]]
                    for p in st.session_state.my_points
                ] + [[
                    st.session_state.my_points[0][1],
                    st.session_state.my_points[0][0]
                ]]]
            }
        }

        st.download_button(
            "⬇ ดาวน์โหลดพื้นที่ของเรา (GeoJSON)",
            data=json.dumps(
                export_data,
                ensure_ascii=False
            ),
            file_name="MON101_MY_PARCEL.geojson",
            mime="application/geo+json"
        )

# =====================================================
# PAGE 2: RED PARCEL MAP
# =====================================================

elif page == "🔴 แผนที่แนวเขตที่ดิน":

    st.title("🔴 แผนที่แนวเขตที่ดิน")

    st.info(
        "หน้านี้แยกจากหน้าวัดพื้นที่ ใช้แสดงเส้นแนวเขตจากข้อมูลแปลงที่นำเข้า"
    )

    uploaded = st.file_uploader(
        "นำเข้าข้อมูลแนวเขต GeoJSON",
        type=["geojson", "json"],
        key="parcel_upload"
    )

    if uploaded:

        try:
            geo = json.loads(
                uploaded.getvalue().decode("utf-8")
            )

            if geo.get("type") not in [
                "FeatureCollection",
                "Feature"
            ]:
                st.error("รูปแบบ GeoJSON ไม่ถูกต้อง")
            else:
                st.session_state.parcel_geojson = geo
                st.success("นำเข้าข้อมูลแนวเขตเรียบร้อย")

        except Exception as e:
            st.error(f"อ่านไฟล์ไม่สำเร็จ: {e}")

    st.checkbox(
        "แสดงพื้นที่ที่เราวัดไว้ทับบนแผนที่",
        key="show_my_shape"
    )

    m = make_map()

    draw_red_parcels(m)

    if st.session_state.show_my_shape:
        draw_my_area(m)

    st_folium(
        m,
        height=680,
        use_container_width=True,
        key="boundary_map"
    )

    if not st.session_state.parcel_geojson:

        st.warning(
            "ยังไม่มีข้อมูลแนวเขตจริง จึงยังไม่แสดงเส้นสีแดง"
        )

        st.markdown(
            "ข้อมูลแนวเขตต้องมาจากชุดข้อมูลที่ได้รับอนุญาต "
            "หรือไฟล์ GeoJSON ที่มีแหล่งที่มาชัดเจน"
        )

# =====================================================
# PAGE 3: COMPARE
# =====================================================

elif page == "⚖️ เปรียบเทียบรูปทรง":

    st.title("⚖️ เปรียบเทียบรูปทรง")

    if not st.session_state.parcel_geojson:

        st.warning(
            "กรุณานำเข้าข้อมูลแนวเขตในหน้าแผนที่แนวเขตก่อน"
        )

    elif len(st.session_state.my_points) < 3:

        st.warning(
            "กรุณาวาดพื้นที่อย่างน้อย 3 จุดในหน้าวัดพื้นที่ก่อน"
        )

    else:

        m = make_map()

        draw_red_parcels(m)
        draw_my_area(m)

        st_folium(
            m,
            height=680,
            use_container_width=True,
            key="compare_map"
        )

        st.success(
            "สีแดง = ข้อมูลแนวเขตที่นำเข้า | สีน้ำเงิน = พื้นที่ที่เราวัด"
        )

        st.metric(
            "พื้นที่ที่เราวัด",
            area_text(
                calculate_area(st.session_state.my_points)
            )
        )

        st.caption(
            "การเปรียบเทียบนี้เป็นการดูรูปทรงบนแผนที่ "
            "ไม่ใช่การรับรองแนวเขตกรรมสิทธิ์"
        )

# =====================================================
# MUSIC
# =====================================================

elif page == "🎵 เครื่องเล่นเพลง":

    st.title("🎵 MON101 GALAXY MUSIC")

    songs = sorted([
        p for p in APP_DIR.iterdir()
        if p.suffix.lower() in [
            ".mp3", ".wav", ".ogg", ".m4a", ".aac"
        ]
    ])

    if not songs:

        st.warning(
            "ไม่พบไฟล์เพลงในโฟลเดอร์เดียวกับ Ta_app.py"
        )

    else:

        names = [p.name for p in songs]

        selected = st.selectbox(
            "เลือกเพลง",
            names
        )

        song = songs[names.index(selected)]

        st.audio(
            str(song),
            format="audio/mpeg"
        )

        st.markdown("### รายชื่อเพลง")

        for i, p in enumerate(songs):
            st.write(f"{i+1}. {p.name}")

# =====================================================
# SERVICE
# =====================================================

elif page == "💰 คำนวณค่าบริการ":

    st.title("💰 คำนวณค่าบริการ")

    rai = st.number_input(
        "ไร่",
        min_value=0,
        step=1
    )

    ngan = st.number_input(
        "งาน",
        min_value=0,
        max_value=3,
        step=1
    )

    wah = st.number_input(
        "ตารางวา",
        min_value=0.0,
        max_value=399.0
    )

    price = st.number_input(
        "ราคาต่อไร่",
        min_value=0.0,
        value=250.0
    )

    total = rai + ngan / 4 + wah / 400

    st.metric(
        "พื้นที่รวม",
        f"{total:.4f} ไร่"
    )

    st.metric(
        "ค่าบริการ",
        f"{total * price:,.2f} บาท"
    )

# =====================================================
# GUIDE
# =====================================================

elif page == "📖 คู่มือ":

    st.title("📖 คู่มือ MON101")

    st.markdown("""
    **1. วัดพื้นที่ของเรา**

    เปิดหน้าวัดพื้นที่ แล้วใช้เครื่องมือวาดรูปหลายเหลี่ยม
    เพื่อสร้างขอบเขตพื้นที่

    **2. บันทึกพื้นที่**

    ดาวน์โหลด GeoJSON เพื่อเก็บสำรองข้อมูล

    **3. แผนที่แนวเขต**

    นำเข้าไฟล์ GeoJSON ของแนวเขตที่ดิน

    **4. เปรียบเทียบ**

    เปิดหน้าเปรียบเทียบเพื่อดูเส้นแดงและเส้นน้ำเงินบนแผนที่เดียวกัน

    **ข้อควรทราบ**

    พื้นที่คำนวณจากแผนที่เป็นค่าประมาณ
    ไม่ใช่เอกสารรับรองแนวเขตทางกฎหมาย
    """)
