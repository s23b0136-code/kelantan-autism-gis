import html
import re
import sqlite3
from datetime import datetime
import pandas as pd
import streamlit as st

KELANTAN_DISTRICTS = [
    "Tumpat",
    "Pasir Mas",
    "Kota Bharu",
    "Pasir Puteh",
    "Machang",
    "Tanah Merah",
    "Kuala Krai",
    "Bachok",
    "Jeli",
    "Gua Musang",
]

THERAPY_SERVICES = [
    "Speech Therapy",
    "ABA Therapy",
    "Occupational Sensory",
    "Early Intervention",
]

DIAGNOSIS_CATEGORIES = [
    "Mild Autism",
    "High-Function Autism",
    "Severe Autism",
]


def strip_trailing_record_id(name: str, record_id: str) -> str:
    clean_name = " ".join(str(name or "").strip().split())
    clean_rid = str(record_id or "").strip()
    if clean_rid:
        clean_name = re.sub(
            rf"\s*\({re.escape(clean_rid)}\)\s*$", "", clean_name, flags=re.IGNORECASE
        ).strip()
    clean_name = re.sub(r"\s*\(KOD-\d+\)\s*$", "", clean_name, flags=re.IGNORECASE).strip()
    return clean_name or "Unnamed Student"


def get_registry_conn():
    db_path = globals().get("DB_PATH", "kelantan_autism_gis.db")
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def get_students_dataframe() -> pd.DataFrame:
    if "students_df" in globals() and isinstance(globals()["students_df"], pd.DataFrame):
        return globals()["students_df"].copy()
    if "load_students_df" in globals() and callable(globals()["load_students_df"]):
        return globals()["load_students_df"]().copy()
    conn = get_registry_conn()
    try:
        df = pd.read_sql_query("SELECT * FROM students ORDER BY record_id ASC", conn)
    finally:
        conn.close()
    return df


def render_status_badge(status_text: str) -> str:
    clean_status = str(status_text or "").strip()
    lower_status = clean_status.lower()
    if "verified" in lower_status:
        bg = "#DCFCE7"
        fg = "#166534"
        border = "#86EFAC"
    elif "pending" in lower_status:
        bg = "#FFEDD5"
        fg = "#9A3412"
        border = "#FDBA74"
    else:
        bg = "#E2E8F0"
        fg = "#1E293B"
        border = "#CBD5E1"
    return (
        f"<span style='display:inline-block;background:{bg};color:{fg};"
        f"border:1px solid {border};padding:4px 12px;border-radius:999px;"
        f"font-family:Inter,sans-serif;font-size:13px;font-weight:600;"
        f"white-space:normal;word-break:break-word;line-height:1.35;'>"
        f"{html.escape(clean_status)}</span>"
    )


