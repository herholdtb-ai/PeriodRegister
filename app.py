import streamlit as st
import pandas as pd
from datetime import datetime
from pathlib import Path
import sys
import os
import json

# --------------------------------------------------
# Project setup
# --------------------------------------------------
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.db_manager import (
    get_learners_by_class,
    get_all_learners,
    save_daily_entry,
    get_all_entries_with_names,
    update_daily_entry,
    delete_daily_entry,
    save_learners_dataframe,
    get_learner_report,
    init_databases
)
from scripts.email_sender import send_daily_reports, send_bulk_range_reports

# Initialize databases to ensure schemas are up to date
init_databases()

st.set_page_config(page_title="Learner Daily Reporting", layout="wide")

import base64
bg_path = PROJECT_ROOT / "config" / "bg_image.dat"
if bg_path.exists():
    try:
        with open(bg_path, "rb") as f:
            encoded_img = base64.b64encode(f.read()).decode()
            st.markdown(f"""
            <style>
            .stApp {{
                background-image: url("data:image/jpeg;base64,{encoded_img}");
                background-size: cover;
                background-repeat: no-repeat;
                background-attachment: fixed;
            }}
            </style>
            """, unsafe_allow_html=True)
    except Exception:
        pass

# --------------------------------------------------
# Options Mapping
# --------------------------------------------------
ATTENDANCE_MAP = {
    "was vandag afwesig vir klas.": 0,
    "was by die skool maar besig met ander aktiwiteite.": 1,
    "het klastoetsgeskryf vandag.": 2,
    "die onderwyser was nie teenwoordig nie, het toesig gehad.": 3,
    "het geen klas gehad vandag nie.": 4,
    "was teenwoordig vandag.": 5
}

HOMEWORK_OPTIONS = [
    "Geen huiswerk gehad die vorige periode nie",
    "Onderwyser afwesig, kon nie werk kontroleer nie.",
    "Leerder afwesig kon nie kontroleer nie.",
    "Leerders word herrinner om werk vorige periode ontvang te voltooi vir die volgende periode.",
    "Leerders het klastoets geskryf vandag, huiswerk was voorbereiding.",
    "Boeke nie by die skool nie",
    "Huiswerk nie gedoen nie",
    "Huiswerk onvolledig gedoen",
    "Huiswerk voltooi maar nie gemerk nie",
    "Huiswerk voltooi en gemerk maar geen regstellings gedoen nie",
    "Huiswerk volledig voltooi"
]

def background_terminate():
    import time
    import subprocess
    time.sleep(2)
    ppid = os.getppid()
    try:
        subprocess.Popen(['taskkill', '/F', '/T', '/PID', str(ppid)], shell=True)
    except Exception:
        pass
    os._exit(0)

def terminate_app():
    st.session_state.terminated = True
    st.rerun()

if st.session_state.get('terminated'):
    st.error("Application has been terminated locally. The server is shutting down...")
    import streamlit.components.v1 as components
    components.html(
        '''
        <div style="font-family: sans-serif; padding: 20px; text-align: center;">
            <p style="color:red; font-size:18px; font-weight:bold;">Application terminated.</p>
            <p>If this page does not close automatically, please click below:</p>
            <button onclick="window.close()" style="padding: 15px 30px; font-size: 18px; cursor: pointer; border:none; border-radius:5px; background-color:#ff4b4b; color:white;">🛑 Close Browser Window</button>
        </div>
        <script>
            setTimeout(function() {
                window.close();
            }, 800);
        </script>
        ''',
        height=250
    )
    import threading
    threading.Thread(target=background_terminate).start()
    st.stop()

# --------------------------------------------------
# Navigation Routing Management
# --------------------------------------------------
if 'page' not in st.session_state:
    st.session_state.page = 'login'

def go_menu(): 
    st.session_state.page = 'menu'
    
LAST_USER_FILE = PROJECT_ROOT / "config" / "last_user.json"

def get_last_email():
    if LAST_USER_FILE.exists():
        try:
            with open(LAST_USER_FILE, 'r') as f:
                return json.load(f).get('email', '')
        except Exception:
            return ""
    return ""

