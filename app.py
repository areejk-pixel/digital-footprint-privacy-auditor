import io
import exifread
import pandas as pd
from PIL import Image
import requests
import streamlit as st

st.set_page_config(
    page_title="Digital Footprint & Anti-Stalking Auditor",
    page_icon="🛡️",
    layout="centered",
)

st.title("🛡️ Digital Footprint & Anti-Stalking Auditor")
st.caption(
    "A human-centric privacy tool to detect & strip photo location leaks and audit public username exposure."
)


# Helper: Convert EXIF GPS degrees/minutes/seconds to decimal coordinates
def convert_to_degrees(value):
  d = float(value.values[0].num) / float(value.values[0].den)
  m = float(value.values[1].num) / float(value.values[1].den)
  s = float(value.values[2].num) / float(value.values[2].den)
  return d + (m / 60.0) + (s / 3600.0)


def get_gps_coords(tags):
  lat = tags.get("GPS GPSLatitude")
  lat_ref = tags.get("GPS GPSLatitudeRef")
  lon = tags.get("GPS GPSLongitude")
  lon_ref = tags.get("GPS GPSLongitudeRef")

  if lat and lat_ref and lon and lon_ref:
    lat_val = convert_to_degrees(lat)
    if lat_ref.values[0] != "N":
      lat_val = -lat_val
    lon_val = convert_to_degrees(lon)
    if lon_ref.values[0] != "E":
      lon_val = -lon_val
    return lat_val, lon_val
  return None


# Create 2 Tabs (Combining Photo Privacy + Username OSINT)
tab1, tab2 = st.tabs(["📸 Photo EXIF & GPS Leak Auditor", "🔎 Username Exposure Check"])

# ==================== TAB 1: PHOTO PRIVACY AUDITOR ====================
with tab1:
  uploaded_file = st.file_uploader(
      "Upload a raw camera photo (JPG/JPEG/PNG)", type=["jpg", "jpeg", "png"]
  )

  if uploaded_file is not None:
    tags = exifread.process_file(uploaded_file)
    coords = get_gps_coords(tags)

    # Privacy Risk Assessment
    st.subheader("🚨 Privacy Risk Assessment")
    if coords:
      st.error(
          f"**HIGH RISK:** Exact GPS location embedded in photo! (`{coords[0]:.5f}, {coords[1]:.5f}`)"
      )
      map_df = pd.DataFrame({"lat": [coords[0]], "lon": [coords[1]]})
      st.map(map_df, zoom=14)
    elif tags:
      st.warning(
          "**MEDIUM RISK:** Device/Timestamp metadata found (no GPS coordinates)."
      )
    else:
      st.success("**LOW RISK:** No hidden EXIF metadata detected.")

    # Show Key Metadata cleanly
    if tags:
      with st.expander("View All Raw EXIF Metadata"):
        for tag, value in tags.items():
          if tag != "JPEGThumbnail":
            st.text(f"{tag}: {value}")

    # 1-Click Metadata Scrubber
    st.subheader("🧹 Anti-Stalking Protection")
    uploaded_file.seek(0)
    img = Image.open(uploaded_file)
    clean_img = Image.new(img.mode, img.size)
    clean_img.putdata(list(img.getdata()))

    buf = io.BytesIO()
    clean_img.save(buf, format="JPEG", quality=95)

    st.download_button(
        label="🛡️ Download Clean Photo (All Metadata Stripped)",
        data=buf.getvalue(),
        file_name=f"clean_{uploaded_file.name}",
        mime="image/jpeg",
    )

# ==================== TAB 2: USERNAME OSINT CHECKER ====================
with tab2:
  st.write(
      "Check if reusing the same handle across platforms allows someone to link your accounts."
  )
  username = st.text_input("Enter a username to audit (e.g., torvalds)")

  platforms = {
      "GitHub": f"https://github.com/{username}",
      "Reddit": f"https://www.reddit.com/user/{username}",
      "Dev.to": f"https://dev.to/{username}",
      "Medium": f"https://medium.com/@{username}",
      "GitLab": f"https://gitlab.com/{username}",
      "Pinterest": f"https://www.pinterest.com/{username}/",
  }

  if st.button("Scan Public Footprint") and username.strip():
    found_count = 0
    headers = {"User-Agent": "Mozilla/5.0"}

    for name, url in platforms.items():
      try:
        res = requests.get(url, headers=headers, timeout=5)
        if res.status_code == 200:
          found_count += 1
          st.warning(f"⚠️ **Exposed on {name}:** [{url}]({url})")
        else:
          st.success(f"✅ Not publicly found on {name}")
      except Exception:
        st.info(f"ℹ️ Could not reach {name}")

    st.metric(
        label="Cross-Platform Linkability Score",
        value=f"{found_count} / {len(platforms)} platforms",
    )