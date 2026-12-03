# -*- coding: utf-8 -*-
"""
MON101 GALAXY PARCEL
แอปวัดพื้นที่และเปรียบเทียบรูปทรงแปลงแบบคร่าว ๆ
หมายเหตุ: เส้นแดงเป็นเส้นอ้างอิงที่ผู้ใช้สร้าง/ปรับจากภาพดาวเทียม ไม่ใช่แนวเขตโฉนด
"""
from pathlib import Path
import json
import math
import base64
import mimetypes
import streamlit.components.v1 as components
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

def build_map(center=(13.7563, 100.5018), zoom=17, mode="measure", fill_opacity=0.10):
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
                            "shapeOptions": {"color": color, "weight": 4, "fillOpacity": fill_opacity}}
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
    "🎵 เครื่องเล่นเพลง",
    "📖 คู่มือการใช้งาน",
]
page = st.radio("เมนูหลัก", pages, horizontal=True, label_visibility="collapsed")

if page == "🛰️ วัดพื้นที่แปลงนา":
    st.subheader("วัดพื้นที่แปลงของเรา")
    st.markdown('<div class="small-note">แตะเครื่องมือรูปหลายเหลี่ยมบนแผนที่ แล้วแตะจุดรอบแปลงให้ครบ จากนั้นดับเบิลคลิกจุดสุดท้ายเพื่อปิดรูป</div>', unsafe_allow_html=True)
    opacity_pct = st.slider("ความโปร่งใสของพื้นที่ที่ระบายสี", 0, 100, 10, 5, help="ปรับให้เห็นคันนาและพื้นผิวดาวเทียมด้านล่างชัดขึ้น")
    fill_opacity = opacity_pct / 100
    m = build_map(mode="measure", fill_opacity=fill_opacity)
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

    st.markdown("### 💰 ประมาณค่าบริการแปลงนี้")
    area_m2 = feature_area_m2(st.session_state.measured) if st.session_state.measured else 0.0
    area_rai = area_m2 / 1600
    st.caption(f"พื้นที่ที่ใช้คำนวณ: {area_rai:.4f} ไร่ ({rai_text(area_m2) if area_m2 else 'ยังไม่ได้วัดพื้นที่'})")
    p1, p2 = st.columns(2)
    with p1:
        plow_rate = st.number_input("ค่าไถนา (บาท / ไร่)", min_value=0.0, value=250.0, step=10.0, key="plow_rate")
    with p2:
        till_rate = st.number_input("ค่าปั่นดิน (บาท / ไร่)", min_value=0.0, value=350.0, step=10.0, key="till_rate")
    do_plow = st.checkbox("คิดค่าไถนา", value=True)
    do_till = st.checkbox("คิดค่าปั่นดิน", value=True)
    plow_total = area_rai * plow_rate if do_plow else 0.0
    till_total = area_rai * till_rate if do_till else 0.0
    totals = st.columns(3)
    totals[0].metric("รวมค่าไถนา", f"{plow_total:,.2f} บาท")
    totals[1].metric("รวมค่าปั่นดิน", f"{till_total:,.2f} บาท")
    totals[2].metric("ยอดรวมทั้งหมด", f"{plow_total+till_total:,.2f} บาท")
    st.caption("สามารถเปลี่ยนอัตราค่าบริการต่อไร่ได้เองตามราคาที่ตกลงกัน")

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

