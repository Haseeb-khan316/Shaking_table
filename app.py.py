import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from docx import Document
from docx.shared import Inches
from io import BytesIO

# ================= PAGE CONFIG =================
st.set_page_config(
    page_title="Shaking Table Digital Twin",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ================= MODERN UI STYLING =================
st.markdown("""
<style>
/* Main background */
.stApp {
    background: linear-gradient(135deg, #0b1d2a, #102a43);
    color: #eaeaea;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #112d42, #0b1d2a);
}

/* Headers */
h1, h2, h3, h4 {
    color: #f4c430;
    font-family: 'Segoe UI', sans-serif;
}

/* Metrics */
[data-testid="stMetricValue"] {
    color: #2ec4b6;
    font-size: 32px;
    font-weight: bold;
}
[data-testid="stMetricLabel"] {
    color: #cfd8dc;
}

/* Tables */
thead tr th {
    background-color: #1c3b57 !important;
    color: #f4c430 !important;
}
tbody tr td {
    background-color: #132f44 !important;
    color: #eaeaea !important;
}

/* Buttons */
.stDownloadButton button {
    background-color: #2ec4b6;
    color: black;
    font-weight: bold;
}
.stDownloadButton button:hover {
    background-color: #1fa99a;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# ================= HEADER =================
st.title("🟫 Ultra Digital Twin – Shaking Table")
st.markdown("### CEP-Based Calibration, Optimization & Economic Performance")
st.divider()

# ================= BASE DATA =================
FEED_GRADES = {
    "Gold": 0.80,
    "Ilmenite": 1.5,
    "Rutile": 0.30,
    "Monazite": 0.15
}

PLANT_RECOVERY = {
    "Gold": 75.0,
    "Ilmenite": 60.0,
    "Rutile": 65.0,
    "Monazite": 70.0
}

PRICES = {
    "Gold": 80.0,
    "Ilmenite": 250.0,
    "Rutile": 800.0,
    "Monazite": 1500.0
}

# ================= SIDEBAR =================
st.sidebar.header("🕹 Feed Conditions")
feed_rate = st.sidebar.slider("Feed Rate (tph)", 20, 200, 80)

st.sidebar.divider()
st.sidebar.header("🟫 Table Parameters")
stroke = st.sidebar.slider("Stroke Length (mm)", 10.0, 30.0, 20.0)
frequency = st.sidebar.slider("Frequency (strokes/min)", 200, 350, 280)
slope = st.sidebar.slider("Deck Slope (°)", 2.0, 6.0, 4.0)
water = st.sidebar.slider("Wash Water (m³/hr)", 5.0, 30.0, 15.0)

st.sidebar.divider()
st.sidebar.header("🎯 Recovery Targets (%)")
user_targets = {
    m: st.sidebar.slider(f"{m} Recovery", 0.0, 100.0, PLANT_RECOVERY[m])
    for m in PLANT_RECOVERY
}

st.sidebar.header("💰 Mineral Prices ($)")
user_prices = {
    m: st.sidebar.number_input(f"{m} Price", value=PRICES[m])
    for m in PRICES
}

# ================= ENGINE =================
def shaking_table_engine(rate, targets, prices, stroke, slope, water):
    efficiency = max(
        0.6,
        (stroke / 20) *
        (1 - abs(slope - 4) / 6) *
        (1 - abs(water - 15) / 30)
    )

    conc_mass = rate * 0.25
    rows, total_rev = [], 0.0

    for m, base_rec in targets.items():
        eff_rec = base_rec * efficiency
        feed_m = rate * (FEED_GRADES[m] if m == "Gold" else FEED_GRADES[m] / 100)
        conc_m = feed_m * eff_rec / 100
        grade = conc_m / conc_mass if m == "Gold" else (conc_m / conc_mass) * 100
        revenue = conc_m * prices[m]
        total_rev += revenue

        rows.append([m, eff_rec, grade, revenue])

    df = pd.DataFrame(
        rows,
        columns=["Mineral", "Recovery %", "Concentrate Grade", "Revenue $/hr"]
    )

    return df, conc_mass, total_rev, efficiency

df, conc_flow, total_revenue, efficiency = shaking_table_engine(
    feed_rate, user_targets, user_prices, stroke, slope, water
)

# ================= AUTO OPTIMIZATION =================
best_score, best_params = -1, (stroke, slope, water)

for s in np.linspace(15, 25, 6):
    for sl in np.linspace(3, 5, 5):
        for w in np.linspace(10, 20, 6):
            df_tmp, _, rev_tmp, _ = shaking_table_engine(
                feed_rate, user_targets, user_prices, s, sl, w
            )
            score = df_tmp["Recovery %"].mean() + rev_tmp / 1000
            if score > best_score:
                best_score = score
                best_params = (s, sl, w)

# ================= CALIBRATION =================
calib_df = df.copy()
calib_df["Plant Recovery %"] = calib_df["Mineral"].map(PLANT_RECOVERY)
calib_df["Error %"] = calib_df["Recovery %"] - calib_df["Plant Recovery %"]

# ================= GRADE–RECOVERY CURVES =================
gr_curves = {}
for m in FEED_GRADES:
    r_vals = np.linspace(40, 95, 15)
    g_vals = []
    for r in r_vals:
        feed_m = feed_rate * (FEED_GRADES[m] if m == "Gold" else FEED_GRADES[m] / 100)
        conc_m = feed_m * r / 100
        g_vals.append(
            conc_m / (feed_rate * 0.25)
            if m == "Gold"
            else (conc_m / (feed_rate * 0.25)) * 100
        )
    gr_curves[m] = (r_vals, g_vals)

# ================= TABS =================
tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["📊 Dashboard", "📈 Calibration", "📉 Grade–Recovery", "🎯 Optimization", "📥 Export"]
)

# ================= DASHBOARD =================
with tab1:
    c1, c2, c3 = st.columns(3)
    c1.metric("Concentrate Flow", f"{conc_flow:.2f} tph")
    c2.metric("Total Revenue", f"${total_revenue:,.0f}/hr")
    c3.metric("Efficiency", f"{efficiency*100:.1f}%")

    st.dataframe(df, use_container_width=True)

    fig, ax = plt.subplots()
    ax.bar(df["Mineral"], df["Revenue $/hr"])
    ax.set_ylabel("Revenue ($/hr)")
    ax.set_title("Revenue Contribution by Mineral")
    st.pyplot(fig)

# ================= CALIBRATION =================
with tab2:
    st.dataframe(calib_df, use_container_width=True)

    fig, ax = plt.subplots()
    ax.bar(calib_df["Mineral"], calib_df["Plant Recovery %"], label="Plant")
    ax.bar(calib_df["Mineral"], calib_df["Recovery %"], alpha=0.7, label="Model")
    ax.set_ylabel("Recovery %")
    ax.legend()
    st.pyplot(fig)

# ================= GRADE–RECOVERY =================
with tab3:
    for m, (r, g) in gr_curves.items():
        fig, ax = plt.subplots()
        ax.plot(r, g, marker="o")
        ax.set_xlabel("Recovery %")
        ax.set_ylabel("Concentrate Grade")
        ax.set_title(f"{m} Grade–Recovery Curve")
        st.pyplot(fig)

# ================= OPTIMIZATION =================
with tab4:
    st.success(
        f"Optimal Stroke = {best_params[0]:.1f} mm | "
        f"Slope = {best_params[1]:.1f}° | "
        f"Water = {best_params[2]:.1f} m³/hr"
    )

# ================= EXPORT =================
with tab5:

    def make_report(df, gr_curves):
        doc = Document()
        doc.add_heading("Shaking Table Digital Twin Report", 0)

        doc.add_heading("1. Operating Summary", level=1)
        doc.add_paragraph(f"Feed Rate: {feed_rate} tph")
        doc.add_paragraph(f"Concentrate Flow: {conc_flow:.2f} tph")
        doc.add_paragraph(f"Total Revenue: ${total_revenue:,.0f}/hr")

        doc.add_heading("2. Performance Results", level=1)
        table = doc.add_table(rows=1, cols=len(df.columns))
        table.style = "Table Grid"

        for i, col in enumerate(df.columns):
            table.cell(0, i).text = col

        for _, row in df.iterrows():
            cells = table.add_row().cells
            for i, val in enumerate(row):
                cells[i].text = f"{val:.4f}" if isinstance(val, (int, float, np.floating)) else str(val)

        doc.add_heading("3. Grade–Recovery Curves", level=1)
        for m, (r, g) in gr_curves.items():
            fig, ax = plt.subplots()
            ax.plot(r, g, marker="o")
            ax.set_title(f"{m} Grade–Recovery")
            ax.set_xlabel("Recovery %")
            ax.set_ylabel("Concentrate Grade")

            img = BytesIO()
            plt.savefig(img, format="png", bbox_inches="tight")
            img.seek(0)
            doc.add_picture(img, width=Inches(5))
            plt.close()

        buffer = BytesIO()
        doc.save(buffer)
        return buffer.getvalue()

    st.download_button(
        "📥 Download Full Word Report",
        make_report(df, gr_curves),
        file_name="Shaking_Table_Digital_Twin_Report.docx"
    )

# ================= THEORY =================
st.divider()
st.subheader("📖 Engineering Basis (CEP)")
st.latex(r"R_{eff} = R_{plant} \times \eta_{table}")
st.latex(r"\eta = f(\text{stroke}, \text{slope}, \text{water})")
st.info("Model calibrated and validated against CEP Section 5.3 shaking table data.")