def save_last_email(email):
    with open(LAST_USER_FILE, 'w') as f:
        json.dump({'email': email}, f)

# --------------------------------------------------
# View: Login
# --------------------------------------------------
if st.session_state.page == 'login':
    colA, colB = st.columns([3, 1])
    with colA:
        st.title("🔐 Login")
    with colB:
        st.write("") # Spacer
        if st.button("🛑 Terminate Application", use_container_width=True):
            terminate_app()

    with st.form("login_form"):
        saved_email = get_last_email()
        email = st.text_input("Email Address", value=saved_email)
        pwd = st.text_input("Password", type="password")
        if st.form_submit_button("Enter App"):
            if email and pwd:
                save_last_email(email)
                st.session_state.email = email
                st.session_state.password = pwd
                st.session_state.page = 'menu'
                st.rerun()
            else:
                st.error("Please enter both email and password")

# --------------------------------------------------
# View: Main Menu
# --------------------------------------------------
elif st.session_state.page == 'menu':
    st.title("Main Menu")
    st.markdown(f"**Logged in as:** `{st.session_state.email}`")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("Capture Daily Data", use_container_width=True, icon="📝"):
            st.session_state.page = 'capture'
            st.rerun()
            
    with col2:
        if st.button("Generate Report", use_container_width=True, icon="📊"):
            st.session_state.page = 'report'
            st.rerun()
            
    with col3:
        if st.button("Edit Database", use_container_width=True, icon="🗄️"):
            st.session_state.page = 'edit'
            st.rerun()

    st.divider()
    if st.button("🛑 Terminate Application"):
        terminate_app()

# --------------------------------------------------
# View: Generate Report
# --------------------------------------------------
elif st.session_state.page == 'report':
    st.title("📊 Learner Report")
    
    colA, colB = st.columns([1, 1])
    with colA:
        if st.button("⬅️ Back to Menu", use_container_width=True): 
            go_menu()
            st.rerun()
    with colB:
        if st.button("🛑 Terminate Application", use_container_width=True):
            terminate_app()
            
    st.divider()

    report_opt = st.radio("Report Type", ["View Learner", "View Grade"], horizontal=True)

    col1, col2 = st.columns(2)
    with col1:
        r_class = st.selectbox("Select Class", ["", "Graad 10 (2026)", "Graad 11 (2026)", "Graad 12 (2026)"], key="r_class")
    
    if r_class:
        learners = get_learners_by_class(r_class)
        
        col3, col4 = st.columns(2)
        with col3:
            start_date = st.date_input("Start Date", value=datetime.today().replace(day=1)).strftime("%Y-%m-%d")
        with col4:
            end_date = st.date_input("End Date", value=datetime.today()).strftime("%Y-%m-%d")

        if report_opt == "View Learner":
            learner_names = learners['learner_name'].tolist() if not learners.empty else []
            with col2:
                r_learner_name = st.selectbox("Select Learner", [""] + learner_names, key="r_learner")
                
            if r_learner_name:
                learner_row = learners[learners['learner_name'] == r_learner_name].iloc[0]
                df_report = get_learner_report(learner_row['id'], start_date, end_date)
                
                col5, col6 = st.columns(2)
                with col5:
                    view_btn = st.button("View Report", type="primary", use_container_width=True)
                with col6:
                    email_btn = st.button("Email Report", use_container_width=True)
                    
                if view_btn:
                    if df_report.empty:
                        st.warning("No records found for this period.")
                    else:
                        st.success("Report generated successfully!")
                        st.write(f"Total reported periods: **{len(df_report)}**")
                        ATTENDANCE_MAP_REVERSE = {v: k for k, v in ATTENDANCE_MAP.items()}
                        df_report['attendance_text'] = df_report['present'].map(ATTENDANCE_MAP_REVERSE)
                        
                        st.markdown("### Attendance Output")
                        att_counts = df_report['attendance_text'].value_counts(normalize=True)
                        for stat, fraction in att_counts.items():
                            st.progress(float(fraction), text=f"{stat} ({fraction*100:.1f}%)")
                            
                        st.markdown("### Homework Status Output")
                        hw_counts = df_report['homework_level'].value_counts(normalize=True)
                        for stat, fraction in hw_counts.items():
                            st.progress(float(fraction), text=f"{stat} ({fraction*100:.1f}%)")
                            
                        st.markdown("### Full Records History")
                        st.dataframe(df_report[['date', 'attendance_text', 'homework_level', 'homework_description', 'comments', 'next_intervention_date']], use_container_width=True)

                if email_btn:
                    if df_report.empty:
                        st.warning("No records found for this period to email.")
                    else:
                        with st.spinner("Dispatching email..."):
                            successful_sends, errors = send_bulk_range_reports(
                                [(learner_row, df_report)], 
                                start_date, end_date, 
                                st.session_state.email, 
                                st.session_state.password
                            )
                            if successful_sends:
                                st.success(f"Successfully sent {len(successful_sends)} emails!")
                            if errors:
                                st.error("Errors occurred:")
                                for e in errors: st.write(f"❌ {e}")

        elif report_opt == "View Grade":
            if st.button(f"Bulk Email Report to {r_class}", type="primary"):
                with st.spinner(f"Generating and dispatching reports for entire {r_class}..."):
                    reports_data = []
                    for idx, learner_row in learners.iterrows():
                        df_r = get_learner_report(learner_row['id'], start_date, end_date)
                        if not df_r.empty:
                            reports_data.append((learner_row, df_r))
                            
                    if not reports_data:
                        st.warning("No recorded data for any learner in this class within the date range.")
                    else:
                        successful_sends, errors = send_bulk_range_reports(
                            reports_data, 
                            start_date, end_date, 
                            st.session_state.email, 
                            st.session_state.password
                        )
                        if successful_sends:
                            st.success(f"Successfully processed {len(reports_data)} learners and dispatched {len(successful_sends)} emails!")
                            with st.expander("View successfully sent emails"):
                                for s in successful_sends: st.write(f"✅ {s}")
                        if errors:
                            st.error("Errors occurred:")
                            for e in errors: st.write(f"❌ {e}")