elif page == "🎵 เครื่องเล่นเพลง":
    st.subheader("🎵 เครื่องเล่นเพลงจากโฟลเดอร์เดียวกับ Ta_app.py")
    music_ext = {".mp3", ".wav", ".ogg", ".m4a", ".aac", ".flac"}
    songs = sorted([p for p in APP_DIR.iterdir() if p.is_file() and p.suffix.lower() in music_ext], key=lambda p: p.name.lower())
    if not songs:
        st.info("ยังไม่พบไฟล์เพลง ให้นำไฟล์เพลงมาใส่ไว้ในโฟลเดอร์เดียวกับ Ta_app.py แล้วรีเฟรชแอป")
    else:
        st.write(f"พบเพลง {len(songs)} เพลง")
        selected = st.selectbox("เลือกเพลงเริ่มต้น", options=range(len(songs)), format_func=lambda i: songs[i].name)
        playlist = []
        total_bytes = 0
        for song in songs:
            raw = song.read_bytes()
            total_bytes += len(raw)
            mime = mimetypes.guess_type(song.name)[0] or "audio/mpeg"
            playlist.append({"name": song.name, "src": "data:" + mime + ";base64," + base64.b64encode(raw).decode("ascii")})
        if total_bytes > 18 * 1024 * 1024:
            st.warning("ไฟล์เพลงรวมมีขนาดใหญ่ อาจทำให้หน้าเพลงโหลดช้า แนะนำให้ลดขนาดไฟล์หรือแบ่งเพลงเป็นชุด")
        payload = json.dumps(playlist, ensure_ascii=False).replace("</", "<\\/")
        html = r'''<!doctype html><html><head><meta charset="utf-8"><style>
        body{margin:0;background:#0b1725;color:#eaf6ff;font-family:Arial,sans-serif}.box{padding:15px;border:1px solid #29445e;border-radius:14px;background:linear-gradient(135deg,#13283d,#09111d)}
        .title{font-size:18px;font-weight:bold;margin-bottom:12px}.now{margin:10px 0;color:#7deaff;overflow-wrap:anywhere}audio{width:100%}button,select{background:#17334b;color:#fff;border:1px solid #3c6687;border-radius:8px;padding:8px 12px;margin:5px 4px 5px 0}.hint{color:#9db4c9;font-size:12px}
        </style></head><body><div class="box"><div class="title">MON101 • CONTINUOUS MUSIC PLAYER</div><div id="now" class="now">เตรียมรายการเพลง...</div><audio id="audio" controls preload="metadata"></audio><br><button id="prev">⏮ ก่อนหน้า</button><button id="play">▶ เล่น</button><button id="next">ถัดไป ⏭</button><label><input type="checkbox" id="loop"> วนซ้ำทั้งรายการ</label><select id="list"></select><div class="hint">เพลงถัดไปจะเล่นอัตโนมัติเมื่อเพลงจบ • มือถืออาจต้องกดเล่นครั้งแรก</div></div>
        <script>const songs=__PLAYLIST__;let idx=__START__;const audio=document.getElementById('audio'),now=document.getElementById('now'),list=document.getElementById('list');songs.forEach((s,i)=>{let o=document.createElement('option');o.value=i;o.textContent=(i+1)+'. '+s.name;list.appendChild(o)});
        function load(i,autoplay){idx=(i+songs.length)%songs.length;audio.src=songs[idx].src;now.textContent='กำลังเลือก: '+songs[idx].name;list.value=idx;if(autoplay){audio.play().catch(()=>{now.textContent='พร้อมเล่น: '+songs[idx].name+' — กดเล่นอีกครั้ง'})}}
        audio.addEventListener('ended',()=>{if(idx===songs.length-1&&!document.getElementById('loop').checked){now.textContent='เล่นครบทุกเพลงแล้ว';return}load(idx+1,true)});
        document.getElementById('prev').onclick=()=>load(idx-1,true);document.getElementById('next').onclick=()=>load(idx+1,true);document.getElementById('play').onclick=()=>audio.play();list.onchange=()=>load(Number(list.value),true);load(idx,false);</script></body></html>'''
        html = html.replace("__PLAYLIST__", payload).replace("__START__", str(selected))
        components.html(html, height=250, scrolling=False)
        st.caption("เบราว์เซอร์มือถืออาจบล็อกการเล่นอัตโนมัติครั้งแรก ต้องแตะเล่นหนึ่งครั้งก่อน เพลงถัดไปจึงจะเล่นต่อเอง")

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

    **4. เครื่องเล่นเพลง**
    - ใส่ไฟล์เพลงไว้โฟลเดอร์เดียวกับ Ta_app.py รองรับ MP3, WAV, OGG, M4A, AAC และ FLAC
    - กดเล่นครั้งแรก แล้วเพลงถัดไปจะเล่นต่ออัตโนมัติเมื่อเพลงจบ

    **5. คำนวณค่าบริการ**
    - ใส่ค่าไถนาและค่าปั่นดินเป็นบาทต่อไร่ได้เอง ระบบคูณพื้นที่และรวมยอดให้

    **ข้อจำกัดสำคัญ**
    - แอปนี้ไม่มีฐานข้อมูลแนวเขตที่ดิน และไม่ยืนยันเจ้าของหรือเลขโฉนด
    - ภาพดาวเทียมทั่วไปไม่ได้บอกแนวเขตกรรมสิทธิ์อย่างแน่นอน
    - ข้อมูลที่วาดเก็บในเซสชันของ Streamlit เท่านั้น หากปิด/รีสตาร์ตแอปอาจหาย ควรดาวน์โหลด GeoJSON เก็บไว้
    """)
st.markdown("---")
st.caption("MON101 GALAXY PARCEL • เครื่องมือช่วยวัดและเปรียบเทียบเบื้องต้นเท่านั้น")