def render_student_registry_page():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Poppins:wght@500;600;700&display=swap');

        /* Calm light background with very faint pattern */
        :root, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
            background-color: #F6F8FA !important;
            background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='320' height='180' viewBox='0 0 320 180'%3E%3Cg opacity='0.045'%3E%3Crect x='24' y='22' width='16' height='16' rx='3' fill='%2317365D'/%3E%3Ccircle cx='40' cy='30' r='3' fill='%2317365D'/%3E%3Crect x='135' y='52' width='16' height='16' rx='3' fill='%232A7B76'/%3E%3Ccircle cx='143' cy='68' r='3' fill='%232A7B76'/%3E%3Crect x='245' y='34' width='16' height='16' rx='3' fill='%2317365D'/%3E%3Ccircle cx='253' cy='34' r='3' fill='%2317365D'/%3E%3Crect x='78' y='118' width='16' height='16' rx='3' fill='%232A7B76'/%3E%3Ccircle cx='94' cy='126' r='3' fill='%232A7B76'/%3E%3Crect x='196' y='126' width='16' height='16' rx='3' fill='%2317365D'/%3E%3Ccircle cx='204' cy='142' r='3' fill='%2317365D'/%3E%3C/g%3E%3C/svg%3E") !important;
            background-repeat: repeat !important;
            background-size: 320px 180px !important;
            font-family: 'Inter', sans-serif !important;
            font-size: 15px !important;
            color: #0F172A !important;
        }

        [data-testid="stMain"] .block-container {
            background: transparent !important;
            padding-top: 1.5rem !important;
        }

        /* Headings: Poppins semi-bold */
        [data-testid="stMain"] h1,
        .reg-page-title {
            font-family: 'Poppins', sans-serif !important;
            font-size: 28px !important;
            font-weight: 600 !important;
            color: #17365D !important;
            line-height: 1.25 !important;
            margin: 0 0 4px 0 !important;
        }

        [data-testid="stMain"] h2,
        [data-testid="stMain"] h3,
        .reg-section-title {
            font-family: 'Poppins', sans-serif !important;
            font-size: 18px !important;
            font-weight: 600 !important;
            color: #17365D !important;
            line-height: 1.35 !important;
            margin: 0 0 8px 0 !important;
        }

        /* Body & widget labels: Inter 15px */
        [data-testid="stMain"] p,
        [data-testid="stMain"] label,
        [data-testid="stMain"] [data-testid="stWidgetLabel"],
        [data-testid="stMain"] [data-testid="stWidgetLabel"] *,
        [data-testid="stMain"] [data-testid="stCaptionContainer"],
        [data-testid="stMain"] [data-testid="stCaptionContainer"] * {
            font-family: 'Inter', sans-serif !important;
            font-size: 15px !important;
            color: #1E293B !important;
            opacity: 1 !important;
        }

        /* White calm cards */
        [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #FFFFFF !important;
            border: 1px solid #DCE4EC !important;
            border-radius: 12px !important;
            padding: 20px 22px !important;
            box-shadow: 0 2px 8px rgba(23, 54, 93, 0.04) !important;
        }

        .reg-header-card {
            background-color: #FFFFFF;
            border: 1px solid #DCE4EC;
            border-left: 5px solid #2A7B76;
            border-radius: 12px;
            padding: 18px 22px;
            margin-bottom: 16px;
            box-shadow: 0 2px 8px rgba(23, 54, 93, 0.04);
        }

        .reg-header-subtitle {
            font-family: 'Inter', sans-serif;
            font-size: 15px;
            color: #475569;
            margin: 0;
        }

        /* Light inputs & selectboxes */
        [data-testid="stMain"] input,
        [data-testid="stMain"] [data-baseweb="input"] > div,
        [data-testid="stMain"] [data-baseweb="select"] > div {
            background-color: #FFFFFF !important;
            color: #0F172A !important;
            border-color: #CBD5E1 !important;
            font-family: 'Inter', sans-serif !important;
            font-size: 15px !important;
            opacity: 1 !important;
        }

        [data-testid="stMain"] [data-baseweb="select"] span,
        [data-testid="stMain"] [data-baseweb="select"] div {
            color: #0F172A !important;
            font-family: 'Inter', sans-serif !important;
            font-size: 15px !important;
            opacity: 1 !important;
        }

        [data-baseweb="popover"] li,
        [data-baseweb="popover"] li * {
            background-color: #FFFFFF !important;
            color: #0F172A !important;
            font-family: 'Inter', sans-serif !important;
            font-size: 15px !important;
        }

        /* Visible active & inactive tabs */
        div[data-baseweb="tab-list"] {
            background-color: #FFFFFF !important;
            border: 1px solid #DCE4EC !important;
            border-radius: 10px !important;
            padding: 6px 10px !important;
            gap: 6px !important;
            margin-top: 8px !important;
            margin-bottom: 12px !important;
        }

        button[data-baseweb="tab"] {
            font-family: 'Inter', sans-serif !important;
            font-size: 15px !important;
            font-weight: 600 !important;
            border-radius: 8px !important;
            padding: 8px 14px !important;
            opacity: 1 !important;
            background-color: transparent !important;
        }

        button[data-baseweb="tab"][aria-selected="false"],
        button[data-baseweb="tab"][aria-selected="false"] * {
            color: #334155 !important;
            -webkit-text-fill-color: #334155 !important;
            opacity: 1 !important;
        }

        button[data-baseweb="tab"][aria-selected="false"]:hover {
            background-color: #F1F5F9 !important;
        }

        button[data-baseweb="tab"][aria-selected="true"],
        button[data-baseweb="tab"][aria-selected="true"] * {
            color: #17365D !important;
            -webkit-text-fill-color: #17365D !important;
            font-weight: 700 !important;
            opacity: 1 !important;
        }

        div[data-baseweb="tab-highlight"] {
            background-color: #2A7B76 !important;
            height: 3px !important;
        }

        /* Buttons: Navy primary, soft teal / light neutral secondary */
        [data-testid="stMain"] .stButton > button[kind="primary"],
        [data-testid="stMain"] .stFormSubmitButton > button {
            background-color: #17365D !important;
            color: #FFFFFF !important;
            border: 1px solid #17365D !important;
            border-radius: 8px !important;
            font-family: 'Inter', sans-serif !important;
            font-size: 15px !important;
            font-weight: 600 !important;
            padding: 10px 16px !important;
        }

        [data-testid="stMain"] .stButton > button[kind="primary"] *,
        [data-testid="stMain"] .stFormSubmitButton > button * {
            color: #FFFFFF !important;
        }

        [data-testid="stMain"] .stButton > button[kind="primary"]:hover:not(:disabled),
        [data-testid="stMain"] .stFormSubmitButton > button:hover:not(:disabled) {
            background-color: #2A7B76 !important;
            border-color: #2A7B76 !important;
        }

        [data-testid="stMain"] .stButton > button[kind="secondary"] {
            background-color: #E6F2F1 !important;
            color: #17365D !important;
            border: 1px solid #2A7B76 !important;
            border-radius: 8px !important;
            font-family: 'Inter', sans-serif !important;
            font-size: 15px !important;
            font-weight: 600 !important;
            padding: 10px 16px !important;
        }

        [data-testid="stMain"] .stButton > button[kind="secondary"] * {
            color: #17365D !important;
        }

        /* Smaller profile summary cards with full text wrapping */
        .profile-mini-card {
            background-color: #F8FAFC;
            border: 1px solid #DCE4EC;
            border-top: 3px solid #2A7B76;
            border-radius: 10px;
            padding: 14px 16px;
            height: 100%;
        }

        .profile-mini-label {
            font-family: 'Inter', sans-serif;
            font-size: 13px;
            font-weight: 600;
            color: #475569;
            margin-bottom: 6px;
        }

        .profile-mini-value {
            font-family: 'Inter', sans-serif;
            font-size: 16px;
            font-weight: 600;
            color: #0F172A;
            line-height: 1.45;
            white-space: normal;
            overflow-wrap: anywhere;
            word-break: break-word;
        }

        .profile-detail-strip {
            background-color: #E6F2F1;
            border: 1px solid #B7DDD9;
            border-left: 4px solid #17365D;
            color: #0F172A;
            border-radius: 10px;
            padding: 12px 16px;
            margin-top: 14px;
            font-family: 'Inter', sans-serif;
            font-size: 15px;
            line-height: 1.5;
            white-space: normal;
            overflow-wrap: anywhere;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    students_df = get_students_dataframe()

    st.markdown(
        """
        <div class="reg-header-card">
            <div class="reg-page-title">Student Registry Management</div>
            <p class="reg-header-subtitle">Search, filter, inspect, add, edit, and delete registered autism student records.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        f1, f2, f3 = st.columns([2, 1.2, 1.2])
        search_q = f1.text_input(
            "Search Student by Name or Record ID",
            placeholder="Type name or KOD-1000...",
        )
        dist_filter = f2.selectbox(
            "Filter by District", ["All Districts"] + KELANTAN_DISTRICTS
        )
        diag_filter = f3.selectbox(
            "Filter by Diagnosis Category", ["All Categories"] + DIAGNOSIS_CATEGORIES
        )

        filtered_df = students_df.copy()
        if not filtered_df.empty:
            if search_q.strip():
                q = search_q.strip().lower()
                filtered_df = filtered_df[
                    filtered_df["student_name"].astype(str).str.lower().str.contains(q, na=False)
                    | filtered_df["record_id"].astype(str).str.lower().str.contains(q, na=False)
                ]
            if dist_filter != "All Districts":
                filtered_df = filtered_df[filtered_df["district"] == dist_filter]
            if diag_filter != "All Categories":
                filtered_df = filtered_df[filtered_df["diagnosis"] == diag_filter]

        st.markdown(
            f"**Showing {len(filtered_df)} of {len(students_df)} registered students**"
        )

        table_df = filtered_df.copy()
        if not table_df.empty:
            table_df["student_name"] = table_df.apply(
                lambda r: strip_trailing_record_id(r["student_name"], r["record_id"]),
                axis=1,
            )

        st.dataframe(
            table_df.rename(
                columns={
                    "record_id": "Record ID",
                    "student_name": "Student Name",
                    "age": "Age",
                    "district": "District",
                    "diagnosis": "Diagnosis Category",
                    "required_service": "Required Therapy",
                    "registered_date": "Registered Date",
                    "status": "Status",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

    tab_view, tab_add, tab_edit, tab_del = st.tabs([
        "View Individual Student Profile",
        "Add New Student Record",
        "Edit Existing Record",
        "Delete Record (With Confirmation)",
    ])

    with tab_view:
        with st.container(border=True):
            if not filtered_df.empty:
                sel_rec_id = st.selectbox(
                    "Select Student Record to Inspect",
                    options=filtered_df["record_id"].tolist(),
                    format_func=lambda rid: (
                        f"{rid} - {strip_trailing_record_id(filtered_df[filtered_df['record_id'] == rid]['student_name'].values[0], rid)}"
                    ),
                )
                s_row = filtered_df[filtered_df["record_id"] == sel_rec_id].iloc[0]
                clean_student_name = strip_trailing_record_id(
                    s_row["student_name"], s_row["record_id"]
                )
                status_badge_html = render_status_badge(s_row["status"])

                v1, v2, v3 = st.columns(3, gap="medium")
                with v1:
                    st.markdown(
                        f"""
                        <div class="profile-mini-card">
                            <div class="profile-mini-label">Student Name</div>
                            <div class="profile-mini-value">{html.escape(str(clean_student_name))}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with v2:
                    st.markdown(
                        f"""
                        <div class="profile-mini-card">
                            <div class="profile-mini-label">District &amp; Age</div>
                            <div class="profile-mini-value">{html.escape(str(s_row['district']))} - Age {int(s_row['age'])}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with v3:
                    st.markdown(
                        f"""
                        <div class="profile-mini-card">
                            <div class="profile-mini-label">Verification Status</div>
                            <div class="profile-mini-value">{status_badge_html}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                st.markdown(
                    f"""
                    <div class="profile-detail-strip">
                        <strong>Diagnosis Category:</strong> {html.escape(str(s_row['diagnosis']))} &nbsp;|&nbsp;
                        <strong>Required Therapy Service:</strong> {html.escape(str(s_row['required_service']))} &nbsp;|&nbsp;
                        <strong>Date Registered:</strong> {html.escape(str(s_row['registered_date']))}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                st.warning("No student matches the current search/filter criteria.")

    with tab_add:
        with st.container(border=True):
            with st.form("add_student_registry_form", clear_on_submit=True):
                a1, a2, a3, a4 = st.columns(4)
                next_num = 1000 + len(students_df)
                new_rid = a1.text_input("Record ID", value=f"KOD-{next_num}")
                new_sname = a2.text_input(
                    "Student Full Name", placeholder="e.g., Ahmad Zikri bin Roslan"
                )
                new_sage = a3.number_input("Age", min_value=1, max_value=21, value=6)
                new_sdist = a4.selectbox("District", KELANTAN_DISTRICTS)

                a5, a6, a7, a8 = st.columns(4)
                new_sdiag = a5.selectbox("Diagnosis Category", DIAGNOSIS_CATEGORIES)
                new_sserv = a6.selectbox("Required Therapy", THERAPY_SERVICES)
                new_sdate = a7.text_input(
                    "Registered Date", value=datetime.now().strftime("%Y-%m-%d")
                )
                new_sstat = a8.selectbox(
                    "Status", ["Verified Active", "Pending Verification"]
                )

                save_student_clicked = st.form_submit_button(
                    "Save New Student Record", type="primary"
                )

                if save_student_clicked:
                    if not new_sname.strip() or not new_rid.strip():
                        st.error("Please enter both Record ID and Student Name.")
                    else:
                        clean_new_name = strip_trailing_record_id(
                            new_sname.strip(), new_rid.strip()
                        )
                        conn = get_registry_conn()
                        try:
                            conn.execute(
                                """
                                INSERT INTO students
                                (record_id, student_name, age, district, diagnosis, required_service, registered_date, status)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                                """,
                                (
                                    new_rid.strip(),
                                    clean_new_name,
                                    int(new_sage),
                                    new_sdist,
                                    new_sdiag,
                                    new_sserv,
                                    new_sdate.strip(),
                                    new_sstat,
                                ),
                            )
                            conn.commit()
                            st.success(
                                f"Student record {new_rid.strip()} added to database!"
                            )
                            st.rerun()
                        except sqlite3.IntegrityError:
                            st.error(
                                "Record ID already exists. Please use a unique Record ID."
                            )
                        finally:
                            conn.close()

    with tab_edit:
        with st.container(border=True):
            if not students_df.empty:
                edit_rid = st.selectbox(
                    "Choose Record to Edit",
                    options=students_df["record_id"].tolist(),
                    format_func=lambda rid: (
                        f"{rid} - {strip_trailing_record_id(students_df[students_df['record_id'] == rid]['student_name'].values[0], rid)}"
                    ),
                    key="edit_student_select",
                )
                cur_s = students_df[students_df["record_id"] == edit_rid].iloc[0]
                cur_clean_name = strip_trailing_record_id(
                    cur_s["student_name"], edit_rid
                )
                with st.form("edit_student_form"):
                    e1, e2, e3 = st.columns(3)
                    ed_name = e1.text_input("Student Name", value=cur_clean_name)
                    ed_age = e2.number_input(
                        "Age", min_value=1, max_value=21, value=int(cur_s["age"])
                    )
                    ed_dist = e3.selectbox(
                        "District",
                        KELANTAN_DISTRICTS,
                        index=(
                            KELANTAN_DISTRICTS.index(cur_s["district"])
                            if cur_s["district"] in KELANTAN_DISTRICTS
                            else 0
                        ),
                    )

                    e4, e5, e6 = st.columns(3)
                    stat_opts = ["Verified Active", "Pending Verification"]
                    ed_diag = e4.selectbox(
                        "Diagnosis Category",
                        DIAGNOSIS_CATEGORIES,
                        index=(
                            DIAGNOSIS_CATEGORIES.index(cur_s["diagnosis"])
                            if cur_s["diagnosis"] in DIAGNOSIS_CATEGORIES
                            else 0
                        ),
                    )
                    ed_serv = e5.selectbox(
                        "Required Therapy",
                        THERAPY_SERVICES,
                        index=(
                            THERAPY_SERVICES.index(cur_s["required_service"])
                            if cur_s["required_service"] in THERAPY_SERVICES
                            else 0
                        ),
                    )
                    ed_stat = e6.selectbox(
                        "Status",
                        stat_opts,
                        index=stat_opts.index(cur_s["status"])
                        if cur_s["status"] in stat_opts
                        else 0,
                    )

                    upd_student_clicked = st.form_submit_button(
                        "Update Student Record", type="primary"
                    )

                    if upd_student_clicked:
                        clean_ed_name = strip_trailing_record_id(
                            ed_name.strip(), edit_rid
                        )
                        conn = get_registry_conn()
                        conn.execute(
                            """
                            UPDATE students
                            SET student_name=?, age=?, district=?, diagnosis=?, required_service=?, status=?
                            WHERE record_id=?
                            """,
                            (
                                clean_ed_name,
                                int(ed_age),
                                ed_dist,
                                ed_diag,
                                ed_serv,
                                ed_stat,
                                edit_rid,
                            ),
                        )
                        conn.commit()
                        conn.close()
                        st.success(f"Updated record {edit_rid}!")
                        st.rerun()

    with tab_del:
        with st.container(border=True):
            if not students_df.empty:
                del_rid = st.selectbox(
                    "Select Student Record to Delete",
                    options=students_df["record_id"].tolist(),
                    format_func=lambda rid: (
                        f"{rid} - {strip_trailing_record_id(students_df[students_df['record_id'] == rid]['student_name'].values[0], rid)}"
                    ),
                    key="del_student_select",
                )
                confirm_del = st.checkbox(
                    f"I confirm that I want to permanently delete student record {del_rid}."
                )
                del_student_clicked = st.button(
                    "Delete Selected Student Record",
                    type="primary",
                    disabled=not confirm_del,
                )
                if del_student_clicked:
                    conn = get_registry_conn()
                    conn.execute("DELETE FROM students WHERE record_id=?", (del_rid,))
                    conn.commit()
                    conn.close()
                    st.success(f"Deleted record {del_rid}.")
                    st.rerun()


if __name__ == "__main__":
    if "page_config_set" not in st.session_state:
        st.set_page_config(
            page_title="Student Registry Management",
            layout="wide",
            initial_sidebar_state="expanded",
        )
        st.session_state["page_config_set"] = True
    render_student_registry_page()