# --------------------------------------------------
# View: Edit Database
# --------------------------------------------------
elif st.session_state.page == 'edit':
    st.title("🗄️ Database Management")
    
    colA, colB = st.columns([1, 1])
    with colA:
        if st.button("⬅️ Back to Menu", use_container_width=True): 
            go_menu()
            st.rerun()
    with colB:
        if st.button("🛑 Terminate Application", use_container_width=True):
            terminate_app()
            
    st.divider()

    # Handle feedback messages from session state
    if "edit_msg" in st.session_state:
        msg_type, msg_text = st.session_state.pop("edit_msg")
        if msg_type == "success": st.success(msg_text)
        elif msg_type == "warning": st.warning(msg_text)
        elif msg_type == "error": st.error(msg_text)

    from src.db_manager import add_learner, update_learner, delete_learner
    
    db_to_manage = st.radio("Database to Manage:", ["Learners", "Daily Entries"], horizontal=True)

    if db_to_manage == "Learners":
        tab1, tab2, tab3, tab4, tab5 = st.tabs(["View Records", "Add Record", "Edit / Delete", "CSV Options", "System Settings"])

        learners_df = get_all_learners()

        with tab1:
            st.subheader("Current Learner Roster")
            st.dataframe(learners_df, use_container_width=True, hide_index=True)

        with tab2:
            st.subheader("Add New Learner")
            with st.form("add_learner_form", clear_on_submit=True):
                n_name = st.text_input("Learner Name (Fltr. Surname Name)")
                n_class = st.selectbox("Class", ["Graad 10 (2026)", "Graad 11 (2026)", "Graad 12 (2026)"])
                n_lemail = st.text_input("Learner Email")
                n_pname = st.text_input("Parent Name")
                n_pemail = st.text_input("Parent Email")
                
                if st.form_submit_button("➕ Append to Database", type="primary"):
                    if n_name.strip() != "":
                        add_learner(n_name, n_class, n_lemail, n_pemail, n_pname)
                        st.success(f"Successfully added {n_name}!")
                        st.rerun()
                    else:
                        st.error("Learner Name is fundamentally required.")

        with tab3:
            st.subheader("Modify Existing Record")
            if not learners_df.empty:
                mod_class = st.selectbox("Filter Class", ["", "Graad 10 (2026)", "Graad 11 (2026)", "Graad 12 (2026)"], key="mod_c")
                if mod_class:
                    filtered_df = learners_df[learners_df['class_name'] == mod_class]
                    selected_name = st.selectbox("Select Learner", [""] + filtered_df['learner_name'].tolist())
                    if selected_name:
                        l_row = filtered_df[filtered_df['learner_name'] == selected_name].iloc[0]
                        
                        with st.form("update_learner_form"):
                            u_name = st.text_input("Learner Name", value=l_row['learner_name'])
                            u_class_opts = ["Graad 10 (2026)", "Graad 11 (2026)", "Graad 12 (2026)"]
                            default_class_idx = u_class_opts.index(l_row['class_name']) if l_row['class_name'] in u_class_opts else 0
                            u_class = st.selectbox("Class", u_class_opts, index=default_class_idx)
                            
                            u_lemail = st.text_input("Learner Email", value=l_row['learner_email'] if pd.notna(l_row['learner_email']) else "")
                            u_pname = st.text_input("Parent Name", value=l_row['parent_name'] if pd.notna(l_row['parent_name']) else "")
                            u_pemail = st.text_input("Parent Email", value=l_row['parent_email'] if pd.notna(l_row['parent_email']) else "")
                            
                            colU, colD = st.columns(2)
                            with colU:
                                sub_update = st.form_submit_button("🔄 Update Record", type="primary", use_container_width=True)
                            with colD:
                                sub_delete = st.form_submit_button("🗑️ Delete Record", use_container_width=True)
                                
                            if sub_update:
                                update_learner(int(l_row['id']), u_name, u_class, u_lemail, u_pemail, u_pname)
                                st.success(f"Updating {u_name} successful!")
                                st.rerun()
                                
                            if sub_delete:
                                delete_learner(int(l_row['id']))
                                st.warning(f"Purging {l_row['learner_name']} system-wide successful!")
                                st.rerun()

        with tab4:
            st.subheader("CSV Backup Pipeline")
            st.info("Download your current records, natively edit them in Excel, and securely upload them back in here to mass-update everything seamlessly!")
            
            csv_buffer = learners_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="⬇️ Download Current Roster [CSV]",
                data=csv_buffer,
                file_name="learners_export.csv",
                mime="text/csv",
                type="primary"
            )
            st.divider()
            st.markdown("### Secure Batch Import")
            uploaded_file = st.file_uploader("Upload an amended CSV configuration", type=["csv"])
            if uploaded_file is not None:
                try:
                    new_df = pd.read_csv(uploaded_file)
                    st.dataframe(new_df.head(), use_container_width=True)
                    if st.button("🚨 Overwrite Master Database with CSV", use_container_width=True):
                        save_learners_dataframe(new_df)
                        st.success("Successfully synced uploaded constraints to production!")
                        st.rerun()
                except Exception as e:
                    st.error(f"Error parsing CSV payload natively: {e}")

        with tab5:
            st.subheader("System Settings")
            st.info("Upload an image to act as the global background of your application! It updates instantly.")
            bg_upload = st.file_uploader("Upload App Background", type=["png", "jpg", "jpeg"])
            if bg_upload is not None:
                if st.button("Apply New Background", type="primary"):
                    bg_path_save = PROJECT_ROOT / "config" / "bg_image.dat"
                    with open(bg_path_save, "wb") as f:
                        f.write(bg_upload.read())
                    st.success("Background applied natively!")
                    st.rerun()
                    
            bg_path_check = PROJECT_ROOT / "config" / "bg_image.dat"
            if bg_path_check.exists():
                st.divider()
                if st.button("🗑️ Remove Custom Background"):
                    os.remove(bg_path_check)
                    st.success("Global background purged!")
                    st.rerun()

    else: # Daily Entries Management
        tab1, tab2 = st.tabs(["View Daily Records", "Edit / Delete"])
        entries_df = get_all_entries_with_names()

        with tab1:
            st.subheader("Daily History")
            st.dataframe(entries_df, use_container_width=True, hide_index=True)

        with tab2:
            st.subheader("Modify Daily Entry")
            if not entries_df.empty:
                sel_date = st.date_input("Filter by Date", value=datetime.today())
                date_str = sel_date.strftime("%Y-%m-%d")
                
                day_entries = entries_df[entries_df['date'] == date_str]
                
                if day_entries.empty:
                    st.info(f"No records found for {date_str}")
                else:
                    selected_learner = st.selectbox("Select Learner to Edit", [""] + day_entries['learner_name'].tolist())
                    
                    if selected_learner:
                        e_row = day_entries[day_entries['learner_name'] == selected_learner].iloc[0]
                        
                        with st.form("update_entry_form"):
                            u_date = st.date_input("Date", value=datetime.strptime(e_row['date'], "%Y-%m-%d"))
                            
                            ATT_REV = {v: k for k, v in ATTENDANCE_MAP.items()}
                            current_att_text = ATT_REV.get(e_row['present'], list(ATTENDANCE_MAP.keys())[0])
                            u_att = st.radio("Attendance Status", list(ATTENDANCE_MAP.keys()), index=list(ATTENDANCE_MAP.keys()).index(current_att_text))
                            
                            hw_opts = HOMEWORK_OPTIONS
                            current_hw = e_row['homework_level']
                            hw_idx = hw_opts.index(current_hw) if current_hw in hw_opts else 0
                            u_hw_level = st.radio("Homework Status", hw_opts, index=hw_idx)
                            
                            u_hw_desc = st.text_input("Next Period Homework", value=e_row['homework_description'] if pd.notna(e_row['homework_description']) else "")
                            u_comments = st.text_area("General Announcement / Comments", value=e_row['comments'] if pd.notna(e_row['comments']) else "")
                            u_next_int = st.date_input("Next Intervention Date", value=datetime.strptime(e_row['next_intervention_date'], "%Y-%m-%d") if pd.notna(e_row['next_intervention_date']) else datetime.today())
                            
                            colU, colD = st.columns(2)
                            with colU:
                                if st.form_submit_button("🔄 Update Entry", type="primary", use_container_width=True):
                                    update_daily_entry(
                                        int(e_row['id']), 
                                        u_date.strftime("%Y-%m-%d"),
                                        ATTENDANCE_MAP[u_att],
                                        u_hw_level,
                                        u_hw_desc,
                                        u_comments,
                                        u_next_int.strftime("%Y-%m-%d")
                                    )
                                    st.session_state.edit_msg = ("success", f"Entry for {selected_learner} on {u_date.strftime('%Y-%m-%d')} updated successfully!")
                                    st.rerun()
                            with colD:
                                if st.form_submit_button("🗑️ Delete Entry", use_container_width=True):
                                    delete_daily_entry(int(e_row['id']))
                                    st.session_state.edit_msg = ("warning", f"Entry for {selected_learner} on {e_row['date']} has been purged!")
                                    st.rerun()

