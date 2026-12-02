import streamlit as st
import streamlit.components.v1 as components

from pathlib import Path
import json
import base64
import mimetypes
import html
import math
from datetime import datetime


# =========================================================
# MON101 GALAXY PARCEL
# =========================================================

APP_DIR = Path(__file__).resolve().parent

LOGO_FILE = APP_DIR / "logo1.jpg"
GEOJSON_FILE = APP_DIR / "parcels.geojson"

st.set_page_config(
    page_title="MON101 GALAXY PARCEL",
    page_icon="🌌",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =========================================================
# STYLE
# =========================================================

st.markdown("""
<style>

html, body, [data-testid="stAppViewContainer"] {
    background: #050916;
    color: #eaf7ff;
}

[data-testid="stHeader"] {
    background: transparent;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#08152d,#030711);
    border-right: 1px solid #164b83;
}

.block-container {
    padding-top: 0.6rem;
    padding-bottom: 0.5rem;
    max-width: 100%;
}

h1, h2, h3 {
    color: #5eeeff !important;
    text-shadow: 0 0 12px #007bff;
}

.stButton > button {
    width: 100%;
    border-radius: 12px;
    border: 1px solid #00d9ff;
    background: linear-gradient(135deg,#092a52,#101c40);
    color: white;
    font-weight: bold;
}

.stButton > button:hover {
    border-color: #fff;
    box-shadow: 0 0 15px #00d9ff;
    color: #fff;
}

[data-testid="stMetric"] {
    background: #0a1930;
    padding: 12px;
    border: 1px solid #174d7c;
    border-radius: 12px;
}

footer {
    visibility: hidden;
}

#MainMenu {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# LOGO
# =========================================================

def get_logo_html():

    if LOGO_FILE.exists():

        data = base64.b64encode(
            LOGO_FILE.read_bytes()
        ).decode("utf-8")

        return f"""
        <img src="data:image/jpeg;base64,{data}"
        style="
        width:75px;
        height:75px;
        object-fit:contain;
        border-radius:50%;
        border:2px solid #00eaff;
        box-shadow:0 0 18px #00bfff;
        ">
        """

    return """
    <div style="
    width:75px;height:75px;
    border-radius:50%;
    border:2px solid #00eaff;
    display:flex;
    align-items:center;
    justify-content:center;
    font-size:32px;
    box-shadow:0 0 18px #00bfff;">
    🌌
    </div>
    """


st.markdown(f"""
<div style="
display:flex;
align-items:center;
gap:15px;
padding:10px;
margin-bottom:10px;
background:linear-gradient(90deg,#06152d,#102a50,#071020);
border:1px solid #12649b;
border-radius:15px;
">
{get_logo_html()}
<div>
<div style="
font-size:25px;
font-weight:900;
letter-spacing:2px;
color:#65f5ff;
text-shadow:0 0 15px #00cfff;">
MON101 GALAXY PARCEL
</div>
<div style="color:#b4dfff;font-size:12px;">
SATELLITE • LAND MEASUREMENT • PARCEL SYSTEM
</div>
</div>
</div>
""", unsafe_allow_html=True)


# =========================================================
# SIDEBAR MENU
# =========================================================

st.sidebar.markdown("## 🌌 GALAXY MENU")

menu = st.sidebar.radio(
    "เลือกการทำงาน",
    [
        "🏠 หน้าหลัก",
        "🛰️ วัดพื้นที่แปลง",
        "🗺️ แผนที่เส้นแบ่งเขต",
        "🔎 ค้นหาแปลง",
        "🎵 เครื่องเล่นเพลง",
        "💰 คำนวณค่าบริการ",
        "📖 คู่มือการใช้งาน"
    ]
)

st.sidebar.markdown("---")
st.sidebar.caption("MON101 GALAXY PARCEL")
st.sidebar.caption("ระบบวัดพื้นที่และแสดงแผนที่")


# =========================================================
# MAP HTML
# =========================================================

def create_map_html(show_boundary=False):

    geojson_data = None

    if show_boundary and GEOJSON_FILE.exists():
        try:
            geojson_data = json.loads(
                GEOJSON_FILE.read_text(encoding="utf-8")
            )
        except Exception:
            geojson_data = None

    geojson_json = json.dumps(geojson_data)

    boundary_script = ""

    if geojson_data:
        boundary_script = f"""
        const boundaryData = {geojson_json};

        if(boundaryData) {{
            L.geoJSON(boundaryData, {{
                style: {{
                    color: '#ffdc48',
                    weight: 2,
                    opacity: 0.9,
                    fillOpacity: 0.04
                }}
            }}).addTo(map);
        }}
        """

    return r"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">

<meta name="viewport"
content="width=device-width, initial-scale=1.0">

<link rel="stylesheet"
href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>

<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>

<style>

* {
    box-sizing:border-box;
}

html,body {
    margin:0;
    padding:0;
    width:100%;
    height:100%;
    overflow:hidden;
    background:#030817;
    font-family:Arial,sans-serif;
}

#map {
    width:100%;
    height:100%;
    background:#071323;
}

.panel {
    position:absolute;
    z-index:1000;
    top:10px;
    left:10px;
    right:10px;
    display:flex;
    flex-wrap:wrap;
    gap:6px;
    pointer-events:none;
}

.panel button {
    pointer-events:auto;
    border:1px solid #00eaff;
    background:rgba(3,18,42,0.94);
    color:#fff;
    padding:9px 12px;
    border-radius:9px;
    font-size:12px;
    font-weight:bold;
    box-shadow:0 0 10px rgba(0,200,255,.35);
}

.panel button:active {
    background:#0878a8;
}

.info {
    position:absolute;
    z-index:1000;
    left:10px;
    right:10px;
    bottom:12px;
    background:rgba(3,12,30,.94);
    border:1px solid #00dfff;
    border-radius:12px;
    padding:12px;
    color:#fff;
    box-shadow:0 0 16px rgba(0,180,255,.35);
}

.area {
    color:#63f5ff;
    font-size:23px;
    font-weight:900;
}

.small {
    font-size:12px;
    color:#b8dfff;
}

.leaflet-control-attribution {
    font-size:9px !important;
}

</style>
</head>

<body>

<div id="map"></div>

<div class="panel">

<button onclick="undoPoint()">↩ ย้อนหมุด</button>

<button onclick="addCenter()">＋ เพิ่มหมุดกลาง</button>

<button onclick="locateMe()">📍 GPS</button>

<button onclick="saveParcel()">💾 บันทึก</button>

<button onclick="downloadParcel()">⬇ ดาวน์โหลด</button>

<button onclick="clearPoints()">✕ ล้างหมุด</button>

</div>

<div class="info">

<div class="small">MON101 GALAXY PARCEL • LIVE AREA</div>

<div class="area" id="area">0 ไร่ 0 งาน 0 ตร.ว.</div>

<div class="small" id="pointCount">จำนวนหมุด: 0</div>

<div class="small">
แตะบนแผนที่เพื่อเพิ่มหมุด • ลากหมุดเพื่อปรับแนวเขต
</div>

</div>

<script>

// =====================================================
// MAP
// =====================================================

const map = L.map('map', {
    zoomControl:true,
    preferCanvas:true
}).setView([13.7563,100.5018], 17);


const satellite = L.tileLayer(
    'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    {
        maxZoom:20,
        attribution:'Tiles © Esri'
    }
).addTo(map);


L.control.scale({
    imperial:false
}).addTo(map);


// =====================================================
// LOCAL STORAGE
// =====================================================

const STORAGE_KEY = "MON101_GALAXY_PARCEL_POINTS_V1";

function readStorage() {

    try {
        const data = localStorage.getItem(STORAGE_KEY);

        if(data) {
            return JSON.parse(data);
        }

    } catch(e) {}

    return [];
}


function writeStorage() {

    try {
        localStorage.setItem(
            STORAGE_KEY,
            JSON.stringify(points)
        );
    } catch(e) {}

}


// =====================================================
// POINTS
// =====================================================

let points = readStorage();

let markers = [];

let polygon = null;


function redraw() {

    markers.forEach(m => map.removeLayer(m));

    markers = [];

    if(polygon) {
        map.removeLayer(polygon);
        polygon = null;
    }

    points.forEach((p,index) => {

        const marker = L.marker(p,{
            draggable:true
        }).addTo(map);

        marker.bindTooltip(
            "หมุด " + (index+1)
        );

        marker.on('drag',function(e) {

            const pos = e.target.getLatLng();

            points[index] = [
                pos.lat,
                pos.lng
            ];

            updatePolygon();
            updateArea();

        });

        marker.on('dragend',function() {

            saveState();

        });

        markers.push(marker);

    });

    updatePolygon();
    updateArea();

}


function saveState() {

    writeStorage();

    updatePolygon();
    updateArea();

}


function updatePolygon() {

    if(polygon) {
        map.removeLayer(polygon);
        polygon = null;
    }

    if(points.length >= 3) {

        polygon = L.polygon(points,{
            color:'#00eaff',
            weight:3,
            fillColor:'#008cff',
            fillOpacity:0.20
        }).addTo(map);

    }

}


// =====================================================
// AREA CALCULATION
// =====================================================

function calculateArea(coords) {

    if(coords.length < 3) return 0;

    const R = 6378137;

    let area = 0;

    for(let i=0;i<coords.length;i++) {

        const p1 = coords[i];

        const p2 = coords[(i+1)%coords.length];

        const lat1 = p1[0] * Math.PI / 180;
        const lat2 = p2[0] * Math.PI / 180;

        const lon1 = p1[1] * Math.PI / 180;
        const lon2 = p2[1] * Math.PI / 180;

        area += (lon2-lon1) *
            (2 + Math.sin(lat1) + Math.sin(lat2));

    }

    area = Math.abs(area * R * R / 2);

    return area;

}


function updateArea() {

    const sqm = calculateArea(points);

    const rai = Math.floor(sqm / 1600);

    const ngan = Math.floor(
        (sqm % 1600) / 400
    );

    const wah = (sqm % 400) / 4;

    document.getElementById("area").innerText =
        rai + " ไร่ " +
        ngan + " งาน " +
        wah.toFixed(2) + " ตร.ว.";

    document.getElementById("pointCount").innerText =
        "จำนวนหมุด: " + points.length +
        " | พื้นที่ประมาณ " + sqm.toFixed(2) + " ตร.ม.";

}


// =====================================================
// MAP EVENTS
// =====================================================

map.on('click',function(e) {

    points.push([
        e.latlng.lat,
        e.latlng.lng
    ]);

    redraw();

    saveState();

});


function undoPoint() {

    points.pop();

    redraw();

    saveState();

}


function addCenter() {

    const c = map.getCenter();

    points.push([c.lat,c.lng]);

    redraw();

    saveState();

}


function clearPoints() {

    if(!confirm("ต้องการล้างหมุดทั้งหมดหรือไม่?")) {
        return;
    }

    points = [];

    redraw();

    saveState();

}


function locateMe() {

    if(!navigator.geolocation) {
        alert("อุปกรณ์ไม่รองรับ GPS");
        return;
    }

    navigator.geolocation.getCurrentPosition(

        function(pos) {

            const lat = pos.coords.latitude;
            const lng = pos.coords.longitude;

            map.setView([lat,lng],19);

            L.circleMarker([lat,lng],{
                radius:9,
                color:'#00ffff',
                fillColor:'#00ffff',
                fillOpacity:0.8
            }).addTo(map);

        },

        function() {
            alert("ไม่สามารถระบุตำแหน่ง GPS ได้ กรุณาอนุญาตตำแหน่ง");
        },

        {
            enableHighAccuracy:true,
            timeout:15000
        }

    );

}


// =====================================================
// SAVE PARCEL
// =====================================================

function saveParcel() {

    if(points.length < 3) {
        alert("กรุณาปักหมุดอย่างน้อย 3 จุด");
        return;
    }

    saveState();

    alert("บันทึกแปลงไว้ในเบราว์เซอร์แล้ว");

}


function downloadParcel() {

    if(points.length < 3) {
        alert("ต้องมีอย่างน้อย 3 หมุด");
        return;
    }

    const data = {
        name:"MON101 PARCEL",
        saved_at:new Date().toISOString(),
        points:points,
        area_sqm:calculateArea(points)
    };

    const blob = new Blob(
        [JSON.stringify(data,null,2)],
        {type:"application/json"}
    );

    const url = URL.createObjectURL(blob);

    const a = document.createElement("a");

    a.href = url;
    a.download = "MON101_PARCEL.json";

    a.click();

    URL.revokeObjectURL(url);

}


// =====================================================
// OPTIONAL PARCEL GEOJSON
// =====================================================

""" + boundary_script + r"""

// =====================================================
// RESTORE
// =====================================================

redraw();

setTimeout(function() {
    map.invalidateSize();
},500);

window.addEventListener('resize',function() {
    map.invalidateSize();
});

</script>

</body>
</html>
"""


# =========================================================
# HOME
# =========================================================

if menu == "🏠 หน้าหลัก":

    st.title("🌌 MON101 GALAXY PARCEL")

    st.markdown("""
    ### ระบบแผนที่และวัดพื้นที่แปลง

    ระบบสำหรับช่วยวัดพื้นที่ภาคสนาม
    แสดงตำแหน่งบนแผนที่ดาวเทียม
    และคำนวณค่าบริการเบื้องต้น
    """)

    c1,c2 = st.columns(2)

    with c1:
        st.info("🛰️ วัดพื้นที่ด้วยหมุดบนแผนที่")

    with c2:
        st.info("📍 ปรับตำแหน่งหมุดได้")

    st.markdown("---")

    st.subheader("ระบบพร้อมใช้งาน")

    st.caption(
        "เลือกเมนูด้านซ้ายเพื่อเริ่มใช้งาน"
    )


# =========================================================
# MEASURE AREA
# =========================================================

elif menu == "🛰️ วัดพื้นที่แปลง":

    st.title("🛰️ วัดพื้นที่แปลง")

    st.caption(
        "แตะแผนที่เพื่อปักหมุด และลากหมุดเพื่อปรับแนวเขต"
    )

    components.html(
        create_map_html(False),
        height=760,
        scrolling=False
    )

    st.caption(
        "หมายเหตุ: พื้นที่เป็นค่าคำนวณโดยประมาณ "
        "ควรตรวจสอบกับข้อมูลรังวัดจริงก่อนนำไปใช้อ้างอิงทางกฎหมาย"
    )


# =========================================================
# BOUNDARY MAP
# =========================================================

elif menu == "🗺️ แผนที่เส้นแบ่งเขต":

    st.title("🗺️ แผนที่เส้นแบ่งเขตที่ดิน")

    if GEOJSON_FILE.exists():

        st.success(
            "พบไฟล์ parcels.geojson"
        )

        st.caption(
            "ระบบจะแสดงข้อมูลแนวเขตจากไฟล์ GeoJSON ที่จัดเตรียมไว้"
        )

    else:

        st.warning(
            "ยังไม่มีไฟล์ parcels.geojson"
        )

        st.info(
            "สามารถวางไฟล์ parcels.geojson "
            "ไว้ในโฟลเดอร์เดียวกับ Ta_app.py ได้"
        )

        st.caption(
            "หากไม่มีข้อมูลแนวเขตจริง แผนที่จะไม่สร้างเส้นแบ่งเขตขึ้นมาเอง"
        )

    components.html(
        create_map_html(True),
        height=760,
        scrolling=False
    )


# =========================================================
# SEARCH PARCEL
# =========================================================

elif menu == "🔎 ค้นหาแปลง":

    st.title("🔎 ค้นหาแปลง")

    st.write(
        "ค้นหาข้อมูลจากไฟล์ parcels.geojson "
        "ที่ติดตั้งไว้ในโฟลเดอร์แอป"
    )

    if not GEOJSON_FILE.exists():

        st.warning(
            "ยังไม่มีข้อมูล parcels.geojson"
        )

    else:

        try:

            geo = json.loads(
                GEOJSON_FILE.read_text(encoding="utf-8")
            )

            features = geo.get("features",[])

            st.success(
                f"พบข้อมูลทั้งหมด {len(features)} รายการ"
            )

            keyword = st.text_input(
                "ค้นหาจากข้อมูลในแปลง"
            ).strip().lower()

            results = []

            for index,feature in enumerate(features):

                props = feature.get("properties",{})

                text_data = json.dumps(
                    props,
                    ensure_ascii=False
                ).lower()

                if not keyword or keyword in text_data:

                    results.append({
                        "ลำดับ":index+1,
                        "ข้อมูล":json.dumps(
                            props,
                            ensure_ascii=False
                        )
                    })

            st.dataframe(
                results,
                use_container_width=True
            )

        except Exception as e:

            st.error(
                f"อ่านไฟล์ GeoJSON ไม่สำเร็จ: {e}"
            )


# =========================================================
# MUSIC PLAYER
# =========================================================

elif menu == "🎵 เครื่องเล่นเพลง":

    st.title("🎵 MON101 GALAXY MUSIC")

    music_extensions = [
        ".mp3",
        ".wav",
        ".ogg",
        ".m4a",
        ".aac",
        ".flac"
    ]

    songs = sorted([
        p for p in APP_DIR.iterdir()
        if p.is_file()
        and p.suffix.lower() in music_extensions
    ])

    if not songs:

        st.warning(
            "ไม่พบเพลงในโฟลเดอร์เดียวกับ Ta_app.py"
        )

        st.info(
            "นำไฟล์ MP3 หรือ WAV มาวางในโฟลเดอร์เดียวกับไฟล์ Python"
        )

    else:

        st.success(
            f"พบเพลงทั้งหมด {len(songs)} เพลง"
        )

        song_names = [p.name for p in songs]

        selected = st.selectbox(
            "เลือกเพลง",
            song_names
        )

        st.markdown(
            "### 🌌 GALAXY AUDIO PLAYER"
        )

        playlist = []

        for song in songs:

            mime = mimetypes.guess_type(
                song.name
            )[0] or "audio/mpeg"

            encoded = base64.b64encode(
                song.read_bytes()
            ).decode("utf-8")

            playlist.append({
                "name":song.name,
                "src":f"data:{mime};base64,{encoded}"
            })

        playlist_json = json.dumps(
            playlist,
            ensure_ascii=False
        )

        selected_index = song_names.index(selected)

        player_html = """
        <!DOCTYPE html>
        <html>
        <head>
        <meta charset="utf-8">
        <style>
        body {
            margin:0;
            padding:15px;
            background:linear-gradient(135deg,#06152d,#111044,#030816);
            color:white;
            font-family:Arial;
            border:1px solid #00dfff;
            border-radius:15px;
        }

        .title {
            color:#63f4ff;
            font-size:20px;
            font-weight:bold;
            text-shadow:0 0 12px #00bfff;
        }

        .disc {
            margin:20px auto;
            width:130px;
            height:130px;
            border-radius:50%;
            border:4px solid #00eaff;
            background:radial-gradient(circle,#fff 0%,#0ff 8%,#101b43 12%,#02030a 65%);
            box-shadow:0 0 25px #00dfff;
            animation:spin 5s linear infinite;
            animation-play-state:paused;
        }

        .disc.playing {
            animation-play-state:running;
        }

        @keyframes spin {
            to { transform:rotate(360deg); }
        }

        audio {
            width:100%;
            margin-top:10px;
        }

        button {
            background:#092c55;
            color:white;
            border:1px solid #00eaff;
            padding:10px 16px;
# =========================================================
# MUSIC PLAYER
# =========================================================

elif menu == "🎵 เครื่องเล่นเพลง":

    st.title("🎵 MON101 GALAXY MUSIC")

    music_extensions = [
        ".mp3",
        ".wav",
        ".ogg",
        ".m4a",
        ".aac",
        ".flac"
    ]

    songs = sorted([
        p for p in APP_DIR.iterdir()
        if p.is_file()
        and p.suffix.lower() in music_extensions
    ])

    if not songs:

        st.warning(
            "ไม่พบเพลงในโฟลเดอร์เดียวกับ Ta_app.py"
        )

        st.info(
            "นำไฟล์ MP3 หรือ WAV มาวางในโฟลเดอร์เดียวกับไฟล์ Python"
        )

    else:

        st.success(
            f"พบเพลงทั้งหมด {len(songs)} เพลง"
        )

        song_names = [p.name for p in songs]

        selected = st.selectbox(
            "เลือกเพลง",
            song_names
        )

        st.markdown(
            "### 🌌 GALAXY AUDIO PLAYER"
        )

        playlist = []

        for song in songs:

            mime = mimetypes.guess_type(
                song.name
            )[0] or "audio/mpeg"

            encoded = base64.b64encode(
                song.read_bytes()
            ).decode("utf-8")

            playlist.append({
                "name":song.name,
                "src":f"data:{mime};base64,{encoded}"
            })

        playlist_json = json.dumps(
            playlist,
            ensure_ascii=False
        )

        selected_index = song_names.index(selected)

        player_html = """
        <!DOCTYPE html>
        <html>
        <head>
        <meta charset="utf-8">
        <style>
        body {
            margin:0;
            padding:15px;
            background:linear-gradient(135deg,#06152d,#111044,#030816);
            color:white;
            font-family:Arial;
            border:1px solid #00dfff;
            border-radius:15px;
        }

        .title {
            color:#63f4ff;
            font-size:20px;
            font-weight:bold;
            text-shadow:0 0 12px #00bfff;
        }

        .disc {
            margin:20px auto;
            width:130px;
            height:130px;
            border-radius:50%;
            border:4px solid #00eaff;
            background:radial-gradient(circle,#fff 0%,#0ff 8%,#101b43 12%,#02030a 65%);
            box-shadow:0 0 25px #00dfff;
            animation:spin 5s linear infinite;
            animation-play-state:paused;
        }

        .disc.playing {
            animation-play-state:running;
        }

        @keyframes spin {
            to { transform:rotate(360deg); }
        }

        audio {
            width:100%;
            margin-top:10px;
        }

        button {
            background:#092c55;
            color:white;
            border:1px solid #00eaff;
            padding:10px 16px;
            border-radius:10px;
            margin:5px;
        }

        #songName {
            color:#8ffaff;
            text-align:center;
            overflow-wrap:anywhere;
        }
        </style>
        </head>

        <body>

        <div class="title">MON101 GALAXY MUSIC</div>

        <div class="disc" id="disc"></div>

        <div id="songName">กำลังเตรียมเพลง</div>

        <audio id="audio" controls></audio>

        <div style="text-align:center">
        <button onclick="previousSong()">⏮ ก่อนหน้า</button>
        <button onclick="togglePlay()">▶ เล่น / หยุด</button>
        <button onclick="nextSong()">⏭ ถัดไป</button>
        </div>

        <script>

        const playlist = PLAYLIST_DATA;

        let current = START_INDEX;

        const audio = document.getElementById("audio");
        const disc = document.getElementById("disc");
        const songName = document.getElementById("songName");

        function loadSong(autoplay=false) {

            audio.src = playlist[current].src;

            songName.innerText =
                (current+1) + ". " + playlist[current].name;

            if(autoplay) {
                audio.play().catch(()=>{});
            }

        }

        function nextSong() {

            current = (current+1) % playlist.length;

            loadSong(true);

        }

        function previousSong() {

            current = (current-1+playlist.length) % playlist.length;

            loadSong(true);

        }

        function togglePlay() {

            if(audio.paused) {
                audio.play().catch(()=>{});
            } else {
                audio.pause();
            }

        }

        audio.addEventListener("ended",nextSong);

        audio.addEventListener("play",()=>{
            disc.classList.add("playing");
        });

        audio.addEventListener("pause",()=>{
            disc.classList.remove("playing");
        });

        loadSong(false);

        </script>

        </body>
        </html>
        """

        player_html = player_html.replace(
            "PLAYLIST_DATA",
            playlist_json
        ).replace(
            "START_INDEX",
            str(selected_index)
        )

        components.html(
            player_html,
            height=360,
            scrolling=False
        )

        st.markdown("### 📀 รายชื่อเพลง")

        for i,song in enumerate(songs):

            st.write(
                f"{i+1}. {song.name}"
            )


# =========================================================
# SERVICE CALCULATOR
# =========================================================

elif menu == "💰 คำนวณค่าบริการ":

    st.title("💰 คำนวณค่าบริการ")

    rai = st.number_input(
        "จำนวนไร่",
        min_value=0,
        value=0,
        step=1
    )

    ngan = st.number_input(
        "จำนวนงาน",
        min_value=0,
        max_value=3,
        value=0,
        step=1
    )

    wah = st.number_input(
        "จำนวนตารางวา",
        min_value=0.0,
        max_value=399.0,
        value=0.0,
        step=1.0
    )

    price = st.number_input(
        "ราคาต่อไร่ (บาท)",
        min_value=0.0,
        value=250.0,
        step=10.0
    )

    total_rai = (
        rai +
        ngan / 4 +
        wah / 400
    )

    total_price = total_rai * price

    st.markdown("---")

    st.metric(
        "พื้นที่รวม",
        f"{total_rai:.4f} ไร่"
    )

    st.metric(
        "ค่าบริการรวม",
        f"{total_price:,.2f} บาท"
    )

    st.success(
        f"พื้นที่ {rai} ไร่ {ngan} งาน {wah} ตารางวา"
    )


# =========================================================
# GUIDE
# =========================================================

elif menu == "📖 คู่มือการใช้งาน":

    st.title("📖 คู่มือ MON101")

    st.markdown("""
    ### 1. วัดพื้นที่แปลง

    - เปิดเมนูวัดพื้นที่
    - แตะแผนที่เพื่อปักหมุด
    - ปักหมุดให้ครบอย่างน้อย 3 จุด
    - ลากหมุดเพื่อปรับขอบเขต
    - ระบบคำนวณพื้นที่ให้อัตโนมัติ

    ### 2. บันทึกแปลง

    - กดปุ่มบันทึกบนแผนที่
    - ข้อมูลหมุดจะถูกเก็บในเบราว์เซอร์
    - ดาวน์โหลดไฟล์ JSON เพื่อเก็บสำรองได้

    ### 3. เพลง

    - วางไฟล์เพลงในโฟลเดอร์เดียวกับ Ta_app.py
    - เปิดเมนูเครื่องเล่นเพลง
    - เลือกเพลงและกดเล่น
    - เมื่อเพลงจบ ระบบจะเล่นเพลงถัดไป

    ### 4. เส้นแบ่งเขต

    - ใช้ไฟล์ parcels.geojson
    - วางไว้ในโฟลเดอร์เดียวกับ Ta_app.py
    - หากไม่มีข้อมูลจริง ระบบจะไม่สร้างเส้นเขตขึ้นมาเอง

    ### ข้อควรทราบ

    พื้นที่จากแผนที่เป็นค่าประมาณสำหรับช่วยวัดเบื้องต้น
    ไม่ใช่เอกสารรับรองแนวเขตทางกฎหมาย
    """)