# --------------------------------------------------
# View: Capture Daily Data
# --------------------------------------------------
elif st.session_state.page == 'capture':
    st.title("Capture Daily Data")
    colA, colB = st.columns([1, 1])
    with colA:
        if st.button("⬅️ Back to Menu", use_container_width=True): 
            go_menu()
            st.rerun()
    with colB:
        if st.button("🛑 Terminate Application", use_container_width=True):
            terminate_app()
    st.divider()

    # Session states initialization for memory resets
    if "c_class" not in st.session_state: st.session_state.c_class = ""
    if "c_learner" not in st.session_state: st.session_state.c_learner = ""

    if st.session_state.pop("clear_class_flag", False):
        st.session_state.c_class = ""
        st.session_state.c_learner = ""
    elif st.session_state.pop("clear_learner_flag", False):
        st.session_state.c_learner = ""

    if "save_success_msg" in st.session_state:
        st.success(st.session_state.pop("save_success_msg"))
    
    # 1-5 Global Form Inputs
    col1, col2 = st.columns(2)
    with col1:
        selected_class = st.selectbox(
            "Select Class", 
            ["", "Graad 10 (2026)", "Graad 11 (2026)", "Graad 12 (2026)"], 
            key="c_class"
        )
        selected_date = st.date_input(
            "Select Date", 
            value=datetime.today()
        )
        next_int_date = st.date_input(
            "Next Intervention Date", 
            value=datetime.today()
        )
        
    with col2:
        next_hw = st.text_input("Next Period Homework")
        gen_ann = st.text_area("General Announcement")

    if selected_class:
        st.subheader(f"Learner Settings ({selected_class})")
        
        # Load active learners from DB
        learners = get_learners_by_class(selected_class)
        
        # Define custom sort key: Surname first (desc), then Name (desc)
        def learner_sort_key(name):
            parts = name.strip().split()
            if not parts: return ("", "")
            surname = parts[-1]
            firstname = " ".join(parts[:-1])
            return (surname, firstname)
            
        learner_names = sorted(learners['learner_name'].tolist(), key=learner_sort_key, reverse=True) if not learners.empty else []
        
        # 6-8 Individual Form Inputs: 5-Column Grid for Learner Selection
        if learner_names:
            cols = st.columns(5)
            for i, name in enumerate(learner_names):
                is_selected = (st.session_state.get('c_learner') == name)
                if cols[i % 5].button(
                    name, 
                    key=f"btn_l_{name}", 
                    type="primary" if is_selected else "secondary", 
                    use_container_width=True
                ):
                    st.session_state.c_learner = name
                    st.rerun()
            
            # Show current selection
            current_l = st.session_state.get('c_learner', '')
            if current_l:
                st.info(f"📍 Current Selection: **{current_l}**")
            else:
                st.warning("⚠️ No learner selected")
            
            selected_learner_name = current_l
        else:
            selected_learner_name = ""
        
        col_rad1, col_rad2 = st.columns(2)
        with col_rad1:
            attendance_text = st.radio("Attendance Status", list(ATTENDANCE_MAP.keys()))
        with col_rad2:
            hw_level = st.radio("Homework Status", HOMEWORK_OPTIONS)

        def attempt_save():
            """Executes row commit functionality"""
            if selected_learner_name:
                learner_row = learners[learners['learner_name'] == selected_learner_name].iloc[0]
                save_daily_entry(
                    date=selected_date.strftime("%Y-%m-%d"),
                    learner_id=learner_row['id'],
                    present=ATTENDANCE_MAP[attendance_text],
                    hw_level=hw_level,
                    hw_desc=next_hw,
                    comments=gen_ann,
                    next_int_date=next_int_date.strftime("%Y-%m-%d")
                )
                return True
            else:
                st.error("Please select a Learner first.")
                return False

        st.divider()
        colA, colB, colC = st.columns(3)
        
        with colA:
            if st.button("Save and new learner", use_container_width=True):
                if attempt_save():
                    st.session_state.clear_learner_flag = True
                    st.session_state.save_success_msg = f"Saved for {selected_learner_name}! Ready for new learner."
                    st.rerun()

        with colB:
            if st.button("Save and new class", use_container_width=True):
                if attempt_save():
                    st.session_state.clear_class_flag = True
                    st.session_state.save_success_msg = f"Saved for {selected_learner_name}! Clearing class."
                    st.rerun()

        with colC:
            if st.button("Send emails", use_container_width=True, type="primary"):
                st.info("Sending emails...")
                successful_sends, errors = send_daily_reports(
                    sender_email=st.session_state.email,
                    app_password=st.session_state.password,
                    date=selected_date.strftime("%Y-%m-%d")
                )
                
                if successful_sends:
                    st.success(f"Successfully sent {len(successful_sends)} emails!")
                    with st.expander("View successfully sent emails list"):
                        for success in successful_sends:
                            st.write(f"✅ {success}")
                else:
                    st.info("No valid emails were successfully sent.")

                if errors:
                    st.error("Encountered errors while sending some emails:")
                    for err in errors:
                        st.write(f"❌ {err}")
