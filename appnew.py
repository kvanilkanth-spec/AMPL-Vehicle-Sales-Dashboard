import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import os
import time
import io
import shutil
import numpy as np
import json
import base64 
import bcrypt 
import sqlite3 
import re

# 1. Page Configuration & Premium Custom CSS
st.set_page_config(page_title="Vehicle Sales System", layout="wide", page_icon="🚗")

st.markdown("""
<style>
    div[data-testid="metric-container"] {
        background-color: #ffffff;
        border: 1px solid #e0e0e0;
        padding: 15px 20px;
        border-radius: 10px;
        box-shadow: 2px 4px 10px rgba(0,0,0,0.05);
        transition: transform 0.3s ease;
    }
    div[data-testid="metric-container"]:hover {
        transform: translateY(-5px);
        box-shadow: 2px 8px 15px rgba(0,0,0,0.1);
    }
    h1, h2, h3 {
        color: #1E3A8A;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    }
    /* Active Menu Styling */
    .stRadio div[role="radiogroup"] > label {
        background-color: #f8f9fa;
        padding: 10px 15px;
        border-radius: 8px;
        border: 1px solid #e0e0e0;
        margin-bottom: 5px;
        transition: all 0.2s ease;
    }
    .stRadio div[role="radiogroup"] > label:hover {
        background-color: #e6f2ff;
        border-color: #1E3A8A;
    }
</style>
""", unsafe_allow_html=True)

# --- PASSWORD HASHING HELPERS ---
def hash_password(password): return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
def verify_password(password, hashed):
    try: return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    except ValueError: return False

# --- USER AUTHENTICATION & MANAGEMENT SYSTEM ---
USERS_FILE = "user_db.json"

ALL_MODULES = [
    "Dashboard", "Search & Edit", "Financial Reports", "OEM Pending Analysis", 
    "Performance & Profitability", "Compliance & RTO Tracker", 
    "F&I Payout Tracker", "AI Smart Search", "All Report", "Sale Analysis", "Master Report Builder",
    "DSR Executive View", "Multi-Year Target vs Achv Hub"
]

DEFAULT_USERS = {
    "admin": {"password": hash_password("admin123"), "role": "admin", "name": "System Admin", "access": ALL_MODULES},
    "manager": {"password": hash_password("manager1"), "role": "manager", "name": "Sales Manager", "access": ["Dashboard", "Financial Reports", "OEM Pending Analysis", "Performance & Profitability", "Compliance & RTO Tracker", "F&I Payout Tracker", "AI Smart Search", "All Report", "Sale Analysis", "Master Report Builder", "DSR Executive View", "Multi-Year Target vs Achv Hub"]},
    "sales": {"password": hash_password("sales1"), "role": "sales", "name": "Sales Executive", "access": ["Dashboard", "OEM Pending Analysis", "Performance & Profitability", "AI Smart Search", "All Report", "Master Report Builder", "DSR Executive View", "Multi-Year Target vs Achv Hub"]}
}

TARGETS_DB_FILE = "targets_db.json"

def load_targets_db():
    if not os.path.exists(TARGETS_DB_FILE): return {}
    try:
        with open(TARGETS_DB_FILE, 'r') as f: return json.load(f)
    except: return {}

def save_targets_db(data):
    with open(TARGETS_DB_FILE, 'w') as f: json.dump(data, f)

def format_lakhs(value):
    if isinstance(value, (int, float)):
        try: val_str = "{:.0f}".format(value)
        except: return value
        if "." in val_str: 
            head, decimal = val_str.split(".")
        else: head, decimal = val_str, ""
        is_neg = head.startswith("-")
        if is_neg: head = head[1:]
        if len(head) <= 3: res = head
        else:
            last3 = head[-3:]
            rest = head[:-3]
            rev = rest[::-1]
            chunks = [rev[i:i+2] for i in range(0, len(rev), 2)]
            res = ",".join(chunks)[::-1] + "," + last3
        if is_neg: res = "-" + res
        return res + ("." + decimal if decimal else "")
    return value

def load_users():
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'w') as f:
            json.dump(DEFAULT_USERS, f, indent=2)
        return DEFAULT_USERS
    try:
        with open(USERS_FILE, 'r') as f:
            data = json.load(f)
            for u in data:
                if data[u].get('role') == 'admin':
                    data[u]['access'] = ALL_MODULES
                elif 'access' not in data[u] or not data[u]['access']:
                    data[u]['access'] = ["Dashboard"]
            return data
    except Exception:
        return DEFAULT_USERS

def save_users(users):
    with open(USERS_FILE, 'w') as f: json.dump(users, f)

USER_AUDIT_LOG_FILE = "user_activity_log.json"

SUBTAB_CATALOG = {
    "Financial Reports": [
        "💵 1. Executive Margin & Register",
        "🏷️ 2. Complete 19-Scheme Discount Breakdown",
        "📅 3. Month-on-Month Financial Matrix",
        "⚖️ 4. Per-Vehicle Unit Economics",
        "🚗 5. Vehicle-Level (VIN) Ledger & Export",
        "📥 6. One-Click Master Financial Workbook (All Sheets)"
    ],
    "OEM Pending Analysis": [
        "📊 Overview & Downloads",
        "⏳ Aging Analysis",
        "✂️ Rejection Tracker",
        "🔍 Smart Drill-Down"
    ],
    "Performance & Profitability": [
        "🏆 1. Rankings, Targets vs ACH & F&I Scorecard",
        "🌍 2. 360° Deep-Dive Profile (FSC / ASM / SM / Outlet / Segment)",
        "📈 3. Month-on-Month Trend & Finance/Insurance",
        "🛡️ 4. Margin Leakage & Loss Radar"
    ],
    "Compliance & RTO Tracker": [
        "🔍 1. Instant Chassis Lookup & Live TR/PR Updater (Auto-Saves to Excel)",
        "⚡ 2. Bulk Pending PR & TR Quick-Update Sheet",
        "📊 3. Dynamic RTO Reports (Outlet / RTA / Consultant / Segment / Month)",
        "⏳ 4. Aging Radar & Escalation Tracker",
        "📥 5. Complete RTO Audit Ledger & Multi-Sheet Workbook"
    ],
    "F&I Payout Tracker": [
        "💳 1. Finance & Bank Payout Command",
        "🛡️ 2. Insurance & Policy Analytics",
        "🏆 3. Team & Outlet F&I Scorecard (Rankings)",
        "📈 4. Month-on-Month F&I Trend",
        "🔍 5. Vehicle Audit Ledger & Master Workbook"
    ],
    "All Report": [
        "🏆 Leaderboard",
        "👨‍💼 Consultant",
        "🚗 Segment",
        "👔 ASM",
        "📅 Month-wise"
    ],
    "Sale Analysis": [
        "👤 Consultant Wise", "👔 ASM Wise", "🕴️ SM Wise", "🏢 Outlet Wise",
        "🚗 Segment Wise", "🔗 Hierarchy Wise", "📅 Month on Month", "🚙 Model Wise"
    ],
    "Multi-Year Target vs Achv Hub": [
        "✏️ 1. Billing Tgt Vs Achv",
        "🚗 2. Model-Wise Retail Tgt Vs Achv (DMS + 4 Auto-Tally)",
        "👨‍💼 3. FSC-Wise Retail Tgt Vs Achv (Manual TGT + Auto Pure-Retail ACH & New Joinee Sync)",
        "➕ 4. Add / Rename Models & New Joinee FSCs",
        "📊 5. Multi-Year YoY Comparison (Billing, Model Retail & FSC Retail)"
    ]
}

def _all_subtabs_flat():
    return {t: list(subs) for t, subs in SUBTAB_CATALOG.items()}

def _log_user_audit(actor, action, target_user, details=""):
    logs = []
    if os.path.exists(USER_AUDIT_LOG_FILE):
        try:
            with open(USER_AUDIT_LOG_FILE, "r", encoding="utf-8") as f_a:
                loaded = json.load(f_a)
                if isinstance(loaded, list):
                    logs = loaded
        except Exception:
            logs = []
    logs.append({
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "actor": str(actor),
        "action": str(action),
        "target_user": str(target_user),
        "details": str(details)
    })
    with open(USER_AUDIT_LOG_FILE, "w", encoding="utf-8") as f_w:
        json.dump(logs[-200:], f_w, indent=2)

def get_allowed_subtabs(tab_name, default_subtabs):
    if st.session_state.get("role") == "admin":
        return default_subtabs
    sub_map = st.session_state.get("subtab_access", {})
    if not isinstance(sub_map, dict) or tab_name not in sub_map:
        return default_subtabs
    chosen = [s for s in sub_map.get(tab_name, []) if s in default_subtabs]
    return chosen if chosen else default_subtabs[:1]

def login_page():
    st.markdown("<h1 style='text-align: center; color: #1E3A8A;'>🔒 Secure Corporate Login</h1>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 1.5, 1])
    with c2:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", use_container_width=True)
            if submitted:
                current_users = load_users()
                if username in current_users and verify_password(password, current_users[username]['password']):
                    u_rec = current_users[username]
                    if not bool(u_rec.get('active', True)):
                        st.error("❌ Account is disabled. Contact Admin.")
                    elif str(u_rec.get('expires_on', '')).strip() and time.strftime('%Y-%m-%d') > str(u_rec.get('expires_on', '')).strip():
                        st.error("❌ Account access expired. Contact Admin.")
                    else:
                        st.session_state['authenticated'] = True
                        st.session_state['user'] = username
                        st.session_state['role'] = u_rec['role']
                        st.session_state['name'] = u_rec['name']
                        st.session_state['access'] = u_rec.get('access', [])
                        st.session_state['subtab_access'] = u_rec.get('subtab_access', _all_subtabs_flat())
                        st.session_state['allowed_outlets'] = u_rec.get('allowed_outlets', [])
                        st.session_state['allowed_segments'] = u_rec.get('allowed_segments', [])
                        _log_user_audit(username, 'LOGIN', username)
                        st.success(f"Welcome {u_rec['name']}!")
                        time.sleep(0.5); st.rerun()
                else: st.error("❌ Invalid Credentials")

if 'authenticated' not in st.session_state: st.session_state['authenticated'] = False

if not st.session_state['authenticated']: login_page()
else:
    REPORTS_FOLDER = "All_Year_Reports"
    TARGETS_FOLDER = "Targets_Data"
    SHEET_NAME = "Retail Format"
    DB_FOLDER = "tally_tos_database"
    BACKUP_FOLDER = "backups"
    DB_NAME = "vehicle_sales.db" 

    if not os.path.exists(REPORTS_FOLDER): os.makedirs(REPORTS_FOLDER)
    if not os.path.exists(TARGETS_FOLDER): os.makedirs(TARGETS_FOLDER)
    if not os.path.exists(DB_FOLDER): os.makedirs(DB_FOLDER)
    if not os.path.exists(BACKUP_FOLDER): os.makedirs(BACKUP_FOLDER)

    def sanitize_df_for_sql(df_to_clean):
        df_cleaned = df_to_clean.copy()
        for col in df_cleaned.columns:
            if 'datetime' in str(df_cleaned[col].dtype):
                df_cleaned[col] = df_cleaned[col].astype(str)
            elif str(df_cleaned[col].dtype) == 'uint64': 
                df_cleaned[col] = df_cleaned[col].astype(str)
            elif df_cleaned[col].dtype == 'object': 
                df_cleaned[col] = df_cleaned[col].apply(lambda x: str(x) if type(x).__name__ == 'Timestamp' or isinstance(x, int) else x)
        return df_cleaned

    def sync_excel_to_sql():
        all_files = [f for f in os.listdir(REPORTS_FOLDER) if f.endswith('.xlsx') and not f.startswith('~')]
        if not all_files:
            st.warning(f"⚠️ No Excel files found in the '{REPORTS_FOLDER}' folder.")
            return False
        df_list = []
        for file in all_files:
            try: df_list.append(pd.read_excel(os.path.join(REPORTS_FOLDER, file), sheet_name=SHEET_NAME))
            except Exception as e: st.error(f"Error reading {file}: {e}")
        if df_list:
            try:
                df_combined = pd.concat(df_list, ignore_index=True)
                df_combined.columns = df_combined.columns.str.strip()
                df_combined = sanitize_df_for_sql(df_combined)
                
                conn = sqlite3.connect(DB_NAME)
                df_combined.to_sql('sales_data', conn, if_exists='replace', index=False)
                conn.close()
                return True
            except Exception as e:
                st.error(f"Excel to SQL Merge Error: {e}")
                return False
        return False

    def get_db_timestamp():
        return os.path.getmtime(DB_NAME) if os.path.exists(DB_NAME) else 0

    @st.cache_data(show_spinner=False) 
    def load_data(last_modified_time):
        if not os.path.exists(DB_NAME):
            if not sync_excel_to_sql(): return None
        try:
            conn = sqlite3.connect(DB_NAME)
            df = pd.read_sql_query("SELECT * FROM sales_data", conn)
            conn.close()
            df.columns = df.columns.str.strip()
            if 'Invoice Date' in df.columns: df['Invoice Date'] = pd.to_datetime(df['Invoice Date'], errors='coerce')
            if 'Chassis No.' in df.columns: df['Chassis No.'] = df['Chassis No.'].astype(str).str.strip()
            
            # Normalize Credit Note column typo variations across F24-25, F25-26, F26-27
            if 'TOTAL Credit Note Amout OEM' in df.columns and 'TOTAL Credit Note Amount OEM' not in df.columns:
                df['TOTAL Credit Note Amount OEM'] = df['TOTAL Credit Note Amout OEM']
            if 'TOTAL Credit Note Amout INTERNAL' in df.columns and 'TOTAL Credit Note Amount INTERNAL' not in df.columns:
                df['TOTAL Credit Note Amount INTERNAL'] = df['TOTAL Credit Note Amout INTERNAL']

            oem_sub_cols = [
                'OEM - RETAIL SCHEME', 'OEM - CORPORATE SCHEME', 'OEM - EXCHANGE SCHEME', 
                'OEM - SPECIAL SCHEME', 'OEM - WHOLESALE SUPPORT', 'OEM - LOYALTY BONUS', 'OEM - OTHERS'
            ]
            rec_oem_sub_cols = [
                'RECEIVED OEM - RETAIL SCHEME', 'RECEIVED OEM - CORPORATE SCHEME', 'RECEIVED OEM - EXCHANGE SCHEME', 
                'RECEIVED OEM - SPECIAL SCHEME', 'RECEIVED OEM - WHOLESALE SUPPORT', 'RECEIVED OEM - LOYALTY BONUS', 'RECEIVED OEM - OTHERS'
            ]
            int_sub_cols = [
                'INTERNAL - RETAIL SCHEME', 'INTERNAL - CORPORATE SCHEME', 'INTERNAL - EXCHANGE SUPPORT', 
                'INTERNAL - Accessories Discount', 'INTERNAL - Dealer Cash Discount', 'INTERNAL - Employee Discount', 
                'INTERNAL - Referral Bonus', 'INTERNAL - EW Scheme', 'INTERNAL - Depreciation', 
                'INTERNAL - Other discounts', 'INTERNAL - Additional Special discount', 'INTERNAL - Loyalty Scheme'
            ]
            core_numeric_cols = [
                'Sale Invoice Amount With GST', 'Sale Invoice Amount Basic Value', 
                'Purchase With GST Value', 'Purchase Basic Value', 
                'TOTAL OEM DISCOUNTS', 'TOTAL OEM NET DISCOUNTS',
                'TOTAL INTERNAL DISCOUNTS', 'TOTAL INTERNAL NET DISCOUNTS', 
                'TOTAL OEM & INTERNAL NET DISCOUNTS', 'TOTAL Credit Note Amount OEM', 
                'TOTAL Credit Note Amount INTERNAL', 'TOTAL Credit Note NET DISCOUNT', 
                'MARGIN', 'TOTAL RECEIVED OEM NET DISCOUNTS', 'FINAL MARGIN', 
                'Expected Final Margin', 'Negitive / Heigh Margin Gap',
                'Accessories Basic Value', 'IDV', 'OD PREMIUM', 'PREMIUM',
                'Sale AgingDays', 'Finance Payout receivable', 'Loan Amount', 
                'TR Amount', 'PR Ordered Amount', 'Month Wise FSC Target', 
                'FSC Tenure (Months)', 'DMS Total Discounts'
            ]
            
            # Convert all sub-columns and totals to numeric cleanly
            for col in oem_sub_cols + rec_oem_sub_cols + int_sub_cols + core_numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0.0)
                else:
                    df[col] = 0.0

            # 1. Exact Excel Formula for CM (TOTAL OEM NET DISCOUNTS) = Sum of AD:AJ (7 OEM Schemes)
            calc_cm = df[oem_sub_cols].sum(axis=1)
            raw_cm = np.where(df['TOTAL OEM NET DISCOUNTS'] != 0, df['TOTAL OEM NET DISCOUNTS'], df['TOTAL OEM DISCOUNTS'])
            df['TOTAL OEM NET DISCOUNTS'] = np.where(raw_cm != 0, raw_cm, calc_cm)
            df['TOTAL OEM DISCOUNTS'] = df['TOTAL OEM NET DISCOUNTS']

            # 2. Exact Excel Formula for CN (TOTAL INTERNAL NET DISCOUNTS) = Sum of AK:AV (12 Internal Schemes)
            calc_cn = df[int_sub_cols].sum(axis=1)
            raw_cn = np.where(df['TOTAL INTERNAL NET DISCOUNTS'] != 0, df['TOTAL INTERNAL NET DISCOUNTS'], df['TOTAL INTERNAL DISCOUNTS'])
            df['TOTAL INTERNAL NET DISCOUNTS'] = np.where(raw_cn != 0, raw_cn, calc_cn)
            df['TOTAL INTERNAL DISCOUNTS'] = df['TOTAL INTERNAL NET DISCOUNTS']

            # 3. Exact Excel Formula for CO (TOTAL OEM & INTERNAL NET DISCOUNTS) = CM + CN
            df['TOTAL OEM & INTERNAL NET DISCOUNTS'] = df['TOTAL OEM NET DISCOUNTS'] + df['TOTAL INTERNAL NET DISCOUNTS']
            df['TOTAL_DISC_CALC'] = df['TOTAL OEM & INTERNAL NET DISCOUNTS']

            # 4. Exact Excel Formula for CP (TOTAL Credit Note NET DISCOUNT) = AW + AX
            calc_cp = df['TOTAL Credit Note Amount OEM'] + df['TOTAL Credit Note Amount INTERNAL']
            df['TOTAL Credit Note NET DISCOUNT'] = np.where(df['TOTAL Credit Note NET DISCOUNT'] != 0, df['TOTAL Credit Note NET DISCOUNT'], calc_cp)

            # 5. Exact Excel Formula for CQ (TOTAL RECEIVED OEM NET DISCOUNTS) = Sum of 7 Received OEM Columns
            calc_cq = df[rec_oem_sub_cols].sum(axis=1)
            df['TOTAL RECEIVED OEM NET DISCOUNTS'] = np.where(df['TOTAL RECEIVED OEM NET DISCOUNTS'] != 0, df['TOTAL RECEIVED OEM NET DISCOUNTS'], calc_cq)

            # 6. Exact Excel Formula for AY (MARGIN) = W (Sale Basic) - AC (Purchase Basic) - CP (Credit Note Net Discount)
            calc_ay = df['Sale Invoice Amount Basic Value'] - df['Purchase Basic Value'] - df['TOTAL Credit Note NET DISCOUNT']
            df['MARGIN'] = np.where(df['MARGIN'] != 0, df['MARGIN'], np.where((df['Sale Invoice Amount Basic Value'] != 0) & (df['Purchase Basic Value'] != 0), calc_ay, 0.0))

            # 7. Exact Excel Formula for DB (Expected Final Margin) = AY (MARGIN) + CM (TOTAL OEM NET DISCOUNTS) + DC (Negitive / Heigh Margin Gap)
            calc_db = df['MARGIN'] + df['TOTAL OEM NET DISCOUNTS'] + df['Negitive / Heigh Margin Gap']
            df['Expected Final Margin'] = np.where(df['Expected Final Margin'] != 0, df['Expected Final Margin'], calc_db)

            # 8. Exact Excel Formula for CL (FINAL MARGIN) = AY (MARGIN) + CQ (TOTAL RECEIVED OEM NET DISCOUNTS)
            calc_cl = df['MARGIN'] + df['TOTAL RECEIVED OEM NET DISCOUNTS']
            df['FINAL MARGIN'] = np.where(df['FINAL MARGIN'] != 0, df['FINAL MARGIN'], calc_cl)

            # 9. Exact Excel Formula for CS (TOTAL OEM NET DISCOUNT PENDINGS) = ROUND(CM - CQ, 0)
            scheme_pairs = [
                ('OEM - RETAIL SCHEME', 'RECEIVED OEM - RETAIL SCHEME', 'Pending Retail'),
                ('OEM - CORPORATE SCHEME', 'RECEIVED OEM - CORPORATE SCHEME', 'Pending Corporate'),
                ('OEM - EXCHANGE SCHEME', 'RECEIVED OEM - EXCHANGE SCHEME', 'Pending Exchange'),
                ('OEM - SPECIAL SCHEME', 'RECEIVED OEM - SPECIAL SCHEME', 'Pending Special'),
                ('OEM - WHOLESALE SUPPORT', 'RECEIVED OEM - WHOLESALE SUPPORT', 'Pending Wholesale'),
                ('OEM - LOYALTY BONUS', 'RECEIVED OEM - LOYALTY BONUS', 'Pending Loyalty'),
                ('OEM - OTHERS', 'RECEIVED OEM - OTHERS', 'Pending Others')
            ]
            for g_c, r_c, p_c in scheme_pairs:
                diff_v = df[g_c] - df[r_c]
                df[p_c] = np.where(diff_v > 1, diff_v, 0.0)
            df['TOTAL OEM NET DISCOUNT PENDINGS'] = (df['TOTAL OEM NET DISCOUNTS'] - df['TOTAL RECEIVED OEM NET DISCOUNTS']).round(0)
            df['PENDING_TOTAL'] = np.maximum(df['TOTAL OEM NET DISCOUNT PENDINGS'], 0.0)

            short_cols = [c for c in df.columns if 'SHORT / EXCESS' in c.upper()]
            for col in short_cols: df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            cn_date_cols = [c for c in df.columns if 'CN DATE' in c.upper()]
            for col in cn_date_cols: df[col] = pd.to_datetime(df[col], errors='coerce')
            return df
        except Exception as e:
            st.error(f"DB Error: {e}"); return None

    # --- AUTO-SYNC TARGETS FUNCTION ---
    @st.cache_data(show_spinner=False)
    def load_all_targets_from_folder(folder_path):
        fsc_data = []
        mod_data = []
        if not os.path.exists(folder_path):
            return None, None
            
        all_files = [f for f in os.listdir(folder_path) if f.endswith('.xlsx') and not f.startswith('~')]
        
        for file in all_files:
            filepath = os.path.join(folder_path, file)
            try:
                if 'FSC' in file.upper() or 'CONSULTANT' in file.upper():
                    df1 = pd.read_excel(filepath)
                    cols = df1.columns
                    for i in range(1, len(cols)):
                        if str(df1.iloc[0, i]).strip().upper() == 'TGT':
                            month_val = cols[i-1]
                            if 'datetime' in str(type(month_val)) or isinstance(month_val, pd.Timestamp):
                                month_str = month_val.strftime('%b').upper()
                                for j in range(1, len(df1)):
                                    name = str(df1.iloc[j, 0]).strip().upper()
                                    tgt = df1.iloc[j, i]
                                    if pd.notna(name) and name != 'NAN' and pd.notna(tgt):
                                        try:
                                            tgt_val = float(tgt)
                                            if tgt_val > 0:
                                                fsc_data.append({'Entity': name, 'Month': month_str, 'Target': tgt_val})
                                        except: pass
                else:
                    df2 = pd.read_excel(filepath, sheet_name=0)
                    row0 = df2.iloc[0]
                    row1 = df2.iloc[1]
                    for i in range(1, len(df2.columns)):
                        if str(row1[i]).strip().upper() == 'TGT':
                            month_val = row0[i]
                            if pd.isna(month_val): month_val = row0[i-1]
                            month_str = str(month_val).strip().upper()[:3]
                            for j in range(2, len(df2)):
                                name = str(df2.iloc[j, 0]).strip().upper()
                                tgt = df2.iloc[j, i]
                                if pd.notna(name) and name != 'NAN' and pd.notna(tgt):
                                    try:
                                        tgt_val = float(tgt)
                                        if tgt_val > 0:
                                            mod_data.append({'Model': name, 'Month': month_str, 'Target': tgt_val})
                                    except: pass
            except Exception as e:
                print(f"Error parsing target file {file}: {e}")
                
        fsc_df = pd.DataFrame(fsc_data) if fsc_data else None
        mod_df = pd.DataFrame(mod_data) if mod_data else None
        return fsc_df, mod_df

    ts = get_db_timestamp()
    raw_df = load_data(ts)
    fsc_tgt_df, mod_tgt_df = load_all_targets_from_folder(TARGETS_FOLDER)

    # ==========================================
    # SIDEBAR: FILTERS & NAVIGATION
    # ==========================================
    with st.sidebar:
        st.markdown(f"### 👤 {st.session_state['name']}")
        st.caption(f"Role: **{st.session_state['role'].upper()}**")
        st.markdown("---")
        
        st.markdown("### 🗓️ Global Date Filter")
        if raw_df is not None and not raw_df.empty and 'Invoice Date' in raw_df.columns:
            min_d, max_d = raw_df['Invoice Date'].min().date(), raw_df['Invoice Date'].max().date()
        else:
            min_d, max_d = pd.to_datetime('today').date(), pd.to_datetime('today').date()
        
        g_start_date = st.date_input("From Date", value=min_d, key="g_start")
        g_end_date = st.date_input("To Date", value=max_d, key="g_end")
        
        st.markdown("---")
        
        allowed_tabs = st.session_state.get('access', [])
        if not allowed_tabs: allowed_tabs = ["Dashboard"]
        st.markdown("### 📌 Main Menu")
        selected_tab = st.radio("Navigate to:", allowed_tabs, label_visibility="collapsed")

        st.markdown("---")
        with st.expander("⚙️ Settings & Database"):
            if st.button("🔄 Sync Sales to SQL", use_container_width=True):
                with st.spinner("Merging Sales data..."):
                    if sync_excel_to_sql():
                        st.cache_data.clear(); st.success("✅ Sales Synced!"); time.sleep(1); st.rerun()
                    else: st.error("❌ Sync Failed.")
            if st.button("📥 Sync Target Folders", use_container_width=True):
                st.cache_data.clear(); st.success("✅ Targets Refreshed!"); time.sleep(1); st.rerun()
            if st.button("💾 Manual DB Backup", use_container_width=True):
                if os.path.exists(DB_NAME):
                    shutil.copy2(DB_NAME, os.path.join(BACKUP_FOLDER, f"SQL_DB_backup_{time.strftime('%Y%m%d_%H%M%S')}.db"))
                    st.success("✅ Backup Created!")

            st.markdown("---")
            auto_refresh = st.checkbox("✅ Auto-Refresh", value=True)
            refresh_rate = st.slider("Refresh Rate (sec)", 5, 60, 10)

            if st.button("🚪 Logout", use_container_width=True):
                st.session_state['authenticated'] = False; st.rerun()

        # --- ADMIN ONLY: SIDEBAR USER & SUB-TAB PERMISSION MANAGER ---
        if st.session_state.get('role') == 'admin':
            st.markdown("---")
            with st.expander("👥 User & Permission Manager (Admin)", expanded=False):
                u_tab1, u_tab2, u_tab3 = st.tabs(["➕ Create / Edit User", "🛠️ Manage / Reset", "📜 Audit Log"])
                all_users_dict = load_users()

                with u_tab1:
                    edit_mode_u = st.selectbox(
                        "Select Existing User to Edit (Or Create New):",
                        ["-- Create New User --"] + list(all_users_dict.keys()),
                        key="adm_u_edit_sel"
                    )
                    base_u = all_users_dict.get(edit_mode_u, {}) if edit_mode_u != "-- Create New User --" else {}
                    preset_choice = st.selectbox(
                        "Role / Designation Preset:",
                        [
                            "Custom", "GM", "CEO", "COO",
                            "ASM / SM", "RTO Executive", "Accounts / Margin Auditor",
                            "F&I Executive", "Sales Consultant (FSC)"
                        ],
                        key="adm_u_preset_sel"
                    )
                    preset_map = {
                        "Custom": (
                            base_u.get("role", "staff"),
                            base_u.get("access", ALL_MODULES),
                            _all_subtabs_flat()
                        ),
                        "GM": ("manager", ALL_MODULES, _all_subtabs_flat()),
                        "CEO": ("manager", ALL_MODULES, _all_subtabs_flat()),
                        "COO": ("manager", ALL_MODULES, _all_subtabs_flat()),
                        "ASM / SM": ("manager", ["Dashboard", "Performance & Profitability", "All Report", "Sale Analysis", "DSR Executive View"], _all_subtabs_flat()),
                        "RTO Executive": ("staff", ["Dashboard", "Compliance & RTO Tracker"], {"Compliance & RTO Tracker": SUBTAB_CATALOG["Compliance & RTO Tracker"]}),
                        "Accounts / Margin Auditor": ("manager", ["Dashboard", "Financial Reports", "OEM Pending Analysis", "Performance & Profitability"], _all_subtabs_flat()),
                        "F&I Executive": ("staff", ["Dashboard", "F&I Payout Tracker", "Performance & Profitability"], {"F&I Payout Tracker": SUBTAB_CATALOG["F&I Payout Tracker"], "Performance & Profitability": ["🏆 1. Rankings, Targets vs ACH & F&I Scorecard"]}),
                        "Sales Consultant (FSC)": ("staff", ["Dashboard", "Performance & Profitability", "Sale Analysis"], {"Performance & Profitability": ["🏆 1. Rankings, Targets vs ACH & F&I Scorecard", "🌍 2. 360° Deep-Dive Profile (FSC / ASM / SM / Outlet / Segment)"]})
                    }
                    d_role, d_tabs, d_sub_map = preset_map[preset_choice]

                    with st.form("admin_create_edit_user_form"):
                        new_u_id = st.text_input(
                            "Username / Login ID:",
                            value="" if edit_mode_u == "-- Create New User --" else edit_mode_u,
                            placeholder="e.g. gm_vizag, ceo_ampl, coo_ops"
                        ).strip().lower()
                        new_u_name = st.text_input(
                            "Full Name:",
                            value=str(base_u.get("name", "")),
                            placeholder="e.g. Suresh K (GM)"
                        ).strip()
                        new_u_pass = st.text_input(
                            "Password (Blank keeps current when editing):",
                            type="password",
                            placeholder="Set or reset password"
                        )
                        r_list = ["staff", "manager", "gm", "coo", "ceo", "admin"]
                        default_r = preset_choice.lower() if preset_choice in ["GM", "CEO", "COO"] else d_role
                        new_u_role = st.selectbox("Role / Designation:", r_list, index=r_list.index(default_r) if default_r in r_list else 0)
                        is_act_u = st.checkbox("Account Active", value=bool(base_u.get("active", True)))
                        exp_dt_str = st.text_input("Access Expiry Date (YYYY-MM-DD or blank):", value=str(base_u.get("expires_on", ""))).strip()

                        selected_perms = st.multiselect(
                            "Allowed Main Tabs:",
                            options=ALL_MODULES,
                            default=[t for t in d_tabs if t in ALL_MODULES] or ["Dashboard"]
                        )

                        chosen_subtabs = {}
                        for t_sub in [t for t in selected_perms if t in SUBTAB_CATALOG]:
                            if new_u_role != "admin":
                                opts_s = SUBTAB_CATALOG[t_sub]
                                if preset_choice == "Custom":
                                    def_s = list(opts_s)
                                else:
                                    def_s = [s for s in d_sub_map.get(t_sub, opts_s) if s in opts_s] or list(opts_s)
                                chosen_subtabs[t_sub] = st.multiselect(
                                    f"↳ Sub-Tabs ({t_sub}):",
                                    options=opts_s,
                                    default=def_s,
                                    key=f"adm_sub_{edit_mode_u}_{preset_choice}_{t_sub}"
                                )

                        if st.form_submit_button("💾 Save User & Permissions", type="primary", use_container_width=True):
                            if not new_u_id or not new_u_name:
                                st.warning("⚠️ Username and Full Name are required.")
                            elif edit_mode_u == "-- Create New User --" and not new_u_pass:
                                st.warning("⚠️ Password is required for a new user.")
                            else:
                                pw_changed = bool(new_u_pass)
                                if new_u_pass:
                                    pw_h = hash_password(new_u_pass)
                                elif edit_mode_u in all_users_dict and "password" in all_users_dict[edit_mode_u]:
                                    pw_h = all_users_dict[edit_mode_u]["password"]
                                else:
                                    pw_h = hash_password("changeme123")

                                if edit_mode_u != "-- Create New User --" and edit_mode_u != new_u_id and edit_mode_u != "admin" and edit_mode_u in all_users_dict:
                                    del all_users_dict[edit_mode_u]

                                final_acc = ALL_MODULES if new_u_role == "admin" else (selected_perms or ["Dashboard"])
                                all_users_dict[new_u_id] = {
                                    "password": pw_h,
                                    "role": new_u_role,
                                    "name": new_u_name,
                                    "active": bool(is_act_u),
                                    "expires_on": exp_dt_str,
                                    "allowed_outlets": [] if new_u_role in ["admin", "ceo", "coo", "gm"] else base_u.get("allowed_outlets", []),
                                    "allowed_segments": [] if new_u_role in ["admin", "ceo", "coo", "gm"] else base_u.get("allowed_segments", []),
                                    "access": final_acc,
                                    "subtab_access": _all_subtabs_flat() if new_u_role == "admin" else chosen_subtabs
                                }
                                save_users(all_users_dict)
                                _log_user_audit(
                                    st.session_state.get("user", "admin"),
                                    "PASSWORD_RESET_AND_SAVE" if pw_changed else "SAVE_USER",
                                    new_u_id,
                                    f"role={new_u_role}, tabs={len(final_acc)}, active={is_act_u}"
                                )
                                st.success(f"✅ Saved user '{new_u_id}'!")
                                time.sleep(0.6)
                                st.rerun()

                with u_tab2:
                    for u_key, u_info in list(all_users_dict.items()):
                        st.markdown(f"**{u_info.get('name')}** (`{u_key}`) — Role: `{u_info.get('role', 'staff').upper()}` | Active: `{u_info.get('active', True)}`")
                        st.caption(f"Tabs: {', '.join(u_info.get('access', []))}")
                        if u_key != "admin":
                            c_a1, c_a2 = st.columns(2)
                            with c_a1:
                                if st.button("🔁 Toggle Active", key=f"adm_tog_{u_key}", use_container_width=True):
                                    all_users_dict[u_key]["active"] = not bool(u_info.get("active", True))
                                    save_users(all_users_dict)
                                    _log_user_audit(st.session_state.get("user", "admin"), "TOGGLE_ACTIVE", u_key)
                                    st.rerun()
                            with c_a2:
                                if st.button("🗑️ Delete", key=f"adm_del_{u_key}", use_container_width=True):
                                    del all_users_dict[u_key]
                                    save_users(all_users_dict)
                                    _log_user_audit(st.session_state.get("user", "admin"), "DELETE_USER", u_key)
                                    st.rerun()
                        st.markdown("---")

                with u_tab3:
                    if os.path.exists(USER_AUDIT_LOG_FILE):
                        try:
                            with open(USER_AUDIT_LOG_FILE, "r", encoding="utf-8") as fa_r:
                                l_data = json.load(fa_r)
                            if l_data:
                                st.dataframe(pd.DataFrame(l_data).tail(30), use_container_width=True, hide_index=True)
                            else:
                                st.info("No audit logs yet.")
                        except Exception:
                            st.info("No audit logs yet.")
                    else:
                        st.info("No audit logs yet.")

                        

    def to_excel(df):
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer: df.to_excel(writer, index=False, sheet_name='Report')
        return output.getvalue()

    def generate_all_report(df_data, group_col_input, title):
        group_cols = [group_col_input] if isinstance(group_col_input, str) else group_col_input
        valid_cols = [c for c in group_cols if c in df_data.columns]
        if not valid_cols: st.error("Columns missing"); return
        
        metrics = {"Sale(GST)": "Sale Invoice Amount With GST", "Sale(Basic)": "Sale Invoice Amount Basic Value", "Pur(GST)": "Purchase With GST Value", "Pur(Basic)": "Purchase Basic Value", "OEM Disc": "TOTAL OEM DISCOUNTS", "Int Disc": "TOTAL INTERNAL NET DISCOUNTS", "Margin": "MARGIN", "Expected Margin": "Expected Final Margin", "Final Margin": "FINAL MARGIN"}
        df_temp = df_data.copy()
        for c in valid_cols: df_temp[c] = df_temp[c].fillna("Unknown")
        grouped = df_temp.groupby(valid_cols)[list(metrics.values())].sum().reset_index()
        counts = df_temp.groupby(valid_cols).size().reset_index(name='Count')
        final = pd.merge(counts, grouped, on=valid_cols)
        if "FINAL MARGIN" in final.columns and "Count" in final.columns: final["Avg Margin"] = (final["FINAL MARGIN"] / final["Count"]).fillna(0)
        total_row = {c: "" for c in valid_cols}; total_row[valid_cols[0]] = "GRAND TOTAL"; total_row["Count"] = final['Count'].sum()
        for col in metrics.values(): total_row[col] = final[col].sum()
        total_row["Avg Margin"] = total_row["FINAL MARGIN"] / total_row["Count"] if total_row["Count"] > 0 else 0
        avg_row = {c: "" for c in valid_cols}; avg_row[valid_cols[0]] = "AVERAGE PER VEHICLE"; avg_row["Count"] = 1
        for col in metrics.values(): avg_row[col] = total_row[col] / total_row["Count"] if total_row["Count"] > 0 else 0
        avg_row["Avg Margin"] = total_row["Avg Margin"]
        final = pd.concat([final, pd.DataFrame([total_row]), pd.DataFrame([avg_row])], ignore_index=True)
        final.rename(columns={v: k for k, v in metrics.items()}, inplace=True)
        money_cols = list(metrics.keys()) + ["Avg Margin"]
        format_dict = {col: (lambda x: f"₹ {format_lakhs(x)}") for col in money_cols if col in final.columns}
        if "Count" in final.columns: format_dict["Count"] = format_lakhs
        def highlight(row):
            if row[valid_cols[0]] == "GRAND TOTAL": return ['background-color: #1E3A8A; color: white; font-weight: bold'] * len(row)
            if row[valid_cols[0]] == "AVERAGE PER VEHICLE": return ['background-color: #e6f3ff; font-weight: bold'] * len(row)
            return [''] * len(row)
        st.subheader(title)
        st.dataframe(final.style.apply(highlight, axis=1).format(format_dict), use_container_width=True)

    def generate_month_wise_pivot(df, group_cols, date_col='Invoice Date', start_date=None, end_date=None):
        for col in group_cols: df[col] = df[col].fillna("Unknown")
        df['Month_Sort'] = df[date_col].dt.to_period('M')
        pivot_data = df.pivot_table(index=group_cols, columns='Month_Sort', values=date_col, aggfunc='count', fill_value=0)
        if start_date and end_date:
            expected_months = pd.period_range(start=start_date, end=end_date, freq='M')
            pivot_data = pivot_data.reindex(columns=expected_months, fill_value=0)
        pivot_data['Total'] = pivot_data.sum(axis=1)
        month_count = len(pivot_data.columns) - 1
        pivot_data['Average'] = pivot_data['Total'] / month_count if month_count > 0 else 0
        gt_row = pivot_data.sum(axis=0)
        if month_count > 0: gt_row['Average'] = gt_row['Total'] / month_count
        if len(group_cols) > 1: gt_name = tuple(['GRAND TOTAL'] + [''] * (len(group_cols) - 1))
        else: gt_name = 'GRAND TOTAL'
        pivot_data.loc[gt_name, :] = gt_row
        pivot_data.columns = [c.strftime('%b-%Y') if isinstance(c, pd.Period) else c for c in pivot_data.columns]
        return pivot_data

    def get_base64_of_bin_file(bin_file):
        with open(bin_file, 'rb') as f: return base64.b64encode(f.read()).decode()

    logo_left_path = "logo_left.png"
    logo_right_path = "logo_right.png"
    img_style = "height: 80px; width: auto; object-fit: contain; max-width: 150px;"
    logo_left_html = f'<img src="data:image/png;base64,{get_base64_of_bin_file(logo_left_path)}" style="{img_style}">' if os.path.exists(logo_left_path) else ""
    logo_right_html = f'<img src="data:image/png;base64,{get_base64_of_bin_file(logo_right_path)}" style="{img_style}">' if os.path.exists(logo_right_path) else ""

    header_html = f"""
    <div style="display: flex; justify-content: space-between; align-items: center; padding: 15px; background: linear-gradient(90deg, #f8f9fa, #e6f2ff); border-radius: 10px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
        <div style="flex: 1; text-align: left;">{logo_left_html}</div>
        <div style="flex: 6; text-align: center;"><h1 style="margin: 0; font-size: 32px; color: #1E3A8A; font-weight: 700;">🚗 Automotive Manufacturers Pvt Ltd Vizag</h1></div>
        <div style="flex: 1; text-align: right;">{logo_right_html}</div>
    </div>
    """
    st.markdown(header_html, unsafe_allow_html=True)

    if raw_df is None or raw_df.empty: 
        st.error(f"❌ Data not found! Please place your Excel files inside the '{REPORTS_FOLDER}' folder and click 'Sync & Merge Excel to SQL' in the sidebar.")
    else:
        # FILTER DF GLOBALLY
        if 'Invoice Date' in raw_df.columns:
            mask = (raw_df['Invoice Date'].dt.date >= g_start_date) & (raw_df['Invoice Date'].dt.date <= g_end_date)
            df = raw_df.loc[mask].copy()
        else:
            df = raw_df.copy()

        if st.session_state.get('role') != 'admin':
            _u_outs = st.session_state.get('allowed_outlets', [])
            _u_segs = st.session_state.get('allowed_segments', [])
            if _u_outs and 'Outlet' in df.columns:
                df = df[df['Outlet'].astype(str).isin(_u_outs)].copy()
            if _u_segs and 'Segment' in df.columns:
                df = df[df['Segment'].astype(str).str.upper().isin([str(x).upper() for x in _u_segs])].copy()

        # ==========================================
        # 1. ADVANCED DASHBOARD TAB (CEO EXECUTIVE COMMAND CENTER)
        # ==========================================
        if selected_tab == "Dashboard":
            st.markdown("### 📊 CEO Executive Command Center — Automotive Manufacturers Pvt Ltd, Vizag")

            dash_base = df.copy()
            _ret_col_d = 'Retail Type (New/Demo)' if 'Retail Type (New/Demo)' in dash_base.columns else ('Source' if 'Source' in dash_base.columns else None)
            if _ret_col_d:
                dash_base['Retail Type'] = dash_base[_ret_col_d].fillna('Unknown').astype(str).str.strip().replace({'': 'Unknown', 'nan': 'Unknown', 'None': 'Unknown'})
            else:
                dash_base['Retail Type'] = 'Unknown'

            if 'GM' not in dash_base.columns:
                dash_base['GM'] = dash_base['General Manager'] if 'General Manager' in dash_base.columns else 'Unknown'
            dash_base['GM'] = dash_base['GM'].fillna('Unknown').astype(str).str.strip().replace({'': 'Unknown', 'nan': 'Unknown', 'None': 'Unknown'})

            for cat_d, def_d in [
                ("Segment", "PV"), ("Outlet", "Unknown"), ("SM", "Unknown"),
                ("ASM", "Unknown"), ("Sales Consultant Name", "Unknown"), ("Model", "Unknown")
            ]:
                if cat_d not in dash_base.columns:
                    dash_base[cat_d] = def_d
                dash_base[cat_d] = dash_base[cat_d].fillna(def_d).astype(str).str.strip().replace({"": def_d, "nan": def_d, "None": def_d})

            DASH_FY_MONTHS = ["APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC", "JAN", "FEB", "MAR"]
            DASH_FYS = [f"FY {y}-{str(y+1)[-2:]}" for y in range(2023, 2035)]
            DASH_HUB_DB = "billing_tgt_achv_clean_db.json"
            DASH_FSC_STORE = "fsc_retail_hub_entries.json"

            with st.expander("🔍 Executive Slicers & Target FY Selector (Filter Dashboard, Targets & CEO PPT)", expanded=False):
                _default_fy_idx = DASH_FYS.index("FY 2026-27") if "FY 2026-27" in DASH_FYS else 3
                es0, es1, es2, es3 = st.columns(4)
                with es0:
                    d_fy_sel = st.selectbox("📅 Target Hub FY:", DASH_FYS, index=_default_fy_idx, key="dash_fy_hub_f")
                with es1:
                    d_seg_sel = st.multiselect("🚗 Segment:", sorted(dash_base["Segment"].unique().tolist()), key="dash_seg_f")
                with es2:
                    d_out_sel = st.multiselect("🏢 Outlet:", sorted(dash_base["Outlet"].unique().tolist()), key="dash_out_f")
                with es3:
                    d_ret_sel = st.multiselect("🏷️ Retail Type:", sorted(dash_base["Retail Type"].unique().tolist()), key="dash_ret_f")

                es4, es5, es6, es7 = st.columns(4)
                with es4:
                    d_gm_sel = st.multiselect("👔 GM:", sorted(dash_base["GM"].unique().tolist()), key="dash_gm_f")
                with es5:
                    d_sm_sel = st.multiselect("🕴️ SM:", sorted(dash_base["SM"].unique().tolist()), key="dash_sm_f")
                with es6:
                    d_asm_sel = st.multiselect("👔 ASM:", sorted(dash_base["ASM"].unique().tolist()), key="dash_asm_f")
                with es7:
                    d_fsc_sel = st.multiselect("👨‍💼 FSC:", sorted(dash_base["Sales Consultant Name"].unique().tolist()), key="dash_fsc_f")

                d_mod_sel = st.multiselect("🚙 Model:", sorted(dash_base["Model"].unique().tolist()), key="dash_mod_f")

            dash_df = dash_base.copy()
            if d_seg_sel: dash_df = dash_df[dash_df["Segment"].isin(d_seg_sel)].copy()
            if d_out_sel: dash_df = dash_df[dash_df["Outlet"].isin(d_out_sel)].copy()
            if d_ret_sel: dash_df = dash_df[dash_df["Retail Type"].isin(d_ret_sel)].copy()
            if d_gm_sel: dash_df = dash_df[dash_df["GM"].isin(d_gm_sel)].copy()
            if d_sm_sel: dash_df = dash_df[dash_df["SM"].isin(d_sm_sel)].copy()
            if d_asm_sel: dash_df = dash_df[dash_df["ASM"].isin(d_asm_sel)].copy()
            if d_fsc_sel: dash_df = dash_df[dash_df["Sales Consultant Name"].isin(d_fsc_sel)].copy()
            if d_mod_sel: dash_df = dash_df[dash_df["Model"].isin(d_mod_sel)].copy()

            oem_cols = [
                "OEM - RETAIL SCHEME", "OEM - CORPORATE SCHEME", "OEM - EXCHANGE SCHEME",
                "OEM - SPECIAL SCHEME", "OEM - WHOLESALE SUPPORT", "OEM - LOYALTY BONUS", "OEM - OTHERS"
            ]
            avail_oem = [c for c in oem_cols if c in dash_df.columns]
            if avail_oem:
                dash_df["CALC_OEM"] = dash_df[avail_oem].sum(axis=1)
                dash_df["TOTAL OEM DISCOUNTS"] = np.where(
                    dash_df.get("TOTAL OEM DISCOUNTS", 0) > 0,
                    dash_df.get("TOTAL OEM DISCOUNTS", 0),
                    dash_df["CALC_OEM"],
                )

            int_cols = [
                "INTERNAL - RETAIL SCHEME", "INTERNAL - CORPORATE SCHEME", "INTERNAL - EXCHANGE SUPPORT",
                "INTERNAL - Accessories Discount", "INTERNAL - Dealer Cash Discount", "INTERNAL - Employee Discount",
                "INTERNAL - Referral Bonus", "INTERNAL - EW Scheme", "INTERNAL - Depreciation",
                "INTERNAL - Other discounts", "INTERNAL - Additional Special discount", "INTERNAL - Loyalty Scheme"
            ]
            avail_int = [c for c in int_cols if c in dash_df.columns]
            if avail_int:
                dash_df["CALC_INT"] = dash_df[avail_int].sum(axis=1)
                dash_df["TOTAL INTERNAL NET DISCOUNTS"] = np.where(
                    dash_df.get("TOTAL INTERNAL NET DISCOUNTS", 0) > 0,
                    dash_df.get("TOTAL INTERNAL NET DISCOUNTS", 0),
                    dash_df["CALC_INT"],
                )

            if "TOTAL_DISC_CALC" not in dash_df.columns:
                dash_df["TOTAL_DISC_CALC"] = dash_df.get("TOTAL OEM DISCOUNTS", 0) + dash_df.get("TOTAL INTERNAL NET DISCOUNTS", 0)

            def _d_norm_seg(v):
                s = str(v or "PV").strip().upper()
                if s in ["PERSONAL", "PV"]: return "PV"
                if s in ["MEAL", "BEV"]: return "BEV"
                if s in ["UVS", "CV"]: return "CV"
                if s in ["LMM"]: return "LMM"
                return s or "PV"

            def _d_norm_m_lbl(v, fy_yr):
                if v is None or pd.isna(v):
                    return None
                if isinstance(v, (pd.Timestamp,)) or "datetime" in str(type(v)):
                    ts_m = pd.to_datetime(v, errors="coerce")
                    return ts_m.strftime("%b-%Y") if pd.notna(ts_m) else None
                t = str(v).strip()
                if not t or t.upper() in ["NAN", "NONE", "ALL", "ROW LABELS", "MONTH"]:
                    return None
                dt_p = pd.to_datetime(t, errors="coerce")
                if pd.notna(dt_p) and ("-" in t or "/" in t or len(t) > 3):
                    return dt_p.strftime("%b-%Y")
                m3 = t.upper()[:3]
                mmap = {
                    "APR": f"Apr-{fy_yr}", "MAY": f"May-{fy_yr}", "JUN": f"Jun-{fy_yr}",
                    "JUL": f"Jul-{fy_yr}", "AUG": f"Aug-{fy_yr}", "SEP": f"Sep-{fy_yr}",
                    "OCT": f"Oct-{fy_yr}", "NOV": f"Nov-{fy_yr}", "DEC": f"Dec-{fy_yr}",
                    "JAN": f"Jan-{fy_yr+1}", "FEB": f"Feb-{fy_yr+1}", "MAR": f"Mar-{fy_yr+1}"
                }
                return mmap.get(m3, t)

            def _d_load_hub_targets(fy_lbl):
                try:
                    fy_yr = int(fy_lbl.split()[1].split("-")[0])
                except Exception:
                    fy_yr = 2026
                fy_m_labels = [
                    f"Apr-{fy_yr}", f"May-{fy_yr}", f"Jun-{fy_yr}", f"Jul-{fy_yr}",
                    f"Aug-{fy_yr}", f"Sep-{fy_yr}", f"Oct-{fy_yr}", f"Nov-{fy_yr}",
                    f"Dec-{fy_yr}", f"Jan-{fy_yr+1}", f"Feb-{fy_yr+1}", f"Mar-{fy_yr+1}"
                ]

                active_m_set = set(fy_m_labels)
                if not dash_df.empty and "Invoice Date" in dash_df.columns:
                    inv_m_vals = set(pd.to_datetime(dash_df["Invoice Date"], errors="coerce").dropna().dt.strftime("%b-%Y").unique())
                    fy_matched = {m for m in inv_m_vals if m in active_m_set}
                    if fy_matched:
                        active_m_set = fy_matched

                hub_obj = {}
                if os.path.exists(DASH_HUB_DB):
                    try:
                        with open(DASH_HUB_DB, "r", encoding="utf-8") as fh:
                            hub_obj = json.load(fh)
                    except Exception:
                        hub_obj = {}
                st_obj = {}
                if os.path.exists(DASH_FSC_STORE):
                    try:
                        with open(DASH_FSC_STORE, "r", encoding="utf-8") as fs:
                            st_obj = json.load(fs)
                    except Exception:
                        st_obj = {}

                del_mods = {str(x).strip().upper() for x in (hub_obj.get("deleted_models", []) if isinstance(hub_obj, dict) else [])}
                ren_mods = {str(k).strip().upper(): str(v).strip() for k, v in ((hub_obj.get("model_renames", {}) if isinstance(hub_obj, dict) else {}) or {}).items()}
                fsc_ren_map = {str(k).strip().upper(): str(v).strip() for k, v in ((hub_obj.get("fsc_renames", {}) if isinstance(hub_obj, dict) else {}) or {}).items()}
                if isinstance(st_obj, dict) and isinstance(st_obj.get("fsc_renames"), dict):
                    for k_r, v_r in st_obj["fsc_renames"].items():
                        fsc_ren_map[str(k_r).strip().upper()] = str(v_r).strip()

                def _apply_m_ren(mr):
                    s = str(mr or "").strip()
                    while s.upper() in ren_mods:
                        s = ren_mods[s.upper()]
                    return s

                def _apply_f_ren(fr):
                    s = str(fr or "").strip()
                    seen = set()
                    while s.upper() in fsc_ren_map and s.upper() not in seen:
                        seen.add(s.upper())
                        s = str(fsc_ren_map[s.upper()]).strip()
                    return s

                bill_rows = []
                fy_bill = hub_obj.get("fy_data", {}).get(fy_lbl, {}) if isinstance(hub_obj, dict) else {}
                if isinstance(fy_bill, dict):
                    for _, rec in fy_bill.items():
                        if not isinstance(rec, dict): continue
                        seg_b = _d_norm_seg(rec.get("Segment", "PV"))
                        mod_b = _apply_m_ren(rec.get("Model", ""))
                        if not mod_b or mod_b.upper() in del_mods: continue
                        t_sum = sum(float(pd.to_numeric(rec.get(f"{m_c}_TGT", 0.0), errors="coerce") or 0.0) for idx_m, m_c in enumerate(DASH_FY_MONTHS) if fy_m_labels[idx_m] in active_m_set)
                        a_sum = sum(float(pd.to_numeric(rec.get(f"{m_c}_ACH", 0.0), errors="coerce") or 0.0) for idx_m, m_c in enumerate(DASH_FY_MONTHS) if fy_m_labels[idx_m] in active_m_set)
                        bill_rows.append({"Segment": seg_b, "Model": mod_b, "Billing_TGT": t_sum, "Billing_ACH": a_sum})
                bill_df = pd.DataFrame(bill_rows) if bill_rows else pd.DataFrame(columns=["Segment", "Model", "Billing_TGT", "Billing_ACH"])

                raw_sub3_entries = []
                if isinstance(st_obj, dict):
                    raw_sub3_entries = list(st_obj.get(fy_lbl, {}).get("entries", []) or [])
                if not raw_sub3_entries and isinstance(hub_obj, dict):
                    for fk_raw, frec in (hub_obj.get("fsc_fy_data", {}).get(fy_lbl, {}) or {}).items():
                        if not isinstance(frec, dict): continue
                        f_nm = _apply_f_ren(frec.get("FSC", fk_raw))
                        if not f_nm: continue
                        for idx_m, m_c in enumerate(DASH_FY_MONTHS):
                            tv = float(pd.to_numeric(frec.get(f"{m_c}_TGT", 0.0), errors="coerce") or 0.0)
                            if tv > 0:
                                raw_sub3_entries.append({
                                    "Month": fy_m_labels[idx_m],
                                    "Segment": _d_norm_seg(frec.get("Segment", "PV")),
                                    "GM": str(frec.get("GM") or "").strip(),
                                    "SM": str(frec.get("SM") or "").strip(),
                                    "ASM": str(frec.get("ASM") or "").strip(),
                                    "FSC": f_nm,
                                    "OUTLET": str(frec.get("OUTLET") or frec.get("Outlet") or "").strip(),
                                    "STATUS": str(frec.get("STATUS") or "Active").strip(),
                                    "TGT": tv,
                                })

                one_ach_lookup = {}
                if raw_df is not None and not raw_df.empty and "Invoice Date" in raw_df.columns and "Sales Consultant Name" in raw_df.columns:
                    p_one = raw_df.copy()
                    p_one["Invoice Date"] = pd.to_datetime(p_one["Invoice Date"], errors="coerce")
                    p_one = p_one[
                        (p_one["Invoice Date"] >= pd.Timestamp(f"{fy_yr}-04-01"))
                        & (p_one["Invoice Date"] <= pd.Timestamp(f"{fy_yr+1}-03-31 23:59:59"))
                    ].copy()
                    if "Retail Type (New/Demo)" in p_one.columns:
                        r_up = p_one["Retail Type (New/Demo)"].fillna("").astype(str).str.strip().str.upper()
                        p_one = p_one[(~r_up.str.contains("DEMO", na=False)) & (~r_up.str.contains("CO-DEALER|CO DEALER|CODEALER", na=False, regex=True))].copy()
                    if not p_one.empty:
                        p_one["ML"] = p_one["Invoice Date"].dt.strftime("%b-%Y")
                        p_one["FK"] = p_one["Sales Consultant Name"].fillna("").astype(str).str.strip().apply(_apply_f_ren).str.upper().str.strip()
                        p_one = p_one[p_one["FK"] != ""].copy()
                        for (ml_k, fk_k), c_v in p_one.groupby(["ML", "FK"]).size().items():
                            one_ach_lookup[(str(ml_k).strip(), str(fk_k).strip())] = int(c_v)

                if raw_sub3_entries:
                    me_sub3 = pd.DataFrame(raw_sub3_entries)
                else:
                    me_sub3 = pd.DataFrame(columns=["Month", "Segment", "GM", "SM", "ASM", "FSC", "OUTLET", "STATUS", "TGT"])

                for col_s3, def_s3 in [
                    ("Month", fy_m_labels[0]), ("Segment", "PV"), ("GM", "Unknown"),
                    ("SM", "Unknown"), ("ASM", "Unknown"), ("FSC", ""),
                    ("OUTLET", "Unknown"), ("STATUS", "Active"), ("TGT", 0.0)
                ]:
                    if col_s3 not in me_sub3.columns:
                        me_sub3[col_s3] = def_s3

                me_sub3["Month"] = me_sub3["Month"].apply(lambda x: _d_norm_m_lbl(x, fy_yr) or fy_m_labels[0])
                me_sub3["Segment"] = me_sub3["Segment"].apply(_d_norm_seg)
                for h_s3 in ["GM", "SM", "ASM", "OUTLET", "STATUS"]:
                    me_sub3[h_s3] = me_sub3[h_s3].fillna("Unknown").astype(str).str.strip().replace({"": "Unknown", "nan": "Unknown", "None": "Unknown"})
                me_sub3["FSC"] = me_sub3["FSC"].fillna("").astype(str).str.strip().apply(_apply_f_ren)
                me_sub3 = me_sub3[me_sub3["FSC"] != ""].copy()
                me_sub3["TGT"] = pd.to_numeric(me_sub3["TGT"], errors="coerce").fillna(0.0)
                me_sub3["ACH"] = [
                    float(one_ach_lookup.get((str(m_v).strip(), str(f_v).strip().upper()), 0))
                    for m_v, f_v in zip(me_sub3["Month"], me_sub3["FSC"])
                ]

                if active_m_set and not me_sub3.empty:
                    me_sub3 = me_sub3[me_sub3["Month"].isin(active_m_set)].copy()
                if d_seg_sel and not me_sub3.empty:
                    me_sub3 = me_sub3[me_sub3["Segment"].isin(d_seg_sel)].copy()
                if d_gm_sel and not me_sub3.empty:
                    me_sub3 = me_sub3[me_sub3["GM"].isin(d_gm_sel)].copy()
                if d_sm_sel and not me_sub3.empty:
                    me_sub3 = me_sub3[me_sub3["SM"].isin(d_sm_sel)].copy()
                if d_asm_sel and not me_sub3.empty:
                    me_sub3 = me_sub3[me_sub3["ASM"].isin(d_asm_sel)].copy()
                if d_fsc_sel and not me_sub3.empty:
                    fsc_sel_u = {str(x).strip().upper() for x in d_fsc_sel}
                    me_sub3 = me_sub3[me_sub3["FSC"].str.upper().isin(fsc_sel_u)].copy()
                if d_out_sel and not me_sub3.empty:
                    me_sub3 = me_sub3[me_sub3["OUTLET"].isin(d_out_sel)].copy()

                if not me_sub3.empty:
                    fsc_ta_d = me_sub3.groupby(["Month", "Segment", "GM", "SM", "ASM", "FSC", "OUTLET"], as_index=False)[["TGT", "ACH"]].sum().rename(
                        columns={"TGT": "FSC_TGT", "ACH": "FSC_ACH"}
                    )
                else:
                    fsc_ta_d = pd.DataFrame(columns=["Month", "Segment", "GM", "SM", "ASM", "FSC", "OUTLET", "FSC_TGT", "FSC_ACH"])

                ret_m_df = pd.DataFrame(columns=["Segment", "Model", "Retail_TGT", "Retail_ACH"])
                return bill_df, ret_m_df, fsc_ta_d

            bill_hub_df, ret_hub_df, fsc_hub_df = _d_load_hub_targets(d_fy_sel)
            if d_seg_sel:
                if not bill_hub_df.empty and "Segment" in bill_hub_df.columns:
                    bill_hub_df = bill_hub_df[bill_hub_df["Segment"].isin(d_seg_sel)]
                if not ret_hub_df.empty and "Segment" in ret_hub_df.columns:
                    ret_hub_df = ret_hub_df[ret_hub_df["Segment"].isin(d_seg_sel)]
            if d_mod_sel:
                if not bill_hub_df.empty and "Model" in bill_hub_df.columns:
                    bill_hub_df = bill_hub_df[bill_hub_df["Model"].isin(d_mod_sel)]
                if not ret_hub_df.empty and "Model" in ret_hub_df.columns:
                    ret_hub_df = ret_hub_df[ret_hub_df["Model"].isin(d_mod_sel)]

            if dash_df.empty:
                st.warning("⚠️ No vehicles match the selected Dashboard slicers.")
            else:
                total_veh = len(dash_df)
                gross_turnover_basic = float(pd.to_numeric(dash_df.get("Sale Invoice Amount Basic Value", 0.0), errors="coerce").fillna(0.0).sum())
                gross_margin_ay = float(pd.to_numeric(dash_df.get("MARGIN", 0.0), errors="coerce").fillna(0.0).sum())
                total_rev = float(dash_df["Sale Invoice Amount With GST"].sum()) if "Sale Invoice Amount With GST" in dash_df.columns else 0.0
                total_exp_margin = float(dash_df["Expected Final Margin"].sum()) if "Expected Final Margin" in dash_df.columns else 0.0
                total_margin = float(dash_df["FINAL MARGIN"].sum()) if "FINAL MARGIN" in dash_df.columns else 0.0
                avg_margin_car = (total_margin / total_veh) if total_veh > 0 else 0.0

                months_count = dash_df["Invoice Date"].dt.to_period("M").nunique() if "Invoice Date" in dash_df.columns else 1
                months_count = max(int(months_count), 1)
                avg_margin_per_month = total_margin / months_count

                tot_oem_disc = float(dash_df["TOTAL OEM DISCOUNTS"].sum()) if "TOTAL OEM DISCOUNTS" in dash_df.columns else 0.0
                tot_int_disc = float(dash_df["TOTAL INTERNAL NET DISCOUNTS"].sum()) if "TOTAL INTERNAL NET DISCOUNTS" in dash_df.columns else 0.0
                total_discounts_given = tot_oem_disc + tot_int_disc
                avg_int_disc_car = (tot_int_disc / total_veh) if total_veh > 0 else 0.0

                tot_oem_rec = float(dash_df["TOTAL RECEIVED OEM NET DISCOUNTS"].sum()) if "TOTAL RECEIVED OEM NET DISCOUNTS" in dash_df.columns else 0.0
                tot_oem_pend = float(dash_df["PENDING_TOTAL"].sum()) if "PENDING_TOTAL" in dash_df.columns else max(tot_oem_disc - tot_oem_rec, 0.0)
                oem_rec_rate = (tot_oem_rec / tot_oem_disc * 100.0) if tot_oem_disc > 0 else 0.0

                hub_bill_tgt = float(bill_hub_df["Billing_TGT"].sum()) if not bill_hub_df.empty else 0.0
                hub_bill_ach = float(bill_hub_df["Billing_ACH"].sum()) if not bill_hub_df.empty else 0.0
                hub_bill_pct = (hub_bill_ach / hub_bill_tgt * 100.0) if hub_bill_tgt > 0 else 0.0

                hub_ret_tgt = float(ret_hub_df["Retail_TGT"].sum()) if not ret_hub_df.empty else 0.0
                hub_ret_ach = float(ret_hub_df["Retail_ACH"].sum()) if not ret_hub_df.empty else 0.0
                hub_ret_pct = (hub_ret_ach / hub_ret_tgt * 100.0) if hub_ret_tgt > 0 else 0.0

                hub_fsc_tgt = float(fsc_hub_df["FSC_TGT"].sum()) if not fsc_hub_df.empty else 0.0
                hub_fsc_ach = float(fsc_hub_df["FSC_ACH"].sum()) if not fsc_hub_df.empty else 0.0
                hub_fsc_pct = (hub_fsc_ach / hub_fsc_tgt * 100.0) if hub_fsc_tgt > 0 else 0.0

                if "FINANCE IN/OUT" in dash_df.columns:
                    fin_s = dash_df["FINANCE IN/OUT"].fillna("").astype(str).str.strip().str.upper()
                    dash_df["_Fin_In"] = (fin_s == "IN HOUSE").astype(int)
                    dash_df["_Fin_Out"] = (fin_s == "OUT HOUSE").astype(int)
                    dash_df["_Fin_Elig"] = (~fin_s.isin(["OWN FUNDS", "LEASE", "", "NAN", "NONE"])).astype(int)
                else:
                    dash_df["_Fin_In"] = dash_df["_Fin_Out"] = dash_df["_Fin_Elig"] = 0

                fin_inhouse = int(dash_df["_Fin_In"].sum())
                fin_outhouse = int(dash_df["_Fin_Out"].sum())
                tot_valid_fin = int(dash_df["_Fin_Elig"].sum())
                fin_in_pct = (fin_inhouse / tot_valid_fin * 100.0) if tot_valid_fin > 0 else 0.0
                tot_fin_payout = float(pd.to_numeric(dash_df.get("Finance Payout receivable", 0.0), errors="coerce").fillna(0.0).sum())

                if "INSURANCE IN/OUT" in dash_df.columns:
                    ins_s = dash_df["INSURANCE IN/OUT"].fillna("").astype(str).str.strip().str.upper()
                    dash_df["_Ins_In"] = (ins_s == "IN HOUSE").astype(int)
                    dash_df["_Ins_Out"] = (ins_s == "OUT HOUSE").astype(int)
                else:
                    dash_df["_Ins_In"] = dash_df["_Ins_Out"] = 0

                ins_inhouse = int(dash_df["_Ins_In"].sum())
                ins_outhouse = int(dash_df["_Ins_Out"].sum())
                tot_valid_ins = ins_inhouse + ins_outhouse
                ins_in_pct = (ins_inhouse / tot_valid_ins * 100.0) if tot_valid_ins > 0 else 0.0
                tot_ins_prem = float(pd.to_numeric(dash_df.get("PREMIUM", 0.0), errors="coerce").fillna(0.0).sum())

                invalid_rto = {"", "NAN", "NONE", "NULL", "0", "0.0", "NA", "N/A", "PENDING", "NO", "-"}
                pr_clean = dash_df["PR Number"].fillna("").astype(str).str.strip().str.upper() if "PR Number" in dash_df.columns else pd.Series([""] * len(dash_df), index=dash_df.index)
                dash_df["_PR_Done"] = (~pr_clean.isin(invalid_rto)).astype(int)
                dash_df["_PR_Pend"] = (dash_df["_PR_Done"] == 0).astype(int)

                done_pr = int(dash_df["_PR_Done"].sum())
                pending_pr = int(dash_df["_PR_Pend"].sum())
                pr_comp_pct = (done_pr / total_veh * 100.0) if total_veh > 0 else 0.0

                st.markdown(f"""
                <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap:12px; margin:8px 0 18px 0;">
                    <div style="background:#ffffff; padding:14px; border-radius:10px; border-top:4px solid #1E3A8A; box-shadow:0 3px 8px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#64748b; font-weight:700;">🚘 VEHICLES RETAILED</div>
                        <div style="font-size:24px; font-weight:800; color:#0f172a; margin-top:4px;">{format_lakhs(total_veh)}</div>
                        <div style="font-size:11px; color:#1d4ed8; font-weight:600;">Monthly Avg: {total_veh / months_count:.1f} cars/mo</div>
                    </div>
                    <div style="background:#ecfeff; padding:14px; border-radius:10px; border-top:4px solid #0891b2; box-shadow:0 3px 8px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#155e75; font-weight:700;">🎯 RETAIL TGT VS ACH</div>
                        <div style="font-size:20px; font-weight:800; color:#083344; margin-top:4px;">{format_lakhs(hub_fsc_ach)} / {format_lakhs(hub_fsc_tgt)}</div>
                        <div style="font-size:11px; color:#0e7490; font-weight:700;">Achv: {hub_fsc_pct:.1f}% | Var: {hub_fsc_ach - hub_fsc_tgt:+.0f}</div>
                    </div>
                    <div style="background:#ffffff; padding:14px; border-radius:10px; border-top:4px solid #0284c7; box-shadow:0 3px 8px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#0369a1; font-weight:700;">💼 GROSS TURNOVER (Basic)</div>
                        <div style="font-size:20px; font-weight:800; color:#0f172a; margin-top:4px;">₹ {format_lakhs(gross_turnover_basic)}</div>
                        <div style="font-size:11px; color:#475569;">Avg Basic: ₹ {format_lakhs(gross_turnover_basic / total_veh if total_veh else 0)}</div>
                    </div>
                    <div style="background:#ffffff; padding:14px; border-radius:10px; border-top:4px solid #0369a1; box-shadow:0 3px 8px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#0369a1; font-weight:700;">💰 GROSS TURNOVER (GST)</div>
                        <div style="font-size:20px; font-weight:800; color:#0f172a; margin-top:4px;">₹ {format_lakhs(total_rev)}</div>
                        <div style="font-size:11px; color:#475569;">Avg Ticket: ₹ {format_lakhs(total_rev / total_veh if total_veh else 0)}</div>
                    </div>
                    <div style="background:#f8fafc; padding:14px; border-radius:10px; border-top:4px solid #4338ca; box-shadow:0 3px 8px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#3730a3; font-weight:700;">💹 GROSS MARGIN (AY)</div>
                        <div style="font-size:20px; font-weight:800; color:#312e81; margin-top:4px;">₹ {format_lakhs(gross_margin_ay)}</div>
                        <div style="font-size:11px; color:#4338ca;">Avg AY/Car: ₹ {format_lakhs(gross_margin_ay / total_veh if total_veh else 0)}</div>
                    </div>
                    <div style="background:#eff6ff; padding:14px; border-radius:10px; border-top:4px solid #2563eb; box-shadow:0 3px 8px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#1e40af; font-weight:700;">🎯 EXPECTED MARGIN (DB)</div>
                        <div style="font-size:20px; font-weight:800; color:#1e3a8a; margin-top:4px;">₹ {format_lakhs(total_exp_margin)}</div>
                        <div style="font-size:11px; color:#1d4ed8;">Avg/Car: ₹ {format_lakhs(total_exp_margin / total_veh if total_veh else 0)}</div>
                    </div>
                    <div style="background:#f0fdf4; padding:14px; border-radius:10px; border-top:4px solid #16a34a; box-shadow:0 3px 8px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#166534; font-weight:700;">💵 ACTUAL NET MARGIN (CL)</div>
                        <div style="font-size:20px; font-weight:800; color:#14532d; margin-top:4px;">₹ {format_lakhs(total_margin)}</div>
                        <div style="font-size:11px; color:#15803d; font-weight:600;">Avg/Car: ₹ {format_lakhs(avg_margin_car)} | Mo: ₹ {format_lakhs(avg_margin_per_month)}</div>
                    </div>
                    <div style="background:#eff6ff; padding:14px; border-radius:10px; border-top:4px solid #2563eb; box-shadow:0 3px 8px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#1e40af; font-weight:700;">🏢 OEM DISCOUNT</div>
                        <div style="font-size:20px; font-weight:800; color:#1e3a8a; margin-top:4px;">₹ {format_lakhs(tot_oem_disc)}</div>
                        <div style="font-size:11px; color:#059669;">Rec: ₹ {format_lakhs(tot_oem_rec)} | Pend: ₹ {format_lakhs(tot_oem_pend)}</div>
                    </div>
                    <div style="background:#fff1f2; padding:14px; border-radius:10px; border-top:4px solid #e11d48; box-shadow:0 3px 8px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#be123c; font-weight:700;">🔴 INTERNAL DISC (LEAKAGE)</div>
                        <div style="font-size:20px; font-weight:800; color:#881337; margin-top:4px;">₹ {format_lakhs(tot_int_disc)}</div>
                        <div style="font-size:11px; color:#9f1239;">Avg/Car: ₹ {format_lakhs(avg_int_disc_car)} | Total Disc: ₹ {format_lakhs(total_discounts_given)}</div>
                    </div>
                    <div style="background:#ffffff; padding:14px; border-radius:10px; border-top:4px solid #059669; box-shadow:0 3px 8px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#047857; font-weight:700;">🔄 OEM CLAIM RECOVERY</div>
                        <div style="font-size:22px; font-weight:800; color:#065f46; margin-top:4px;">{oem_rec_rate:.1f}%</div>
                        <div style="font-size:11px; color:#dc2626; font-weight:600;">Pending: ₹ {format_lakhs(tot_oem_pend)}</div>
                    </div>
                    <div style="background:#f8fafc; padding:14px; border-radius:10px; border-top:4px solid #0284c7; box-shadow:0 3px 8px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#0369a1; font-weight:700;">🏦 FINANCE IN-HOUSE %</div>
                        <div style="font-size:22px; font-weight:800; color:#0f172a; margin-top:4px;">{fin_in_pct:.1f}%</div>
                        <div style="font-size:11px; color:#0284c7;">IN: {format_lakhs(fin_inhouse)} | OUT: {format_lakhs(fin_outhouse)} | Pay: ₹ {format_lakhs(tot_fin_payout)}</div>
                    </div>
                    <div style="background:#faf5ff; padding:14px; border-radius:10px; border-top:4px solid #7c3aed; box-shadow:0 3px 8px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#5b21b6; font-weight:700;">🛡️ INSURANCE IN-HOUSE %</div>
                        <div style="font-size:22px; font-weight:800; color:#4c1d95; margin-top:4px;">{ins_in_pct:.1f}%</div>
                        <div style="font-size:11px; color:#6d28d9;">IN: {format_lakhs(ins_inhouse)} | OUT: {format_lakhs(ins_outhouse)} | Prem: ₹ {format_lakhs(tot_ins_prem)}</div>
                    </div>
                    <div style="background:#fffbeb; padding:14px; border-radius:10px; border-top:4px solid #d97706; box-shadow:0 3px 8px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#92400e; font-weight:700;">🚦 PR COMPLIANCE</div>
                        <div style="font-size:22px; font-weight:800; color:#78350f; margin-top:4px;">{pr_comp_pct:.1f}%</div>
                        <div style="font-size:11px; color:#b91c1c; font-weight:600;">Done: {format_lakhs(done_pr)} | PR Pending: {format_lakhs(pending_pr)}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                seg_exec_df = dash_df.groupby("Segment", as_index=False).agg(
                    Units=("Chassis No.", "count"),
                    Revenue_GST=("Sale Invoice Amount With GST", "sum"),
                    Expected_Margin=("Expected Final Margin", "sum"),
                    Net_Margin=("FINAL MARGIN", "sum"),
                    OEM_Disc=("TOTAL OEM DISCOUNTS", "sum"),
                    Internal_Disc=("TOTAL INTERNAL NET DISCOUNTS", "sum"),
                    Fin_In=("_Fin_In", "sum"),
                    Fin_Elig=("_Fin_Elig", "sum"),
                    Ins_In=("_Ins_In", "sum"),
                    PR_Pending=("_PR_Pend", "sum"),
                ).sort_values("Units", ascending=False)
                seg_exec_df["Avg_Margin_Car"] = np.where(seg_exec_df["Units"] > 0, seg_exec_df["Net_Margin"] / seg_exec_df["Units"], 0.0)
                seg_exec_df["Fin_In_%"] = np.where(seg_exec_df["Fin_Elig"] > 0, seg_exec_df["Fin_In"] / seg_exec_df["Fin_Elig"] * 100.0, 0.0)
                seg_exec_df["Ins_In_%"] = np.where(seg_exec_df["Units"] > 0, seg_exec_df["Ins_In"] / seg_exec_df["Units"] * 100.0, 0.0)

                out_exec_df = dash_df.groupby(["Outlet", "Segment"], as_index=False).agg(
                    Units=("Chassis No.", "count"),
                    Revenue_GST=("Sale Invoice Amount With GST", "sum"),
                    Expected_Margin=("Expected Final Margin", "sum"),
                    Net_Margin=("FINAL MARGIN", "sum"),
                    Internal_Disc=("TOTAL INTERNAL NET DISCOUNTS", "sum"),
                    Fin_In=("_Fin_In", "sum"),
                    Fin_Elig=("_Fin_Elig", "sum"),
                    Ins_In=("_Ins_In", "sum"),
                    PR_Pending=("_PR_Pend", "sum"),
                ).sort_values("Units", ascending=False)
                out_exec_df["Avg_Margin_Car"] = np.where(out_exec_df["Units"] > 0, out_exec_df["Net_Margin"] / out_exec_df["Units"], 0.0)
                out_exec_df["Fin_In_%"] = np.where(out_exec_df["Fin_Elig"] > 0, out_exec_df["Fin_In"] / out_exec_df["Fin_Elig"] * 100.0, 0.0)
                out_exec_df["Ins_In_%"] = np.where(out_exec_df["Units"] > 0, out_exec_df["Ins_In"] / out_exec_df["Units"] * 100.0, 0.0)

                mod_exec_df = dash_df.groupby(["Segment", "Model"], as_index=False).agg(
                    Units=("Chassis No.", "count"),
                    Revenue_GST=("Sale Invoice Amount With GST", "sum"),
                    Expected_Margin=("Expected Final Margin", "sum"),
                    Net_Margin=("FINAL MARGIN", "sum"),
                    OEM_Disc=("TOTAL OEM DISCOUNTS", "sum"),
                    Internal_Disc=("TOTAL INTERNAL NET DISCOUNTS", "sum"),
                ).sort_values("Units", ascending=False)
                mod_exec_df["Avg_Margin_Car"] = np.where(mod_exec_df["Units"] > 0, mod_exec_df["Net_Margin"] / mod_exec_df["Units"], 0.0)
                mod_exec_df["Avg_Int_Disc_Car"] = np.where(mod_exec_df["Units"] > 0, mod_exec_df["Internal_Disc"] / mod_exec_df["Units"], 0.0)

                if not ret_hub_df.empty:
                    r_agg_m = ret_hub_df.groupby(ret_hub_df["Model"].astype(str).str.strip().str.upper(), as_index=False)[["Retail_TGT", "Retail_ACH"]].sum().rename(columns={"Model": "_M_KEY"})
                    mod_exec_df["_M_KEY"] = mod_exec_df["Model"].astype(str).str.strip().str.upper()
                    mod_exec_df = pd.merge(mod_exec_df, r_agg_m, on="_M_KEY", how="left").drop(columns=["_M_KEY"])
                    mod_exec_df["Retail_TGT"] = mod_exec_df["Retail_TGT"].fillna(0.0)
                    mod_exec_df["Retail_ACH"] = mod_exec_df["Retail_ACH"].fillna(mod_exec_df["Units"])
                    mod_exec_df["Retail_Achv_%"] = np.where(mod_exec_df["Retail_TGT"] > 0, mod_exec_df["Retail_ACH"] / mod_exec_df["Retail_TGT"] * 100.0, 0.0)
                else:
                    mod_exec_df["Retail_TGT"] = 0.0
                    mod_exec_df["Retail_ACH"] = mod_exec_df["Units"]
                    mod_exec_df["Retail_Achv_%"] = 0.0

                sm_lb = dash_df.groupby(["SM", "Segment"], as_index=False).agg(
                    Units=("Chassis No.", "count"),
                    Net_Margin=("FINAL MARGIN", "sum"),
                    Internal_Disc=("TOTAL INTERNAL NET DISCOUNTS", "sum"),
                    Fin_In=("_Fin_In", "sum"),
                    Ins_In=("_Ins_In", "sum")
                ).sort_values("Units", ascending=False)
                sm_lb["Avg_Margin"] = np.where(sm_lb["Units"] > 0, sm_lb["Net_Margin"] / sm_lb["Units"], 0.0)

                asm_lb = dash_df.groupby(["ASM", "Segment"], as_index=False).agg(
                    Units=("Chassis No.", "count"),
                    Net_Margin=("FINAL MARGIN", "sum"),
                    Internal_Disc=("TOTAL INTERNAL NET DISCOUNTS", "sum"),
                    Fin_In=("_Fin_In", "sum"),
                    Ins_In=("_Ins_In", "sum")
                ).sort_values("Units", ascending=False)
                asm_lb["Avg_Margin"] = np.where(asm_lb["Units"] > 0, asm_lb["Net_Margin"] / asm_lb["Units"], 0.0)

                fsc_lb = dash_df.groupby(["Sales Consultant Name", "Outlet", "Segment"], as_index=False).agg(
                    Units=("Chassis No.", "count"),
                    Net_Margin=("FINAL MARGIN", "sum"),
                    Internal_Disc=("TOTAL INTERNAL NET DISCOUNTS", "sum"),
                    Fin_In=("_Fin_In", "sum"),
                    Ins_In=("_Ins_In", "sum")
                ).sort_values(["Units", "Net_Margin"], ascending=False).head(15).reset_index(drop=True)
                fsc_lb.insert(0, "Rank", range(1, len(fsc_lb) + 1))
                fsc_lb["Avg_Margin"] = np.where(fsc_lb["Units"] > 0, fsc_lb["Net_Margin"] / fsc_lb["Units"], 0.0)

                d_tab1, d_tab2, d_tab3, d_tab4, d_tab5 = st.tabs([
                    "📈 1. Executive Pulse & Target vs Achv",
                    "💰 2. Margin, Discount & Leakage Matrix",
                    "🏦 3. F&I & RTO Compliance Health",
                    "🏆 4. Management & Team Leaderboard",
                    "📥 5. Detailed CEO Presentation (PPTX / HTML) & Excel Pack"
                ])

                with d_tab1:
                    dc1, dc2 = st.columns([1.6, 1.1])
                    with dc1:
                        if "Invoice Date" in dash_df.columns:
                            m_trend = dash_df.copy()
                            m_trend["Month_Year"] = m_trend["Invoice Date"].dt.strftime("%Y-%m")
                            m_agg = m_trend.groupby("Month_Year", as_index=False).agg(
                                Units=("Chassis No.", "count"),
                                Net_Margin=("FINAL MARGIN", "sum"),
                                Expected_Margin=("Expected Final Margin", "sum"),
                            ).sort_values("Month_Year")
                            if not m_agg.empty:
                                fig_dual = go.Figure()
                                fig_dual.add_trace(go.Bar(x=m_agg["Month_Year"], y=m_agg["Units"], name="Vehicles Sold", marker_color="#1E3A8A", yaxis="y1"))
                                fig_dual.add_trace(go.Scatter(x=m_agg["Month_Year"], y=m_agg["Net_Margin"], name="Actual Net Margin (₹)", mode="lines+markers", line=dict(color="#16a34a", width=3), yaxis="y2"))
                                fig_dual.update_layout(
                                    title="📅 Monthly Sales Volume vs Actual Net Margin Trend",
                                    yaxis=dict(title="Vehicles Sold"),
                                    yaxis2=dict(title="Net Margin (₹)", overlaying="y", side="right"),
                                    legend=dict(orientation="h", y=1.12),
                                    plot_bgcolor="rgba(0,0,0,0)"
                                )
                                st.plotly_chart(fig_dual, use_container_width=True)
                    with dc2:
                        fig_seg_d = px.pie(seg_exec_df, values="Units", names="Segment", hole=0.52, title="🎯 Volume Mix by Segment", color_discrete_sequence=px.colors.qualitative.Set2)
                        st.plotly_chart(fig_seg_d, use_container_width=True)

                    st.markdown(f"#### 🎯 Multi-Year Target vs Achievement Hub ({d_fy_sel}) — Model Retail & FSC Retail")
                    ta_c1, ta_c2 = st.columns(2)
                    with ta_c1:
                        if not ret_hub_df.empty:
                            m_ta_ch = ret_hub_df.groupby("Model", as_index=False)[["Retail_TGT", "Retail_ACH"]].sum().sort_values("Retail_ACH", ascending=False).head(12)
                            st.plotly_chart(px.bar(m_ta_ch, x="Model", y=["Retail_TGT", "Retail_ACH"], barmode="group", title=f"🚗 Model Retail Target vs Pure ACH ({d_fy_sel})"), use_container_width=True)
                        else:
                            st.info("ℹ️ No Model Retail Hub targets saved for selected FY.")
                    with ta_c2:
                        if not fsc_hub_df.empty:
                            f_ta_ch = fsc_hub_df.groupby("FSC", as_index=False)[["FSC_TGT", "FSC_ACH"]].sum().sort_values("FSC_ACH", ascending=False).head(12)
                            st.plotly_chart(px.bar(f_ta_ch, x="FSC", y=["FSC_TGT", "FSC_ACH"], barmode="group", title=f"👨‍💼 Top 12 FSC Retail Target vs Pure ACH ({d_fy_sel})"), use_container_width=True)
                        else:
                            st.info("ℹ️ No FSC Retail Hub targets saved for selected FY.")

                    if not bill_hub_df.empty:
                        st.markdown(f"##### 📦 Billing Target vs Achievement ({d_fy_sel}) — Target: `{format_lakhs(hub_bill_tgt)}` | Achv: `{format_lakhs(hub_bill_ach)}` (`{hub_bill_pct:.1f}%`)")
                        b_show = bill_hub_df.copy()
                        b_show["Variance"] = b_show["Billing_ACH"] - b_show["Billing_TGT"]
                        b_show["Achv_%"] = np.where(b_show["Billing_TGT"] > 0, b_show["Billing_ACH"] / b_show["Billing_TGT"] * 100.0, 0.0)
                        st.dataframe(b_show.sort_values("Billing_ACH", ascending=False).head(15).style.format({"Billing_TGT": "{:.0f}", "Billing_ACH": "{:.0f}", "Variance": "{:+.0f}", "Achv_%": "{:.1f}%"}), use_container_width=True)

                    dc3, dc4 = st.columns(2)
                    with dc3:
                        out_bar_df = out_exec_df.groupby("Outlet", as_index=False)[["Units", "Net_Margin"]].sum().sort_values("Units", ascending=False).head(10)
                        fig_out_d = px.bar(out_bar_df, x="Outlet", y="Units", text_auto=True, color="Net_Margin", color_continuous_scale="Blues", title="🏢 Top 10 Outlets (Volume & Net Margin)")
                        st.plotly_chart(fig_out_d, use_container_width=True)
                    with dc4:
                        mod_bar_df = mod_exec_df.head(10).sort_values("Units", ascending=True)
                        fig_mod_d = px.bar(mod_bar_df, x="Units", y="Model", orientation="h", text_auto=True, color="Net_Margin", color_continuous_scale="Purples", title="🚙 Top 10 Models (Volume & Net Margin)")
                        st.plotly_chart(fig_mod_d, use_container_width=True)

                with d_tab2:
                    st.subheader("💰 Profitability Bridge & Outlet × Segment Margin Heatmap")
                    mc1, mc2 = st.columns(2)
                    with mc1:
                        try:
                            hm_piv = out_exec_df.pivot(index="Outlet", columns="Segment", values="Avg_Margin_Car").fillna(0)
                            fig_hm_d = px.imshow(hm_piv, text_auto=".0f", color_continuous_scale="RdYlGn", aspect="auto", title="🗺️ Avg Net Margin / Car (₹) — Outlet × Segment")
                            st.plotly_chart(fig_hm_d, use_container_width=True)
                        except Exception:
                            st.info("Heatmap requires multiple outlets/segments.")
                    with mc2:
                        bridge_df = pd.DataFrame({
                            "Component": ["Expected Margin (DB)", "Actual Net Margin (CL)", "OEM Discounts (CM)", "OEM Pending (CS)", "Internal Discounts (CN)"],
                            "Amount": [total_exp_margin, total_margin, tot_oem_disc, tot_oem_pend, tot_int_disc]
                        })
                        fig_br = px.bar(bridge_df, x="Component", y="Amount", text_auto=".2s", color="Component", title="⚖️ Margin vs Discount & Pending Overview (₹)")
                        st.plotly_chart(fig_br, use_container_width=True)

                    st.markdown("#### 🚨 Top Internal Discount Leakage Models (Sorted Highest to Lowest)")
                    leak_mod_show = mod_exec_df.sort_values("Internal_Disc", ascending=False).head(15)
                    st.dataframe(
                        leak_mod_show.style.format({
                            "Revenue_GST": lambda x: f"₹ {format_lakhs(x)}",
                            "Expected_Margin": lambda x: f"₹ {format_lakhs(x)}",
                            "Net_Margin": lambda x: f"₹ {format_lakhs(x)}",
                            "OEM_Disc": lambda x: f"₹ {format_lakhs(x)}",
                            "Internal_Disc": lambda x: f"₹ {format_lakhs(x)}",
                            "Avg_Margin_Car": lambda x: f"₹ {format_lakhs(x)}",
                            "Avg_Int_Disc_Car": lambda x: f"₹ {format_lakhs(x)}",
                            "Retail_TGT": "{:.0f}", "Retail_ACH": "{:.0f}", "Retail_Achv_%": "{:.1f}%"
                        }),
                        use_container_width=True
                    )

                with d_tab3:
                    st.subheader("🏦 Finance, Insurance & RTO Registration Compliance Pulse")
                    fi_r1, fi_r2, fi_r3 = st.columns(3)
                    with fi_r1:
                        if "FINANCE IN/OUT" in dash_df.columns:
                            fin_pie = dash_df["FINANCE IN/OUT"].fillna("UNKNOWN").astype(str).str.strip().str.upper().replace({"": "UNKNOWN", "NAN": "UNKNOWN"}).value_counts().reset_index()
                            fin_pie.columns = ["Channel", "Count"]
                            st.plotly_chart(px.pie(fin_pie, values="Count", names="Channel", hole=0.48, title="💳 Finance Channel Split"), use_container_width=True)
                    with fi_r2:
                        if "INSURANCE IN/OUT" in dash_df.columns:
                            ins_pie = dash_df["INSURANCE IN/OUT"].fillna("UNKNOWN").astype(str).str.strip().str.upper().replace({"": "UNKNOWN", "NAN": "UNKNOWN"}).value_counts().reset_index()
                            ins_pie.columns = ["Channel", "Count"]
                            st.plotly_chart(px.pie(ins_pie, values="Count", names="Channel", hole=0.48, title="🛡️ Insurance Channel Split"), use_container_width=True)
                    with fi_r3:
                        rto_pie = pd.DataFrame({"PR Status": ["PR Registered", "PR Pending"], "Count": [done_pr, pending_pr]})
                        st.plotly_chart(px.pie(rto_pie, values="Count", names="PR Status", hole=0.48, color="PR Status", color_discrete_map={"PR Registered": "#16a34a", "PR Pending": "#ef4444"}, title="🚦 PR Registration Status"), use_container_width=True)

                    st.markdown("#### 🏢 Outlet-Wise F&I Penetration & Pending PR Health")
                    st.dataframe(
                        out_exec_df[["Outlet", "Segment", "Units", "Fin_In", "Fin_In_%", "Ins_In", "Ins_In_%", "PR_Pending"]].style.format({
                            "Units": "{:.0f}", "Fin_In": "{:.0f}", "Fin_In_%": "{:.1f}%",
                            "Ins_In": "{:.0f}", "Ins_In_%": "{:.1f}%", "PR_Pending": "{:.0f}"
                        }),
                        use_container_width=True
                    )

                with d_tab4:
                    st.subheader("🏆 Executive Scorecards — SM, ASM & Top Sales Consultants")
                    ld_c1, ld_c2 = st.columns(2)
                    with ld_c1:
                        st.markdown("##### 🕴️ Sales Manager (SM) Scorecard")
                        st.dataframe(sm_lb.style.format({"Net_Margin": lambda x: f"₹ {format_lakhs(x)}", "Internal_Disc": lambda x: f"₹ {format_lakhs(x)}", "Avg_Margin": lambda x: f"₹ {format_lakhs(x)}"}), use_container_width=True)
                    with ld_c2:
                        st.markdown("##### 👔 Assistant Sales Manager (ASM) Scorecard")
                        st.dataframe(asm_lb.style.format({"Net_Margin": lambda x: f"₹ {format_lakhs(x)}", "Internal_Disc": lambda x: f"₹ {format_lakhs(x)}", "Avg_Margin": lambda x: f"₹ {format_lakhs(x)}"}), use_container_width=True)

                    st.markdown("##### 🏅 Top 15 Sales Consultants (FSC)")
                    st.dataframe(fsc_lb.style.format({"Net_Margin": lambda x: f"₹ {format_lakhs(x)}", "Internal_Disc": lambda x: f"₹ {format_lakhs(x)}", "Avg_Margin": lambda x: f"₹ {format_lakhs(x)}"}), use_container_width=True)

                with d_tab5:
                    st.subheader("📥 Detailed Boardroom CEO Presentation (6-Slide `.pptx` / Slide Deck) & Master Excel Pack")
                    st.write("Download a detailed **6-Slide 16:9 Widescreen CEO PowerPoint Deck** (Executive KPIs + Target vs Achv Hub, Segment & Outlet Matrix, Model Profitability & Leakage, F&I & RTO Compliance Health, Management SM/ASM Scorecard, and Top 15 FSC Leaderboard) or **Multi-Sheet Excel Workbook**.")

                    def _build_ceo_pptx_bytes():
                        try:
                            from pptx import Presentation
                            from pptx.util import Inches, Pt
                            from pptx.dml.color import RGBColor
                        except ImportError:
                            return None

                        prs = Presentation()
                        prs.slide_width = Inches(13.333)
                        prs.slide_height = Inches(7.5)
                        blank_layout = prs.slide_layouts[6]

                        NAVY = RGBColor(30, 58, 138)
                        DARK = RGBColor(15, 23, 42)
                        MUTED = RGBColor(100, 116, 139)
                        GREEN = RGBColor(22, 163, 74)
                        RED_C = RGBColor(185, 28, 28)
                        LIGHT_BG = RGBColor(241, 245, 249)
                        WHITE = RGBColor(255, 255, 255)

                        def add_header(slide, title_txt, sub_txt):
                            band = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
                            band.fill.solid()
                            band.fill.fore_color.rgb = NAVY
                            band.line.fill.background()
                            tf = band.text_frame
                            tf.word_wrap = True
                            p = tf.paragraphs[0]
                            p.text = title_txt
                            p.font.size = Pt(22)
                            p.font.bold = True
                            p.font.color.rgb = WHITE
                            p2 = tf.add_paragraph()
                            p2.text = sub_txt
                            p2.font.size = Pt(11)
                            p2.font.color.rgb = RGBColor(219, 234, 254)

                        def add_df_table(slide, df_tbl, left, top, width, height, max_rows=14):
                            d_sub = df_tbl.head(max_rows).copy()
                            rows_n, cols_n = len(d_sub) + 1, len(d_sub.columns)
                            tbl_shape = slide.shapes.add_table(rows_n, cols_n, Inches(left), Inches(top), Inches(width), Inches(height))
                            tbl = tbl_shape.table
                            for j, col_name in enumerate(d_sub.columns):
                                cell = tbl.cell(0, j)
                                cell.fill.solid()
                                cell.fill.fore_color.rgb = NAVY
                                cell.text = str(col_name)
                                for p in cell.text_frame.paragraphs:
                                    p.font.size = Pt(9.5)
                                    p.font.bold = True
                                    p.font.color.rgb = WHITE
                            for i, (_, r_vals) in enumerate(d_sub.iterrows(), start=1):
                                for j, val in enumerate(r_vals):
                                    cell = tbl.cell(i, j)
                                    if i % 2 == 0:
                                        cell.fill.solid()
                                        cell.fill.fore_color.rgb = LIGHT_BG
                                    cell.text = str(val)
                                    for p in cell.text_frame.paragraphs:
                                        p.font.size = Pt(9)
                                        p.font.color.rgb = DARK

                        period_str = f"Automotive Manufacturers Pvt Ltd, Vizag  |  Invoice: {g_start_date} to {g_end_date}  |  Target Hub: {d_fy_sel}"

                        s1 = prs.slides.add_slide(blank_layout)
                        add_header(s1, "1. Executive Business & Target vs Achievement Summary", period_str)
                        kpi_items = [
                            ("Total Vehicles Sold", f"{format_lakhs(total_veh)}"),
                            ("Retail TGT vs ACH", f"{format_lakhs(hub_fsc_ach)} / {format_lakhs(hub_fsc_tgt)} ({hub_fsc_pct:.1f}%)"),
                            ("Billing TGT vs ACH", f"{format_lakhs(hub_bill_ach)} / {format_lakhs(hub_bill_tgt)} ({hub_bill_pct:.1f}%)"),
                            ("Gross Revenue (GST)", f"Rs. {format_lakhs(total_rev)}"),
                            ("Expected Margin (DB)", f"Rs. {format_lakhs(total_exp_margin)}"),
                            ("Actual Net Margin (CL)", f"Rs. {format_lakhs(total_margin)}"),
                            ("Avg Net Margin / Car", f"Rs. {format_lakhs(avg_margin_car)}"),
                            ("OEM Discounts & Recovery", f"Rs. {format_lakhs(tot_oem_disc)} ({oem_rec_rate:.1f}%)"),
                            ("Internal Discounts (CN)", f"Rs. {format_lakhs(tot_int_disc)}"),
                            ("Finance In-House %", f"{fin_in_pct:.1f}% ({fin_inhouse}/{tot_valid_fin})"),
                            ("Insurance & PR %", f"Ins: {ins_in_pct:.1f}% | PR: {pr_comp_pct:.1f}%"),
                        ]
                        for idx_k, (k_lbl, k_val) in enumerate(kpi_items):
                            r_i, c_i = divmod(idx_k, 4)
                            bx = s1.shapes.add_shape(1, Inches(0.45 + c_i * 3.15), Inches(1.32 + r_i * 1.92), Inches(2.95), Inches(1.68))
                            bx.fill.solid()
                            bx.fill.fore_color.rgb = LIGHT_BG
                            bx.line.color.rgb = NAVY
                            tf_b = bx.text_frame
                            tf_b.word_wrap = True
                            p1 = tf_b.paragraphs[0]
                            p1.text = k_lbl.upper()
                            p1.font.size = Pt(9.5)
                            p1.font.bold = True
                            p1.font.color.rgb = MUTED
                            p2 = tf_b.add_paragraph()
                            p2.text = k_val
                            p2.font.size = Pt(16)
                            p2.font.bold = True
                            p2.font.color.rgb = GREEN if "Net Margin" in k_lbl else (RED_C if "Internal Discounts" in k_lbl else DARK)

                        s2 = prs.slides.add_slide(blank_layout)
                        add_header(s2, "2. Segment & Outlet Performance Breakdown", period_str)
                        seg_fmt_ppt = seg_exec_df[["Segment", "Units", "Revenue_GST", "Net_Margin", "Avg_Margin_Car", "Fin_In_%", "Ins_In_%", "PR_Pending"]].copy()
                        for c_m in ["Revenue_GST", "Net_Margin", "Avg_Margin_Car"]:
                            seg_fmt_ppt[c_m] = seg_fmt_ppt[c_m].apply(lambda x: f"Rs. {format_lakhs(x)}")
                        for c_p in ["Fin_In_%", "Ins_In_%"]:
                            seg_fmt_ppt[c_p] = seg_fmt_ppt[c_p].apply(lambda x: f"{x:.1f}%")
                        add_df_table(s2, seg_fmt_ppt, 0.4, 1.22, 12.5, 2.1, max_rows=6)

                        out_fmt_ppt = out_exec_df[["Outlet", "Segment", "Units", "Net_Margin", "Avg_Margin_Car", "Internal_Disc", "Fin_In_%", "Ins_In_%", "PR_Pending"]].copy()
                        for c_m in ["Net_Margin", "Avg_Margin_Car", "Internal_Disc"]:
                            out_fmt_ppt[c_m] = out_fmt_ppt[c_m].apply(lambda x: f"Rs. {format_lakhs(x)}")
                        for c_p in ["Fin_In_%", "Ins_In_%"]:
                            out_fmt_ppt[c_p] = out_fmt_ppt[c_p].apply(lambda x: f"{x:.1f}%")
                        add_df_table(s2, out_fmt_ppt, 0.4, 3.55, 12.5, 3.55, max_rows=10)

                        s3 = prs.slides.add_slide(blank_layout)
                        add_header(s3, f"3. Target vs Achievement Hub ({d_fy_sel}) & Model Profitability", period_str)
                        mod_fmt_ppt = mod_exec_df[["Segment", "Model", "Retail_TGT", "Retail_ACH", "Retail_Achv_%", "Net_Margin", "Avg_Margin_Car", "Internal_Disc", "Avg_Int_Disc_Car"]].copy()
                        mod_fmt_ppt["Retail_TGT"] = mod_fmt_ppt["Retail_TGT"].apply(lambda x: f"{x:.0f}")
                        mod_fmt_ppt["Retail_ACH"] = mod_fmt_ppt["Retail_ACH"].apply(lambda x: f"{x:.0f}")
                        mod_fmt_ppt["Retail_Achv_%"] = mod_fmt_ppt["Retail_Achv_%"].apply(lambda x: f"{x:.1f}%")
                        for c_m in ["Net_Margin", "Avg_Margin_Car", "Internal_Disc", "Avg_Int_Disc_Car"]:
                            mod_fmt_ppt[c_m] = mod_fmt_ppt[c_m].apply(lambda x: f"Rs. {format_lakhs(x)}")
                        add_df_table(s3, mod_fmt_ppt, 0.4, 1.25, 12.5, 5.8, max_rows=14)

                        s4 = prs.slides.add_slide(blank_layout)
                        add_header(s4, "4. Finance, Insurance & RTO Compliance Health", period_str)
                        fi_rto_ppt = out_exec_df[["Outlet", "Segment", "Units", "Fin_In", "Fin_In_%", "Ins_In", "Ins_In_%", "PR_Pending"]].copy()
                        fi_rto_ppt["Fin_In_%"] = fi_rto_ppt["Fin_In_%"].apply(lambda x: f"{x:.1f}%")
                        fi_rto_ppt["Ins_In_%"] = fi_rto_ppt["Ins_In_%"].apply(lambda x: f"{x:.1f}%")
                        add_df_table(s4, fi_rto_ppt, 0.4, 1.25, 12.5, 5.8, max_rows=14)

                        s5 = prs.slides.add_slide(blank_layout)
                        add_header(s5, "5. Management Performance Scorecard (SM & ASM)", period_str)
                        sm_ppt = sm_lb[["SM", "Segment", "Units", "Net_Margin", "Avg_Margin", "Internal_Disc", "Fin_In", "Ins_In"]].copy()
                        for c_m in ["Net_Margin", "Avg_Margin", "Internal_Disc"]:
                            sm_ppt[c_m] = sm_ppt[c_m].apply(lambda x: f"Rs. {format_lakhs(x)}")
                        add_df_table(s5, sm_ppt, 0.4, 1.25, 12.5, 2.75, max_rows=7)

                        asm_ppt = asm_lb[["ASM", "Segment", "Units", "Net_Margin", "Avg_Margin", "Internal_Disc", "Fin_In", "Ins_In"]].copy()
                        for c_m in ["Net_Margin", "Avg_Margin", "Internal_Disc"]:
                            asm_ppt[c_m] = asm_ppt[c_m].apply(lambda x: f"Rs. {format_lakhs(x)}")
                        add_df_table(s5, asm_ppt, 0.4, 4.2, 12.5, 2.85, max_rows=7)

                        s6 = prs.slides.add_slide(blank_layout)
                        add_header(s6, "6. Top 15 Sales Consultants (FSC) Leaderboard", period_str)
                        fsc_fmt_ppt = fsc_lb[["Rank", "Sales Consultant Name", "Outlet", "Segment", "Units", "Net_Margin", "Avg_Margin", "Internal_Disc", "Fin_In", "Ins_In"]].copy()
                        for c_m in ["Net_Margin", "Avg_Margin", "Internal_Disc"]:
                            fsc_fmt_ppt[c_m] = fsc_fmt_ppt[c_m].apply(lambda x: f"Rs. {format_lakhs(x)}")
                        add_df_table(s6, fsc_fmt_ppt, 0.4, 1.25, 12.5, 5.8, max_rows=15)

                        bio_ppt = io.BytesIO()
                        prs.save(bio_ppt)
                        return bio_ppt.getvalue()

                    def _build_ceo_html_deck():
                        seg_h = seg_exec_df.to_html(index=False, classes="tbl")
                        out_h = out_exec_df.to_html(index=False, classes="tbl")
                        mod_h = mod_exec_df.head(20).to_html(index=False, classes="tbl")
                        sm_h = sm_lb.to_html(index=False, classes="tbl")
                        asm_h = asm_lb.to_html(index=False, classes="tbl")
                        fsc_h = fsc_lb.to_html(index=False, classes="tbl")
                        return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>CEO Executive Presentation - AMPL Vizag</title>
                        <style>
                            body {{ font-family: 'Segoe UI', Arial, sans-serif; background:#e2e8f0; margin:0; padding:20px; color:#0f172a; }}
                            .slide {{ width: 1280px; min-height: 720px; margin: 0 auto 24px auto; background:#fff; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.12); overflow:hidden; page-break-after:always; }}
                            .hdr {{ background:linear-gradient(90deg,#1E3A8A,#2563eb); color:#fff; padding:22px 32px; }}
                            .hdr h1 {{ margin:0; font-size:24px; }} .hdr p {{ margin:4px 0 0 0; font-size:13px; opacity:0.9; }}
                            .body {{ padding:24px 32px; }}
                            .kgrid {{ display:grid; grid-template-columns:repeat(4,1fr); gap:14px; }}
                            .kcard {{ background:#f8fafc; border-left:4px solid #1E3A8A; border-radius:8px; padding:14px; }}
                            .klbl {{ font-size:11px; color:#64748b; font-weight:700; text-transform:uppercase; }}
                            .kval {{ font-size:19px; font-weight:800; margin-top:4px; }}
                            .tbl {{ width:100%; border-collapse:collapse; font-size:12px; margin-top:10px; }}
                            .tbl th {{ background:#1E3A8A; color:#fff; padding:8px; text-align:left; }}
                            .tbl td {{ border:1px solid #cbd5e1; padding:6px 8px; }}
                            .tbl tr:nth-child(even) {{ background:#f8fafc; }}
                            @media print {{ body {{ background:#fff; padding:0; }} .slide {{ box-shadow:none; margin:0; width:100%; }} }}
                        </style></head><body>
                        <div class="slide"><div class="hdr"><h1>1. Executive Business & Target vs Achievement Summary</h1><p>Automotive Manufacturers Pvt Ltd, Vizag | Invoice: {g_start_date} to {g_end_date} | Hub FY: {d_fy_sel}</p></div>
                        <div class="body"><div class="kgrid">
                            <div class="kcard"><div class="klbl">Vehicles Retailed</div><div class="kval">{format_lakhs(total_veh)}</div></div>
                            <div class="kcard"><div class="klbl">Retail TGT vs ACH</div><div class="kval">{format_lakhs(hub_fsc_ach)} / {format_lakhs(hub_fsc_tgt)} ({hub_fsc_pct:.1f}%)</div></div>
                            <div class="kcard"><div class="klbl">Actual Net Margin</div><div class="kval" style="color:#16a34a;">₹ {format_lakhs(total_margin)}</div></div>
                            <div class="kcard"><div class="klbl">Avg Net Margin / Car</div><div class="kval">₹ {format_lakhs(avg_margin_car)}</div></div>
                            <div class="kcard"><div class="klbl">OEM Discounts & Recovery</div><div class="kval">₹ {format_lakhs(tot_oem_disc)} ({oem_rec_rate:.1f}%)</div></div>
                            <div class="kcard"><div class="klbl">Internal Discounts</div><div class="kval" style="color:#dc2626;">₹ {format_lakhs(tot_int_disc)}</div></div>
                            <div class="kcard"><div class="klbl">Finance / Insurance / PR %</div><div class="kval" style="font-size:15px;">Fin: {fin_in_pct:.1f}% | Ins: {ins_in_pct:.1f}% | PR: {pr_comp_pct:.1f}%</div></div>
                        </div><h3 style="color:#1E3A8A;margin-top:20px;">Segment Performance</h3>{seg_h}</div></div>
                        <div class="slide"><div class="hdr"><h1>2. Outlet & Segment Matrix</h1><p>Automotive Manufacturers Pvt Ltd, Vizag | Period: {g_start_date} to {g_end_date}</p></div><div class="body">{out_h}</div></div>
                        <div class="slide"><div class="hdr"><h1>3. Model Target vs Achv, Profitability & Discount Analysis</h1><p>Automotive Manufacturers Pvt Ltd, Vizag | Period: {g_start_date} to {g_end_date}</p></div><div class="body">{mod_h}</div></div>
                        <div class="slide"><div class="hdr"><h1>4. Management Scorecard (SM & ASM)</h1><p>Automotive Manufacturers Pvt Ltd, Vizag | Period: {g_start_date} to {g_end_date}</p></div><div class="body"><h3>Sales Managers (SM)</h3>{sm_h}<h3 style="margin-top:16px;">Assistant Sales Managers (ASM)</h3>{asm_h}</div></div>
                        <div class="slide"><div class="hdr"><h1>5. Top 15 Sales Consultants Leaderboard</h1><p>Automotive Manufacturers Pvt Ltd, Vizag | Period: {g_start_date} to {g_end_date}</p></div><div class="body">{fsc_h}</div></div>
                        </body></html>""".encode("utf-8")

                    def _build_ceo_excel_pack():
                        bio_x = io.BytesIO()
                        with pd.ExcelWriter(bio_x, engine="openpyxl") as writer:
                            pd.DataFrame([{
                                "Vehicles_Sold": total_veh, "Revenue_GST": total_rev,
                                "Expected_Margin": total_exp_margin, "Actual_Net_Margin": total_margin,
                                "Avg_Margin_Per_Car": avg_margin_car, "OEM_Discounts": tot_oem_disc,
                                "OEM_Received": tot_oem_rec, "OEM_Pending": tot_oem_pend,
                                "Internal_Discounts": tot_int_disc, "Finance_In_Pct": fin_in_pct,
                                "Insurance_In_Pct": ins_in_pct, "PR_Compliance_Pct": pr_comp_pct,
                                "Hub_FY": d_fy_sel, "Model_Retail_TGT": hub_ret_tgt,
                                "Model_Retail_ACH": hub_ret_ach, "FSC_Retail_TGT": hub_fsc_tgt,
                                "FSC_Retail_ACH": hub_fsc_ach, "Billing_TGT": hub_bill_tgt,
                                "Billing_ACH": hub_bill_ach,
                            }]).to_excel(writer, index=False, sheet_name="1_Executive_KPIs")
                            seg_exec_df.to_excel(writer, index=False, sheet_name="2_Segment_Summary")
                            out_exec_df.to_excel(writer, index=False, sheet_name="3_Outlet_Segment")
                            mod_exec_df.to_excel(writer, index=False, sheet_name="4_Model_Profitability")
                            fsc_lb.to_excel(writer, index=False, sheet_name="5_Top_Consultants")
                            if not ret_hub_df.empty:
                                ret_hub_df.to_excel(writer, index=False, sheet_name="6_Model_Retail_Hub")
                            if not fsc_hub_df.empty:
                                fsc_hub_df.head(500).to_excel(writer, index=False, sheet_name="7_FSC_Retail_Hub")
                        return bio_x.getvalue()

                    ex_c1, ex_c2, ex_c3 = st.columns(3)
                    pptx_data = _build_ceo_pptx_bytes()
                    with ex_c1:
                        if pptx_data is not None:
                            st.download_button(
                                label="📽️ Download 6-Slide PowerPoint Deck (.pptx)",
                                data=pptx_data,
                                file_name=f"AMPL_Vizag_CEO_Presentation_{g_start_date}_to_{g_end_date}.pptx",
                                mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                                type="primary",
                                use_container_width=True,
                            )
                        else:
                            st.info("Install `python-pptx` (`pip install python-pptx`) for direct `.pptx` export, or use the Slide Deck HTML button next to it.")
                    with ex_c2:
                        st.download_button(
                            label="🖥️ Download Slide Deck (HTML / Print PDF)",
                            data=_build_ceo_html_deck(),
                            file_name=f"AMPL_Vizag_CEO_Slides_{g_start_date}_to_{g_end_date}.html",
                            mime="text/html",
                            use_container_width=True,
                        )
                    with ex_c3:
                        st.download_button(
                            label="📊 Download CEO Excel Workbook (.xlsx)",
                            data=_build_ceo_excel_pack(),
                            file_name=f"AMPL_Vizag_CEO_Report_{g_start_date}_to_{g_end_date}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            use_container_width=True,
                        )

                    with st.expander("📄 Quick Raw Data Preview (Top 100 Rows)"):
                        st.dataframe(dash_df.head(100), use_container_width=True)
                        
        # ==========================================
        # 2. SEARCH & EDIT TAB 
        # ==========================================
        elif selected_tab == "Search & Edit":
            st.header("🔍 Search & Edit Records")
            st.markdown("Use this tool to find specific invoices or chassis numbers and update their details directly into the SQL Database.")
            
            c_s1, c_s2 = st.columns([1, 2])
            search_mode = c_s1.selectbox("Search By:", ["Chassis No. (Last 8 / Full)", "General Search"])
            search_val = c_s2.text_input("Enter Value to Search...").strip()
            
            if search_val:
                if search_mode == "Chassis No. (Last 8 / Full)":
                    if 'Chassis No.' in raw_df.columns: mask = raw_df['Chassis No.'].str.contains(search_val, case=False, na=False)
                    else: mask = pd.Series([False]*len(raw_df))
                else: mask = raw_df.apply(lambda x: x.astype(str).str.contains(search_val, case=False, na=False)).any(axis=1)
                
                res = raw_df[mask]
                if not res.empty:
                    st.success(f"✅ Found {len(res)} record(s)")
                    idx = res.index[0]
                    st.markdown(f"**Editing Record for Chassis:** `{raw_df.at[idx, 'Chassis No.'] if 'Chassis No.' in raw_df.columns else 'Unknown'}` | **Customer:** `{raw_df.at[idx, 'Customer Name'] if 'Customer Name' in raw_df.columns else 'Unknown'}`")
                    
                    def save_changes(new_data_dict):
                        try:
                            if os.path.exists(DB_NAME):
                                shutil.copy2(DB_NAME, os.path.join(BACKUP_FOLDER, f"SQL_DB_backup_{time.strftime('%Y%m%d_%H%M%S')}.db"))
                            for c, v in new_data_dict.items():
                                if c not in raw_df.columns: raw_df[c] = None
                                raw_df.at[idx, c] = v
                                
                            df_safe = sanitize_df_for_sql(raw_df)
                            conn = sqlite3.connect(DB_NAME)
                            df_safe.to_sql('sales_data', conn, if_exists='replace', index=False)
                            conn.close()
                            st.cache_data.clear(); st.success("✅ Saved Successfully!"); time.sleep(1); st.rerun()
                        except Exception as e: st.error(f"Error: {e}")

                    with st.expander("📝 Update Basic Sale Details", expanded=False):
                        with st.form("sale_form"):
                            sale_cols = ["Model", "Variant", "Colour", "Chassis No.", "Engine No", "Customer Name", "Employee Code (HRMS)", "Sales Consultant Name", "Month Wise FSC Target", "ASM", "SM", "Outlet", "Expected Final Margin"]
                            s_data = {}; cols = st.columns(4)
                            for i, col in enumerate(sale_cols):
                                val = str(raw_df.at[idx, col]) if col in raw_df.columns and pd.notna(raw_df.at[idx, col]) else ""
                                with cols[i % 4]: s_data[col] = st.text_input(col, value=val)
                            if st.form_submit_button("💾 Save Sale Details"): save_changes(s_data)
                            
                    with st.expander("💰 Update Discount & Credit Notes", expanded=False):
                        t_oem, t_int, t_cn = st.tabs(["🔹 OEM Discounts", "🔹 Internal Discounts", "🔹 Credit Note & Final Margin"])
                        with t_oem:
                            with st.form("oem_form"):
                                oem_cols = ["OEM - RETAIL SCHEME", "OEM - CORPORATE SCHEME", "OEM - EXCHANGE SCHEME", "OEM - SPECIAL SCHEME", "OEM - WHOLESALE SUPPORT", "OEM - LOYALTY BONUS", "OEM - OTHERS", "TOTAL OEM DISCOUNTS"]
                                o_data = {}; c_oem = st.columns(4)
                                for i, col in enumerate(oem_cols):
                                    val = str(raw_df.at[idx, col]) if col in raw_df.columns and pd.notna(raw_df.at[idx, col]) else ""
                                    with c_oem[i % 4]: o_data[col] = st.text_input(col, value=val)
                                if st.form_submit_button("💾 Save OEM Discounts"): save_changes(o_data)
                        with t_int:
                            with st.form("int_form"):
                                int_cols = ["INTERNAL - RETAIL SCHEME", "INTERNAL - CORPORATE SCHEME", "INTERNAL - EXCHANGE SUPPORT", "INTERNAL - Accessories Discount", "INTERNAL - Dealer Cash Discount", "INTERNAL - Employee Discount", "INTERNAL - Referral Bonus", "INTERNAL - EW Scheme", "INTERNAL - Depreciation", "INTERNAL - Other discounts", "INTERNAL - Additional Special discount", "INTERNAL - Loyalty Scheme", "TOTAL INTERNAL NET DISCOUNTS"]
                                i_data = {}; c_int = st.columns(4)
                                for i, col in enumerate(int_cols):
                                    val = str(raw_df.at[idx, col]) if col in raw_df.columns and pd.notna(raw_df.at[idx, col]) else ""
                                    with c_int[i % 4]: i_data[col] = st.text_input(col, value=val)
                                if st.form_submit_button("💾 Save Internal Discounts"): save_changes(i_data)
                        with t_cn:
                            with st.form("cn_form"):
                                cn_cols = ["TOTAL Credit Note Amount OEM", "TOTAL Credit Note Amount INTERNAL", "TOTAL Credit Note NET DISCOUNT", "MARGIN", "RECEIVED OEM - RETAIL SCHEME", "RECEIVED OEM - CORPORATE SCHEME", "RECEIVED OEM - EXCHANGE SCHEME", "RECEIVED OEM - SPECIAL SCHEME", "RECEIVED OEM - WHOLESALE SUPPORT", "RECEIVED OEM - LOYALTY BONUS", "RECEIVED OEM - OTHERS", "TOTAL RECEIVED OEM NET DISCOUNTS", "RECEIVED OEM REMARKS (IF ANY REASON OR CREDIT NOTE NO)", "FINAL MARGIN", "Credit Note Reference No", "Credit Note Reference Date"]
                                cn_data = {}; c_cn = st.columns(4)
                                for i, col in enumerate(cn_cols):
                                    val = str(raw_df.at[idx, col]) if col in raw_df.columns and pd.notna(raw_df.at[idx, col]) else ""
                                    with c_cn[i % 4]: cn_data[col] = st.text_input(col, value=val)
                                if st.form_submit_button("💾 Save Credit Note Info"): save_changes(cn_data)
                                
                    with st.expander("💳 Finance & Insurance Updation", expanded=False):
                        t_fin, t_ins = st.tabs(["💳 Finance", "🛡️ Insurance"])
                        with t_fin:
                            with st.form("fin_form"):
                                fin_cols = ["FINANCE IN/OUT", "Name of the Financier", "Loan Amount", "% of payout", "Finance Payout receivable"]
                                f_data = {}; c_fin = st.columns(3)
                                for i, col in enumerate(fin_cols):
                                    val = str(raw_df.at[idx, col]) if col in raw_df.columns and pd.notna(raw_df.at[idx, col]) else ""
                                    with c_fin[i % 3]: f_data[col] = st.text_input(col, value=val)
                                if st.form_submit_button("💾 Save Finance Details"): save_changes(f_data)
                        with t_ins:
                            with st.form("ins_form"):
                                ins_cols = ["INSURANCE IN/OUT", "INS DISCOUNT %", "Policy NO", "Insurance Company Name"]
                                ins_data = {}; c_ins = st.columns(2)
                                for i, col in enumerate(ins_cols):
                                    val = str(raw_df.at[idx, col]) if col in raw_df.columns and pd.notna(raw_df.at[idx, col]) else ""
                                    with c_ins[i % 2]: ins_data[col] = st.text_input(col, value=val)
                                if st.form_submit_button("💾 Save Insurance Details"): save_changes(ins_data)
                                
                    with st.expander("🚦 HSRP & PR/TR Updation", expanded=False):
                        t_tr, t_pr = st.tabs(["🔸 TR Details", "🔸 PR Details"])
                        with t_tr:
                            with st.form("tr_form"):
                                tr_cols = ["TR Date", "TR Number", "Application Number", "RTA NAME", "TR Amount"]
                                tr_data = {}; c_tr = st.columns(3)
                                for i, col in enumerate(tr_cols):
                                    val = str(raw_df.at[idx, col]) if col in raw_df.columns and pd.notna(raw_df.at[idx, col]) else ""
                                    with c_tr[i % 3]: tr_data[col] = st.text_input(col, value=val)
                                if st.form_submit_button("💾 Save TR Details"): save_changes(tr_data)
                        with t_pr:
                            with st.form("pr_form"):
                                pr_cols = ["PR Number", "PR REGISTRATION DATE", "MGF DATE", "FUEL", "VEHICLE CLASS", "PR Ordered Date", "PR Ordered Status", "PR Ordered Amount", "PR STATUS REMARKS"]
                                pr_data = {}; c_pr = st.columns(3)
                                for i, col in enumerate(pr_cols):
                                    val = str(raw_df.at[idx, col]) if col in raw_df.columns and pd.notna(raw_df.at[idx, col]) else ""
                                    with c_pr[i % 3]: pr_data[col] = st.text_input(col, value=val)
                                if st.form_submit_button("💾 Save PR Details"): save_changes(pr_data)

                    with st.expander("✨ Update F26-27 & Any Newly Inserted Excel Columns (Auto-Detected)", expanded=False):
                        all_known = set(sale_cols + oem_cols + int_cols + cn_cols + fin_cols + ins_cols + tr_cols + pr_cols + ['S.No.', 'PENDING_TOTAL', 'TOTAL_DISC_CALC'])
                        dyn_extra_cols = [c for c in raw_df.columns if c not in all_known and not c.startswith('Unnamed:')]
                        sel_dyn_edit = st.multiselect("Select any column from Excel to update:", dyn_extra_cols, default=[c for c in ["General Manager", "CEO Name", "FSC Tenure (Months)", "Negitive / Heigh Margin Gap", "Negitive / Heigh Margin Remarks", "Accessories Basic Value", "IDV", "OD PREMIUM", "PREMIUM", "Model Year", "Mfg Year", "DeliveryDate", "Sale AgingDays", "Sale StockAging", "Sales Point"] if c in dyn_extra_cols])
                        if sel_dyn_edit:
                            with st.form("dyn_extra_form"):
                                dyn_data = {}; c_dyn = st.columns(3)
                                for i, col in enumerate(sel_dyn_edit):
                                    val = str(raw_df.at[idx, col]) if col in raw_df.columns and pd.notna(raw_df.at[idx, col]) else ""
                                    with c_dyn[i % 3]: dyn_data[col] = st.text_input(col, value=val)
                                if st.form_submit_button("💾 Save Dynamic Columns"): save_changes(dyn_data)
            else: st.warning("⚠️ No records found matching your search.")

        # ==========================================
        # 3. FINANCIAL REPORTS (PRO COMMAND CENTER)
        # ==========================================
        elif selected_tab == "Financial Reports":
            st.header("📈 Financial & Margin Reports — Executive Command Center")
            st.info("💡 Filter by any combination of Segment, Outlet, Model, Consultant, ASM, SM, GM, or Month — and instantly export any financial or margin view requested by Management or Auditors!")

            report_df = df.copy()
            if 'Invoice Date' in report_df.columns:
                report_df['Invoice Month'] = report_df['Invoice Date'].dt.strftime('%Y-%m (%b)')
                report_df['Financial Year'] = np.where(
                    report_df['Invoice Date'].notna(),
                    "FY " + np.where(report_df['Invoice Date'].dt.month >= 4, report_df['Invoice Date'].dt.year, report_df['Invoice Date'].dt.year - 1).astype(str) + "-" + ((np.where(report_df['Invoice Date'].dt.month >= 4, report_df['Invoice Date'].dt.year, report_df['Invoice Date'].dt.year - 1) + 1) % 100).astype(str),
                    "Unknown"
                )
            else:
                report_df['Invoice Month'] = "Unknown"
                report_df['Financial Year'] = "Unknown"

            # --- 1. UNIVERSAL SLICER & MULTI-FILTER BAR ---
            with st.expander("🔍 Quick Multi-Filter Bar (Slice by Segment, Outlet, Model, ASM, SM, Consultant, Month, or Retail Type)", expanded=True):
                fc1, fc2, fc3, fc4 = st.columns(4)
                with fc1:
                    f_seg = st.multiselect("🚗 Segment:", sorted(report_df['Segment'].dropna().astype(str).unique()) if 'Segment' in report_df.columns else [])
                    f_sm = st.multiselect("🕴️ SM:", sorted(report_df['SM'].dropna().astype(str).unique()) if 'SM' in report_df.columns else [])
                with fc2:
                    f_out = st.multiselect("🏢 Outlet:", sorted(report_df['Outlet'].dropna().astype(str).unique()) if 'Outlet' in report_df.columns else [])
                    f_asm = st.multiselect("👔 ASM:", sorted(report_df['ASM'].dropna().astype(str).unique()) if 'ASM' in report_df.columns else [])
                with fc3:
                    f_mod = st.multiselect("🚙 Model:", sorted(report_df['Model'].dropna().astype(str).unique()) if 'Model' in report_df.columns else [])
                    f_fsc = st.multiselect("👨‍💼 Sales Consultant:", sorted(report_df['Sales Consultant Name'].dropna().astype(str).unique()) if 'Sales Consultant Name' in report_df.columns else [])
                with fc4:
                    f_mon = st.multiselect("📅 Invoice Month:", sorted(report_df['Invoice Month'].dropna().astype(str).unique()))
                    ret_col_fin = 'Retail Type (New/Demo)' if 'Retail Type (New/Demo)' in report_df.columns else ('Source' if 'Source' in report_df.columns else None)
                    f_ret = st.multiselect("🏷️ Retail Type / Source:", sorted(report_df[ret_col_fin].dropna().astype(str).unique()) if ret_col_fin else [])

                if f_seg: report_df = report_df[report_df['Segment'].astype(str).isin(f_seg)]
                if f_out: report_df = report_df[report_df['Outlet'].astype(str).isin(f_out)]
                if f_mod: report_df = report_df[report_df['Model'].astype(str).isin(f_mod)]
                if f_sm: report_df = report_df[report_df['SM'].astype(str).isin(f_sm)]
                if f_asm: report_df = report_df[report_df['ASM'].astype(str).isin(f_asm)]
                if f_fsc: report_df = report_df[report_df['Sales Consultant Name'].astype(str).isin(f_fsc)]
                if f_mon: report_df = report_df[report_df['Invoice Month'].astype(str).isin(f_mon)]
                if f_ret and ret_col_fin: report_df = report_df[report_df[ret_col_fin].astype(str).isin(f_ret)]

            # --- 2. EXECUTIVE FINANCIAL KPI RIBBON (TOTAL + PER-CAR AVERAGES) ---
            f_cnt = len(report_df)
            f_sale_gst = report_df['Sale Invoice Amount With GST'].sum()
            f_sale_bas = report_df['Sale Invoice Amount Basic Value'].sum()
            f_pur_gst = report_df['Purchase With GST Value'].sum()
            f_pur_bas = report_df['Purchase Basic Value'].sum()
            f_base_mgn = report_df['MARGIN'].sum()
            f_oem_disc = report_df['TOTAL OEM DISCOUNTS'].sum()
            f_oem_rec = report_df['TOTAL RECEIVED OEM NET DISCOUNTS'].sum()
            f_oem_pend = report_df['PENDING_TOTAL'].sum()
            f_int_disc = report_df['TOTAL INTERNAL NET DISCOUNTS'].sum()
            f_tot_disc = report_df['TOTAL_DISC_CALC'].sum()
            f_cn_disc = report_df['TOTAL Credit Note NET DISCOUNT'].sum()
            f_exp_mgn = report_df['Expected Final Margin'].sum()
            f_fin_mgn = report_df['FINAL MARGIN'].sum()
            f_fin_pay = report_df['Finance Payout receivable'].sum()
            f_acc_bas = report_df['Accessories Basic Value'].sum() if 'Accessories Basic Value' in report_df.columns else 0.0

            fin_kpi_cards = f'''
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 12px; margin-bottom: 18px;">
                <div style="background:#ffffff; padding:14px; border-radius:10px; border-left:4px solid #1E3A8A; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#64748b; font-weight:700; text-transform:uppercase;">🚘 Units Sold</div>
                    <div style="font-size:22px; font-weight:800; color:#0f172a; margin-top:4px;">{format_lakhs(f_cnt)}</div>
                    <div style="font-size:11px; color:#475569;">Sale(GST): ₹ {format_lakhs(f_sale_gst)}</div>
                </div>
                <div style="background:#ffffff; padding:14px; border-radius:10px; border-left:4px solid #0284c7; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#0369a1; font-weight:700; text-transform:uppercase;">📊 Sale vs Purchase (Basic)</div>
                    <div style="font-size:18px; font-weight:800; color:#0f172a; margin-top:4px;">₹ {format_lakhs(f_sale_bas)}</div>
                    <div style="font-size:11px; color:#475569;">Pur(Basic): ₹ {format_lakhs(f_pur_bas)}</div>
                </div>
                <div style="background:#eff6ff; padding:14px; border-radius:10px; border-left:4px solid #2563eb; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#1d4ed8; font-weight:700; text-transform:uppercase;">🎯 Expected Margin (DB)</div>
                    <div style="font-size:20px; font-weight:800; color:#1e3a8a; margin-top:4px;">₹ {format_lakhs(f_exp_mgn)}</div>
                    <div style="font-size:11px; color:#1e40af;">Avg/Car: ₹ {format_lakhs(f_exp_mgn/f_cnt if f_cnt>0 else 0)}</div>
                </div>
                <div style="background:#f8fafc; padding:14px; border-radius:10px; border-left:4px solid #6366f1; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#4338ca; font-weight:700; text-transform:uppercase;">💵 Base Margin (AY)</div>
                    <div style="font-size:20px; font-weight:800; color:#312e81; margin-top:4px;">₹ {format_lakhs(f_base_mgn)}</div>
                    <div style="font-size:11px; color:#4338ca;">Avg/Car: ₹ {format_lakhs(f_base_mgn/f_cnt if f_cnt>0 else 0)}</div>
                </div>
                <div style="background:#f0fdf4; padding:14px; border-radius:10px; border-left:4px solid #16a34a; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#15803d; font-weight:700; text-transform:uppercase;">🟢 Final Net Margin (CL)</div>
                    <div style="font-size:20px; font-weight:800; color:#14532d; margin-top:4px;">₹ {format_lakhs(f_fin_mgn)}</div>
                    <div style="font-size:11px; color:#166534;">Avg/Car: ₹ {format_lakhs(f_fin_mgn/f_cnt if f_cnt>0 else 0)}</div>
                </div>
                <div style="background:#ffffff; padding:14px; border-radius:10px; border-left:4px solid #0891b2; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#0e7490; font-weight:700; text-transform:uppercase;">🏢 OEM Given vs Rec</div>
                    <div style="font-size:18px; font-weight:800; color:#0f172a; margin-top:4px;">₹ {format_lakhs(f_oem_disc)}</div>
                    <div style="font-size:11px; color:#059669;">Rec: ₹ {format_lakhs(f_oem_rec)} | Pend: ₹ {format_lakhs(f_oem_pend)}</div>
                </div>
                <div style="background:#fff1f2; padding:14px; border-radius:10px; border-left:4px solid #e11d48; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#be123c; font-weight:700; text-transform:uppercase;">🔴 Internal Disc (CN)</div>
                    <div style="font-size:20px; font-weight:800; color:#881337; margin-top:4px;">₹ {format_lakhs(f_int_disc)}</div>
                    <div style="font-size:11px; color:#9f1239;">Avg/Car: ₹ {format_lakhs(f_int_disc/f_cnt if f_cnt>0 else 0)}</div>
                </div>
            </div>
            '''
            st.markdown(fin_kpi_cards, unsafe_allow_html=True)

            # --- 3. FLEXIBLE GROUPING & REPORT MODE SELECTOR ---
            st.markdown('<div style="background-color: #f8f9fa; padding: 15px; border-radius: 8px; border: 1px solid #e2e8f0; margin-bottom: 18px;">', unsafe_allow_html=True)
            g_col1, g_col2 = st.columns([1.5, 1.5])
            with g_col1:
                view_options_list = [
                    "Segment", "Model", "Variant", "Outlet", "Sales Consultant Name", 
                    "ASM", "SM", "General Manager", "CEO Name", "Invoice Month", "Financial Year",
                    "Outlet vs Segment", "Outlet vs Segment vs Model", 
                    "Segment vs Model vs Variant", "Team Hierarchy (Segment ➔ SM ➔ ASM ➔ FSC)",
                    "Month-wise", "Custom Multi-Level Grouping (Pick Any Columns)"
                ]
                view_option = st.selectbox("📊 1. Select Preset Grouping (Or Choose Custom Multi-Level):", view_options_list, key="fin_grp")
            with g_col2:
                all_fin_dims = [c for c in [
                    "Segment", "Outlet", "Model", "Variant", "Colour", "Sales Consultant Name", 
                    "ASM", "SM", "General Manager", "CEO Name", "Invoice Month", "Financial Year",
                    "Source", "Retail Type (New/Demo)", "FINANCE IN/OUT", "INSURANCE IN/OUT", 
                    "Name of the Financier", "Insurance Company Name", "OEM STATUS", "Sale StockAging", 
                    "Model Year", "Mfg Year", "Sales Point", "Customer Name", "Chassis No."
                ] if c in report_df.columns]
                if view_option == "Custom Multi-Level Grouping (Pick Any Columns)":
                    custom_group_cols = st.multiselect("🧩 2. Pick Any Combination of Grouping Columns:", all_fin_dims, default=["Outlet", "Segment", "Model"])
                else:
                    st.caption("💡 Tip: Select **'Custom Multi-Level Grouping'** on the left if someone asks for a custom combination of columns!")
                    custom_group_cols = []
            st.markdown('</div>', unsafe_allow_html=True)

            if view_option == "Outlet vs Segment": group_cols = ["Outlet", "Segment"]
            elif view_option == "Outlet vs Segment vs Model": group_cols = ["Outlet", "Segment", "Model"]
            elif view_option == "Segment vs Model vs Variant": group_cols = ["Segment", "Model", "Variant"]
            elif view_option == "Team Hierarchy (Segment ➔ SM ➔ ASM ➔ FSC)": group_cols = ["Segment", "SM", "ASM", "Sales Consultant Name", "Outlet"]
            elif view_option == "Month-wise": group_cols = ["Invoice Month", "Model", "Segment", "Outlet"]
            elif view_option == "Custom Multi-Level Grouping (Pick Any Columns)": group_cols = custom_group_cols if custom_group_cols else ["Segment"]
            else: group_cols = [view_option]

            group_cols = [c for c in group_cols if c in report_df.columns]

            if not group_cols:
                st.warning("⚠️ Selected grouping columns are not present in the dataset.")
            elif report_df.empty:
                st.warning("⚠️ No vehicles match your selected filters.")
            else:
                # 6 Professional Sub-Tabs inside Financial Reports so ANY question can be answered immediately!
                f_sub1, f_sub2, f_sub3, f_sub4, f_sub5, f_sub6 = st.tabs([
                    "💵 1. Executive Margin & Register",
                    "🏷️ 2. Complete 19-Scheme Discount Breakdown",
                    "📅 3. Month-on-Month Financial Matrix",
                    "⚖️ 4. Per-Vehicle Unit Economics",
                    "🚗 5. Vehicle-Level (VIN) Ledger & Export",
                    "📥 6. One-Click Master Financial Workbook (All Sheets)"
                ])

                # Pre-calculate core tables for display & multi-sheet Excel export
                for c in group_cols:
                    report_df[c] = report_df[c].fillna("Unknown").astype(str)

                margin_summary = report_df.groupby(group_cols).agg(
                    Units_Sold=('Chassis No.', 'count'),
                    Sale_GST=('Sale Invoice Amount With GST', 'sum'),
                    Sale_Basic=('Sale Invoice Amount Basic Value', 'sum'),
                    Pur_Basic=('Purchase Basic Value', 'sum'),
                    OEM_Discounts=('TOTAL OEM DISCOUNTS', 'sum'),
                    OEM_Received=('TOTAL RECEIVED OEM NET DISCOUNTS', 'sum'),
                    OEM_Pending=('PENDING_TOTAL', 'sum'),
                    Internal_Discounts=('TOTAL INTERNAL NET DISCOUNTS', 'sum'),
                    Total_Discounts=('TOTAL_DISC_CALC', 'sum'),
                    CN_Net_Discount=('TOTAL Credit Note NET DISCOUNT', 'sum'),
                    Expected_Dealer_Margin=('Expected Final Margin', 'sum'),
                    Actual_Dealer_Margin=('MARGIN', 'sum'),
                    Net_Dealer_Margin=('FINAL MARGIN', 'sum'),
                    Margin_Gap=('Negitive / Heigh Margin Gap', 'sum')
                ).reset_index()

                margin_summary['Dealer_Margin_Utilized'] = margin_summary['Actual_Dealer_Margin'] - margin_summary['Net_Dealer_Margin']
                margin_summary['Expected_Margin_Per_Car'] = (margin_summary['Expected_Dealer_Margin'] / margin_summary['Units_Sold']).fillna(0)
                margin_summary['Actual_Margin_Per_Car'] = (margin_summary['Actual_Dealer_Margin'] / margin_summary['Units_Sold']).fillna(0)
                margin_summary['Net_Margin_Per_Car'] = (margin_summary['Net_Dealer_Margin'] / margin_summary['Units_Sold']).fillna(0)
                margin_summary['OEM_Disc_Per_Car'] = (margin_summary['OEM_Discounts'] / margin_summary['Units_Sold']).fillna(0)
                margin_summary['Int_Disc_Per_Car'] = (margin_summary['Internal_Discounts'] / margin_summary['Units_Sold']).fillna(0)
                margin_summary['Margin_Utilized_Per_Car'] = (margin_summary['Dealer_Margin_Utilized'] / margin_summary['Units_Sold']).fillna(0)

                t_u = margin_summary['Units_Sold'].sum()
                total_row_data = {c: '' for c in group_cols}
                total_row_data[group_cols[0]] = 'Total'
                for sum_col in ['Units_Sold', 'Sale_GST', 'Sale_Basic', 'Pur_Basic', 'OEM_Discounts', 'OEM_Received', 'OEM_Pending', 'Internal_Discounts', 'Total_Discounts', 'CN_Net_Discount', 'Expected_Dealer_Margin', 'Actual_Dealer_Margin', 'Net_Dealer_Margin', 'Margin_Gap', 'Dealer_Margin_Utilized']:
                    total_row_data[sum_col] = margin_summary[sum_col].sum()
                total_row_data['Expected_Margin_Per_Car'] = total_row_data['Expected_Dealer_Margin'] / t_u if t_u > 0 else 0
                total_row_data['Actual_Margin_Per_Car'] = total_row_data['Actual_Dealer_Margin'] / t_u if t_u > 0 else 0
                total_row_data['Net_Margin_Per_Car'] = total_row_data['Net_Dealer_Margin'] / t_u if t_u > 0 else 0
                total_row_data['OEM_Disc_Per_Car'] = total_row_data['OEM_Discounts'] / t_u if t_u > 0 else 0
                total_row_data['Int_Disc_Per_Car'] = total_row_data['Internal_Discounts'] / t_u if t_u > 0 else 0
                total_row_data['Margin_Utilized_Per_Car'] = total_row_data['Dealer_Margin_Utilized'] / t_u if t_u > 0 else 0

                final_margin_df = pd.concat([margin_summary, pd.DataFrame([total_row_data])], ignore_index=True)

                # --- SUB-TAB 1: EXECUTIVE MARGIN & REGISTER ---
                with f_sub1:
                    st.subheader(f"💵 Detailed Margin Analysis: {' ➔ '.join(group_cols)}")
                    disp_mgn_df = final_margin_df[group_cols + [
                        'Units_Sold', 'Expected_Dealer_Margin', 'Actual_Dealer_Margin', 'OEM_Discounts', 
                        'OEM_Received', 'Internal_Discounts', 'Net_Dealer_Margin', 'Dealer_Margin_Utilized', 
                        'Expected_Margin_Per_Car', 'Actual_Margin_Per_Car', 'Net_Margin_Per_Car', 'Margin_Utilized_Per_Car'
                    ]].rename(columns={
                        'Units_Sold': 'Units Sold', 'Expected_Dealer_Margin': 'Expected Dealer Margin',
                        'Actual_Dealer_Margin': 'Base Margin (AY)', 'OEM_Discounts': 'OEM Discounts (CM)',
                        'OEM_Received': 'OEM Received (CQ)', 'Internal_Discounts': 'Internal Discounts (CN)',
                        'Net_Dealer_Margin': 'Final Net Margin (CL)', 'Dealer_Margin_Utilized': 'Dealer Margin Utilized',
                        'Expected_Margin_Per_Car': 'Expected Margin / Car', 'Actual_Margin_Per_Car': 'Base Margin / Car',
                        'Net_Margin_Per_Car': 'Net Margin / Car', 'Margin_Utilized_Per_Car': 'Margin Utilized / Car'
                    })

                    def style_total(row):
                        return ['background-color: #1E3A8A; color: white; font-weight: bold' if str(row[group_cols[0]]) == 'Total' else '' for _ in row]

                    mgn_fmt = {col: (lambda x: f"₹ {format_lakhs(x)}") for col in disp_mgn_df.columns if col not in group_cols and col != 'Units Sold'}
                    mgn_fmt['Units Sold'] = format_lakhs

                    st.dataframe(disp_mgn_df.style.apply(style_total, axis=1).format(mgn_fmt), use_container_width=True)
                    st.download_button("📥 Download Margin Analysis Table (Excel)", data=to_excel(disp_mgn_df), file_name="Detailed_Margin_Analysis.xlsx", key="dl_mgn_t1")

                    if view_option == "Outlet vs Segment":
                        st.markdown("##### 🗺️ Margin Distribution Map (Net Margin Per Car)")
                        try:
                            pivot_map = margin_summary.pivot(index='Outlet', columns='Segment', values='Net_Margin_Per_Car').fillna(0)
                            fig_hm = px.imshow(pivot_map, text_auto=True, color_continuous_scale='Blues', aspect="auto")
                            st.plotly_chart(fig_hm, use_container_width=True)
                        except: pass

                    st.markdown("---")
                    generate_all_report(report_df, group_cols, f"📑 Detailed {' ➔ '.join(group_cols)} Financial Register")

                # --- SUB-TAB 2: COMPLETE 19-SCHEME DISCOUNT BREAKDOWN (7 OEM + 12 INTERNAL) ---
                with f_sub2:
                    st.subheader(f"🏷️ Complete Scheme-by-Scheme Discount Breakdown: {' ➔ '.join(group_cols)}")
                    st.write("Answers any question on **which exact scheme** (Retail, Corporate, Exchange, Cash Discount, Accessories, EW, Loyalty, etc.) was given across any group.")
                    
                    oem_7 = [
                        'OEM - RETAIL SCHEME', 'OEM - CORPORATE SCHEME', 'OEM - EXCHANGE SCHEME', 
                        'OEM - SPECIAL SCHEME', 'OEM - WHOLESALE SUPPORT', 'OEM - LOYALTY BONUS', 'OEM - OTHERS'
                    ]
                    int_12 = [
                        'INTERNAL - RETAIL SCHEME', 'INTERNAL - CORPORATE SCHEME', 'INTERNAL - EXCHANGE SUPPORT', 
                        'INTERNAL - Accessories Discount', 'INTERNAL - Dealer Cash Discount', 'INTERNAL - Employee Discount', 
                        'INTERNAL - Referral Bonus', 'INTERNAL - EW Scheme', 'INTERNAL - Depreciation', 
                        'INTERNAL - Other discounts', 'INTERNAL - Additional Special discount', 'INTERNAL - Loyalty Scheme'
                    ]
                    disc_view_type = st.radio("Select Discount View:", ["All 19 Schemes Combined", "🔹 7 OEM Schemes Only", "🔴 12 Internal Schemes Only"], horizontal=True)
                    
                    active_scheme_cols = (oem_7 + ['TOTAL OEM DISCOUNTS'] + int_12 + ['TOTAL INTERNAL NET DISCOUNTS', 'TOTAL_DISC_CALC']) if "All" in disc_view_type else ((oem_7 + ['TOTAL OEM DISCOUNTS', 'TOTAL RECEIVED OEM NET DISCOUNTS', 'PENDING_TOTAL']) if "OEM" in disc_view_type else (int_12 + ['TOTAL INTERNAL NET DISCOUNTS']))
                    active_scheme_cols = [c for c in active_scheme_cols if c in report_df.columns]

                    disc_grp = report_df.groupby(group_cols)[active_scheme_cols].sum().reset_index()
                    cnt_s = report_df.groupby(group_cols).size().reset_index(name='Units Sold')
                    disc_grp = pd.merge(cnt_s, disc_grp, on=group_cols)

                    gt_d = {c: '' for c in group_cols}
                    gt_d[group_cols[0]] = 'GRAND TOTAL'
                    gt_d['Units Sold'] = disc_grp['Units Sold'].sum()
                    for sc in active_scheme_cols: gt_d[sc] = disc_grp[sc].sum()

                    avg_d = {c: '' for c in group_cols}
                    avg_d[group_cols[0]] = 'AVERAGE PER CAR'
                    avg_d['Units Sold'] = 1
                    for sc in active_scheme_cols: avg_d[sc] = gt_d[sc] / gt_d['Units Sold'] if gt_d['Units Sold'] > 0 else 0

                    disc_final_df = pd.concat([disc_grp, pd.DataFrame([gt_d]), pd.DataFrame([avg_d])], ignore_index=True)
                    disc_fmt = {sc: (lambda x: f"₹ {format_lakhs(x)}") for sc in active_scheme_cols}
                    disc_fmt['Units Sold'] = format_lakhs

                    def hl_disc(r):
                        if str(r[group_cols[0]]) == 'GRAND TOTAL': return ['background-color: #1E3A8A; color: white; font-weight: bold'] * len(r)
                        if str(r[group_cols[0]]) == 'AVERAGE PER CAR': return ['background-color: #fef2f2; color: #991b1b; font-weight: bold'] * len(r)
                        return [''] * len(r)

                    st.dataframe(disc_final_df.style.apply(hl_disc, axis=1).format(disc_fmt), use_container_width=True)
                    st.download_button("📥 Download 19-Scheme Discount Breakdown (Excel)", data=to_excel(disc_final_df), file_name="Complete_Discount_Breakdown.xlsx", key="dl_disc_t2")

                # --- SUB-TAB 3: MONTH-ON-MONTH FINANCIAL MATRIX ---
                with f_sub3:
                    st.subheader(f"📅 Month-on-Month Financial Trend Matrix: {' ➔ '.join(group_cols)}")
                    mom_metric_map = {
                        "Final Net Margin (CL)": "FINAL MARGIN",
                        "Expected Final Margin (DB)": "Expected Final Margin",
                        "Base Margin (AY)": "MARGIN",
                        "Total Internal Net Discounts (CN)": "TOTAL INTERNAL NET DISCOUNTS",
                        "Total OEM Discounts (CM)": "TOTAL OEM DISCOUNTS",
                        "Total Combined Discounts (CO)": "TOTAL_DISC_CALC",
                        "OEM Pending Claims (CS)": "PENDING_TOTAL",
                        "Sale Revenue With GST": "Sale Invoice Amount With GST",
                        "Sale Basic Value (W)": "Sale Invoice Amount Basic Value",
                        "Purchase Basic Value (AC)": "Purchase Basic Value",
                        "Vehicles Sold (Count)": "Chassis No."
                    }
                    sel_mom_label = st.selectbox("📈 Select Financial Metric to Pivot Across Months:", list(mom_metric_map.keys()))
                    sel_mom_col = mom_metric_map[sel_mom_label]
                    is_cnt_mom = (sel_mom_col == "Chassis No.")

                    if 'Invoice Date' in report_df.columns:
                        mom_df = report_df.copy()
                        mom_df['Month_Period'] = mom_df['Invoice Date'].dt.to_period('M')
                        piv_mom = mom_df.pivot_table(
                            index=group_cols,
                            columns='Month_Period',
                            values=sel_mom_col,
                            aggfunc='count' if is_cnt_mom else 'sum',
                            fill_value=0
                        )
                        piv_mom = piv_mom.reindex(sorted(piv_mom.columns), axis=1)
                        piv_mom.columns = [str(c.strftime('%b-%Y')) if hasattr(c, 'strftime') else str(c) for c in piv_mom.columns]
                        month_c_list = list(piv_mom.columns)
                        piv_mom['Total'] = piv_mom[month_c_list].sum(axis=1)
                        piv_mom['Monthly Avg'] = piv_mom['Total'] / max(len(month_c_list), 1)
                        piv_mom = piv_mom.reset_index()

                        gt_m = {c: '' for c in group_cols}
                        gt_m[group_cols[0]] = 'GRAND TOTAL'
                        for mc in month_c_list + ['Total', 'Monthly Avg']:
                            gt_m[mc] = piv_mom[mc].sum()
                        piv_mom = pd.concat([piv_mom, pd.DataFrame([gt_m])], ignore_index=True)

                        mom_fmt = {mc: (format_lakhs if is_cnt_mom else (lambda x: f"₹ {format_lakhs(x)}")) for mc in month_c_list + ['Total', 'Monthly Avg']}
                        st.dataframe(piv_mom.style.format(mom_fmt), use_container_width=True)
                        st.download_button(f"📥 Download Month-on-Month {sel_mom_label} (Excel)", data=to_excel(piv_mom), file_name="Month_Wise_Financial_Matrix.xlsx", key="dl_mom_t3")

                # --- SUB-TAB 4: PER-VEHICLE UNIT ECONOMICS (AVERAGE PER CAR) ---
                with f_sub4:
                    st.subheader(f"⚖️ Per-Vehicle Unit Economics (Average Per Car): {' ➔ '.join(group_cols)}")
                    st.write("Shows exact **Per-Car Averages** for Revenue, Purchase Cost, Base Margin, OEM Discount, Internal Discount, Expected Margin, and Final Net Margin.")
                    unit_econ_df = final_margin_df[group_cols + ['Units_Sold']].copy()
                    unit_econ_df['Avg Sale Basic / Car'] = (final_margin_df['Sale_Basic'] / final_margin_df['Units_Sold'].replace(0, np.nan)).fillna(0)
                    unit_econ_df['Avg Purchase Basic / Car'] = (final_margin_df['Pur_Basic'] / final_margin_df['Units_Sold'].replace(0, np.nan)).fillna(0)
                    unit_econ_df['Avg Base Margin (AY) / Car'] = final_margin_df['Actual_Margin_Per_Car']
                    unit_econ_df['Avg OEM Disc (CM) / Car'] = final_margin_df['OEM_Disc_Per_Car']
                    unit_econ_df['Avg Internal Disc (CN) / Car'] = final_margin_df['Int_Disc_Per_Car']
                    unit_econ_df['Avg Expected Margin (DB) / Car'] = final_margin_df['Expected_Margin_Per_Car']
                    unit_econ_df['Avg Final Margin (CL) / Car'] = final_margin_df['Net_Margin_Per_Car']
                    unit_econ_df['Net Margin % on Basic'] = np.where(final_margin_df['Sale_Basic'] > 0, (final_margin_df['Net_Dealer_Margin'] / final_margin_df['Sale_Basic']) * 100, 0.0)

                    ue_fmt = {c: (lambda x: f"₹ {format_lakhs(x)}") for c in unit_econ_df.columns if c not in group_cols and c not in ['Units_Sold', 'Net Margin % on Basic']}
                    ue_fmt['Units_Sold'] = format_lakhs
                    ue_fmt['Net Margin % on Basic'] = "{:.2f}%"

                    st.dataframe(unit_econ_df.style.apply(style_total, axis=1).format(ue_fmt), use_container_width=True)
                    st.download_button("📥 Download Per-Car Unit Economics (Excel)", data=to_excel(unit_econ_df), file_name="Per_Vehicle_Unit_Economics.xlsx", key="dl_ue_t4")

                # --- SUB-TAB 5: VEHICLE-LEVEL (VIN / CHASSIS) LEDGER & INSTANT FILTER ---
                with f_sub5:
                    st.subheader("🚗 Vehicle-by-Vehicle (VIN / Chassis) Financial Audit Ledger")
                    v_f1, v_f2 = st.columns([1.5, 1.5])
                    with v_f1:
                        vin_filter_mode = st.selectbox("🔎 Filter Vehicles By Financial Condition:", [
                            "All Vehicles in Current Selection",
                            "🚨 Zero or Negative Final Margin Vehicles (<= 0)",
                            "⚠️ Vehicles where Final Margin < Expected Margin",
                            "🔴 Vehicles with High Internal Discount (> ₹25,000)",
                            "⏳ Vehicles with Pending OEM Claims (> ₹1)",
                            "💎 High Profitability Vehicles (Final Margin > ₹50,000)"
                        ])
                    with v_f2:
                        vin_search_txt = st.text_input("🔍 Quick Search (Chassis / Customer / Invoice / Consultant):").strip()

                    vin_df = report_df.copy()
                    if "Zero or Negative" in vin_filter_mode:
                        vin_df = vin_df[vin_df['FINAL MARGIN'] <= 0]
                    elif "Final Margin < Expected" in vin_filter_mode:
                        vin_df = vin_df[(vin_df['Expected Final Margin'] - vin_df['FINAL MARGIN']) > 100]
                    elif "High Internal Discount" in vin_filter_mode:
                        vin_df = vin_df[vin_df['TOTAL INTERNAL NET DISCOUNTS'] > 25000]
                    elif "Pending OEM Claims" in vin_filter_mode:
                        vin_df = vin_df[vin_df['PENDING_TOTAL'] > 1]
                    elif "High Profitability" in vin_filter_mode:
                        vin_df = vin_df[vin_df['FINAL MARGIN'] > 50000]

                    if vin_search_txt:
                        m_vin = vin_df.astype(str).apply(lambda x: x.str.contains(vin_search_txt, case=False, na=False)).any(axis=1)
                        vin_df = vin_df[m_vin]

                    vin_ledger_cols = [c for c in [
                        'Invoice Date', 'Invoice No.', 'Chassis No.', 'Customer Name', 'Segment', 'Outlet', 
                        'Model', 'Variant', 'Sales Consultant Name', 'ASM', 'SM', 
                        'Sale Invoice Amount With GST', 'Sale Invoice Amount Basic Value', 
                        'Purchase With GST Value', 'Purchase Basic Value', 
                        'TOTAL OEM DISCOUNTS', 'TOTAL RECEIVED OEM NET DISCOUNTS', 'PENDING_TOTAL',
                        'TOTAL INTERNAL NET DISCOUNTS', 'TOTAL Credit Note NET DISCOUNT',
                        'MARGIN', 'Expected Final Margin', 'FINAL MARGIN',
                        'Negitive / Heigh Margin Gap', 'Negitive / Heigh Margin Remarks',
                        'FINANCE IN/OUT', 'Name of the Financier', 'Finance Payout receivable',
                        'INSURANCE IN/OUT', 'Insurance Company Name', 'Accessories Basic Value'
                    ] if c in vin_df.columns]

                    st.markdown(f"**Showing `{len(vin_df)}` vehicles** | Total Final Margin: **`₹ {format_lakhs(vin_df['FINAL MARGIN'].sum())}`** | Total Internal Disc: **`₹ {format_lakhs(vin_df['TOTAL INTERNAL NET DISCOUNTS'].sum())}`**")
                    st.dataframe(vin_df[vin_ledger_cols], use_container_width=True)
                    st.download_button("📥 Download Filtered Vehicle Ledger (Excel)", data=to_excel(vin_df[vin_ledger_cols]), file_name="Vehicle_Financial_Audit_Ledger.xlsx", key="dl_vin_t5")

                # --- SUB-TAB 6: ONE-CLICK MASTER FINANCIAL WORKBOOK (MULTI-SHEET EXCEL) ---
                with f_sub6:
                    st.subheader("📥 One-Click Master Financial Workbook Export (Multi-Sheet Excel)")
                    st.write("Generates a single professional Excel workbook containing **6 ready-to-share sheets** (Segment Summary, Outlet Summary, Model Summary, Consultant Summary, 19-Scheme Discount Breakdown, and Full Vehicle Ledger) so you can answer any question on the spot!")
                    
                    def build_master_fin_workbook():
                        out_bio = io.BytesIO()
                        with pd.ExcelWriter(out_bio, engine='openpyxl') as writer:
                            disp_mgn_df.to_excel(writer, index=False, sheet_name='1_Current_Group_Margin')
                            disc_final_df.to_excel(writer, index=False, sheet_name='2_19_Scheme_Discounts')
                            unit_econ_df.to_excel(writer, index=False, sheet_name='3_Per_Car_Economics')
                            for s_name, g_col_w in [('4_Segment_Summary', ['Segment']), ('5_Outlet_Summary', ['Outlet', 'Segment']), ('6_Model_Summary', ['Segment', 'Model']), ('7_Consultant_Summary', ['Sales Consultant Name', 'Outlet'])]:
                                valid_gw = [c for c in g_col_w if c in report_df.columns]
                                if valid_gw:
                                    tmp_w = report_df.groupby(valid_gw).agg(
                                        Units_Sold=('Chassis No.', 'count'),
                                        Sale_GST=('Sale Invoice Amount With GST', 'sum'),
                                        Sale_Basic=('Sale Invoice Amount Basic Value', 'sum'),
                                        Purchase_Basic=('Purchase Basic Value', 'sum'),
                                        OEM_Discount=('TOTAL OEM DISCOUNTS', 'sum'),
                                        OEM_Received=('TOTAL RECEIVED OEM NET DISCOUNTS', 'sum'),
                                        OEM_Pending=('PENDING_TOTAL', 'sum'),
                                        Internal_Discount=('TOTAL INTERNAL NET DISCOUNTS', 'sum'),
                                        Base_Margin=('MARGIN', 'sum'),
                                        Expected_Margin=('Expected Final Margin', 'sum'),
                                        Final_Net_Margin=('FINAL MARGIN', 'sum')
                                    ).reset_index()
                                    tmp_w.to_excel(writer, index=False, sheet_name=s_name)
                            vin_df[vin_ledger_cols].to_excel(writer, index=False, sheet_name='8_VIN_Audit_Ledger')
                        return out_bio.getvalue()

                    st.download_button(
                        label="📊 Download Complete 8-Sheet Financial & Margin Master Workbook (.xlsx)",
                        data=build_master_fin_workbook(),
                        file_name=f"Master_Financial_Margin_Report_{g_start_date}_to_{g_end_date}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        type="primary",
                        use_container_width=True
                    )

        # ==========================================
        # 4. SMART OEM PENDING ANALYSIS
        # ==========================================
        elif selected_tab == "OEM Pending Analysis":
            st.header("📉 Smart OEM Pending & Rejection Analysis")
            st.info("💡 Dates are controlled by the Global Filter in the Sidebar.")
            p_df = df.copy()
            
            scheme_details = [
                ('OEM - RETAIL SCHEME', 'RECEIVED OEM - RETAIL SCHEME', 'Pending Retail'),
                ('OEM - CORPORATE SCHEME', 'RECEIVED OEM - CORPORATE SCHEME', 'Pending Corporate'),
                ('OEM - EXCHANGE SCHEME', 'RECEIVED OEM - EXCHANGE SCHEME', 'Pending Exchange'),
                ('OEM - SPECIAL SCHEME', 'RECEIVED OEM - SPECIAL SCHEME', 'Pending Special'),
                ('OEM - WHOLESALE SUPPORT', 'RECEIVED OEM - WHOLESALE SUPPORT', 'Pending Wholesale'),
                ('OEM - LOYALTY BONUS', 'RECEIVED OEM - LOYALTY BONUS', 'Pending Loyalty'),
                ('OEM - OTHERS', 'RECEIVED OEM - OTHERS', 'Pending Others')
            ]

            given_cols_exist = [s[0] for s in scheme_details if s[0] in p_df.columns]
            if given_cols_exist:
                p_df['CALC_TOTAL_OEM'] = p_df[given_cols_exist].sum(axis=1)
                if 'TOTAL OEM DISCOUNTS' in p_df.columns:
                    p_df['TOTAL OEM DISCOUNTS'] = np.where(p_df['TOTAL OEM DISCOUNTS'] > 0, p_df['TOTAL OEM DISCOUNTS'], p_df['CALC_TOTAL_OEM'])
                else:
                    p_df['TOTAL OEM DISCOUNTS'] = p_df['CALC_TOTAL_OEM']
            
            pending_cols = []
            for given, rec, name in scheme_details:
                if given in p_df.columns and rec in p_df.columns:
                    calc_pending = p_df[given].fillna(0) - p_df[rec].fillna(0)
                    p_df[name] = np.where(calc_pending > 1, calc_pending, 0)
                    pending_cols.append(name)
            
            if pending_cols: p_df['PENDING_TOTAL'] = p_df[pending_cols].sum(axis=1)
            else: p_df['PENDING_TOTAL'] = 0
            
            p_df['STATUS'] = np.where(p_df['PENDING_TOTAL'] > 1, "PENDING", "RECEIVED/CLEARED")
            
            short_cols = [c for c in p_df.columns if 'SHORT / EXCESS' in c.upper()]
            cn_date_cols = [c for c in p_df.columns if 'CN DATE' in c.upper()]

            p_df['TOTAL RECEIVED OEM NET DISCOUNTS SHORT / EXCESS AMOUNT'] = p_df[short_cols].abs().sum(axis=1) if short_cols else 0
            p_df['TOTAL OEM NET DISCOUNT PENDINGS'] = p_df['PENDING_TOTAL']
            p_df['FINAL RECEIVED DATE'] = p_df[cn_date_cols].max(axis=1).dt.date if cn_date_cols else pd.NaT
            p_df['PENDING AGING'] = (pd.to_datetime('today') - p_df['Invoice Date']).dt.days.fillna(0).astype(int)
            
            if 'FINAL RECEIVED DATE' in p_df.columns:
                p_df['CLEARING DAYS'] = (pd.to_datetime(p_df['FINAL RECEIVED DATE']) - p_df['Invoice Date']).dt.days.fillna(0).astype(int)
                p_df['CLEARING DAYS'] = np.where(p_df['CLEARING DAYS'] > 0, p_df['CLEARING DAYS'], 0)
            else: p_df['CLEARING DAYS'] = 0
                
            p_df['OEM RECOVERY %'] = np.where(p_df['TOTAL OEM DISCOUNTS'] > 0, (p_df['TOTAL RECEIVED OEM NET DISCOUNTS'] / p_df['TOTAL OEM DISCOUNTS']) * 100, 0).round(2)

            conds = [
                (p_df['PENDING_TOTAL'] <= 1) & (p_df['TOTAL RECEIVED OEM NET DISCOUNTS SHORT / EXCESS AMOUNT'] <= 1),
                (p_df['PENDING_TOTAL'] <= 1) & (p_df['TOTAL RECEIVED OEM NET DISCOUNTS SHORT / EXCESS AMOUNT'] > 1),
                (p_df['PENDING_TOTAL'] > 1) & (p_df.get('TOTAL RECEIVED OEM NET DISCOUNTS', pd.Series([0]*len(p_df))) > 0)
            ]
            
            p_df['OEM STATUS'] = np.select(conds, ["Fully Cleared", "Cleared with Rejections", "Partially Cleared"], default="Fully Pending")
            p_df['OEM FOLLOWP'] = np.select(conds, ["None", "Check Rejections", "Follow-up for Balance"], default=np.where(p_df['PENDING AGING'] > 60, "Urgent Follow-up", np.where(p_df['PENDING AGING'] > 30, "Routine Follow-up", "Wait for Processing")))
            p_df['OEM PRIORITY LEVEL'] = np.select(conds, ["Low", "Medium", np.where(p_df['PENDING AGING'] > 60, "High", "Medium")], default=np.where(p_df['PENDING AGING'] > 60, "High", np.where(p_df['PENDING AGING'] > 30, "Medium", "Low")))

            tot_pend = p_df[p_df['STATUS']=="PENDING"]['PENDING_TOTAL'].sum()
            tot_rec = p_df['TOTAL RECEIVED OEM NET DISCOUNTS'].sum() if 'TOTAL RECEIVED OEM NET DISCOUNTS' in p_df.columns else 0
            tot_given = p_df['TOTAL OEM DISCOUNTS'].sum()
            rec_rate = (tot_rec / tot_given * 100) if tot_given > 0 else 0.0
            
            oem_kpi_html = f"""
            <div style="display: flex; flex-wrap: wrap; gap: 15px; margin-bottom: 20px;">
                <div style="flex: 1; min-width: 250px; background-color: #ffffff; padding: 20px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); border-left: 5px solid #ef4444;">
                    <p style="margin: 0; color: #6b7280; font-size: 15px; font-weight: 600;">🔴 Total True Pending Amount</p>
                    <h3 style="margin: 10px 0 0 0; color: #1f2937; font-size: 28px;">₹ {format_lakhs(tot_pend)}</h3>
                </div>
                <div style="flex: 1; min-width: 250px; background-color: #ffffff; padding: 20px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); border-left: 5px solid #10b981;">
                    <p style="margin: 0; color: #6b7280; font-size: 15px; font-weight: 600;">🟢 Total Received Amount</p>
                    <h3 style="margin: 10px 0 0 0; color: #1f2937; font-size: 28px;">₹ {format_lakhs(tot_rec)}</h3>
                </div>
                <div style="flex: 1; min-width: 250px; background-color: #ffffff; padding: 20px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); border-left: 5px solid #3b82f6;">
                    <p style="margin: 0; color: #6b7280; font-size: 15px; font-weight: 600;">📈 Claim Recovery Rate</p>
                    <h3 style="margin: 10px 0 0 0; color: #1f2937; font-size: 28px;">{rec_rate:.1f}%</h3>
                </div>
            </div>
            """
            st.markdown(oem_kpi_html, unsafe_allow_html=True)
            st.markdown("---")

            t_over, t_aging, t_reject, t_drill = st.tabs([
                "📊 Overview & Downloads", "⏳ Aging Analysis", "✂️ Rejection Tracker", "🔍 Smart Drill-Down"
            ])

            with t_over:
                base_cols = ['Chassis No.', 'Customer Name', 'Invoice No.', 'Invoice Date', 'Model', 'Outlet', 'Sales Consultant Name']
                valid_base = [c for c in base_cols if c in p_df.columns]
                adv_export_cols = ['TOTAL RECEIVED OEM NET DISCOUNTS SHORT / EXCESS AMOUNT', 'TOTAL OEM NET DISCOUNT PENDINGS', 'OEM STATUS', 'OEM FOLLOWP', 'OEM PRIORITY LEVEL', 'OEM RECOVERY %', 'FINAL RECEIVED DATE', 'CLEARING DAYS', 'PENDING AGING']
                received_cols_only = [pair[1] for pair in scheme_details if pair[1] in p_df.columns]
                
                complete_export_cols = valid_base + pending_cols + received_cols_only + ['TOTAL OEM DISCOUNTS', 'TOTAL RECEIVED OEM NET DISCOUNTS', 'PENDING_TOTAL'] + adv_export_cols
                complete_export_df = p_df[complete_export_cols].copy()
                complete_export_df = complete_export_df.loc[:, (complete_export_df != 0).any(axis=0)]
                
                pending_export_df = p_df[p_df['STATUS'] == "PENDING"].copy()
                if not pending_export_df.empty:
                    final_p_cols = valid_base + pending_cols + ['PENDING_TOTAL'] + adv_export_cols
                    pending_final_export = pending_export_df[final_p_cols].copy()
                    pending_final_export = pending_final_export.loc[:, (pending_final_export != 0).any(axis=0)]
                else: pending_final_export = pd.DataFrame()
                
                received_export_df = p_df[p_df['STATUS'] == "RECEIVED/CLEARED"].copy()
                if not received_export_df.empty:
                    final_r_cols = valid_base + received_cols_only + ['TOTAL RECEIVED OEM NET DISCOUNTS'] + adv_export_cols
                    received_final_export = received_export_df[final_r_cols].copy()
                    received_final_export = received_final_export.loc[:, (received_final_export != 0).any(axis=0)]
                else: received_final_export = pd.DataFrame()

                d1, d2, d3 = st.columns(3)
                with d1:
                    st.markdown(f"**🔴 Pending Records: {len(pending_final_export)}**")
                    if not pending_final_export.empty: st.download_button("📥 Download PENDING List", data=to_excel(pending_final_export), file_name="Detailed_Pending_List.xlsx", use_container_width=True)
                with d2:
                    st.markdown(f"**🟢 Received Records: {len(received_final_export)}**")
                    if not received_final_export.empty: st.download_button("📥 Download RECEIVED List", data=to_excel(received_final_export), file_name="Detailed_Received_List.xlsx", use_container_width=True)
                with d3:
                    st.markdown(f"**📊 Total Records: {len(complete_export_df)}**")
                    if not complete_export_df.empty: st.download_button("📥 Download COMPLETE List", data=to_excel(complete_export_df), file_name="Complete_Schemes_List.xlsx", use_container_width=True)
                
                st.markdown("---")
                c_chart1, c_chart2 = st.columns(2)
                scheme_data = []
                for given, rec, name in scheme_details:
                    if name in p_df.columns:
                        pend_amt = p_df[name].sum()
                        if pend_amt > 1: scheme_data.append({"Scheme Type": name.replace("Pending ", ""), "Pending Amount": pend_amt})
                
                scheme_df = pd.DataFrame(scheme_data)
                with c_chart1:
                    st.markdown("**Pending by Scheme Type**")
                    if not scheme_df.empty:
                        fig = px.pie(scheme_df, values='Pending Amount', names='Scheme Type', hole=0.4, color_discrete_sequence=px.colors.qualitative.Set3)
                        st.plotly_chart(fig, use_container_width=True)
                with c_chart2:
                    st.markdown("**Pending vs Received (Group Wise)**")
                    p_group_by = st.selectbox("Group By:", ["Segment", "Model", "Outlet", "Sales Consultant Name"], key="p_group_old")
                    if p_group_by in p_df.columns:
                        p_grouped = p_df.copy(); p_grouped[p_group_by] = p_grouped[p_group_by].fillna("Unknown")
                        p_report = p_grouped.groupby(p_group_by)[["TOTAL RECEIVED OEM NET DISCOUNTS", "PENDING_TOTAL"]].sum().reset_index()
                        p_report.rename(columns={"TOTAL RECEIVED OEM NET DISCOUNTS": "Received", "PENDING_TOTAL": "Pending"}, inplace=True)
                        fig_bar = px.bar(p_report, x=p_group_by, y=["Received", "Pending"], barmode='group')
                        st.plotly_chart(fig_bar, use_container_width=True)
                
                st.markdown("---")
                st.subheader("💳 OEM Credit Note Analysis")
                cn_col = "TOTAL Credit Note Amount OEM"
                if cn_col in p_df.columns:
                    cn_df = p_df[p_df[cn_col] > 0].copy()
                    if not cn_df.empty:
                        cn_html = f"""
                        <div style="display: flex; flex-wrap: wrap; gap: 15px; margin-bottom: 20px;">
                            <div style="flex: 1; min-width: 250px; background-color: #ffffff; padding: 15px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); border-left: 5px solid #8b5cf6;">
                                <p style="margin: 0; color: #6b7280; font-size: 14px; font-weight: 600;">💳 Total Credit Note Amount</p>
                                <h3 style="margin: 5px 0 0 0; color: #111827; font-size: 24px;">₹ {format_lakhs(cn_df[cn_col].sum())}</h3>
                            </div>
                            <div style="flex: 1; min-width: 250px; background-color: #ffffff; padding: 15px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); border-left: 5px solid #f59e0b;">
                                <p style="margin: 0; color: #6b7280; font-size: 14px; font-weight: 600;">🔢 Total Credit Note Count</p>
                                <h3 style="margin: 5px 0 0 0; color: #111827; font-size: 24px;">{format_lakhs(len(cn_df))}</h3>
                            </div>
                        </div>
                        """
                        st.markdown(cn_html, unsafe_allow_html=True)
                        disp_cols = [c for c in valid_base + [cn_col, 'Credit Note Reference No', 'Credit Note Reference Date', 'RECEIVED OEM REMARKS (IF ANY REASON OR CREDIT NOTE NO)'] if c in cn_df.columns]
                        st.dataframe(cn_df[disp_cols].style.format({cn_col: lambda x: f"₹ {format_lakhs(x)}"}))
                    else: st.info("No records found with Credit Note Amount > 0.")

                st.markdown("---")
                st.subheader("📑 Scheme Wise Performance (Given vs Received vs Pending)")
                summary_data = []
                for given, rec, name in scheme_details:
                    if given in p_df.columns and rec in p_df.columns:
                        s_given = p_df[given].sum(); s_rec = p_df[rec].sum()
                        s_pend = p_df[name].sum() if name in p_df.columns else (s_given - s_rec)
                        summary_data.append({"Scheme Type": name.replace("Pending ", ""), "Total OEM Discounts": s_given, "Actual OEM Received": s_rec, "Pending OEM": s_pend, "Recovery %": (s_rec / s_given * 100) if s_given > 0 else 0})
                if summary_data:
                    summ_df = pd.DataFrame(summary_data)
                    gt_g, gt_r, gt_p = summ_df["Total OEM Discounts"].sum(), summ_df["Actual OEM Received"].sum(), summ_df["Pending OEM"].sum()
                    gt_row = pd.DataFrame([{"Scheme Type": "GRAND TOTAL", "Total OEM Discounts": gt_g, "Actual OEM Received": gt_r, "Pending OEM": gt_p, "Recovery %": (gt_r / gt_g * 100) if gt_g > 0 else 0}])
                    summ_df = pd.concat([summ_df, gt_row], ignore_index=True)
                    st.dataframe(summ_df.style.format({"Total OEM Discounts": lambda x: f"₹ {format_lakhs(x)}", "Actual OEM Received": lambda x: f"₹ {format_lakhs(x)}", "Pending OEM": lambda x: f"₹ {format_lakhs(x)}", "Recovery %": "{:.1f}%"}).apply(lambda x: ['background-color: #1E3A8A; color: white; font-weight: bold' if x['Scheme Type'] == 'GRAND TOTAL' else '' for _ in x], axis=1), use_container_width=True)
                    
                    detailed_df = p_df[valid_base.copy()].copy(); pending_cols_list, received_cols_list, given_cols_list = [], [], []
                    for given, rec, name in scheme_details:
                        if given in p_df.columns and rec in p_df.columns:
                            s_name = name.replace("Pending ", "")
                            g_col, r_col, p_col = f"{s_name} - Given", f"{s_name} - Received", f"{s_name} - Pending"
                            detailed_df[g_col] = p_df[given]; detailed_df[r_col] = p_df[rec]
                            detailed_df[p_col] = p_df[name] if name in p_df.columns else (p_df[given] - p_df[rec])
                            given_cols_list.append(g_col); received_cols_list.append(r_col); pending_cols_list.append(p_col)
                    
                    detailed_df["TOTAL GIVEN"] = p_df["TOTAL OEM DISCOUNTS"]
                    detailed_df["TOTAL RECEIVED"] = p_df["TOTAL RECEIVED OEM NET DISCOUNTS"]
                    detailed_df["TOTAL DIFFERENCE AMOUNT"] = p_df["PENDING_TOTAL"]
                    pending_cols_list.append("TOTAL DIFFERENCE AMOUNT"); received_cols_list.append("TOTAL RECEIVED"); given_cols_list.append("TOTAL GIVEN")
                    
                    def to_styled_excel(df):
                        output = io.BytesIO()
                        try:
                            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                                p_cols = [c for c in pending_cols_list if c in df.columns]
                                r_cols = [c for c in received_cols_list if c in df.columns]
                                g_cols = [c for c in given_cols_list if c in df.columns]
                                styler = df.style
                                apply_fn = getattr(styler, 'map', getattr(styler, 'applymap', None))
                                if p_cols: styler = apply_fn(lambda v: 'color: red; font-weight: bold' if isinstance(v, (int, float)) and v > 0 else '', subset=p_cols)
                                if r_cols: styler = apply_fn(lambda v: 'color: green' if isinstance(v, (int, float)) and v > 0 else '', subset=r_cols)
                                if g_cols: styler = apply_fn(lambda v: 'color: blue', subset=g_cols)
                                styler.to_excel(writer, index=False, sheet_name='Scheme_Wise_Report')
                        except Exception:
                            output = io.BytesIO()
                            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                                df.to_excel(writer, index=False, sheet_name='Scheme_Wise_Report')
                        return output.getvalue()
                        
                    st.download_button("Download Detailed Scheme Wise Report (Color Coded)", data=to_styled_excel(detailed_df), file_name="Detailed_Scheme_Wise_Report.xlsx")

            with t_aging:
                st.subheader("⏳ True Aging Bucket Analysis")
                aging_df = p_df[p_df['STATUS'] == "PENDING"].copy() 
                if not aging_df.empty and 'Invoice Date' in aging_df.columns:
                    bins = [-1, 30, 60, 90, 9999]; labels = ['0-30 Days', '31-60 Days', '61-90 Days', '90+ Days (Critical)']
                    aging_df['Aging Bucket'] = pd.cut(aging_df['PENDING AGING'], bins=bins, labels=labels)
                    aging_summary = aging_df.groupby('Aging Bucket').agg(Count=('Chassis No.', 'count'), Total_Pending_Amount=('PENDING_TOTAL', 'sum')).reset_index()
                    ag1, ag2 = st.columns([1, 2])
                    with ag1: st.dataframe(aging_summary.style.format({'Total_Pending_Amount': lambda x: f"₹ {format_lakhs(x)}"}))
                    with ag2:
                        fig_age = px.bar(aging_summary, x='Aging Bucket', y='Total_Pending_Amount', color='Aging Bucket', title="Pending Amount by Age", color_discrete_map={'0-30 Days':'green', '31-60 Days':'#ffcc00', '61-90 Days':'orange', '90+ Days (Critical)':'red'})
                        st.plotly_chart(fig_age, use_container_width=True)
                else: st.success("No pending records found to calculate aging!")

            with t_reject:
                st.subheader("✂️ OEM Disallowed / Rejection Tracker")
                reject_data = []; impacted_indices = set()
                for given, rec, name in scheme_details:
                    if given in p_df.columns and rec in p_df.columns:
                        mask_short = (p_df[rec] > 0) & (p_df[given] > p_df[rec])
                        if mask_short.any():
                            short_amount = (p_df.loc[mask_short, given] - p_df.loc[mask_short, rec]).sum()
                            if short_amount > 1:
                                reject_data.append({"Scheme/Category": given.replace("OEM - ", ""), "Disallowed Amount": short_amount})
                                impacted_indices.update(p_df[mask_short].index.tolist())
                if reject_data:
                    rej_df = pd.DataFrame(reject_data)
                    st.error(f"Total Disallowed / Cut Amount: ₹ {format_lakhs(rej_df['Disallowed Amount'].sum())}")
                    rj1, rj2 = st.columns(2)
                    with rj1: st.dataframe(rej_df.style.format({'Disallowed Amount': lambda x: f"₹ {format_lakhs(x)}"}))
                    with rj2:
                        fig_rej = px.pie(rej_df, values='Disallowed Amount', names='Scheme/Category', hole=0.3, title="Rejections by Scheme")
                        st.plotly_chart(fig_rej, use_container_width=True)
                    st.markdown("**Vehicles with Disallowed / Rejected Amounts:**")
                    if impacted_indices:
                        impacted_df = p_df.loc[list(impacted_indices)].copy(); impacted_df['Total_Lost'] = 0
                        for g, r, n in scheme_details:
                            if g in impacted_df.columns and r in impacted_df.columns:
                                loss = impacted_df[g].fillna(0) - impacted_df[r].fillna(0)
                                loss = np.where((impacted_df[r] > 0) & (loss > 0), loss, 0)
                                impacted_df['Total_Lost'] += loss
                        show_rej_cols = valid_base + ['Total_Lost']
                        st.dataframe(impacted_df[show_rej_cols].style.format({'Total_Lost': lambda x: f"₹ {format_lakhs(x)}"}))
                else: st.success("No rejected claims found! All processed claims are paid fully.")

            with t_drill:
                st.subheader("🔍 Scheme-Wise Pending Details Drill-down")
                drill_scheme = st.selectbox("Select a Scheme to Drill Down:", [s[2].replace("Pending ", "") for s in scheme_details])
                name_col = f"Pending {drill_scheme}"
                g_col = next(s[0] for s in scheme_details if s[2] == name_col)
                r_col = next(s[1] for s in scheme_details if s[2] == name_col)
                if name_col in p_df.columns:
                    drill_df = p_df[p_df[name_col] > 1].copy() 
                    if not drill_df.empty:
                        st.metric(f"Total Cars Pending for {drill_scheme}", len(drill_df))
                        show_cols = ['Outlet', 'Sales Consultant Name', 'Customer Name', 'Chassis No.', 'Invoice Date', g_col, r_col, name_col, 'OEM STATUS', 'OEM FOLLOWP', 'OEM PRIORITY LEVEL', 'OEM RECOVERY %', 'FINAL RECEIVED DATE', 'CLEARING DAYS', 'PENDING AGING']
                        st.dataframe(drill_df[show_cols].style.format({g_col: lambda x: f"₹ {format_lakhs(x)}", r_col: lambda x: f"₹ {format_lakhs(x)}", name_col: lambda x: f"₹ {format_lakhs(x)}", 'OEM RECOVERY %': "{:.1f}%"}))
                    else: st.success(f"All claims cleared for {drill_scheme}! No pending records.")

        # ==========================================
        # 5. PERFORMANCE & PROFITABILITY
        # ==========================================

        elif selected_tab == "Performance & Profitability":
                st.header("🚀 Advanced 360° Performance, Target vs Achievement & Profitability Command Center")
                st.info("💡 Integrated with **Multi-Year Target vs Achv Hub ➔ 3. FSC-Wise Retail Tgt Vs Achv** (`Manual TGT` + `Auto Pure-Retail ACH` & `New Joinee Sync`) plus live **Finance & Insurance Penetration %**, **Rankings**, **Per-Car Averages**, **Month-on-Month Trends**, and **Executive Presentation Export**.")

                import openpyxl as _xl_perf

                PERF_FY_MONTHS = ['APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC', 'JAN', 'FEB', 'MAR']
                PERF_FYS = [f"FY {y}-{str(y+1)[-2:]}" for y in range(2023, 2035)]
                PERF_HUB_DB_FILE = "billing_tgt_achv_clean_db.json"
                PERF_STORE_FILE = "fsc_retail_hub_entries.json"

                def _perf_norm_seg(val):
                    s = str(val or "PV").strip().upper()
                    if s in ["PERSONAL", "PV"]: return "PV"
                    if s in ["MEAL", "BEV"]: return "BEV"
                    if s in ["UVS", "CV"]: return "CV"
                    if s in ["LMM"]: return "LMM"
                    return s or "PV"

                def _perf_norm_month_str(val, fy_yr=2026):
                    if val is None or pd.isna(val):
                        return None
                    if isinstance(val, (pd.Timestamp,)) or "datetime" in str(type(val)):
                        ts_m = pd.to_datetime(val, errors="coerce")
                        return ts_m.strftime("%b-%Y") if pd.notna(ts_m) else None
                    txt = str(val).strip()
                    if not txt or txt.upper() in ["NAN", "NONE", "ALL", "ROW LABELS", "MONTH"]:
                        return None
                    dt_p = pd.to_datetime(txt, errors="coerce")
                    if pd.notna(dt_p) and ("-" in txt or "/" in txt or len(txt) > 3):
                        return dt_p.strftime("%b-%Y")
                    m3 = txt.upper()[:3]
                    m_map = {
                        "APR": f"Apr-{fy_yr}", "MAY": f"May-{fy_yr}", "JUN": f"Jun-{fy_yr}",
                        "JUL": f"Jul-{fy_yr}", "AUG": f"Aug-{fy_yr}", "SEP": f"Sep-{fy_yr}",
                        "OCT": f"Oct-{fy_yr}", "NOV": f"Nov-{fy_yr}", "DEC": f"Dec-{fy_yr}",
                        "JAN": f"Jan-{fy_yr+1}", "FEB": f"Feb-{fy_yr+1}", "MAR": f"Mar-{fy_yr+1}"
                    }
                    return m_map.get(m3, txt)

                def _perf_load_renames_and_deleted():
                    renames, deleted = {}, set()
                    for p_json in [PERF_HUB_DB_FILE, PERF_STORE_FILE]:
                        if os.path.exists(p_json):
                            try:
                                with open(p_json, "r", encoding="utf-8") as fj:
                                    obj = json.load(fj)
                                if isinstance(obj, dict):
                                    if isinstance(obj.get("fsc_renames"), dict):
                                        for k_r, v_r in obj["fsc_renames"].items():
                                            renames[str(k_r).upper().strip()] = str(v_r).strip()
                                    if isinstance(obj.get("deleted_fscs"), list):
                                        for d_f in obj["deleted_fscs"]:
                                            deleted.add(str(d_f).upper().strip())
                            except Exception:
                                pass
                    return renames, deleted

                def _perf_apply_fsc_rename(name_str, renames_map):
                    s = str(name_str or "").strip()
                    if not s:
                        return ""
                    seen = set()
                    while s.upper().strip() in renames_map and s.upper().strip() not in seen:
                        seen.add(s.upper().strip())
                        s = str(renames_map[s.upper().strip()]).strip()
                    return s

                def _perf_build_fsc_tgt_ach_df(fy_label, src_sales_df):
                    try:
                        fy_yr = int(fy_label.split()[1].split("-")[0])
                    except Exception:
                        fy_yr = 2026
                    fy_m_labels = [
                        f"Apr-{fy_yr}", f"May-{fy_yr}", f"Jun-{fy_yr}", f"Jul-{fy_yr}",
                        f"Aug-{fy_yr}", f"Sep-{fy_yr}", f"Oct-{fy_yr}", f"Nov-{fy_yr}",
                        f"Dec-{fy_yr}", f"Jan-{fy_yr+1}", f"Feb-{fy_yr+1}", f"Mar-{fy_yr+1}"
                    ]
                    renames_map, deleted_set = _perf_load_renames_and_deleted()
                    base_raw = raw_df.copy() if (raw_df is not None and not raw_df.empty) else src_sales_df.copy()
                    ach_lookup, meta_lookup, one_tgt_lookup = {}, {}, {}
                    if base_raw is not None and not base_raw.empty and "Sales Consultant Name" in base_raw.columns:
                        tmp_o = base_raw.copy()
                        if "Invoice Date" in tmp_o.columns:
                            tmp_o["Invoice Date"] = pd.to_datetime(tmp_o["Invoice Date"], errors="coerce")
                            dt_s = pd.Timestamp(f"{fy_yr}-04-01")
                            dt_e = pd.Timestamp(f"{fy_yr+1}-03-31 23:59:59")
                            tmp_o = tmp_o[(tmp_o["Invoice Date"] >= dt_s) & (tmp_o["Invoice Date"] <= dt_e)].copy()
                        if not tmp_o.empty:
                            tmp_o["FSC_Disp"] = tmp_o["Sales Consultant Name"].fillna("").astype(str).str.strip().apply(lambda x: _perf_apply_fsc_rename(x, renames_map))
                            tmp_o["FSC_Key"] = tmp_o["FSC_Disp"].str.upper().str.strip()
                            tmp_o = tmp_o[(tmp_o["FSC_Key"] != "") & (tmp_o["FSC_Key"] != "NAN") & (~tmp_o["FSC_Key"].isin(deleted_set))].copy()
                            if "Invoice Date" in tmp_o.columns:
                                for fk_g, grp_g in tmp_o.sort_values("Invoice Date", ascending=False).groupby("FSC_Key", sort=False):
                                    seg_g = _perf_norm_seg(grp_g["Segment"].dropna().iloc[0]) if "Segment" in grp_g.columns and not grp_g["Segment"].dropna().empty else "PV"
                                    sm_g = str(grp_g["SM"].dropna().iloc[0]).strip() if "SM" in grp_g.columns and not grp_g["SM"].dropna().empty else "Unknown"
                                    asm_g = str(grp_g["ASM"].dropna().iloc[0]).strip() if "ASM" in grp_g.columns and not grp_g["ASM"].dropna().empty else "Unknown"
                                    out_g = str(grp_g["Outlet"].dropna().iloc[0]).strip() if "Outlet" in grp_g.columns and not grp_g["Outlet"].dropna().empty else "Unknown"
                                    meta_lookup[fk_g] = {
                                        "Segment": seg_g, "GM": "", "SM": sm_g or "Unknown",
                                        "ASM": asm_g or "Unknown", "OUTLET": out_g or "Unknown",
                                        "STATUS": "Active", "FSC": grp_g["FSC_Disp"].iloc[0]
                                    }
                                ret_c = "Retail Type (New/Demo)" if "Retail Type (New/Demo)" in tmp_o.columns else None
                                if ret_c:
                                    r_up = tmp_o[ret_c].fillna("").astype(str).str.strip().str.upper()
                                    pure_m = (~r_up.str.contains("DEMO", na=False)) & (~r_up.str.contains("CO-DEALER|CO DEALER|CODEALER", na=False, regex=True))
                                    tmp_pure = tmp_o[pure_m].copy()
                                else:
                                    tmp_pure = tmp_o.copy()
                                tmp_pure["Month_Lbl"] = tmp_pure["Invoice Date"].dt.strftime("%b-%Y")
                                for (m_l, fk_c), cnt_v in tmp_pure.groupby(["Month_Lbl", "FSC_Key"]).size().items():
                                    ach_lookup[(str(m_l).strip(), str(fk_c).strip())] = int(cnt_v)
                                if "Month Wise FSC Target" in tmp_o.columns:
                                    tmp_o["Month Wise FSC Target"] = pd.to_numeric(tmp_o["Month Wise FSC Target"], errors="coerce").fillna(0.0)
                                    tmp_o["Month_Lbl"] = tmp_o["Invoice Date"].dt.strftime("%b-%Y")
                                    for (m_l, fk_c), t_mx in tmp_o.groupby(["Month_Lbl", "FSC_Key"])["Month Wise FSC Target"].max().items():
                                        if float(t_mx) > 0:
                                            one_tgt_lookup[(str(m_l).strip(), str(fk_c).strip())] = float(t_mx)
                    tgt_records = {}
                    if os.path.exists(PERF_STORE_FILE):
                        try:
                            with open(PERF_STORE_FILE, "r", encoding="utf-8") as fs:
                                st_obj = json.load(fs)
                            fy_st_entries = st_obj.get(fy_label, {}).get("entries", []) if isinstance(st_obj, dict) else []
                            for er in fy_st_entries:
                                f_d = _perf_apply_fsc_rename(er.get("FSC", ""), renames_map)
                                fk = f_d.upper().strip()
                                m_l = _perf_norm_month_str(er.get("Month"), fy_yr)
                                if not fk or not m_l or fk in deleted_set:
                                    continue
                                m_base = meta_lookup.get(fk, {})
                                out_v = str(er.get("OUTLET") or m_base.get("OUTLET") or "Unknown").strip() or "Unknown"
                                tgt_records[(m_l, fk)] = {
                                    "Month": m_l, "Segment": _perf_norm_seg(er.get("Segment") or m_base.get("Segment") or "PV"),
                                    "GM": str(er.get("GM") or "").strip(), "SM": str(er.get("SM") or m_base.get("SM") or "Unknown").strip() or "Unknown",
                                    "ASM": str(er.get("ASM") or m_base.get("ASM") or "Unknown").strip() or "Unknown",
                                    "FSC": m_base.get("FSC") or f_d, "OUTLET": out_v,
                                    "STATUS": str(er.get("STATUS") or m_base.get("STATUS") or "Active").strip() or "Active",
                                    "TGT": float(pd.to_numeric(er.get("TGT", 0.0), errors="coerce") or 0.0)
                                }
                        except Exception:
                            pass
                    if os.path.exists(PERF_HUB_DB_FILE):
                        try:
                            with open(PERF_HUB_DB_FILE, "r", encoding="utf-8") as fb:
                                b_obj = json.load(fb)
                            f_fy_d = b_obj.get("fsc_fy_data", {}).get(fy_label, {}) if isinstance(b_obj, dict) else {}
                            if isinstance(f_fy_d, dict):
                                for fk_raw, f_rec in f_fy_d.items():
                                    f_d = _perf_apply_fsc_rename(f_rec.get("FSC", fk_raw), renames_map)
                                    fk = f_d.upper().strip()
                                    if not fk or fk in deleted_set:
                                        continue
                                    m_base = meta_lookup.get(fk, {})
                                    for idx_m, m_c in enumerate(PERF_FY_MONTHS):
                                        m_l = fy_m_labels[idx_m]
                                        t_v = float(pd.to_numeric(f_rec.get(f"{m_c}_TGT", 0.0), errors="coerce") or 0.0)
                                        if (m_l, fk) not in tgt_records and t_v > 0:
                                            out_v = str(f_rec.get("OUTLET") or f_rec.get("Outlet") or m_base.get("OUTLET") or "Unknown").strip() or "Unknown"
                                            tgt_records[(m_l, fk)] = {
                                                "Month": m_l, "Segment": _perf_norm_seg(f_rec.get("Segment") or m_base.get("Segment") or "PV"),
                                                "GM": str(f_rec.get("GM") or "").strip(), "SM": str(f_rec.get("SM") or m_base.get("SM") or "Unknown").strip() or "Unknown",
                                                "ASM": str(f_rec.get("ASM") or m_base.get("ASM") or "Unknown").strip() or "Unknown",
                                                "FSC": m_base.get("FSC") or f_d, "OUTLET": out_v,
                                                "STATUS": str(f_rec.get("STATUS") or m_base.get("STATUS") or "Active").strip() or "Active",
                                                "TGT": t_v
                                            }
                        except Exception:
                            pass
                    all_pairs = set(tgt_records.keys()) | set(ach_lookup.keys()) | set(one_tgt_lookup.keys())
                    rows_out = []
                    for (m_l, fk) in sorted(all_pairs, key=lambda x: (fy_m_labels.index(x[0]) if x[0] in fy_m_labels else 99, x[1])):
                        if fk in deleted_set:
                            continue
                        m_base = meta_lookup.get(fk, {})
                        rec = tgt_records.get((m_l, fk)) or {
                            "Month": m_l, "Segment": m_base.get("Segment", "PV"), "GM": m_base.get("GM", ""),
                            "SM": m_base.get("SM", "Unknown"), "ASM": m_base.get("ASM", "Unknown"),
                            "FSC": m_base.get("FSC", fk.title()), "OUTLET": m_base.get("OUTLET", "Unknown"),
                            "STATUS": m_base.get("STATUS", "Active"), "TGT": float(one_tgt_lookup.get((m_l, fk), 0.0))
                        }
                        ach_v = int(ach_lookup.get((m_l, fk), 0))
                        tgt_v = float(rec.get("TGT", 0.0) or 0.0)
                        rows_out.append({
                            "Month": rec["Month"], "Segment": rec["Segment"], "GM": rec["GM"],
                            "SM": rec["SM"], "ASM": rec["ASM"], "FSC": rec["FSC"],
                            "OUTLET": rec["OUTLET"], "STATUS": rec["STATUS"],
                            "TGT": tgt_v, "ACH": float(ach_v), "Variance": float(ach_v) - tgt_v,
                            "Achv_%": (float(ach_v) / tgt_v * 100.0) if tgt_v > 0 else 0.0
                        })
                    if not rows_out:
                        return pd.DataFrame(columns=["Month", "Segment", "GM", "SM", "ASM", "FSC", "OUTLET", "STATUS", "TGT", "ACH", "Variance", "Achv_%"])
                    return pd.DataFrame(rows_out)

                renames_map_p, deleted_set_p = _perf_load_renames_and_deleted()
                p_base = df.copy()
                p_base["FSC_Clean"] = p_base["Sales Consultant Name"].fillna("Unknown").astype(str).str.strip().apply(lambda x: _perf_apply_fsc_rename(x, renames_map_p)) if "Sales Consultant Name" in p_base.columns else "Unknown"
                p_base["FSC"] = p_base["FSC_Clean"]
                p_base["Segment_Clean"] = p_base["Segment"].fillna("PV").astype(str).str.strip().apply(_perf_norm_seg) if "Segment" in p_base.columns else "PV"
                for h_col in ["SM", "ASM", "Outlet"]:
                    if h_col not in p_base.columns:
                        p_base[h_col] = "Unknown"
                    p_base[h_col] = p_base[h_col].fillna("Unknown").astype(str).str.strip().replace({"": "Unknown", "nan": "Unknown", "None": "Unknown"})
                p_base["OUTLET"] = p_base["Outlet"]
                p_base["Month_Lbl"] = p_base["Invoice Date"].dt.strftime("%b-%Y") if "Invoice Date" in p_base.columns else "Unknown"

                if "FINANCE IN/OUT" in p_base.columns:
                    fin_u = p_base["FINANCE IN/OUT"].fillna("").astype(str).str.strip().str.upper()
                    p_base["Fin_InHouse"] = (fin_u == "IN HOUSE").astype(int)
                    p_base["Fin_OutHouse"] = (fin_u == "OUT HOUSE").astype(int)
                    p_base["Fin_Valid"] = (~fin_u.isin(["OWN FUNDS", "LEASE", "", "NAN", "NONE"])).astype(int)
                else:
                    p_base["Fin_InHouse"] = p_base["Fin_OutHouse"] = p_base["Fin_Valid"] = 0

                if "INSURANCE IN/OUT" in p_base.columns:
                    ins_u = p_base["INSURANCE IN/OUT"].fillna("").astype(str).str.strip().str.upper()
                    p_base["Ins_InHouse"] = (ins_u == "IN HOUSE").astype(int)
                    p_base["Ins_OutHouse"] = (ins_u == "OUT HOUSE").astype(int)
                else:
                    p_base["Ins_InHouse"] = p_base["Ins_OutHouse"] = 0

                for num_c, def_val in [
                    ("Sale Invoice Amount With GST", 0.0), ("Sale Invoice Amount Basic Value", 0.0),
                    ("Purchase Basic Value", 0.0), ("Expected Final Margin", 0.0), ("MARGIN", 0.0),
                    ("FINAL MARGIN", 0.0), ("TOTAL OEM DISCOUNTS", 0.0), ("TOTAL RECEIVED OEM NET DISCOUNTS", 0.0),
                    ("TOTAL INTERNAL NET DISCOUNTS", 0.0), ("Finance Payout receivable", 0.0)
                ]:
                    if num_c not in p_base.columns:
                        p_base[num_c] = def_val
                    p_base[num_c] = pd.to_numeric(p_base[num_c], errors="coerce").fillna(def_val)

                with st.expander("🔍 Advanced Performance & Profitability Filters (FY, Month, Segment, SM, ASM, Outlet, Consultant)", expanded=True):
                    pf1, pf2, pf3, pf4 = st.columns(4)
                    with pf1:
                        sel_perf_fy = st.selectbox("📅 Financial Year (For FSC Tgt vs Achv):", PERF_FYS, index=3, key="perf_fy_sel")
                        avail_p_months = sorted(p_base["Month_Lbl"].dropna().unique().tolist())
                        sel_p_months = st.multiselect("📆 Month(s):", avail_p_months, default=[], key="perf_m_sel")
                    with pf2:
                        sel_p_segs = st.multiselect("🚗 Segment:", sorted(p_base["Segment_Clean"].dropna().unique().tolist()), default=[], key="perf_seg_sel")
                        sel_p_outs = st.multiselect("🏢 Outlet:", sorted(p_base["Outlet"].dropna().unique().tolist()), default=[], key="perf_out_sel")
                    with pf3:
                        sel_p_sms = st.multiselect("🕴️ Sales Manager (SM):", sorted(p_base["SM"].dropna().unique().tolist()), default=[], key="perf_sm_sel")
                        sel_p_asms = st.multiselect("👔 Assistant Sales Manager (ASM):", sorted(p_base["ASM"].dropna().unique().tolist()), default=[], key="perf_asm_sel")
                    with pf4:
                        sel_p_fscs = st.multiselect("👨‍💼 Sales Consultant (FSC):", sorted(p_base["FSC_Clean"].dropna().unique().tolist()), default=[], key="perf_fsc_sel")
                        rank_by_metric = st.selectbox("🏅 Rank / Sort Leaderboard By:", [
                            "Pure Retail ACH (ONE REPORT)", "Total Sales Units (Invoice)", "Final Net Margin (₹)",
                            "Avg Net Margin / Car (₹)", "Achievement % vs Target", "Finance In-House Count", "Insurance In-House Count"
                        ], key="perf_rank_metric")

                p_filt = p_base.copy()
                if sel_p_months: p_filt = p_filt[p_filt["Month_Lbl"].isin(sel_p_months)]
                if sel_p_segs: p_filt = p_filt[p_filt["Segment_Clean"].isin(sel_p_segs)]
                if sel_p_outs: p_filt = p_filt[p_filt["Outlet"].isin(sel_p_outs)]
                if sel_p_sms: p_filt = p_filt[p_filt["SM"].isin(sel_p_sms)]
                if sel_p_asms: p_filt = p_filt[p_filt["ASM"].isin(sel_p_asms)]
                if sel_p_fscs: p_filt = p_filt[p_filt["FSC_Clean"].isin(sel_p_fscs)]

                fsc_ta_df = _perf_build_fsc_tgt_ach_df(sel_perf_fy, p_base)
                if not fsc_ta_df.empty:
                    if sel_p_months: fsc_ta_df = fsc_ta_df[fsc_ta_df["Month"].isin(sel_p_months)]
                    if sel_p_segs: fsc_ta_df = fsc_ta_df[fsc_ta_df["Segment"].isin(sel_p_segs)]
                    if sel_p_outs: fsc_ta_df = fsc_ta_df[fsc_ta_df["OUTLET"].isin(sel_p_outs)]
                    if sel_p_sms: fsc_ta_df = fsc_ta_df[fsc_ta_df["SM"].isin(sel_p_sms)]
                    if sel_p_asms: fsc_ta_df = fsc_ta_df[fsc_ta_df["ASM"].isin(sel_p_asms)]
                    if sel_p_fscs: fsc_ta_df = fsc_ta_df[fsc_ta_df["FSC"].isin(sel_p_fscs)]

                tot_ta_tgt = float(fsc_ta_df["TGT"].sum()) if not fsc_ta_df.empty else 0.0
                tot_ta_ach = float(fsc_ta_df["ACH"].sum()) if not fsc_ta_df.empty else 0.0
                tot_ta_pct = (tot_ta_ach / tot_ta_tgt * 100.0) if tot_ta_tgt > 0 else 0.0
                tot_p_units = len(p_filt)
                tot_p_exp_mgn = float(p_filt["Expected Final Margin"].sum())
                tot_p_net_mgn = float(p_filt["FINAL MARGIN"].sum())
                avg_p_net_mgn = (tot_p_net_mgn / tot_p_units) if tot_p_units > 0 else 0.0
                tot_p_int_dsc = float(p_filt["TOTAL INTERNAL NET DISCOUNTS"].sum())
                fin_ih_cnt = int(p_filt["Fin_InHouse"].sum())
                fin_oh_cnt = int(p_filt["Fin_OutHouse"].sum())
                fin_val_tot = int(p_filt["Fin_Valid"].sum())
                fin_ih_pct = (fin_ih_cnt / fin_val_tot * 100.0) if fin_val_tot > 0 else 0.0
                ins_ih_cnt = int(p_filt["Ins_InHouse"].sum())
                ins_oh_cnt = int(p_filt["Ins_OutHouse"].sum())
                ins_tot_cnt = ins_ih_cnt + ins_oh_cnt
                ins_ih_pct = (ins_ih_cnt / ins_tot_cnt * 100.0) if ins_tot_cnt > 0 else 0.0

                st.markdown(f"""
                <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap:12px; margin:10px 0 16px 0;">
                    <div style="background:#ffffff; padding:14px; border-radius:10px; border-left:4px solid #1E3A8A; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#64748b; font-weight:700;">🎯 FSC TGT vs PURE ACH</div>
                        <div style="font-size:20px; font-weight:800; color:#0f172a;">{format_lakhs(tot_ta_ach)} / {format_lakhs(tot_ta_tgt)}</div>
                        <div style="font-size:11px; color:#1d4ed8; font-weight:700;">Achv: {tot_ta_pct:.1f}% (ONE REPORT)</div>
                    </div>
                    <div style="background:#f0fdf4; padding:14px; border-radius:10px; border-left:4px solid #16a34a; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#166534; font-weight:700;">💵 ACTUAL NET MARGIN</div>
                        <div style="font-size:20px; font-weight:800; color:#14532d;">₹ {format_lakhs(tot_p_net_mgn)}</div>
                        <div style="font-size:11px; color:#15803d;">Avg/Car: ₹ {format_lakhs(avg_p_net_mgn)} ({tot_p_units} cars)</div>
                    </div>
                    <div style="background:#eff6ff; padding:14px; border-radius:10px; border-left:4px solid #2563eb; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#1e40af; font-weight:700;">🏦 FINANCE (IN / OUT)</div>
                        <div style="font-size:20px; font-weight:800; color:#1e3a8a;">IN: {format_lakhs(fin_ih_cnt)} ({fin_ih_pct:.1f}%)</div>
                        <div style="font-size:11px; color:#3b82f6;">Out-House: {format_lakhs(fin_oh_cnt)}</div>
                    </div>
                    <div style="background:#faf5ff; padding:14px; border-radius:10px; border-left:4px solid #7c3aed; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#5b21b6; font-weight:700;">🛡️ INSURANCE (IN / OUT)</div>
                        <div style="font-size:20px; font-weight:800; color:#4c1d95;">IN: {format_lakhs(ins_ih_cnt)} ({ins_ih_pct:.1f}%)</div>
                        <div style="font-size:11px; color:#7c3aed;">Out-House: {format_lakhs(ins_oh_cnt)}</div>
                    </div>
                    <div style="background:#fff1f2; padding:14px; border-radius:10px; border-left:4px solid #e11d48; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#be123c; font-weight:700;">🔴 INTERNAL DISCOUNT</div>
                        <div style="font-size:20px; font-weight:800; color:#881337;">₹ {format_lakhs(tot_p_int_dsc)}</div>
                        <div style="font-size:11px; color:#9f1239;">Exp Mgn: ₹ {format_lakhs(tot_p_exp_mgn)}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                def _build_scorecard_table(grp_cols_list, ta_df_in, sales_df_in):
                    s_work = sales_df_in.copy() if sales_df_in is not None else pd.DataFrame()
                    t_work = ta_df_in.copy() if ta_df_in is not None else pd.DataFrame()
                    alias_pairs = [("FSC", "FSC_Clean"), ("FSC_Clean", "FSC"), ("OUTLET", "Outlet"), ("Outlet", "OUTLET"), ("Segment_Clean", "Segment"), ("Segment", "Segment_Clean")]
                    for col_req in grp_cols_list:
                        if not s_work.empty and col_req not in s_work.columns:
                            for a_src, a_dst in alias_pairs:
                                if col_req == a_src and a_dst in s_work.columns:
                                    s_work[col_req] = s_work[a_dst]
                                    break
                            if col_req not in s_work.columns:
                                s_work[col_req] = "Unknown"
                        if not t_work.empty and col_req not in t_work.columns:
                            for a_src, a_dst in alias_pairs:
                                if col_req == a_src and a_dst in t_work.columns:
                                    t_work[col_req] = t_work[a_dst]
                                    break
                            if col_req not in t_work.columns:
                                t_work[col_req] = "Unknown"

                    if not s_work.empty:
                        for gc_s in grp_cols_list:
                            s_work[gc_s] = s_work[gc_s].fillna("Unknown").astype(str).str.strip().replace({"": "Unknown", "nan": "Unknown"})
                        s_grp = s_work.groupby(grp_cols_list, as_index=False).agg(
                            Sales_Units=("Chassis No.", "count"), Revenue_GST=("Sale Invoice Amount With GST", "sum"),
                            Expected_Margin=("Expected Final Margin", "sum"), Base_Margin=("MARGIN", "sum"),
                            Final_Net_Margin=("FINAL MARGIN", "sum"), OEM_Disc=("TOTAL OEM DISCOUNTS", "sum"),
                            Int_Disc=("TOTAL INTERNAL NET DISCOUNTS", "sum"), Fin_In=("Fin_InHouse", "sum"),
                            Fin_Out=("Fin_OutHouse", "sum"), Fin_Valid_Cnt=("Fin_Valid", "sum"),
                            Ins_In=("Ins_InHouse", "sum"), Ins_Out=("Ins_OutHouse", "sum")
                        )
                    else:
                        s_grp = pd.DataFrame(columns=grp_cols_list + ["Sales_Units", "Revenue_GST", "Expected_Margin", "Base_Margin", "Final_Net_Margin", "OEM_Disc", "Int_Disc", "Fin_In", "Fin_Out", "Fin_Valid_Cnt", "Ins_In", "Ins_Out"])

                    if not t_work.empty:
                        for gc_t in grp_cols_list:
                            t_work[gc_t] = t_work[gc_t].fillna("Unknown").astype(str).str.strip().replace({"": "Unknown", "nan": "Unknown"})
                        ta_grp = t_work.groupby(grp_cols_list, as_index=False)[["TGT", "ACH"]].sum()
                        merged_sc = pd.merge(ta_grp, s_grp, on=grp_cols_list, how="outer")
                    else:
                        merged_sc = s_grp.copy()
                        if "TGT" not in merged_sc.columns: merged_sc["TGT"] = 0.0
                        if "ACH" not in merged_sc.columns: merged_sc["ACH"] = 0.0

                    for gc_i in grp_cols_list:
                        if gc_i not in merged_sc.columns: merged_sc[gc_i] = "Unknown"
                        merged_sc[gc_i] = merged_sc[gc_i].fillna("Unknown").astype(str)
                    for num_k in ["TGT", "ACH", "Sales_Units", "Revenue_GST", "Expected_Margin", "Base_Margin", "Final_Net_Margin", "OEM_Disc", "Int_Disc", "Fin_In", "Fin_Out", "Fin_Valid_Cnt", "Ins_In", "Ins_Out"]:
                        if num_k not in merged_sc.columns: merged_sc[num_k] = 0.0
                        merged_sc[num_k] = pd.to_numeric(merged_sc[num_k], errors="coerce").fillna(0.0)
                    merged_sc["Variance"] = merged_sc["ACH"] - merged_sc["TGT"]
                    merged_sc["Achv_%"] = np.where(merged_sc["TGT"] > 0, (merged_sc["ACH"] / merged_sc["TGT"]) * 100.0, 0.0)
                    merged_sc["Avg_Margin_Car"] = np.where(merged_sc["Sales_Units"] > 0, merged_sc["Final_Net_Margin"] / merged_sc["Sales_Units"], 0.0)
                    merged_sc["Avg_Int_Disc_Car"] = np.where(merged_sc["Sales_Units"] > 0, merged_sc["Int_Disc"] / merged_sc["Sales_Units"], 0.0)
                    ins_denom = merged_sc["Ins_In"] + merged_sc["Ins_Out"]
                    merged_sc["Fin_In_%"] = np.where(merged_sc["Fin_Valid_Cnt"] > 0, merged_sc["Fin_In"] / merged_sc["Fin_Valid_Cnt"] * 100.0, 0.0)
                    merged_sc["Ins_In_%"] = np.where(ins_denom > 0, merged_sc["Ins_In"] / ins_denom * 100.0, 0.0)
                    sort_col_map = {
                        "Pure Retail ACH (ONE REPORT)": "ACH", "Total Sales Units (Invoice)": "Sales_Units",
                        "Final Net Margin (₹)": "Final_Net_Margin", "Avg Net Margin / Car (₹)": "Avg_Margin_Car",
                        "Achievement % vs Target": "Achv_%", "Finance In-House Count": "Fin_In",
                        "Insurance In-House Count": "Ins_In"
                    }
                    s_col = sort_col_map.get(rank_by_metric, "ACH")
                    merged_sc = merged_sc.sort_values([s_col, "Final_Net_Margin", "ACH"], ascending=[False, False, False]).reset_index(drop=True)
                    merged_sc.insert(0, "Rank", range(1, len(merged_sc) + 1))
                    gt_d = {c: "" for c in ["Rank"] + grp_cols_list}
                    gt_d["Rank"] = "TOTAL"
                    gt_d[grp_cols_list[0]] = "GRAND TOTAL"
                    for sc_n in ["TGT", "ACH", "Variance", "Sales_Units", "Revenue_GST", "Expected_Margin", "Base_Margin", "Final_Net_Margin", "OEM_Disc", "Int_Disc", "Fin_In", "Fin_Out", "Fin_Valid_Cnt", "Ins_In", "Ins_Out"]:
                        gt_d[sc_n] = merged_sc[sc_n].sum()
                    gt_d["Achv_%"] = (gt_d["ACH"] / gt_d["TGT"] * 100.0) if gt_d["TGT"] > 0 else 0.0
                    gt_d["Avg_Margin_Car"] = (gt_d["Final_Net_Margin"] / gt_d["Sales_Units"]) if gt_d["Sales_Units"] > 0 else 0.0
                    gt_d["Avg_Int_Disc_Car"] = (gt_d["Int_Disc"] / gt_d["Sales_Units"]) if gt_d["Sales_Units"] > 0 else 0.0
                    gt_d["Fin_In_%"] = (gt_d["Fin_In"] / gt_d["Fin_Valid_Cnt"] * 100.0) if gt_d["Fin_Valid_Cnt"] > 0 else 0.0
                    gt_d["Ins_In_%"] = (gt_d["Ins_In"] / (gt_d["Ins_In"] + gt_d["Ins_Out"]) * 100.0) if (gt_d["Ins_In"] + gt_d["Ins_Out"]) > 0 else 0.0
                    return pd.concat([merged_sc, pd.DataFrame([gt_d])], ignore_index=True)

                ptab1, ptab2, ptab3, ptab4 = st.tabs([
                    "🏆 1. Rankings, Targets vs ACH & F&I Scorecard",
                    "🌍 2. 360° Deep-Dive Profile (FSC / ASM / SM / Outlet / Segment)",
                    "📈 3. Month-on-Month Trend & Finance/Insurance",
                    "🛡️ 4. Margin Leakage & Loss Radar"
                ])

                with ptab1:
                    st.subheader("🏆 Team Rankings, Target vs Pure-Retail ACH, Averages & Finance/Insurance Penetration")
                    sc_level = st.radio("Select Scorecard Level:", ["👨‍💼 FSC Wise", "👔 ASM Wise", "🕴️ SM Wise", "🏢 Outlet Wise", "🚗 Segment Wise"], horizontal=True, key="perf_sc_level_rad")
                    lvl_col_map = {
                        "👨‍💼 FSC Wise": ["FSC", "Segment_Clean", "SM", "ASM", "OUTLET"],
                        "👔 ASM Wise": ["ASM", "Segment_Clean", "SM"],
                        "🕴️ SM Wise": ["SM", "Segment_Clean"],
                        "🏢 Outlet Wise": ["OUTLET", "Segment_Clean"],
                        "🚗 Segment Wise": ["Segment_Clean"]
                    }
                    g_cols_sc = lvl_col_map[sc_level]
                    fsc_ta_mapped = fsc_ta_df.rename(columns={"Segment": "Segment_Clean", "Outlet": "OUTLET"}).copy() if not fsc_ta_df.empty else pd.DataFrame()
                    sc_table = _build_scorecard_table(g_cols_sc, fsc_ta_mapped, p_filt)
                    disp_sc_cols = ["Rank"] + g_cols_sc + ["TGT", "ACH", "Variance", "Achv_%", "Sales_Units", "Final_Net_Margin", "Avg_Margin_Car", "Avg_Int_Disc_Car", "Fin_In", "Fin_Out", "Fin_In_%", "Ins_In", "Ins_Out", "Ins_In_%"]
                    sc_show = sc_table[[c for c in disp_sc_cols if c in sc_table.columns]].copy()
                    fmt_sc = {
                        "TGT": "{:.0f}", "ACH": "{:.0f}", "Variance": "{:+.0f}", "Achv_%": "{:.1f}%",
                        "Sales_Units": "{:.0f}", "Final_Net_Margin": lambda x: f"₹ {format_lakhs(x)}",
                        "Avg_Margin_Car": lambda x: f"₹ {format_lakhs(x)}", "Avg_Int_Disc_Car": lambda x: f"₹ {format_lakhs(x)}",
                        "Fin_In": "{:.0f}", "Fin_Out": "{:.0f}", "Fin_In_%": "{:.1f}%",
                        "Ins_In": "{:.0f}", "Ins_Out": "{:.0f}", "Ins_In_%": "{:.1f}%"
                    }
                    st.dataframe(
                        sc_show.style.apply(lambda r: ["background-color: #1E3A8A; color: white; font-weight: bold" if str(r.get("Rank", "")) == "TOTAL" else "" for _ in r], axis=1).format(fmt_sc),
                        use_container_width=True, height=520
                    )
                    st.download_button(
                        f"📥 Download {sc_level} Scorecard (Target, ACH, Averages & F&I) (.xlsx)",
                        data=to_excel(sc_show),
                        file_name=f"Performance_Scorecard_{sc_level.split()[1]}_{sel_perf_fy.replace(' ', '_')}.xlsx",
                        type="primary", key="dl_perf_sc_xl"
                    )
                    top_chart_df = sc_table[sc_table["Rank"] != "TOTAL"].head(15).copy()
                    if not top_chart_df.empty:
                        y_c = "ACH" if "ACH" in rank_by_metric else ("Sales_Units" if "Units" in rank_by_metric else ("Final_Net_Margin" if "Net Margin" in rank_by_metric else ("Avg_Margin_Car" if "Avg" in rank_by_metric else ("Achv_%" if "Achievement" in rank_by_metric else ("Fin_In" if "Finance" in rank_by_metric else "Ins_In")))))
                        fig_rk = px.bar(top_chart_df, x=g_cols_sc[0], y=y_c, text_auto=True, title=f"🏅 Top 15 {sc_level} by {rank_by_metric}", color=y_c, color_continuous_scale="Blues")
                        st.plotly_chart(fig_rk, use_container_width=True)

                with ptab2:
                    st.markdown("### 🌍 360° Individual / Group Deep-Dive Profile (Target vs ACH, Rank, Averages & F&I %)")
                    dp1, dp2, dp3 = st.columns([1.2, 1.5, 1.3])
                    with dp1:
                        prof_cat = st.selectbox("1. Select Profile Category:", ["AGM", "FSC (Sales Consultant)", "ASM", "SM", "OUTLET", "Segment"], key="perf_360_cat")
                    cat_col_map = {"AGM": "AGM", "FSC (Sales Consultant)": "FSC_Clean", "ASM": "ASM", "SM": "SM", "OUTLET": "Outlet", "Segment": "Segment_Clean"}
                    p_col = cat_col_map[prof_cat]

                    p_360 = p_filt.copy()
                    if p_col not in p_360.columns:
                        p_360[p_col] = ""

                    if p_col == "AGM":
                        _agm_s = p_360["AGM"].fillna("").astype(str).str.strip()
                        _bad = _agm_s.str.upper().isin(["", "UNKNOWN", "NAN", "NONE", "0", "NOT AVAILABLE"])
                        if _bad.all() and raw_df is not None and not raw_df.empty and "AGM" in raw_df.columns:
                            _tmp_r = raw_df.copy()
                            _tmp_r["_fk"] = _tmp_r["Sales Consultant Name"].fillna("").astype(str).str.strip().str.upper() if "Sales Consultant Name" in _tmp_r.columns else ""
                            _tmp_r["_ag"] = _tmp_r["AGM"].fillna("").astype(str).str.strip()
                            _tmp_r = _tmp_r[~_tmp_r["_ag"].str.upper().isin(["", "UNKNOWN", "NAN", "NONE", "0", "NOT AVAILABLE"])]
                            if not _tmp_r.empty and "FSC_Clean" in p_360.columns:
                                _r_map = _tmp_r.groupby("_fk")["_ag"].agg(lambda s: s.mode().iloc[0] if not s.mode().empty else s.iloc[0]).to_dict()
                                p_360["AGM"] = p_360["FSC_Clean"].astype(str).str.strip().str.upper().map(_r_map).fillna("")

                    def _is_valid_ent(v):
                        s = str(v or "").strip()
                        return bool(s) and s.upper() not in ["UNKNOWN", "NAN", "NONE", "0", "NOT AVAILABLE"]

                    ent_options = sorted({str(x).strip() for x in p_360[p_col].dropna().tolist() if _is_valid_ent(x)})
                    if not ent_options and not fsc_ta_df.empty:
                        ta_col_alt = "FSC" if p_col == "FSC_Clean" else ("OUTLET" if p_col == "Outlet" else ("Segment" if p_col == "Segment_Clean" else p_col))
                        if ta_col_alt in fsc_ta_df.columns:
                            ent_options = sorted({str(x).strip() for x in fsc_ta_df[ta_col_alt].dropna().tolist() if _is_valid_ent(x)})

                    with dp2:
                        sel_ent = st.selectbox(f"2. Select {prof_cat}:", ent_options if ent_options else ["No Data"], key="perf_360_ent")

                    if sel_ent and sel_ent != "No Data":
                        sel_u = str(sel_ent).strip().upper()
                        ent_sales = p_360[p_360[p_col].astype(str).str.strip().str.upper() == sel_u].copy()

                        if p_col == "AGM":
                            _agm_tgt_rows = []
                            if os.path.exists("fsc_retail_hub_entries.json"):
                                try:
                                    with open("fsc_retail_hub_entries.json", "r", encoding="utf-8") as _fh_agm:
                                        _st_agm = json.load(_fh_agm)
                                    _ents_agm = (_st_agm.get(sel_perf_fy, {}) or {}).get("entries", []) or []
                                    for er in _ents_agm:
                                        if str(er.get("AGM") or "").strip().upper() == sel_u:
                                            _m_a = str(er.get("Month") or "").strip()
                                            _t_a = float(pd.to_numeric(er.get("TGT", 0.0), errors="coerce") or 0.0)
                                            _agm_tgt_rows.append({"Month": _m_a, "TGT": _t_a})
                                except Exception:
                                    pass

                            _tgt_by_m = {}
                            if _agm_tgt_rows:
                                _df_tm = pd.DataFrame(_agm_tgt_rows)
                                _tgt_by_m = _df_tm.groupby("Month")["TGT"].sum().to_dict()

                            _ach_by_m = {}
                            _one_agm_df = pd.DataFrame()
                            if raw_df is not None and not raw_df.empty and "AGM" in raw_df.columns:
                                _one_agm_df = raw_df[raw_df["AGM"].astype(str).str.strip().str.upper() == sel_u].copy()
                                if "Retail Type (New/Demo)" in _one_agm_df.columns:
                                    _r_up = _one_agm_df["Retail Type (New/Demo)"].fillna("").astype(str).str.strip().str.upper()
                                    _one_agm_df = _one_agm_df[(~_r_up.str.contains("DEMO", na=False)) & (~_r_up.str.contains("CO-DEALER|CO DEALER|CODEALER", na=False, regex=True))].copy()
                                if not _one_agm_df.empty and "Invoice Date" in _one_agm_df.columns:
                                    _one_agm_df["Invoice Date"] = pd.to_datetime(_one_agm_df["Invoice Date"], errors="coerce")
                                    _one_agm_df["_ML"] = _one_agm_df["Invoice Date"].dt.strftime("%b-%Y")
                                    _ach_by_m = _one_agm_df.groupby("_ML").size().to_dict()

                            _all_m_agm = sorted(set(_tgt_by_m.keys()) | set(_ach_by_m.keys()))
                            if sel_p_months:
                                _all_m_agm = [m for m in _all_m_agm if m in set(sel_p_months)]

                            _ent_ta_rows = []
                            for m_k in _all_m_agm:
                                _t_v = float(_tgt_by_m.get(m_k, 0.0))
                                _a_v = float(_ach_by_m.get(m_k, 0))
                                _ent_ta_rows.append({"Month": m_k, "TGT": _t_v, "ACH": _a_v})
                            ent_ta = pd.DataFrame(_ent_ta_rows) if _ent_ta_rows else pd.DataFrame(columns=["Month", "TGT", "ACH"])

                            if not _one_agm_df.empty:
                                ent_sales = _one_agm_df.copy()
                                ent_sales["FSC_Clean"] = ent_sales["Sales Consultant Name"].fillna("Unknown").astype(str).str.strip() if "Sales Consultant Name" in ent_sales.columns else "Unknown"
                                ent_sales["Segment_Clean"] = ent_sales["Segment"].fillna("PV").astype(str).str.strip() if "Segment" in ent_sales.columns else "PV"
                                ent_sales["Month_Lbl"] = ent_sales["Invoice Date"].dt.strftime("%b-%Y") if "Invoice Date" in ent_sales.columns else "Unknown"
                                if "FINANCE IN/OUT" in ent_sales.columns:
                                    _fu = ent_sales["FINANCE IN/OUT"].fillna("").astype(str).str.strip().str.upper()
                                    ent_sales["Fin_InHouse"] = (_fu == "IN HOUSE").astype(int)
                                    ent_sales["Fin_OutHouse"] = (_fu == "OUT HOUSE").astype(int)
                                    ent_sales["Fin_Valid"] = (~_fu.isin(["OWN FUNDS", "LEASE", "", "NAN", "NONE"])).astype(int)
                                else:
                                    ent_sales["Fin_InHouse"] = ent_sales["Fin_OutHouse"] = ent_sales["Fin_Valid"] = 0
                                if "INSURANCE IN/OUT" in ent_sales.columns:
                                    _iu = ent_sales["INSURANCE IN/OUT"].fillna("").astype(str).str.strip().str.upper()
                                    ent_sales["Ins_InHouse"] = (_iu == "IN HOUSE").astype(int)
                                    ent_sales["Ins_OutHouse"] = (_iu == "OUT HOUSE").astype(int)
                                else:
                                    ent_sales["Ins_InHouse"] = ent_sales["Ins_OutHouse"] = 0
                                if sel_p_months:
                                    ent_sales = ent_sales[ent_sales["Month_Lbl"].isin(sel_p_months)].copy()
                        else:
                            ta_match_col = "FSC" if p_col == "FSC_Clean" else ("OUTLET" if p_col == "Outlet" else ("Segment" if p_col == "Segment_Clean" else p_col))
                            if not fsc_ta_df.empty and ta_match_col in fsc_ta_df.columns:
                                ent_ta = fsc_ta_df[fsc_ta_df[ta_match_col].astype(str).str.strip().str.upper() == sel_u].copy()
                            else:
                                ent_ta = pd.DataFrame()

                        e_tgt = float(ent_ta["TGT"].sum()) if (not ent_ta.empty and "TGT" in ent_ta.columns) else 0.0
                        e_ach = float(ent_ta["ACH"].sum()) if (not ent_ta.empty and "ACH" in ent_ta.columns) else 0.0
                        e_var = e_ach - e_tgt
                        e_ach_pct = (e_ach / e_tgt * 100.0) if e_tgt > 0 else 0.0

                        e_units = len(ent_sales)
                        e_net_mgn = float(ent_sales["FINAL MARGIN"].sum()) if (not ent_sales.empty and "FINAL MARGIN" in ent_sales.columns) else 0.0
                        e_exp_mgn = float(ent_sales["Expected Final Margin"].sum()) if (not ent_sales.empty and "Expected Final Margin" in ent_sales.columns) else 0.0
                        e_int_dsc = float(ent_sales["TOTAL INTERNAL NET DISCOUNTS"].sum()) if (not ent_sales.empty and "TOTAL INTERNAL NET DISCOUNTS" in ent_sales.columns) else 0.0
                        e_avg_mgn = (e_net_mgn / e_units) if e_units > 0 else 0.0
                        e_avg_dsc = (e_int_dsc / e_units) if e_units > 0 else 0.0

                        e_fin_ih = int(ent_sales["Fin_InHouse"].sum()) if (not ent_sales.empty and "Fin_InHouse" in ent_sales.columns) else 0
                        e_fin_oh = int(ent_sales["Fin_OutHouse"].sum()) if (not ent_sales.empty and "Fin_OutHouse" in ent_sales.columns) else 0
                        e_fin_val = int(ent_sales["Fin_Valid"].sum()) if (not ent_sales.empty and "Fin_Valid" in ent_sales.columns) else 0
                        e_fin_ih_pct = (e_fin_ih / e_fin_val * 100.0) if e_fin_val > 0 else 0.0
                        e_fin_oh_pct = (e_fin_oh / e_fin_val * 100.0) if e_fin_val > 0 else 0.0

                        e_ins_ih = int(ent_sales["Ins_InHouse"].sum()) if (not ent_sales.empty and "Ins_InHouse" in ent_sales.columns) else 0
                        e_ins_oh = int(ent_sales["Ins_OutHouse"].sum()) if (not ent_sales.empty and "Ins_OutHouse" in ent_sales.columns) else 0
                        e_ins_tot = e_ins_ih + e_ins_oh
                        e_ins_ih_pct = (e_ins_ih / e_ins_tot * 100.0) if e_ins_tot > 0 else 0.0
                        e_ins_oh_pct = (e_ins_oh / e_ins_tot * 100.0) if e_ins_tot > 0 else 0.0

                        peer_valid = p_360[p_360[p_col].apply(_is_valid_ent)]
                        peer_units = peer_valid.groupby(p_col).size().sort_values(ascending=False) if not peer_valid.empty else pd.Series(dtype=int)
                        e_rank = int(list(peer_units.index).index(sel_ent) + 1) if sel_ent in peer_units.index else "-"
                        e_peer_tot = len(peer_units)

                        with dp3:
                            st.write("")
                            ppt_360_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>360 Executive Presentation - {sel_ent}</title>
                            <style>body{{font-family:Segoe UI,Arial,sans-serif;background:#f8fafc;color:#0f172a;margin:0;padding:24px;}}
                            .slide{{background:#ffffff;border-radius:12px;padding:28px;margin-bottom:24px;box-shadow:0 4px 14px rgba(0,0,0,0.08);border-top:5px solid #1E3A8A;}}
                            h1,h2{{color:#1E3A8A;margin-top:0;}} .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px;margin:16px 0;}}
                            .card{{background:#f1f5f9;border-radius:10px;padding:14px;border-left:4px solid #2563eb;}} .val{{font-size:20px;font-weight:800;margin-top:4px;}}
                            table{{width:100%;border-collapse:collapse;margin-top:12px;font-size:13px;}} th,td{{border:1px solid #cbd5e1;padding:8px;text-align:left;}} th{{background:#1E3A8A;color:#fff;}}</style></head><body>
                            <div class="slide"><h1>Executive 360° Performance & Profitability Presentation</h1>
                            <p><b>Entity:</b> {sel_ent} ({prof_cat}) | <b>FY:</b> {sel_perf_fy} | <b>Rank:</b> #{e_rank} of {e_peer_tot}</p>
                            <div class="grid">
                            <div class="card"><div>Target vs Pure ACH</div><div class="val">{e_ach:.0f} / {e_tgt:.0f} ({e_ach_pct:.1f}%)</div></div>
                            <div class="card"><div>Final Net Margin & Avg/Car</div><div class="val">₹ {format_lakhs(e_net_mgn)} (Avg: ₹ {format_lakhs(e_avg_mgn)})</div></div>
                            <div class="card"><div>Finance In-House (Count & %)</div><div class="val">{e_fin_ih} ({e_fin_ih_pct:.1f}%) | Out: {e_fin_oh} ({e_fin_oh_pct:.1f}%)</div></div>
                            <div class="card"><div>Insurance In-House (Count & %)</div><div class="val">{e_ins_ih} ({e_ins_ih_pct:.1f}%) | Out: {e_ins_oh} ({e_ins_oh_pct:.1f}%)</div></div>
                            </div></div>
                            <div class="slide"><h2>Month-wise Target vs ONE REPORT Pure-Retail ACH</h2>
                            {ent_ta.groupby("Month", as_index=False)[["TGT", "ACH"]].sum().to_html(index=False) if not ent_ta.empty else "<p>No target rows</p>"}</div>
                            </body></html>"""
                            st.download_button(
                                "📊 Download 360° Executive PPT/HTML Presentation",
                                data=ppt_360_html.encode("utf-8"),
                                file_name=f"360_Presentation_{sel_ent.replace(' ', '_')}_{sel_perf_fy.replace(' ', '_')}.html",
                                mime="text/html", type="primary", use_container_width=True, key="dl_360_ppt_html"
                            )

                        st.markdown(f"""
                        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap:12px; margin:12px 0 16px 0;">
                            <div style="background:#ffffff; padding:14px; border-radius:10px; border-left:4px solid #1E3A8A; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                                <div style="font-size:11px; color:#64748b; font-weight:700;">🏅 SALES RANK</div>
                                <div style="font-size:22px; font-weight:800; color:#0f172a;">#{e_rank} <span style="font-size:12px; color:#64748b;">/ {e_peer_tot}</span></div>
                            </div>
                            <div style="background:#eff6ff; padding:14px; border-radius:10px; border-left:4px solid #2563eb; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                                <div style="font-size:11px; color:#1e40af; font-weight:700;">🎯 TGT vs PURE ACH</div>
                                <div style="font-size:20px; font-weight:800; color:#1e3a8a;">{format_lakhs(e_ach)} / {format_lakhs(e_tgt)}</div>
                                <div style="font-size:11px; color:#1d4ed8;">Achv: {e_ach_pct:.1f}% | Var: {e_var:+.0f}</div>
                            </div>
                            <div style="background:#f0fdf4; padding:14px; border-radius:10px; border-left:4px solid #16a34a; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                                <div style="font-size:11px; color:#166534; font-weight:700;">💵 NET MARGIN & AVG</div>
                                <div style="font-size:20px; font-weight:800; color:#14532d;">₹ {format_lakhs(e_net_mgn)}</div>
                                <div style="font-size:11px; color:#15803d;">Avg/Car: ₹ {format_lakhs(e_avg_mgn)} | Avg Disc: ₹ {format_lakhs(e_avg_dsc)}</div>
                            </div>
                            <div style="background:#fefce8; padding:14px; border-radius:10px; border-left:4px solid #ca8a04; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                                <div style="font-size:11px; color:#854d0e; font-weight:700;">🏦 FINANCE (IN / OUT)</div>
                                <div style="font-size:18px; font-weight:800; color:#713f12;">IN: {e_fin_ih} ({e_fin_ih_pct:.1f}%)</div>
                                <div style="font-size:11px; color:#92400e;">OUT: {e_fin_oh} ({e_fin_oh_pct:.1f}%)</div>
                            </div>
                            <div style="background:#faf5ff; padding:14px; border-radius:10px; border-left:4px solid #7c3aed; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                                <div style="font-size:11px; color:#5b21b6; font-weight:700;">🛡️ INSURANCE (IN / OUT)</div>
                                <div style="font-size:18px; font-weight:800; color:#4c1d95;">IN: {e_ins_ih} ({e_ins_ih_pct:.1f}%)</div>
                                <div style="font-size:11px; color:#6d28d9;">OUT: {e_ins_oh} ({e_ins_oh_pct:.1f}%)</div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                        p360_c1, p360_c2 = st.columns(2)
                        with p360_c1:
                            if not ent_sales.empty and "Model" in ent_sales.columns:
                                mod_piv_360 = ent_sales.pivot_table(index="Model", values=["Chassis No.", "Fin_InHouse", "Ins_InHouse", "FINAL MARGIN"], aggfunc={"Chassis No.": "count", "Fin_InHouse": "sum", "Ins_InHouse": "sum", "FINAL MARGIN": "sum"}, fill_value=0).reset_index().rename(columns={"Chassis No.": "Units", "Fin_InHouse": "Fin_In", "Ins_InHouse": "Ins_In", "FINAL MARGIN": "Net_Margin"})
                                mod_piv_360["Fin_In_%"] = np.where(mod_piv_360["Units"] > 0, mod_piv_360["Fin_In"] / mod_piv_360["Units"] * 100.0, 0.0)
                                mod_piv_360["Ins_In_%"] = np.where(mod_piv_360["Units"] > 0, mod_piv_360["Ins_In"] / mod_piv_360["Units"] * 100.0, 0.0)
                                st.markdown(f"#### 🧩 Model-Wise Pivot & F&I % for **{sel_ent}**")
                                st.dataframe(mod_piv_360.style.format({"Units": "{:.0f}", "Fin_In": "{:.0f}", "Fin_In_%": "{:.1f}%", "Ins_In": "{:.0f}", "Ins_In_%": "{:.1f}%", "Net_Margin": lambda x: f"₹ {format_lakhs(x)}"}), use_container_width=True)
                        with p360_c2:
                            if not ent_sales.empty and "Month_Lbl" in ent_sales.columns:
                                m_360_ch = ent_sales.groupby("Month_Lbl", as_index=False).agg(Units=("Chassis No.", "count"), Fin_In=("Fin_InHouse", "sum"), Ins_In=("Ins_InHouse", "sum"))
                                m_360_ch["Fin_In_%"] = np.where(m_360_ch["Units"] > 0, m_360_ch["Fin_In"] / m_360_ch["Units"] * 100.0, 0.0)
                                m_360_ch["Ins_In_%"] = np.where(m_360_ch["Units"] > 0, m_360_ch["Ins_In"] / m_360_ch["Units"] * 100.0, 0.0)
                                st.plotly_chart(px.bar(m_360_ch, x="Month_Lbl", y=["Units", "Fin_In", "Ins_In"], barmode="group", title=f"📊 Month-wise Volume & F&I Trend — {sel_ent}"), use_container_width=True)

                        if not ent_ta.empty:
                            st.markdown(f"#### 📅 Month-wise Target vs ONE REPORT Pure-Retail ACH for **{sel_ent}**")
                            m_ta_show = ent_ta.groupby("Month", as_index=False)[["TGT", "ACH"]].sum()
                            m_ta_show["Variance"] = m_ta_show["ACH"] - m_ta_show["TGT"]
                            m_ta_show["Achv_%"] = np.where(m_ta_show["TGT"] > 0, m_ta_show["ACH"] / m_ta_show["TGT"] * 100.0, 0.0)
                            st.dataframe(m_ta_show.style.format({"TGT": "{:.0f}", "ACH": "{:.0f}", "Variance": "{:+.0f}", "Achv_%": "{:.1f}%"}), use_container_width=True)
                        if not ent_sales.empty:
                            v_cols_360 = [c for c in ["Invoice Date", "Chassis No.", "Customer Name", "Model", "Segment_Clean", "Outlet", "FINANCE IN/OUT", "INSURANCE IN/OUT", "Expected Final Margin", "TOTAL INTERNAL NET DISCOUNTS", "FINAL MARGIN"] if c in ent_sales.columns]
                            st.dataframe(ent_sales[v_cols_360], use_container_width=True)

                with ptab3:
                    st.markdown("## 📈 Month-on-Month Performance, Side-by-Side FY Comparison & F&I Penetration")
                    st.caption("View 1 shows the unified Month-on-Month table (Target, Pure ACH, Gap %, Margins & F&I). View 2 places same calendar months side-by-side (e.g., Apr-2025 vs Apr-2026) with exact YoY Difference, Target Gap, and % Growth.")

                    m_dt1, m_dt2, m_fy_cnt = st.columns([1.2, 1.2, 1.6])
                    with m_dt1:
                        perf_man_from = st.date_input("📅 Manual From Date:", value=g_start_date, key="perf_mom_from_d")
                    with m_dt2:
                        perf_man_to = st.date_input("📅 Manual To Date:", value=g_end_date, key="perf_mom_to_d")
                    with m_fy_cnt:
                        cmp_fy_span = st.selectbox(
                            "📊 Side-by-Side FY Comparison Span:",
                            [2, 3, 4, 5],
                            index=0,
                            format_func=lambda n: f"Last {n} Financial Years (Side-by-Side)",
                            key="perf_cmp_fy_span_sel"
                        )

                    all_fys_in_range = []
                    for fy_cand in PERF_FYS:
                        try:
                            y_c = int(fy_cand.split()[1].split("-")[0])
                        except Exception:
                            continue
                        fy_start_d = pd.Timestamp(f"{y_c}-04-01").date()
                        fy_end_d = pd.Timestamp(f"{y_c+1}-03-31").date()
                        d_lo = perf_man_from if perf_man_from else fy_start_d
                        d_hi = perf_man_to if perf_man_to else fy_end_d
                        if d_lo <= fy_end_d and d_hi >= fy_start_d:
                            all_fys_in_range.append(fy_cand)
                    if not all_fys_in_range:
                        all_fys_in_range = [sel_perf_fy]

                    p_mom_base = p_base.copy()
                    if "Invoice Date" in p_mom_base.columns and perf_man_from and perf_man_to:
                        p_mom_base = p_mom_base[
                            (p_mom_base["Invoice Date"].dt.date >= perf_man_from) &
                            (p_mom_base["Invoice Date"].dt.date <= perf_man_to)
                        ].copy()
                    if sel_p_segs: p_mom_base = p_mom_base[p_mom_base["Segment_Clean"].isin(sel_p_segs)]
                    if sel_p_outs: p_mom_base = p_mom_base[p_mom_base["Outlet"].isin(sel_p_outs)]
                    if sel_p_sms: p_mom_base = p_mom_base[p_mom_base["SM"].isin(sel_p_sms)]
                    if sel_p_asms: p_mom_base = p_mom_base[p_mom_base["ASM"].isin(sel_p_asms)]
                    if sel_p_fscs: p_mom_base = p_mom_base[p_mom_base["FSC_Clean"].isin(sel_p_fscs)]
                    if sel_p_months: p_mom_base = p_mom_base[p_mom_base["Month_Lbl"].isin(sel_p_months)]

                    combined_ta_frames = []
                    for fy_r in all_fys_in_range:
                        df_ta_r = _perf_build_fsc_tgt_ach_df(fy_r, p_base)
                        if not df_ta_r.empty:
                            if sel_p_segs: df_ta_r = df_ta_r[df_ta_r["Segment"].isin(sel_p_segs)]
                            if sel_p_outs: df_ta_r = df_ta_r[df_ta_r["OUTLET"].isin(sel_p_outs)]
                            if sel_p_sms: df_ta_r = df_ta_r[df_ta_r["SM"].isin(sel_p_sms)]
                            if sel_p_asms: df_ta_r = df_ta_r[df_ta_r["ASM"].isin(sel_p_asms)]
                            if sel_p_fscs: df_ta_r = df_ta_r[df_ta_r["FSC"].isin(sel_p_fscs)]
                            if sel_p_months: df_ta_r = df_ta_r[df_ta_r["Month"].isin(sel_p_months)]
                            combined_ta_frames.append(df_ta_r)
                    fsc_ta_range_df = pd.concat(combined_ta_frames, ignore_index=True) if combined_ta_frames else pd.DataFrame(columns=["Month", "TGT", "ACH"])

                    def _build_formula_xlsx(title_txt, subtitle_txt, df_data_rows, col_specs, total_mode_map, sheet_title="Report"):
                        import openpyxl
                        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
                        from openpyxl.utils import get_column_letter

                        wb = openpyxl.Workbook()
                        ws = wb.active
                        ws.title = sheet_title[:31]

                        navy_fill = PatternFill("solid", fgColor="1E3A8A")
                        sub_fill = PatternFill("solid", fgColor="EFF6FF")
                        zebra_fill = PatternFill("solid", fgColor="F8FAFC")
                        gt_fill = PatternFill("solid", fgColor="DBEAFE")
                        thin_side = Side(style="thin", color="CBD5E1")
                        med_navy = Side(style="medium", color="1E3A8A")
                        cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
                        gt_border = Border(left=thin_side, right=thin_side, top=med_navy, bottom=med_navy)

                        max_c = len(col_specs)
                        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_c)
                        t_cell = ws.cell(row=1, column=1, value=title_txt)
                        t_cell.font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
                        t_cell.fill = navy_fill
                        t_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
                        ws.row_dimensions[1].height = 28

                        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_c)
                        s_cell = ws.cell(row=2, column=1, value=subtitle_txt)
                        s_cell.font = Font(name="Calibri", size=10, italic=True, color="1E3A8A")
                        s_cell.fill = sub_fill
                        s_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
                        ws.row_dimensions[2].height = 20

                        hdr_row = 4
                        ws.row_dimensions[hdr_row].height = 28
                        col_ltr_map = {}
                        for c_idx, sp in enumerate(col_specs, start=1):
                            ltr = get_column_letter(c_idx)
                            col_ltr_map[sp["key"]] = ltr
                            hc = ws.cell(row=hdr_row, column=c_idx, value=sp["header"])
                            hc.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
                            hc.fill = navy_fill
                            hc.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                            hc.border = cell_border

                        start_data_r = hdr_row + 1
                        for r_offset, (_, r_data) in enumerate(df_data_rows.iterrows()):
                            cur_r = start_data_r + r_offset
                            ws.row_dimensions[cur_r].height = 20
                            row_fill = zebra_fill if r_offset % 2 == 1 else PatternFill(fill_type=None)
                            for c_idx, sp in enumerate(col_specs, start=1):
                                k_name = sp["key"]
                                kind = sp.get("kind", "text")
                                cell = ws.cell(row=cur_r, column=c_idx)
                                if callable(sp.get("formula_fn")):
                                    cell.value = sp["formula_fn"](cur_r, col_ltr_map)
                                else:
                                    raw_v = r_data.get(k_name, 0)
                                    if kind == "text":
                                        cell.value = str(raw_v) if pd.notna(raw_v) else ""
                                    else:
                                        cell.value = 0.0 if pd.isna(raw_v) else float(raw_v)

                                cell.alignment = Alignment(horizontal="left" if kind == "text" else "right", vertical="center")
                                if kind == "int":
                                    cell.number_format = "#,##0;(#,##0);0"
                                elif kind == "curr":
                                    cell.number_format = "₹ #,##0;₹ -#,##0;₹ 0"
                                elif kind == "pct":
                                    cell.number_format = "0.0"

                                if row_fill.fill_type:
                                    cell.fill = row_fill
                                cell.border = cell_border
                                cell.font = Font(name="Calibri", size=10, color="0F172A")

                        end_data_r = start_data_r + len(df_data_rows) - 1
                        gt_r = end_data_r + 1
                        ws.row_dimensions[gt_r].height = 24
                        for c_idx, sp in enumerate(col_specs, start=1):
                            k_name = sp["key"]
                            kind = sp.get("kind", "text")
                            ltr = col_ltr_map[k_name]
                            g_cell = ws.cell(row=gt_r, column=c_idx)
                            t_mode = total_mode_map.get(k_name)
                            if c_idx == 1:
                                g_cell.value = "GRAND TOTAL"
                                g_cell.alignment = Alignment(horizontal="left", vertical="center")
                            elif callable(t_mode):
                                g_cell.value = t_mode(start_data_r, end_data_r, gt_r, col_ltr_map)
                                g_cell.alignment = Alignment(horizontal="right", vertical="center")
                            elif t_mode == "sum" and end_data_r >= start_data_r:
                                g_cell.value = f"=SUM({ltr}{start_data_r}:{ltr}{end_data_r})"
                                g_cell.alignment = Alignment(horizontal="right", vertical="center")
                            elif t_mode == "avg_pct" and end_data_r >= start_data_r:
                                g_cell.value = f"=AVERAGE({ltr}{start_data_r}:{ltr}{end_data_r})"
                                g_cell.alignment = Alignment(horizontal="right", vertical="center")
                            else:
                                g_cell.value = ""

                            if kind == "int":
                                g_cell.number_format = "#,##0;(#,##0);0"
                            elif kind == "curr":
                                g_cell.number_format = "₹ #,##0;₹ -#,##0;₹ 0"
                            elif kind == "pct":
                                g_cell.number_format = "0.0"

                            g_cell.font = Font(name="Calibri", size=10, bold=True, color="0F172A")
                            g_cell.fill = gt_fill
                            g_cell.border = gt_border

                        for c_idx, sp in enumerate(col_specs, start=1):
                            ltr = get_column_letter(c_idx)
                            ws.column_dimensions[ltr].width = max(len(sp["header"]) + 5, 14)
                        ws.freeze_panes = f"B{start_data_r}"

                        bio_out = io.BytesIO()
                        wb.save(bio_out)
                        return bio_out.getvalue()

                    if p_mom_base.empty and fsc_ta_range_df.empty:
                        st.info("ℹ️ No sales or target data available for the selected date range and filters.")
                    else:
                        if not p_mom_base.empty:
                            mom_s = p_mom_base.groupby("Month_Lbl", as_index=False).agg(
                                Invoice_Units=("Chassis No.", "count"),
                                Gross_Margin_AY=("MARGIN", "sum"),
                                Expected_Margin=("Expected Final Margin", "sum"),
                                Final_Net_Margin=("FINAL MARGIN", "sum"),
                                Internal_Discount=("TOTAL INTERNAL NET DISCOUNTS", "sum"),
                                Fin_InHouse=("Fin_InHouse", "sum"),
                                Fin_OutHouse=("Fin_OutHouse", "sum"),
                                Fin_Valid=("Fin_Valid", "sum"),
                                Ins_InHouse=("Ins_InHouse", "sum"),
                                Ins_OutHouse=("Ins_OutHouse", "sum"),
                            )
                        else:
                            mom_s = pd.DataFrame(columns=["Month_Lbl", "Invoice_Units", "Gross_Margin_AY", "Expected_Margin", "Final_Net_Margin", "Internal_Discount", "Fin_InHouse", "Fin_OutHouse", "Fin_Valid", "Ins_InHouse", "Ins_OutHouse"])

                        if not fsc_ta_range_df.empty:
                            mom_ta = fsc_ta_range_df.groupby("Month", as_index=False)[["TGT", "ACH"]].sum().rename(columns={"Month": "Month_Lbl", "ACH": "Pure_Retail_ACH"})
                            mom_p = pd.merge(mom_ta, mom_s, on="Month_Lbl", how="outer")
                        else:
                            mom_p = mom_s.copy()
                            mom_p["TGT"] = 0.0
                            mom_p["Pure_Retail_ACH"] = mom_p.get("Invoice_Units", 0.0)

                        for c_num_m in ["TGT", "Pure_Retail_ACH", "Invoice_Units", "Gross_Margin_AY", "Expected_Margin", "Final_Net_Margin", "Internal_Discount", "Fin_InHouse", "Fin_OutHouse", "Fin_Valid", "Ins_InHouse", "Ins_OutHouse"]:
                            if c_num_m not in mom_p.columns: mom_p[c_num_m] = 0.0
                            mom_p[c_num_m] = pd.to_numeric(mom_p[c_num_m], errors="coerce").fillna(0.0)

                        mom_p["_m_dt"] = pd.to_datetime("01-" + mom_p["Month_Lbl"].astype(str), format="%d-%b-%Y", errors="coerce")
                        mom_p = mom_p.sort_values(["_m_dt", "Month_Lbl"]).drop(columns=["_m_dt"]).reset_index(drop=True)

                        mom_p["Tgt_Gap"] = mom_p["Pure_Retail_ACH"] - mom_p["TGT"]
                        mom_p["Achv_%"] = np.where(mom_p["TGT"] > 0, mom_p["Pure_Retail_ACH"] / mom_p["TGT"] * 100.0, 0.0)
                        mom_p["Avg_Gross_AY_Car"] = np.where(mom_p["Invoice_Units"] > 0, mom_p["Gross_Margin_AY"] / mom_p["Invoice_Units"], 0.0)
                        mom_p["Avg_Net_Margin_Car"] = np.where(mom_p["Invoice_Units"] > 0, mom_p["Final_Net_Margin"] / mom_p["Invoice_Units"], 0.0)
                        mom_p["Fin_In_%"] = np.where(mom_p["Fin_Valid"] > 0, mom_p["Fin_InHouse"] / mom_p["Fin_Valid"] * 100.0, 0.0)
                        ins_den_m = mom_p["Ins_InHouse"] + mom_p["Ins_OutHouse"]
                        mom_p["Ins_In_%"] = np.where(ins_den_m > 0, mom_p["Ins_InHouse"] / ins_den_m * 100.0, 0.0)

                        end_fy_idx = PERF_FYS.index(sel_perf_fy) if sel_perf_fy in PERF_FYS else 3
                        start_fy_idx = max(end_fy_idx - cmp_fy_span + 1, 0)
                        selected_cmp_fys = PERF_FYS[start_fy_idx : end_fy_idx + 1]
                        latest_fy = selected_cmp_fys[-1]
                        prev_fy_1 = selected_cmp_fys[-2] if len(selected_cmp_fys) >= 2 else selected_cmp_fys[0]
                        earliest_fy = selected_cmp_fys[0]

                        p_cmp_sales = p_base.copy()
                        if sel_p_segs: p_cmp_sales = p_cmp_sales[p_cmp_sales["Segment_Clean"].isin(sel_p_segs)]
                        if sel_p_outs: p_cmp_sales = p_cmp_sales[p_cmp_sales["Outlet"].isin(sel_p_outs)]
                        if sel_p_sms: p_cmp_sales = p_cmp_sales[p_cmp_sales["SM"].isin(sel_p_sms)]
                        if sel_p_asms: p_cmp_sales = p_cmp_sales[p_cmp_sales["ASM"].isin(sel_p_asms)]
                        if sel_p_fscs: p_cmp_sales = p_cmp_sales[p_cmp_sales["FSC_Clean"].isin(sel_p_fscs)]

                        m_codes_12 = ["APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC", "JAN", "FEB", "MAR"]
                        multi_fy_frames = []
                        for fy_item in selected_cmp_fys:
                            try:
                                y0_i = int(fy_item.split()[1].split("-")[0])
                            except Exception:
                                y0_i = 2026
                            m_lbls_12 = [f"Apr-{y0_i}", f"May-{y0_i}", f"Jun-{y0_i}", f"Jul-{y0_i}", f"Aug-{y0_i}", f"Sep-{y0_i}", f"Oct-{y0_i}", f"Nov-{y0_i}", f"Dec-{y0_i}", f"Jan-{y0_i+1}", f"Feb-{y0_i+1}", f"Mar-{y0_i+1}"]
                            ta_i = _perf_build_fsc_tgt_ach_df(fy_item, p_base)
                            if not ta_i.empty:
                                if sel_p_segs: ta_i = ta_i[ta_i["Segment"].isin(sel_p_segs)]
                                if sel_p_outs: ta_i = ta_i[ta_i["OUTLET"].isin(sel_p_outs)]
                                if sel_p_sms: ta_i = ta_i[ta_i["SM"].isin(sel_p_sms)]
                                if sel_p_asms: ta_i = ta_i[ta_i["ASM"].isin(sel_p_asms)]
                                if sel_p_fscs: ta_i = ta_i[ta_i["FSC"].isin(sel_p_fscs)]

                            s_fy_i = p_cmp_sales.copy()
                            if not s_fy_i.empty and "Invoice Date" in s_fy_i.columns:
                                s_fy_i = s_fy_i[(s_fy_i["Invoice Date"] >= pd.Timestamp(f"{y0_i}-04-01")) & (s_fy_i["Invoice Date"] <= pd.Timestamp(f"{y0_i+1}-03-31 23:59:59"))]
                            s_m_i = s_fy_i.groupby("Month_Lbl", as_index=False).agg(
                                Units=("Chassis No.", "count"),
                                Gross_AY=("MARGIN", "sum"),
                                Net_CL=("FINAL MARGIN", "sum"),
                                Fin_In=("Fin_InHouse", "sum"),
                                Fin_Val=("Fin_Valid", "sum"),
                                Ins_In=("Ins_InHouse", "sum"),
                                Ins_Out=("Ins_OutHouse", "sum"),
                            ) if not s_fy_i.empty else pd.DataFrame(columns=["Month_Lbl", "Units", "Gross_AY", "Net_CL", "Fin_In", "Fin_Val", "Ins_In", "Ins_Out"])
                            t_m_i = ta_i.groupby("Month", as_index=False)[["TGT", "ACH"]].sum().rename(columns={"Month": "Month_Lbl"}) if not ta_i.empty else pd.DataFrame(columns=["Month_Lbl", "TGT", "ACH"])

                            rows_i = []
                            for mc3, mlf in zip(m_codes_12, m_lbls_12):
                                rs = s_m_i[s_m_i["Month_Lbl"] == mlf]
                                rt = t_m_i[t_m_i["Month_Lbl"] == mlf]
                                u_v = float(rs["Units"].sum()) if not rs.empty else 0.0
                                fi_v = float(rs["Fin_In"].sum()) if not rs.empty else 0.0
                                fv_v = float(rs["Fin_Val"].sum()) if not rs.empty else 0.0
                                ii_v = float(rs["Ins_In"].sum()) if not rs.empty else 0.0
                                io_v = float(rs["Ins_Out"].sum()) if not rs.empty else 0.0
                                iden_v = ii_v + io_v
                                rows_i.append({
                                    "Month": mc3,
                                    f"{fy_item}_Label": mlf,
                                    f"{fy_item}_TGT": float(rt["TGT"].sum()) if not rt.empty else 0.0,
                                    f"{fy_item}_ACH": float(rt["ACH"].sum()) if not rt.empty else 0.0,
                                    f"{fy_item}_Units": u_v,
                                    f"{fy_item}_Gross_AY": float(rs["Gross_AY"].sum()) if not rs.empty else 0.0,
                                    f"{fy_item}_Net_CL": float(rs["Net_CL"].sum()) if not rs.empty else 0.0,
                                    f"{fy_item}_Fin_%": (fi_v / fv_v * 100.0) if fv_v > 0 else 0.0,
                                    f"{fy_item}_Ins_%": (ii_v / iden_v * 100.0) if iden_v > 0 else 0.0,
                                })
                            multi_fy_frames.append(pd.DataFrame(rows_i).set_index("Month"))

                        multi_cmp_df = pd.concat(multi_fy_frames, axis=1).reset_index()

                        multi_cmp_df["Month_Pair"] = multi_cmp_df[f"{prev_fy_1}_Label"] + " vs " + multi_cmp_df[f"{latest_fy}_Label"]

                        multi_cmp_df["YoY_Units_Diff"] = multi_cmp_df[f"{latest_fy}_Units"] - multi_cmp_df[f"{prev_fy_1}_Units"]
                        multi_cmp_df["YoY_Units_%"] = np.where(multi_cmp_df[f"{prev_fy_1}_Units"] > 0, (multi_cmp_df["YoY_Units_Diff"] / multi_cmp_df[f"{prev_fy_1}_Units"]) * 100.0, 0.0)
                        multi_cmp_df["Span_Units_Diff"] = multi_cmp_df[f"{latest_fy}_Units"] - multi_cmp_df[f"{earliest_fy}_Units"]
                        multi_cmp_df["Span_Units_%"] = np.where(multi_cmp_df[f"{earliest_fy}_Units"] > 0, (multi_cmp_df["Span_Units_Diff"] / multi_cmp_df[f"{earliest_fy}_Units"]) * 100.0, 0.0)

                        multi_cmp_df["Latest_Tgt_Gap"] = multi_cmp_df[f"{latest_fy}_ACH"] - multi_cmp_df[f"{latest_fy}_TGT"]
                        multi_cmp_df["Latest_Achv_%"] = np.where(multi_cmp_df[f"{latest_fy}_TGT"] > 0, (multi_cmp_df[f"{latest_fy}_ACH"] / multi_cmp_df[f"{latest_fy}_TGT"]) * 100.0, 0.0)
                        multi_cmp_df["YoY_ACH_Diff"] = multi_cmp_df[f"{latest_fy}_ACH"] - multi_cmp_df[f"{prev_fy_1}_ACH"]
                        multi_cmp_df["YoY_ACH_%"] = np.where(multi_cmp_df[f"{prev_fy_1}_ACH"] > 0, (multi_cmp_df["YoY_ACH_Diff"] / multi_cmp_df[f"{prev_fy_1}_ACH"]) * 100.0, 0.0)

                        multi_cmp_df["YoY_Gross_AY_Diff"] = multi_cmp_df[f"{latest_fy}_Gross_AY"] - multi_cmp_df[f"{prev_fy_1}_Gross_AY"]
                        multi_cmp_df["YoY_Gross_AY_%"] = np.where(multi_cmp_df[f"{prev_fy_1}_Gross_AY"] != 0, (multi_cmp_df["YoY_Gross_AY_Diff"] / multi_cmp_df[f"{prev_fy_1}_Gross_AY"].abs()) * 100.0, 0.0)

                        multi_cmp_df["YoY_Net_CL_Diff"] = multi_cmp_df[f"{latest_fy}_Net_CL"] - multi_cmp_df[f"{prev_fy_1}_Net_CL"]
                        multi_cmp_df["YoY_Net_CL_%"] = np.where(multi_cmp_df[f"{prev_fy_1}_Net_CL"] != 0, (multi_cmp_df["YoY_Net_CL_Diff"] / multi_cmp_df[f"{prev_fy_1}_Net_CL"].abs()) * 100.0, 0.0)

                        multi_cmp_df["YoY_Fin_%_Diff"] = multi_cmp_df[f"{latest_fy}_Fin_%"] - multi_cmp_df[f"{prev_fy_1}_Fin_%"]
                        multi_cmp_df["YoY_Ins_%_Diff"] = multi_cmp_df[f"{latest_fy}_Ins_%"] - multi_cmp_df[f"{prev_fy_1}_Ins_%"]

                        def _color_gap_cell(val):
                            if isinstance(val, (int, float)) and not pd.isna(val):
                                if val > 0:
                                    return "color: #15803d; font-weight: 700;"
                                if val < 0:
                                    return "color: #dc2626; font-weight: 700;"
                            return ""

                        v_sub1, v_sub2 = st.tabs([
                            "📊 View 1: Month-on-Month Target, Pure ACH, Margins & F&I",
                            f"🔄 View 2: Side-by-Side Month Comparison ({prev_fy_1} vs {latest_fy} — Apr-25 vs Apr-26)"
                        ])

                        # =========================================================
                        # VIEW 1: MONTH-ON-MONTH TARGET, PURE ACH, MARGINS & F&I
                        # =========================================================
                        with v_sub1:
                            tot_tgt_m = mom_p["TGT"].sum()
                            tot_ach_m = mom_p["Pure_Retail_ACH"].sum()
                            tot_gap_m = tot_ach_m - tot_tgt_m
                            tot_achv_pct_m = (tot_ach_m / tot_tgt_m * 100.0) if tot_tgt_m > 0 else 0.0
                            tot_inv_m = mom_p["Invoice_Units"].sum()
                            tot_gross_m = mom_p["Gross_Margin_AY"].sum()
                            tot_net_m = mom_p["Final_Net_Margin"].sum()
                            tot_fin_in_m = mom_p["Fin_InHouse"].sum()
                            tot_fin_oh_m = mom_p["Fin_OutHouse"].sum()
                            tot_fin_val_m = mom_p["Fin_Valid"].sum()
                            tot_fin_pct_m = (tot_fin_in_m / tot_fin_val_m * 100.0) if tot_fin_val_m > 0 else 0.0
                            tot_ins_in_m = mom_p["Ins_InHouse"].sum()
                            tot_ins_oh_m = mom_p["Ins_OutHouse"].sum()
                            tot_ins_den_m = tot_ins_in_m + tot_ins_oh_m
                            tot_ins_pct_m = (tot_ins_in_m / tot_ins_den_m * 100.0) if tot_ins_den_m > 0 else 0.0

                            st.markdown(f"""
                            <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap:10px; margin:8px 0 14px 0;">
                                <div style="background:#eff6ff; padding:12px; border-radius:10px; border-left:4px solid #1d4ed8;">
                                    <div style="font-size:11px; color:#1e40af; font-weight:700;">🎯 TARGET VS PURE ACH</div>
                                    <div style="font-size:18px; font-weight:800; color:#1e3a8a;">{tot_ach_m:,.0f} / {tot_tgt_m:,.0f}</div>
                                    <div style="font-size:11px; color:#1d4ed8;">Gap: {tot_gap_m:+,.0f} | Achv: {tot_achv_pct_m:.1f}%</div>
                                </div>
                                <div style="background:#f8fafc; padding:12px; border-radius:10px; border-left:4px solid #4338ca;">
                                    <div style="font-size:11px; color:#3730a3; font-weight:700;">💹 GROSS MARGIN (AY)</div>
                                    <div style="font-size:18px; font-weight:800; color:#312e81;">₹ {format_lakhs(tot_gross_m)}</div>
                                    <div style="font-size:11px; color:#4338ca;">Avg/Car: ₹ {format_lakhs(tot_gross_m / tot_inv_m if tot_inv_m else 0)}</div>
                                </div>
                                <div style="background:#f0fdf4; padding:12px; border-radius:10px; border-left:4px solid #16a34a;">
                                    <div style="font-size:11px; color:#166534; font-weight:700;">💵 FINAL NET MARGIN (CL)</div>
                                    <div style="font-size:18px; font-weight:800; color:#14532d;">₹ {format_lakhs(tot_net_m)}</div>
                                    <div style="font-size:11px; color:#15803d;">Avg/Car: ₹ {format_lakhs(tot_net_m / tot_inv_m if tot_inv_m else 0)}</div>
                                </div>
                                <div style="background:#ecfeff; padding:12px; border-radius:10px; border-left:4px solid #0284c7;">
                                    <div style="font-size:11px; color:#0369a1; font-weight:700;">🏦 FINANCE IN-HOUSE</div>
                                    <div style="font-size:18px; font-weight:800; color:#0f172a;">{tot_fin_in_m:,.0f} ({tot_fin_pct_m:.1f}%)</div>
                                    <div style="font-size:11px; color:#0284c7;">Out-House: {tot_fin_oh_m:,.0f}</div>
                                </div>
                                <div style="background:#faf5ff; padding:12px; border-radius:10px; border-left:4px solid #7c3aed;">
                                    <div style="font-size:11px; color:#5b21b6; font-weight:700;">🛡️ INSURANCE IN-HOUSE</div>
                                    <div style="font-size:18px; font-weight:800; color:#4c1d95;">{tot_ins_in_m:,.0f} ({tot_ins_pct_m:.1f}%)</div>
                                    <div style="font-size:11px; color:#6d28d9;">Out-House: {tot_ins_oh_m:,.0f}</div>
                                </div>
                            </div>
                            """, unsafe_allow_html=True)

                            mom_show_cols = [
                                "Month_Lbl", "TGT", "Pure_Retail_ACH", "Tgt_Gap", "Achv_%",
                                "Invoice_Units", "Gross_Margin_AY", "Avg_Gross_AY_Car",
                                "Final_Net_Margin", "Avg_Net_Margin_Car", "Internal_Discount",
                                "Fin_InHouse", "Fin_OutHouse", "Fin_In_%",
                                "Ins_InHouse", "Ins_OutHouse", "Ins_In_%"
                            ]
                            mom_show = mom_p[mom_show_cols].copy()
                            gt_mom = pd.DataFrame([{
                                "Month_Lbl": "GRAND TOTAL",
                                "TGT": tot_tgt_m,
                                "Pure_Retail_ACH": tot_ach_m,
                                "Tgt_Gap": tot_gap_m,
                                "Achv_%": tot_achv_pct_m,
                                "Invoice_Units": tot_inv_m,
                                "Gross_Margin_AY": tot_gross_m,
                                "Avg_Gross_AY_Car": (tot_gross_m / tot_inv_m) if tot_inv_m > 0 else 0.0,
                                "Final_Net_Margin": tot_net_m,
                                "Avg_Net_Margin_Car": (tot_net_m / tot_inv_m) if tot_inv_m > 0 else 0.0,
                                "Internal_Discount": mom_p["Internal_Discount"].sum(),
                                "Fin_InHouse": tot_fin_in_m,
                                "Fin_OutHouse": tot_fin_oh_m,
                                "Fin_In_%": tot_fin_pct_m,
                                "Ins_InHouse": tot_ins_in_m,
                                "Ins_OutHouse": tot_ins_oh_m,
                                "Ins_In_%": tot_ins_pct_m,
                            }])
                            mom_show_gt = pd.concat([mom_show, gt_mom], ignore_index=True)

                            st.dataframe(
                                mom_show_gt.style.apply(lambda r: ["background-color: #1E3A8A; color: white; font-weight: bold" if str(r.get("Month_Lbl", "")) == "GRAND TOTAL" else "" for _ in r], axis=1)
                                .map(_color_gap_cell, subset=["Tgt_Gap"])
                                .format({
                                    "TGT": "{:.0f}", "Pure_Retail_ACH": "{:.0f}", "Tgt_Gap": "{:+.0f}", "Achv_%": "{:.1f}%",
                                    "Invoice_Units": "{:.0f}",
                                    "Gross_Margin_AY": lambda x: f"₹ {format_lakhs(x)}",
                                    "Avg_Gross_AY_Car": lambda x: f"₹ {format_lakhs(x)}",
                                    "Final_Net_Margin": lambda x: f"₹ {format_lakhs(x)}",
                                    "Avg_Net_Margin_Car": lambda x: f"₹ {format_lakhs(x)}",
                                    "Internal_Discount": lambda x: f"₹ {format_lakhs(x)}",
                                    "Fin_InHouse": "{:.0f}", "Fin_OutHouse": "{:.0f}", "Fin_In_%": "{:.1f}%",
                                    "Ins_InHouse": "{:.0f}", "Ins_OutHouse": "{:.0f}", "Ins_In_%": "{:.1f}%"
                                }),
                                use_container_width=True
                            )

                            t1_specs = [
                                {"key": "Month_Lbl", "header": "Month", "kind": "text"},
                                {"key": "TGT", "header": "Target (TGT)", "kind": "int"},
                                {"key": "Pure_Retail_ACH", "header": "Pure Retail ACH", "kind": "int"},
                                {"key": "Tgt_Gap", "header": "Gap (ACH - TGT)", "kind": "int", "formula_fn": lambda r, m: f"={m['Pure_Retail_ACH']}{r}-{m['TGT']}{r}"},
                                {"key": "Achv_%", "header": "Achv %", "kind": "pct", "formula_fn": lambda r, m: f"=IF({m['TGT']}{r}>0,({m['Pure_Retail_ACH']}{r}/{m['TGT']}{r})*100,0)"},
                                {"key": "Invoice_Units", "header": "Invoice Units", "kind": "int"},
                                {"key": "Gross_Margin_AY", "header": "Gross Margin (AY)", "kind": "curr"},
                                {"key": "Avg_Gross_AY_Car", "header": "Avg Gross AY / Car", "kind": "curr", "formula_fn": lambda r, m: f"=IF({m['Invoice_Units']}{r}>0,{m['Gross_Margin_AY']}{r}/{m['Invoice_Units']}{r},0)"},
                                {"key": "Final_Net_Margin", "header": "Final Net Margin (CL)", "kind": "curr"},
                                {"key": "Avg_Net_Margin_Car", "header": "Avg Net CL / Car", "kind": "curr", "formula_fn": lambda r, m: f"=IF({m['Invoice_Units']}{r}>0,{m['Final_Net_Margin']}{r}/{m['Invoice_Units']}{r},0)"},
                                {"key": "Internal_Discount", "header": "Internal Discount", "kind": "curr"},
                                {"key": "Fin_InHouse", "header": "Finance In-House", "kind": "int"},
                                {"key": "Fin_OutHouse", "header": "Finance Out-House", "kind": "int"},
                                {"key": "Fin_In_%", "header": "Finance In %", "kind": "pct", "formula_fn": lambda r, m: f"=IF(({m['Fin_InHouse']}{r}+{m['Fin_OutHouse']}{r})>0,({m['Fin_InHouse']}{r}/({m['Fin_InHouse']}{r}+{m['Fin_OutHouse']}{r}))*100,0)"},
                                {"key": "Ins_InHouse", "header": "Insurance In-House", "kind": "int"},
                                {"key": "Ins_OutHouse", "header": "Insurance Out-House", "kind": "int"},
                                {"key": "Ins_In_%", "header": "Insurance In %", "kind": "pct", "formula_fn": lambda r, m: f"=IF(({m['Ins_InHouse']}{r}+{m['Ins_OutHouse']}{r})>0,({m['Ins_InHouse']}{r}/({m['Ins_InHouse']}{r}+{m['Ins_OutHouse']}{r}))*100,0)"},
                            ]
                            t1_tot_map = {
                                "TGT": "sum", "Pure_Retail_ACH": "sum",
                                "Tgt_Gap": lambda s, e, g, m: f"={m['Pure_Retail_ACH']}{g}-{m['TGT']}{g}",
                                "Achv_%": lambda s, e, g, m: f"=IF({m['TGT']}{g}>0,({m['Pure_Retail_ACH']}{g}/{m['TGT']}{g})*100,0)",
                                "Invoice_Units": "sum", "Gross_Margin_AY": "sum",
                                "Avg_Gross_AY_Car": lambda s, e, g, m: f"=IF({m['Invoice_Units']}{g}>0,{m['Gross_Margin_AY']}{g}/{m['Invoice_Units']}{g},0)",
                                "Final_Net_Margin": "sum",
                                "Avg_Net_Margin_Car": lambda s, e, g, m: f"=IF({m['Invoice_Units']}{g}>0,{m['Final_Net_Margin']}{g}/{m['Invoice_Units']}{g},0)",
                                "Internal_Discount": "sum", "Fin_InHouse": "sum", "Fin_OutHouse": "sum",
                                "Fin_In_%": lambda s, e, g, m: f"=IF(({m['Fin_InHouse']}{g}+{m['Fin_OutHouse']}{g})>0,({m['Fin_InHouse']}{g}/({m['Fin_InHouse']}{g}+{m['Fin_OutHouse']}{g}))*100,0)",
                                "Ins_InHouse": "sum", "Ins_OutHouse": "sum",
                                "Ins_In_%": lambda s, e, g, m: f"=IF(({m['Ins_InHouse']}{g}+{m['Ins_OutHouse']}{g})>0,({m['Ins_InHouse']}{g}/({m['Ins_InHouse']}{g}+{m['Ins_OutHouse']}{g}))*100,0)",
                            }
                            t1_xlsx_bytes = _build_formula_xlsx(
                                title_txt="1. Month-on-Month Target, Pure ACH, Gap %, Margins & F&I Penetration",
                                subtitle_txt=f"AMPL Vizag | Period: {perf_man_from} to {perf_man_to} | Hub FYs: {', '.join(all_fys_in_range)}",
                                df_data_rows=mom_show,
                                col_specs=t1_specs,
                                total_mode_map=t1_tot_map,
                                sheet_title="1_MoM_Trend_FI"
                            )
                            st.download_button(
                                "📥 Download View 1 Table with Excel Formulas (.xlsx)",
                                data=t1_xlsx_bytes,
                                file_name=f"MoM_Target_ACH_Margins_FI_{perf_man_from}_to_{perf_man_to}.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                type="primary",
                                key="dl_mom_perf_xl"
                            )

                            v1_c1, v1_c2 = st.columns(2)
                            with v1_c1:
                                st.plotly_chart(px.bar(mom_p, x="Month_Lbl", y=["TGT", "Pure_Retail_ACH"], barmode="group", title="Month-wise Target vs Pure-Retail ACH"), use_container_width=True)
                            with v1_c2:
                                st.plotly_chart(px.line(mom_p, x="Month_Lbl", y=["Fin_In_%", "Ins_In_%"], markers=True, title="Month-wise Finance In-House % vs Insurance In-House %"), use_container_width=True)

                        # =========================================================
                        # VIEW 2: SIDE-BY-SIDE MONTH COMPARISON (RE-VERIFIED & CLEANED)
                        # =========================================================
                        with v_sub2:
                            st.markdown(f"#### 🔄 Side-by-Side Month Comparison (`{prev_fy_1}` vs `{latest_fy}` / `{' ➔ '.join(selected_cmp_fys)}`)")
                            st.caption("Same months placed side-by-side (e.g., Apr-2025 vs Apr-2026) with exact YoY Difference, Latest Target Gap, and % Growth.")

                            sbs_cols = ["Month_Pair"]
                            for fy_c in selected_cmp_fys:
                                sbs_cols.append(f"{fy_c}_Units")
                            sbs_cols.extend(["YoY_Units_Diff", "YoY_Units_%"])
                            if len(selected_cmp_fys) > 2:
                                sbs_cols.extend(["Span_Units_Diff", "Span_Units_%"])

                            for fy_c in selected_cmp_fys:
                                sbs_cols.append(f"{fy_c}_TGT")
                            for fy_c in selected_cmp_fys:
                                sbs_cols.append(f"{fy_c}_ACH")
                            sbs_cols.extend(["Latest_Tgt_Gap", "Latest_Achv_%", "YoY_ACH_Diff", "YoY_ACH_%"])

                            for fy_c in selected_cmp_fys:
                                sbs_cols.append(f"{fy_c}_Gross_AY")
                            sbs_cols.extend(["YoY_Gross_AY_Diff", "YoY_Gross_AY_%"])

                            for fy_c in selected_cmp_fys:
                                sbs_cols.append(f"{fy_c}_Net_CL")
                            sbs_cols.extend(["YoY_Net_CL_Diff", "YoY_Net_CL_%"])

                            for fy_c in selected_cmp_fys:
                                sbs_cols.append(f"{fy_c}_Fin_%")
                            sbs_cols.append("YoY_Fin_%_Diff")

                            for fy_c in selected_cmp_fys:
                                sbs_cols.append(f"{fy_c}_Ins_%")
                            sbs_cols.append("YoY_Ins_%_Diff")

                            sbs_df = multi_cmp_df[sbs_cols].copy()

                            gt_sbs = {"Month_Pair": "GRAND TOTAL"}
                            for col_m in sbs_cols:
                                if col_m == "Month_Pair":
                                    continue
                                if col_m == "YoY_Units_%":
                                    pu = float(sbs_df[f"{prev_fy_1}_Units"].sum())
                                    cu = float(sbs_df[f"{latest_fy}_Units"].sum())
                                    gt_sbs[col_m] = ((cu - pu) / pu * 100.0) if pu > 0 else 0.0
                                elif col_m == "Span_Units_%":
                                    eu = float(sbs_df[f"{earliest_fy}_Units"].sum())
                                    cu = float(sbs_df[f"{latest_fy}_Units"].sum())
                                    gt_sbs[col_m] = ((cu - eu) / eu * 100.0) if eu > 0 else 0.0
                                elif col_m == "Latest_Achv_%":
                                    lt = float(sbs_df[f"{latest_fy}_TGT"].sum())
                                    la = float(sbs_df[f"{latest_fy}_ACH"].sum())
                                    gt_sbs[col_m] = (la / lt * 100.0) if lt > 0 else 0.0
                                elif col_m == "YoY_ACH_%":
                                    pa = float(sbs_df[f"{prev_fy_1}_ACH"].sum())
                                    ca = float(sbs_df[f"{latest_fy}_ACH"].sum())
                                    gt_sbs[col_m] = ((ca - pa) / pa * 100.0) if pa > 0 else 0.0
                                elif col_m == "YoY_Gross_AY_%":
                                    pg = float(sbs_df[f"{prev_fy_1}_Gross_AY"].sum())
                                    cg = float(sbs_df[f"{latest_fy}_Gross_AY"].sum())
                                    gt_sbs[col_m] = ((cg - pg) / abs(pg) * 100.0) if pg != 0 else 0.0
                                elif col_m == "YoY_Net_CL_%":
                                    pn = float(sbs_df[f"{prev_fy_1}_Net_CL"].sum())
                                    cn = float(sbs_df[f"{latest_fy}_Net_CL"].sum())
                                    gt_sbs[col_m] = ((cn - pn) / abs(pn) * 100.0) if pn != 0 else 0.0
                                elif col_m.endswith("_Fin_%"):
                                    active_f = sbs_df[sbs_df[col_m] > 0][col_m]
                                    gt_sbs[col_m] = float(active_f.mean()) if not active_f.empty else 0.0
                                elif col_m.endswith("_Ins_%"):
                                    active_i = sbs_df[sbs_df[col_m] > 0][col_m]
                                    gt_sbs[col_m] = float(active_i.mean()) if not active_i.empty else 0.0
                                elif col_m == "YoY_Fin_%_Diff":
                                    gt_sbs[col_m] = float(gt_sbs.get(f"{latest_fy}_Fin_%", 0.0)) - float(gt_sbs.get(f"{prev_fy_1}_Fin_%", 0.0))
                                elif col_m == "YoY_Ins_%_Diff":
                                    gt_sbs[col_m] = float(gt_sbs.get(f"{latest_fy}_Ins_%", 0.0)) - float(gt_sbs.get(f"{prev_fy_1}_Ins_%", 0.0))
                                else:
                                    gt_sbs[col_m] = float(sbs_df[col_m].sum())

                            sbs_gt_df = pd.concat([sbs_df, pd.DataFrame([gt_sbs])], ignore_index=True)

                            fmt_sbs = {}
                            diff_highlight_cols = [c for c in sbs_cols if "Diff" in c or "Gap" in c or (c.endswith("_%") and ("YoY" in c or "Span" in c))]
                            for col_m in sbs_cols:
                                if col_m == "Month_Pair":
                                    continue
                                if "Gross_AY" in col_m or "Net_CL" in col_m:
                                    if col_m.endswith("_%"):
                                        fmt_sbs[col_m] = "{:+.1f}%"
                                    else:
                                        fmt_sbs[col_m] = lambda x: f"₹ {format_lakhs(x)}"
                                elif col_m.endswith("_%") or col_m.endswith("_%_Diff"):
                                    fmt_sbs[col_m] = "{:+.1f}%" if ("Diff" in col_m or "YoY" in col_m or "Span" in col_m) else "{:.1f}%"
                                elif "Diff" in col_m or "Gap" in col_m:
                                    fmt_sbs[col_m] = "{:+.0f}"
                                else:
                                    fmt_sbs[col_m] = "{:.0f}"

                            st.dataframe(
                                sbs_gt_df.style.apply(lambda r: ["background-color: #1E3A8A; color: white; font-weight: bold" if str(r.get("Month_Pair", "")) == "GRAND TOTAL" else "" for _ in r], axis=1)
                                .map(_color_gap_cell, subset=diff_highlight_cols)
                                .format(fmt_sbs),
                                use_container_width=True
                            )

                            t2_specs = [{"key": "Month_Pair", "header": "Month Comparison", "kind": "text"}]
                            for fy_c in selected_cmp_fys:
                                t2_specs.append({"key": f"{fy_c}_Units", "header": f"{fy_c} Units", "kind": "int"})
                            t2_specs.extend([
                                {"key": "YoY_Units_Diff", "header": "Units Diff (YoY)", "kind": "int", "formula_fn": lambda r, m, l=latest_fy, p=prev_fy_1: f"={m[f'{l}_Units']}{r}-{m[f'{p}_Units']}{r}"},
                                {"key": "YoY_Units_%", "header": "Units Growth %", "kind": "pct", "formula_fn": lambda r, m, l=latest_fy, p=prev_fy_1: f"=IF({m[f'{p}_Units']}{r}>0,(({m[f'{l}_Units']}{r}-{m[f'{p}_Units']}{r})/{m[f'{p}_Units']}{r})*100,0)"},
                            ])
                            if len(selected_cmp_fys) > 2:
                                t2_specs.extend([
                                    {"key": "Span_Units_Diff", "header": f"Units Diff ({earliest_fy}->{latest_fy})", "kind": "int", "formula_fn": lambda r, m, l=latest_fy, e0=earliest_fy: f"={m[f'{l}_Units']}{r}-{m[f'{e0}_Units']}{r}"},
                                    {"key": "Span_Units_%", "header": f"Units Growth % ({earliest_fy}->{latest_fy})", "kind": "pct", "formula_fn": lambda r, m, l=latest_fy, e0=earliest_fy: f"=IF({m[f'{e0}_Units']}{r}>0,(({m[f'{l}_Units']}{r}-{m[f'{e0}_Units']}{r})/{m[f'{e0}_Units']}{r})*100,0)"},
                                ])

                            for fy_c in selected_cmp_fys:
                                t2_specs.append({"key": f"{fy_c}_TGT", "header": f"{fy_c} TGT", "kind": "int"})
                            for fy_c in selected_cmp_fys:
                                t2_specs.append({"key": f"{fy_c}_ACH", "header": f"{fy_c} Pure ACH", "kind": "int"})
                            t2_specs.extend([
                                {"key": "Latest_Tgt_Gap", "header": f"{latest_fy} TGT Gap", "kind": "int", "formula_fn": lambda r, m, l=latest_fy: f"={m[f'{l}_ACH']}{r}-{m[f'{l}_TGT']}{r}"},
                                {"key": "Latest_Achv_%", "header": f"{latest_fy} Achv %", "kind": "pct", "formula_fn": lambda r, m, l=latest_fy: f"=IF({m[f'{l}_TGT']}{r}>0,({m[f'{l}_ACH']}{r}/{m[f'{l}_TGT']}{r})*100,0)"},
                                {"key": "YoY_ACH_Diff", "header": "Pure ACH Diff (YoY)", "kind": "int", "formula_fn": lambda r, m, l=latest_fy, p=prev_fy_1: f"={m[f'{l}_ACH']}{r}-{m[f'{p}_ACH']}{r}"},
                                {"key": "YoY_ACH_%", "header": "Pure ACH Growth %", "kind": "pct", "formula_fn": lambda r, m, l=latest_fy, p=prev_fy_1: f"=IF({m[f'{p}_ACH']}{r}>0,(({m[f'{l}_ACH']}{r}-{m[f'{p}_ACH']}{r})/{m[f'{p}_ACH']}{r})*100,0)"},
                            ])

                            for fy_c in selected_cmp_fys:
                                t2_specs.append({"key": f"{fy_c}_Gross_AY", "header": f"{fy_c} Gross AY", "kind": "curr"})
                            t2_specs.extend([
                                {"key": "YoY_Gross_AY_Diff", "header": "Gross AY Diff (YoY)", "kind": "curr", "formula_fn": lambda r, m, l=latest_fy, p=prev_fy_1: f"={m[f'{l}_Gross_AY']}{r}-{m[f'{p}_Gross_AY']}{r}"},
                                {"key": "YoY_Gross_AY_%", "header": "Gross AY Growth %", "kind": "pct", "formula_fn": lambda r, m, l=latest_fy, p=prev_fy_1: f"=IF({m[f'{p}_Gross_AY']}{r}<>0,(({m[f'{l}_Gross_AY']}{r}-{m[f'{p}_Gross_AY']}{r})/ABS({m[f'{p}_Gross_AY']}{r}))*100,0)"},
                            ])

                            for fy_c in selected_cmp_fys:
                                t2_specs.append({"key": f"{fy_c}_Net_CL", "header": f"{fy_c} Net CL", "kind": "curr"})
                            t2_specs.extend([
                                {"key": "YoY_Net_CL_Diff", "header": "Net CL Diff (YoY)", "kind": "curr", "formula_fn": lambda r, m, l=latest_fy, p=prev_fy_1: f"={m[f'{l}_Net_CL']}{r}-{m[f'{p}_Net_CL']}{r}"},
                                {"key": "YoY_Net_CL_%", "header": "Net CL Growth %", "kind": "pct", "formula_fn": lambda r, m, l=latest_fy, p=prev_fy_1: f"=IF({m[f'{p}_Net_CL']}{r}<>0,(({m[f'{l}_Net_CL']}{r}-{m[f'{p}_Net_CL']}{r})/ABS({m[f'{p}_Net_CL']}{r}))*100,0)"},
                            ])

                            for fy_c in selected_cmp_fys:
                                t2_specs.append({"key": f"{fy_c}_Fin_%", "header": f"{fy_c} Fin In %", "kind": "pct"})
                            t2_specs.append({"key": "YoY_Fin_%_Diff", "header": "Fin In % Diff", "kind": "pct", "formula_fn": lambda r, m, l=latest_fy, p=prev_fy_1: f"={m[f'{l}_Fin_%']}{r}-{m[f'{p}_Fin_%']}{r}"})

                            for fy_c in selected_cmp_fys:
                                t2_specs.append({"key": f"{fy_c}_Ins_%", "header": f"{fy_c} Ins In %", "kind": "pct"})
                            t2_specs.append({"key": "YoY_Ins_%_Diff", "header": "Ins In % Diff", "kind": "pct", "formula_fn": lambda r, m, l=latest_fy, p=prev_fy_1: f"={m[f'{l}_Ins_%']}{r}-{m[f'{p}_Ins_%']}{r}"})

                            t2_tot_map = {}
                            for sp_2 in t2_specs:
                                kn = sp_2["key"]
                                if kn == "Month_Pair":
                                    continue
                                if kn.endswith("_Fin_%") or kn.endswith("_Ins_%"):
                                    t2_tot_map[kn] = "avg_pct"
                                elif kn == "YoY_Units_Diff":
                                    t2_tot_map[kn] = lambda s, e, g, m, l=latest_fy, p=prev_fy_1: f"={m[f'{l}_Units']}{g}-{m[f'{p}_Units']}{g}"
                                elif kn == "YoY_Units_%":
                                    t2_tot_map[kn] = lambda s, e, g, m, l=latest_fy, p=prev_fy_1: f"=IF({m[f'{p}_Units']}{g}>0,(({m[f'{l}_Units']}{g}-{m[f'{p}_Units']}{g})/{m[f'{p}_Units']}{g})*100,0)"
                                elif kn == "Span_Units_Diff":
                                    t2_tot_map[kn] = lambda s, e, g, m, l=latest_fy, e0=earliest_fy: f"={m[f'{l}_Units']}{g}-{m[f'{e0}_Units']}{g}"
                                elif kn == "Span_Units_%":
                                    t2_tot_map[kn] = lambda s, e, g, m, l=latest_fy, e0=earliest_fy: f"=IF({m[f'{e0}_Units']}{g}>0,(({m[f'{l}_Units']}{g}-{m[f'{e0}_Units']}{g})/{m[f'{e0}_Units']}{g})*100,0)"
                                elif kn == "Latest_Tgt_Gap":
                                    t2_tot_map[kn] = lambda s, e, g, m, l=latest_fy: f"={m[f'{l}_ACH']}{g}-{m[f'{l}_TGT']}{g}"
                                elif kn == "Latest_Achv_%":
                                    t2_tot_map[kn] = lambda s, e, g, m, l=latest_fy: f"=IF({m[f'{l}_TGT']}{g}>0,({m[f'{l}_ACH']}{g}/{m[f'{l}_TGT']}{g})*100,0)"
                                elif kn == "YoY_ACH_Diff":
                                    t2_tot_map[kn] = lambda s, e, g, m, l=latest_fy, p=prev_fy_1: f"={m[f'{l}_ACH']}{g}-{m[f'{p}_ACH']}{g}"
                                elif kn == "YoY_ACH_%":
                                    t2_tot_map[kn] = lambda s, e, g, m, l=latest_fy, p=prev_fy_1: f"=IF({m[f'{p}_ACH']}{g}>0,(({m[f'{l}_ACH']}{g}-{m[f'{p}_ACH']}{g})/{m[f'{p}_ACH']}{g})*100,0)"
                                elif kn == "YoY_Gross_AY_Diff":
                                    t2_tot_map[kn] = lambda s, e, g, m, l=latest_fy, p=prev_fy_1: f"={m[f'{l}_Gross_AY']}{g}-{m[f'{p}_Gross_AY']}{g}"
                                elif kn == "YoY_Gross_AY_%":
                                    t2_tot_map[kn] = lambda s, e, g, m, l=latest_fy, p=prev_fy_1: f"=IF({m[f'{p}_Gross_AY']}{g}<>0,(({m[f'{l}_Gross_AY']}{g}-{m[f'{p}_Gross_AY']}{g})/ABS({m[f'{p}_Gross_AY']}{g}))*100,0)"
                                elif kn == "YoY_Net_CL_Diff":
                                    t2_tot_map[kn] = lambda s, e, g, m, l=latest_fy, p=prev_fy_1: f"={m[f'{l}_Net_CL']}{g}-{m[f'{p}_Net_CL']}{g}"
                                elif kn == "YoY_Net_CL_%":
                                    t2_tot_map[kn] = lambda s, e, g, m, l=latest_fy, p=prev_fy_1: f"=IF({m[f'{p}_Net_CL']}{g}<>0,(({m[f'{l}_Net_CL']}{g}-{m[f'{p}_Net_CL']}{g})/ABS({m[f'{p}_Net_CL']}{g}))*100,0)"
                                elif kn == "YoY_Fin_%_Diff":
                                    t2_tot_map[kn] = lambda s, e, g, m, l=latest_fy, p=prev_fy_1: f"={m[f'{l}_Fin_%']}{g}-{m[f'{p}_Fin_%']}{g}"
                                elif kn == "YoY_Ins_%_Diff":
                                    t2_tot_map[kn] = lambda s, e, g, m, l=latest_fy, p=prev_fy_1: f"={m[f'{l}_Ins_%']}{g}-{m[f'{p}_Ins_%']}{g}"
                                else:
                                    t2_tot_map[kn] = "sum"

                            t2_xlsx_bytes = _build_formula_xlsx(
                                title_txt=f"2. Side-by-Side Month Comparison ({' ➔ '.join(selected_cmp_fys)}) — Diff, Gap & % Growth",
                                subtitle_txt=f"AMPL Vizag | Span: {cmp_fy_span} FYs ({earliest_fy} to {latest_fy})",
                                df_data_rows=sbs_df,
                                col_specs=t2_specs,
                                total_mode_map=t2_tot_map,
                                sheet_title="2_Side_By_Side_FY"
                            )
                            st.download_button(
                                f"📥 Download Side-by-Side {cmp_fy_span}-FY Comparison with Excel Formulas (.xlsx)",
                                data=t2_xlsx_bytes,
                                file_name=f"Side_By_Side_{cmp_fy_span}FY_MoM_Comparison_{earliest_fy.replace(' ', '_')}_to_{latest_fy.replace(' ', '_')}.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                type="primary",
                                key="dl_multi_fy_cmp_xl"
                            )

                            v2_c1, v2_c2 = st.columns(2)
                            with v2_c1:
                                st.plotly_chart(px.bar(multi_cmp_df, x="Month_Pair", y=[f"{fy_c}_Units" for fy_c in selected_cmp_fys], barmode="group", title=f"Side-by-Side Units ({earliest_fy} ➔ {latest_fy})"), use_container_width=True)
                            with v2_c2:
                                st.plotly_chart(px.bar(multi_cmp_df, x="Month_Pair", y=[f"{fy_c}_Net_CL" for fy_c in selected_cmp_fys], barmode="group", title=f"Side-by-Side Final Net Margin CL ({earliest_fy} ➔ {latest_fy})"), use_container_width=True)

                with ptab4:
                    st.markdown("### 🛡️ Margin Leakage & Zero/Negative Margin Radar")
                    if p_filt.empty:
                        st.info("ℹ️ No sales data in current filter.")
                    else:
                        neg_p = p_filt[p_filt["FINAL MARGIN"] <= 0].sort_values("FINAL MARGIN")
                        st.markdown(f"**Zero / Negative Final Margin Vehicles:** `{len(neg_p)}` | **Total Internal Discount:** `₹ {format_lakhs(tot_p_int_dsc)}`")
                        if not neg_p.empty:
                            n_cols = [c for c in ["Invoice Date", "Chassis No.", "Customer Name", "Outlet", "Segment_Clean", "SM", "ASM", "FSC_Clean", "Model", "Expected Final Margin", "TOTAL INTERNAL NET DISCOUNTS", "FINAL MARGIN"] if c in neg_p.columns]
                            st.dataframe(neg_p[n_cols].style.format({
                                "Expected Final Margin": lambda x: f"₹ {format_lakhs(x)}",
                                "TOTAL INTERNAL NET DISCOUNTS": lambda x: f"₹ {format_lakhs(x)}",
                                "FINAL MARGIN": lambda x: f"₹ {format_lakhs(x)}"
                            }), use_container_width=True)
                        else:
                            st.success("✅ No zero or negative net margin vehicles in the selected filters.")


        # ==========================================
        # 6. COMPLIANCE & RTO TRACKER (PRO COMMAND CENTER + SAFE EXCEL SYNC)
        # ==========================================
        elif selected_tab == "Compliance & RTO Tracker":
            st.header("🚦 Compliance, TR, PR & HSRP Tracker — Executive Command Center")
            st.info("💡 Answer any RTO/Compliance query instantly, search any Chassis for live TR/PR status, and update TR/PR details with 100% Safe Auto-Save directly to both SQL & Original Excel files!")

            # --- DATE FORMATTER HELPER (30-Oct-2026 & Oct-26) ---
            def format_rto_date_val(val, is_mgf=False):
                if val is None or pd.isna(val):
                    return ""
                s_val = str(val).strip()
                if s_val.lower() in ['', 'nan', 'none', 'nat', 'null']:
                    return ""
                dt = pd.to_datetime(s_val, errors='coerce')
                if pd.notna(dt):
                    return dt.strftime('%b-%y') if is_mgf else dt.strftime('%d-%b-%Y')
                return s_val

            # --- FAST & SAFE EXCEL + SQL TWO-WAY UPDATER (ZERO DISTURBANCE TO OTHER COLUMNS/FORMULAS) ---
            def update_rto_in_sql_and_excel(updates_by_chassis):
                """
                updates_by_chassis: dict of { 'CHASSIS_NO': {'PR Number': '...', 'TR Number': '...', ...} }
                Fast single-row SQLite UPDATE + Cell-by-Cell openpyxl Excel update with exact Date Formatting.
                """
                import openpyxl
                updated_excel_files = []
                try:
                    # 1. Fast Single-Row Update in SQLite Database
                    conn = sqlite3.connect(DB_NAME)
                    cursor = conn.cursor()

                    for ch_no, col_dict in updates_by_chassis.items():
                        ch_clean = str(ch_no).strip().upper()
                        mask_ch = raw_df['Chassis No.'].astype(str).str.strip().str.upper() == ch_clean
                        set_clauses = []
                        sql_params = []

                        for col_name, new_val in col_dict.items():
                            # Enforce Exact Date Formats (30-Oct-2026 & Oct-26)
                            if col_name in ["PR REGISTRATION DATE", "TR Date", "PR Ordered Date"]:
                                new_val = format_rto_date_val(new_val, is_mgf=False)
                                col_dict[col_name] = new_val
                            elif col_name == "MGF DATE":
                                new_val = format_rto_date_val(new_val, is_mgf=True)
                                col_dict[col_name] = new_val
                            elif (
                                pd.api.types.is_numeric_dtype(raw_df.get(col_name, pd.Series(dtype='object')))
                                or col_name in ["TR Amount", "PR Ordered Amount"]
                            ):
                                clean_val = str(new_val).strip().replace(",", "").replace("₹", "")
                                if clean_val in ["", "nan", "None", "NULL"]:
                                    new_val = np.nan
                                else:
                                    try:
                                        new_val = float(clean_val)
                                    except ValueError:
                                        raise ValueError(
                                            f"{col_name} must contain a valid number. Received: {new_val}"
                                        )
                                col_dict[col_name] = new_val

                            if col_name not in raw_df.columns:
                                raw_df[col_name] = None
                                cursor.execute(f'ALTER TABLE sales_data ADD COLUMN "{col_name}" TEXT')

                            if mask_ch.any():
                                raw_df.loc[mask_ch, col_name] = new_val

                            set_clauses.append(f'"{col_name}" = ?')
                            sql_params.append("" if pd.isna(new_val) or new_val is None else str(new_val))

                        if set_clauses:
                            sql_params.append(ch_clean)
                            cursor.execute(
                                f'UPDATE sales_data SET {", ".join(set_clauses)} WHERE UPPER(TRIM("Chassis No.")) = ?',
                                sql_params
                            )

                    conn.commit()
                    conn.close()

                    # 2. Safely Update Original Excel File(s) Cell-by-Cell using openpyxl
                    all_xl_files = [f for f in os.listdir(REPORTS_FOLDER) if f.endswith('.xlsx') and not f.startswith('~')]
                    target_chassis_set = {str(k).strip().upper(): v for k, v in updates_by_chassis.items()}
                    remaining_chassis = set(target_chassis_set.keys())

                    for xl_file in all_xl_files:
                        if not remaining_chassis:
                            break
                        xl_path = os.path.join(REPORTS_FOLDER, xl_file)
                        try:
                            wb = openpyxl.load_workbook(xl_path)
                            if SHEET_NAME not in wb.sheetnames:
                                wb.close()
                                continue
                            ws = wb[SHEET_NAME]

                            # Map header names in Row 1 to column indices (1-based)
                            header_map = {}
                            for col_idx in range(1, ws.max_column + 1):
                                h_val = ws.cell(row=1, column=col_idx).value
                                if h_val is not None:
                                    header_map[str(h_val).strip()] = col_idx

                            if 'Chassis No.' not in header_map:
                                wb.close()
                                continue

                            chassis_col_idx = header_map['Chassis No.']
                            file_modified = False

                            # Scan rows to find matching Chassis No.
                            for row_idx in range(2, ws.max_row + 1):
                                cell_ch = ws.cell(row=row_idx, column=chassis_col_idx).value
                                if cell_ch is not None:
                                    cell_ch_clean = str(cell_ch).strip().upper()
                                    if cell_ch_clean in target_chassis_set:
                                        col_updates = target_chassis_set[cell_ch_clean]
                                        for c_name, c_val in col_updates.items():
                                            c_name_clean = str(c_name).strip()
                                            if c_name_clean not in header_map:
                                                new_c_idx = ws.max_column + 1
                                                ws.cell(row=1, column=new_c_idx, value=c_name_clean)
                                                header_map[c_name_clean] = new_c_idx
                                            target_c_idx = header_map[c_name_clean]
                                            cell = ws.cell(row=row_idx, column=target_c_idx)
                                            cell.value = None if pd.isna(c_val) else c_val
                                            if c_name_clean in ["PR REGISTRATION DATE", "TR Date", "PR Ordered Date", "MGF DATE"]:
                                                cell.number_format = '@'
                                        file_modified = True
                                        remaining_chassis.discard(cell_ch_clean)
                                        if not remaining_chassis:
                                            break

                            if file_modified:
                                wb.save(xl_path)
                                updated_excel_files.append(xl_file)
                            wb.close()
                        except PermissionError:
                            st.error(f"⚠️ Permission Denied: '{xl_file}' is currently open in Microsoft Excel! Please close the Excel file and click Save again so changes can write to Excel.")
                            return False, updated_excel_files
                        except Exception as ex_xl:
                            st.warning(f"⚠️ Could not update Excel file '{xl_file}': {ex_xl}")

                    st.cache_data.clear()
                    return True, updated_excel_files
                except Exception as e:
                    st.error(f"❌ Error during RTO Save: {e}")
                    return False, updated_excel_files

            # --- PREPARE & NORMALIZE RTO DATAFRAME ---
            rto_df = df.copy()
            rto_tr_cols = ["TR Date", "TR Number", "Application Number", "RTA NAME", "TR Amount"]
            rto_pr_cols = ["PR Number", "PR REGISTRATION DATE", "MGF DATE", "FUEL", "VEHICLE CLASS", "PR Ordered Date", "PR Ordered Status", "PR Ordered Amount", "PR STATUS REMARKS"]
            for col in rto_tr_cols + rto_pr_cols:
                if col not in rto_df.columns:
                    rto_df[col] = ""

            rto_df['TR Amount'] = pd.to_numeric(rto_df['TR Amount'], errors='coerce').fillna(0.0)
            rto_df['PR Ordered Amount'] = pd.to_numeric(rto_df['PR Ordered Amount'], errors='coerce').fillna(0.0)

            # Detect Retail Type column dynamically
            ret_col_rto = 'Retail Type (New/Demo)' if 'Retail Type (New/Demo)' in rto_df.columns else ('Source' if 'Source' in rto_df.columns else None)

            # Parse TR Date & PR REGISTRATION DATE cleanly for filtering & display
            rto_df['TR_Date_Parsed'] = pd.to_datetime(rto_df['TR Date'], errors='coerce')
            rto_df['PR_Reg_Date_Parsed'] = pd.to_datetime(rto_df['PR REGISTRATION DATE'], errors='coerce')

            rto_df['TR_Date_Filter_Str'] = np.where(
                rto_df['TR_Date_Parsed'].notna(),
                rto_df['TR_Date_Parsed'].dt.strftime('%d-%b-%Y'),
                rto_df['TR Date'].fillna('').astype(str).str.strip().replace({'': 'Missing / Blank', 'nan': 'Missing / Blank', 'None': 'Missing / Blank', 'NaT': 'Missing / Blank'})
            )
            rto_df['PR_Reg_Date_Filter_Str'] = np.where(
                rto_df['PR_Reg_Date_Parsed'].notna(),
                rto_df['PR_Reg_Date_Parsed'].dt.strftime('%d-%b-%Y'),
                rto_df['PR REGISTRATION DATE'].fillna('').astype(str).str.strip().replace({'': 'Missing / Blank', 'nan': 'Missing / Blank', 'None': 'Missing / Blank', 'NaT': 'Missing / Blank'})
            )

            def is_valid_reg_value(series):
                s_clean = series.fillna('').astype(str).str.strip().str.upper()
                invalid_tokens = {'', 'NAN', 'NONE', 'NULL', '0', '0.0', 'NA', 'N/A', 'PENDING', 'NO', '-'}
                return ~s_clean.isin(invalid_tokens)

            rto_df['TR_Status'] = np.where(is_valid_reg_value(rto_df['TR Number']), "TR Issued", "TR Pending")
            rto_df['PR_Status'] = np.where(is_valid_reg_value(rto_df['PR Number']), "PR Registered", "PR Pending")

            rto_df['HSRP_Plate_Status'] = rto_df['PR Ordered Status'].fillna('').astype(str).str.strip()
            rto_df['HSRP_Plate_Status'] = np.where(
                rto_df['HSRP_Plate_Status'].str.upper().isin(['', 'NAN', 'NONE', 'NULL']),
                np.where(rto_df['PR_Status'] == "PR Registered", "PR Done (Status Unset)", "Pending Order"),
                rto_df['HSRP_Plate_Status']
            )

            if 'Invoice Date' in rto_df.columns:
                rto_df['Days_Since_Invoice'] = (pd.to_datetime('today') - rto_df['Invoice Date']).dt.days.fillna(0).astype(int)
                rto_df['Invoice_Month'] = rto_df['Invoice Date'].dt.strftime('%Y-%m (%b)')
            else:
                rto_df['Days_Since_Invoice'] = 0
                rto_df['Invoice_Month'] = "Unknown"

            aging_bins = [-9999, 7, 15, 30, 60, 999999]
            aging_labels = ['0-7 Days (Fresh)', '8-15 Days (Normal)', '16-30 Days (Follow-up)', '31-60 Days (High Risk)', '60+ Days (Critical Penalty)']
            rto_df['RTO_Aging_Bucket'] = pd.cut(rto_df['Days_Since_Invoice'], bins=aging_bins, labels=aging_labels).astype(str)

            # --- 1. UNIVERSAL SLICER & MULTI-FILTER BAR ---
            with st.expander("🔍 Universal RTO Multi-Filter Bar (Slice by Outlet, Segment, Retail Type, RTA Office, Consultant, TR/PR Status, TR Date, PR Registration Date, Aging Bucket)", expanded=True):
                rc1, rc2, rc3, rc4 = st.columns(4)
                with rc1:
                    rf_seg = st.multiselect("🚗 Segment:", sorted(rto_df['Segment'].dropna().astype(str).unique()) if 'Segment' in rto_df.columns else [], key="rf_seg")
                    rf_tr = st.multiselect("🪪 TR Status:", ["TR Issued", "TR Pending"], key="rf_tr")
                    rf_tr_dates = st.multiselect("📅 TR Date (Select Dates):", sorted(rto_df['TR_Date_Filter_Str'].dropna().astype(str).unique()), key="rf_tr_dates")
                with rc2:
                    rf_out = st.multiselect("🏢 Outlet:", sorted(rto_df['Outlet'].dropna().astype(str).unique()) if 'Outlet' in rto_df.columns else [], key="rf_out")
                    rf_pr = st.multiselect("🔢 PR Status:", ["PR Registered", "PR Pending"], key="rf_pr")
                    rf_pr_dates = st.multiselect("📅 PR REGISTRATION DATE (Select Dates):", sorted(rto_df['PR_Reg_Date_Filter_Str'].dropna().astype(str).unique()), key="rf_pr_dates")
                with rc3:
                    rf_rta = st.multiselect("🏛️ RTA Office (RTA NAME):", sorted([x for x in rto_df['RTA NAME'].dropna().astype(str).unique() if x.strip() not in ['', 'nan', 'None']]), key="rf_rta")
                    rf_age = st.multiselect("⏳ Aging Bucket:", aging_labels, key="rf_age")
                    rf_ret = st.multiselect("🏷️ Retail Type:", sorted(rto_df[ret_col_rto].dropna().astype(str).unique()) if ret_col_rto else [], key="rf_ret")
                with rc4:
                    rf_fsc = st.multiselect("👨‍💼 Sales Consultant:", sorted(rto_df['Sales Consultant Name'].dropna().astype(str).unique()) if 'Sales Consultant Name' in rto_df.columns else [], key="rf_fsc")
                    rf_mon = st.multiselect("📅 Invoice Month:", sorted(rto_df['Invoice_Month'].dropna().astype(str).unique()), key="rf_mon")

                dr_col1, dr_col2 = st.columns(2)
                with dr_col1:
                    use_tr_range = st.checkbox("📆 Filter by TR Date Range (From ➔ To)", value=False, key="chk_tr_rng")
                    if use_tr_range:
                        valid_tr_dts = rto_df['TR_Date_Parsed'].dropna()
                        min_tr_d = valid_tr_dts.min().date() if not valid_tr_dts.empty else g_start_date
                        max_tr_d = valid_tr_dts.max().date() if not valid_tr_dts.empty else g_end_date
                        tr_d1, tr_d2 = st.columns(2)
                        tr_start_d = tr_d1.date_input("TR From Date:", value=min_tr_d, key="tr_from_d")
                        tr_end_d = tr_d2.date_input("TR To Date:", value=max_tr_d, key="tr_to_d")
                with dr_col2:
                    use_pr_range = st.checkbox("📆 Filter by PR REGISTRATION DATE Range (From ➔ To)", value=False, key="chk_pr_rng")
                    if use_pr_range:
                        valid_pr_dts = rto_df['PR_Reg_Date_Parsed'].dropna()
                        min_pr_d = valid_pr_dts.min().date() if not valid_pr_dts.empty else g_start_date
                        max_pr_d = valid_pr_dts.max().date() if not valid_pr_dts.empty else g_end_date
                        pr_d1, pr_d2 = st.columns(2)
                        pr_start_d = pr_d1.date_input("PR Reg From Date:", value=min_pr_d, key="pr_from_d")
                        pr_end_d = pr_d2.date_input("PR Reg To Date:", value=max_pr_d, key="pr_to_d")

                if rf_seg: rto_df = rto_df[rto_df['Segment'].astype(str).isin(rf_seg)]
                if rf_out: rto_df = rto_df[rto_df['Outlet'].astype(str).isin(rf_out)]
                if rf_rta: rto_df = rto_df[rto_df['RTA NAME'].astype(str).isin(rf_rta)]
                if rf_fsc: rto_df = rto_df[rto_df['Sales Consultant Name'].astype(str).isin(rf_fsc)]
                if rf_tr: rto_df = rto_df[rto_df['TR_Status'].isin(rf_tr)]
                if rf_pr: rto_df = rto_df[rto_df['PR_Status'].isin(rf_pr)]
                if rf_age: rto_df = rto_df[rto_df['RTO_Aging_Bucket'].isin(rf_age)]
                if rf_ret and ret_col_rto: rto_df = rto_df[rto_df[ret_col_rto].astype(str).isin(rf_ret)]
                if rf_mon: rto_df = rto_df[rto_df['Invoice_Month'].isin(rf_mon)]
                if rf_tr_dates: rto_df = rto_df[rto_df['TR_Date_Filter_Str'].isin(rf_tr_dates)]
                if rf_pr_dates: rto_df = rto_df[rto_df['PR_Reg_Date_Filter_Str'].isin(rf_pr_dates)]
                if use_tr_range:
                    rto_df = rto_df[rto_df['TR_Date_Parsed'].notna() & (rto_df['TR_Date_Parsed'].dt.date >= tr_start_d) & (rto_df['TR_Date_Parsed'].dt.date <= tr_end_d)]
                if use_pr_range:
                    rto_df = rto_df[rto_df['PR_Reg_Date_Parsed'].notna() & (rto_df['PR_Reg_Date_Parsed'].dt.date >= pr_start_d) & (rto_df['PR_Reg_Date_Parsed'].dt.date <= pr_end_d)]

            # --- 2. EXECUTIVE RTO KPI RIBBON ---
            tot_rto_cars = len(rto_df)
            tr_done_cnt = int((rto_df['TR_Status'] == "TR Issued").sum())
            tr_pend_cnt = int((rto_df['TR_Status'] == "TR Pending").sum())
            tr_done_pct = (tr_done_cnt / tot_rto_cars * 100) if tot_rto_cars > 0 else 0.0

            pr_done_cnt = int((rto_df['PR_Status'] == "PR Registered").sum())
            pr_pend_cnt = int((rto_df['PR_Status'] == "PR Pending").sum())
            pr_done_pct = (pr_done_cnt / tot_rto_cars * 100) if tot_rto_cars > 0 else 0.0

            tr_done_pr_pend = int(((rto_df['TR_Status'] == "TR Issued") & (rto_df['PR_Status'] == "PR Pending")).sum())
            high_risk_pr_cnt = int(((rto_df['PR_Status'] == "PR Pending") & (rto_df['Days_Since_Invoice'] > 30)).sum())
            crit_risk_pr_cnt = int(((rto_df['PR_Status'] == "PR Pending") & (rto_df['Days_Since_Invoice'] > 60)).sum())

            tot_tr_amt = rto_df['TR Amount'].sum()
            tot_pr_amt = rto_df['PR Ordered Amount'].sum()

            rto_kpi_ribbon = f"""
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin-bottom: 18px;">
                <div style="background:#ffffff; padding:14px; border-radius:10px; border-left:4px solid #1E3A8A; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#64748b; font-weight:700; text-transform:uppercase;">🚘 Total Vehicles</div>
                    <div style="font-size:24px; font-weight:800; color:#0f172a; margin-top:4px;">{format_lakhs(tot_rto_cars)}</div>
                    <div style="font-size:11px; color:#475569;">Filtered Selection</div>
                </div>
                <div style="background:#f0fdf4; padding:14px; border-radius:10px; border-left:4px solid #16a34a; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#15803d; font-weight:700; text-transform:uppercase;">🟢 TR Issued</div>
                    <div style="font-size:22px; font-weight:800; color:#14532d; margin-top:4px;">{format_lakhs(tr_done_cnt)} <span style="font-size:13px;">({tr_done_pct:.1f}%)</span></div>
                    <div style="font-size:11px; color:#166534;">TR Amt: ₹ {format_lakhs(tot_tr_amt)}</div>
                </div>
                <div style="background:#fff7ed; padding:14px; border-radius:10px; border-left:4px solid #f97316; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#c2410c; font-weight:700; text-transform:uppercase;">🟠 TR Pending</div>
                    <div style="font-size:24px; font-weight:800; color:#9a3412; margin-top:4px;">{format_lakhs(tr_pend_cnt)}</div>
                    <div style="font-size:11px; color:#c2410c;">Immediate TR Action</div>
                </div>
                <div style="background:#eff6ff; padding:14px; border-radius:10px; border-left:4px solid #2563eb; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#1d4ed8; font-weight:700; text-transform:uppercase;">✅ PR Registered</div>
                    <div style="font-size:22px; font-weight:800; color:#1e3a8a; margin-top:4px;">{format_lakhs(pr_done_cnt)} <span style="font-size:13px;">({pr_done_pct:.1f}%)</span></div>
                    <div style="font-size:11px; color:#1e40af;">PR Amt: ₹ {format_lakhs(tot_pr_amt)}</div>
                </div>
                <div style="background:#fef2f2; padding:14px; border-radius:10px; border-left:4px solid #ef4444; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#b91c1c; font-weight:700; text-transform:uppercase;">🔴 PR Pending (Total)</div>
                    <div style="font-size:24px; font-weight:800; color:#7f1d1d; margin-top:4px;">{format_lakhs(pr_pend_cnt)}</div>
                    <div style="font-size:11px; color:#991b1b;">TR Done but PR Pend: {format_lakhs(tr_done_pr_pend)}</div>
                </div>
                <div style="background:#450a0a; padding:14px; border-radius:10px; border-left:4px solid #f87171; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#fecaca; font-weight:700; text-transform:uppercase;">🚨 Overdue PR (>30 Days)</div>
                    <div style="font-size:24px; font-weight:800; color:#ffffff; margin-top:4px;">{format_lakhs(high_risk_pr_cnt)}</div>
                    <div style="font-size:11px; color:#fca5a5;">Critical (60+ Days): {format_lakhs(crit_risk_pr_cnt)}</div>
                </div>
            </div>
            """
            st.markdown(rto_kpi_ribbon, unsafe_allow_html=True)

            # --- 3. FIVE SPECIALIZED RTO COMMAND SUB-TABS ---
            rto_t1, rto_t2, rto_t3, rto_t4, rto_t5 = st.tabs([
                "🔍 1. Instant Chassis Lookup & Live TR/PR Updater (Auto-Saves to Excel)",
                "⚡ 2. Bulk Pending PR & TR Quick-Update Sheet",
                "📊 3. Dynamic RTO Reports (Outlet / RTA / Consultant / Segment / Month)",
                "⏳ 4. Aging Radar & Escalation Tracker",
                "📥 5. Complete RTO Audit Ledger & Multi-Sheet Workbook"
            ])

            # =========================================================================
            # SUB-TAB 1: INSTANT CHASSIS LOOKUP & SINGLE-VEHICLE LIVE UPDATER
            # =========================================================================
            with rto_t1:
                st.subheader("🔍 Search Any Vehicle (Chassis / Customer / TR No / PR No) & Update Live")
                st.write("Search any vehicle below to immediately see whether **TR Number** and **PR Number** have arrived, view full registration details, and update missing TR/PR info directly into **both SQL and your Original Excel file**.")

                sc_col1, sc_col2 = st.columns([1.2, 2.8])
                with sc_col1:
                    rto_search_by = st.selectbox("Search Vehicle By:", [
                        "Chassis No. (Last 5 / 8 / Full)",
                        "Customer Name",
                        "TR Number",
                        "PR Number",
                        "Application Number",
                        "Invoice No."
                    ])
                with sc_col2:
                    rto_search_q = st.text_input("🔎 Enter Search Value (e.g., last 6 digits of Chassis or Customer Name):", key="rto_single_q").strip()

                if rto_search_q:
                    col_map_search = {
                        "Chassis No. (Last 5 / 8 / Full)": "Chassis No.",
                        "Customer Name": "Customer Name",
                        "TR Number": "TR Number",
                        "PR Number": "PR Number",
                        "Application Number": "Application Number",
                        "Invoice No.": "Invoice No."
                    }
                    s_col_name = col_map_search.get(rto_search_by, "Chassis No.")
                    if s_col_name in raw_df.columns:
                        s_matches = raw_df[raw_df[s_col_name].astype(str).str.contains(rto_search_q, case=False, na=False)].copy()
                    else:
                        s_matches = raw_df[raw_df.astype(str).apply(lambda x: x.str.contains(rto_search_q, case=False, na=False)).any(axis=1)].copy()

                    if s_matches.empty:
                        st.warning(f"⚠️ No vehicle found matching `{rto_search_q}` in `{rto_search_by}`.")
                    else:
                        st.success(f"✅ Found **{len(s_matches)}** matching vehicle(s).")
                        if len(s_matches) > 1:
                            s_matches['Select_Label'] = (
                                s_matches['Chassis No.'].astype(str) + " | " +
                                s_matches.get('Customer Name', pd.Series(['']*len(s_matches))).astype(str) + " | " +
                                s_matches.get('Model', pd.Series(['']*len(s_matches))).astype(str) + " | " +
                                s_matches.get('Outlet', pd.Series(['']*len(s_matches))).astype(str)
                            )
                            chosen_label = st.selectbox("Select Exact Vehicle to View / Update:", s_matches['Select_Label'].tolist())
                            sel_row = s_matches[s_matches['Select_Label'] == chosen_label].iloc[0]
                        else:
                            sel_row = s_matches.iloc[0]

                        sel_chassis = str(sel_row.get('Chassis No.', '')).strip()
                        sel_engine = str(sel_row.get('Engine No', '')).strip()
                        sel_cust = str(sel_row.get('Customer Name', 'Unknown')).strip()
                        sel_mod = str(sel_row.get('Model', 'Unknown')).strip()
                        sel_var = str(sel_row.get('Variant', '')).strip()
                        sel_out = str(sel_row.get('Outlet', 'Unknown')).strip()
                        sel_fsc = str(sel_row.get('Sales Consultant Name', 'Unknown')).strip()
                        sel_inv_dt = pd.to_datetime(sel_row.get('Invoice Date'), errors='coerce')
                        sel_inv_str = sel_inv_dt.strftime('%d-%b-%Y') if pd.notna(sel_inv_dt) else "N/A"
                        sel_days = int((pd.to_datetime('today') - sel_inv_dt).days) if pd.notna(sel_inv_dt) else 0

                        cur_tr_no = str(sel_row.get('TR Number', '') if pd.notna(sel_row.get('TR Number')) else '').strip()
                        cur_pr_no = str(sel_row.get('PR Number', '') if pd.notna(sel_row.get('PR Number')) else '').strip()

                        tr_is_done = cur_tr_no.upper() not in ['', 'NAN', 'NONE', 'NULL', '0', '0.0', 'PENDING', 'NA', 'N/A', '-']
                        pr_is_done = cur_pr_no.upper() not in ['', 'NAN', 'NONE', 'NULL', '0', '0.0', 'PENDING', 'NA', 'N/A', '-']

                        tr_badge_bg = "#dcfce7" if tr_is_done else "#ffedd5"
                        tr_badge_bd = "#16a34a" if tr_is_done else "#ea580c"
                        tr_badge_tx = "#14532d" if tr_is_done else "#9a3412"
                        tr_status_label = f"🟢 TR ISSUED: {cur_tr_no}" if tr_is_done else "🔴 TR NUMBER PENDING"

                        pr_badge_bg = "#dbeafe" if pr_is_done else "#fee2e2"
                        pr_badge_bd = "#2563eb" if pr_is_done else "#dc2626"
                        pr_badge_tx = "#1e3a8a" if pr_is_done else "#7f1d1d"
                        pr_status_label = f"🟢 PR REGISTERED: {cur_pr_no}" if pr_is_done else f"🔴 PR NUMBER PENDING ({sel_days} Days since Invoice)"

                        # Formatted Dates for Banner Display (30-Oct-2026 & Oct-26)
                        disp_tr_dt = format_rto_date_val(sel_row.get('TR Date'), is_mgf=False) or "N/A"
                        disp_pr_dt = format_rto_date_val(sel_row.get('PR REGISTRATION DATE'), is_mgf=False) or "N/A"
                        disp_pr_ord_dt = format_rto_date_val(sel_row.get('PR Ordered Date'), is_mgf=False) or "N/A"
                        disp_mgf_dt = format_rto_date_val(sel_row.get('MGF DATE'), is_mgf=True) or "N/A"

                        # Instant Status Banner
                        st.markdown(f"""
                        <div style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:12px; padding:16px; margin:12px 0;">
                            <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:10px; border-bottom:1px solid #e2e8f0; padding-bottom:10px; margin-bottom:12px;">
                                <div>
                                    <span style="font-size:12px; color:#64748b; font-weight:700;">CHASSIS NO:</span>
                                    <span style="font-size:18px; color:#0f172a; font-weight:800; font-family:monospace; margin-left:6px;">{sel_chassis}</span>
                                    <span style="font-size:12px; color:#64748b; font-weight:700; margin-left:14px;">ENGINE NO:</span>
                                    <span style="font-size:16px; color:#dc2626; font-weight:800; font-family:monospace; margin-left:5px;">{sel_engine}</span>
                                    <span style="margin-left:14px; font-size:13px; color:#334155;">👤 <b>{sel_cust}</b> | 🚙 {sel_mod} ({sel_var}) | 🏢 {sel_out} | 👨‍💼 {sel_fsc} | 📅 Inv: {sel_inv_str}</span>
                                </div>
                            </div>
                            <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap:14px;">
                                <div style="background:{tr_badge_bg}; border:2px solid {tr_badge_bd}; border-radius:10px; padding:12px;">
                                    <div style="font-size:11px; font-weight:700; color:{tr_badge_tx}; text-transform:uppercase;">Temporary Registration (TR) Status</div>
                                    <div style="font-size:18px; font-weight:800; color:{tr_badge_tx}; margin-top:4px;">{tr_status_label}</div>
                                    <div style="font-size:12px; color:{tr_badge_tx}; margin-top:4px;">TR Date: <b>{disp_tr_dt}</b> | RTA: <b>{sel_row.get('RTA NAME', 'N/A')}</b> | App No: <b>{sel_row.get('Application Number', 'N/A')}</b></div>
                                </div>
                                <div style="background:{pr_badge_bg}; border:2px solid {pr_badge_bd}; border-radius:10px; padding:12px;">
                                    <div style="font-size:11px; font-weight:700; color:{pr_badge_tx}; text-transform:uppercase;">Permanent Registration (PR) & HSRP Status</div>
                                    <div style="font-size:18px; font-weight:800; color:{pr_badge_tx}; margin-top:4px;">{pr_status_label}</div>
                                    <div style="font-size:12px; color:{pr_badge_tx}; margin-top:4px;">
                                        PR REGISTRATION DATE: <b>{disp_pr_dt}</b> | PR Ordered Date: <b>{disp_pr_ord_dt}</b> | MGF DATE: <b>{disp_mgf_dt}</b><br>
                                        Plate Status: <b>{sel_row.get('PR Ordered Status', 'N/A')}</b> | Remarks: <b>{sel_row.get('PR STATUS REMARKS', 'N/A')}</b>
                                    </div>
                                </div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                        # Live Edit Form for TR & PR Details
                        st.markdown("#### 📝 Update TR, PR & HSRP Details (Auto-Syncs to SQL Database & Original Excel File)")
                        with st.form(key=f"rto_live_update_form_{sel_chassis}"):
                            f_tr_col, f_pr_col = st.columns(2)
                            rto_form_vals = {}

                            with f_tr_col:
                                st.markdown("##### 🪪 1. Temporary Registration (TR) Details")
                                for col_t in rto_tr_cols:
                                    raw_v = sel_row.get(col_t, '')
                                    if col_t == "TR Date":
                                        cur_v = format_rto_date_val(raw_v, is_mgf=False)
                                    else:
                                        cur_v = str(raw_v) if col_t in sel_row and pd.notna(raw_v) and str(raw_v).lower() != 'nan' else ""
                                    rto_form_vals[col_t] = st.text_input(f"{col_t}", value=cur_v, key=f"f_tr_{sel_chassis}_{col_t}")

                            with f_pr_col:
                                st.markdown("##### 🔢 2. Permanent Registration (PR) & HSRP Details")
                                for col_p in rto_pr_cols:
                                    raw_v = sel_row.get(col_p, '')
                                    if col_p in ["PR REGISTRATION DATE", "PR Ordered Date"]:
                                        cur_v = format_rto_date_val(raw_v, is_mgf=False)
                                    elif col_p == "MGF DATE":
                                        cur_v = format_rto_date_val(raw_v, is_mgf=True)
                                    else:
                                        cur_v = str(raw_v) if col_p in sel_row and pd.notna(raw_v) and str(raw_v).lower() != 'nan' else ""
                                    rto_form_vals[col_p] = st.text_input(f"{col_p}", value=cur_v, key=f"f_pr_{sel_chassis}_{col_p}")

                            save_rto_btn = st.form_submit_button("💾 Save TR & PR Details to Excel & SQL Database", type="primary", use_container_width=True)
                            if save_rto_btn:
                                with st.spinner(f"Saving TR & PR details for Chassis `{sel_chassis}` to SQL & Excel..."):
                                    ok, mod_files = update_rto_in_sql_and_excel({sel_chassis: rto_form_vals})
                                    if ok:
                                        if mod_files:
                                            st.success(f"✅ Successfully updated SQL Database AND Excel file(s): `{', '.join(mod_files)}`!")
                                        else:
                                            st.success("✅ Successfully updated SQL Database!")
                                        time.sleep(0.6)
                                        st.rerun()

            # =========================================================================
            # SUB-TAB 2: BULK PENDING PR & TR QUICK-UPDATE SHEET
            # =========================================================================
            with rto_t2:
                st.subheader("⚡ Bulk Pending PR & TR Quick-Update Table")
                st.write("Update multiple vehicles at once! Edit `TR Number`, `TR Date`, `RTA NAME`, `PR Number`, `PR REGISTRATION DATE`, `PR Ordered Status`, or `PR STATUS REMARKS` directly in the table below and click **Save All Changes**.")

                bulk_filter_mode = st.radio(
                    "Select Vehicles to Load in Bulk Editor:",
                    ["🔴 All PR Pending Vehicles", "🟠 All TR Pending Vehicles", "🚨 High Risk PR Pending (>30 Days)", "📋 All Filtered Vehicles"],
                    horizontal=True
                )

                if "High Risk" in bulk_filter_mode:
                    bulk_src_df = rto_df[(rto_df['PR_Status'] == "PR Pending") & (rto_df['Days_Since_Invoice'] > 30)].copy()
                elif "PR Pending" in bulk_filter_mode:
                    bulk_src_df = rto_df[rto_df['PR_Status'] == "PR Pending"].copy()
                elif "TR Pending" in bulk_filter_mode:
                    bulk_src_df = rto_df[rto_df['TR_Status'] == "TR Pending"].copy()
                else:
                    bulk_src_df = rto_df.copy()

                bulk_src_df = bulk_src_df.sort_values('Days_Since_Invoice', ascending=False)

                if bulk_src_df.empty:
                    st.success("🎉 No vehicles pending in this category!")
                else:
                    readonly_cols = [c for c in ['Chassis No.', 'Customer Name', 'Invoice Date', 'Days_Since_Invoice', 'Outlet', 'Model', 'Sales Consultant Name'] if c in bulk_src_df.columns]
                    editable_rto_cols = ["TR Number", "TR Date", "Application Number", "RTA NAME", "TR Amount", "PR Number", "PR REGISTRATION DATE", "PR Ordered Date", "PR Ordered Status", "PR Ordered Amount", "PR STATUS REMARKS"]

                    bulk_disp_df = bulk_src_df[readonly_cols + editable_rto_cols].copy()
                    if 'Invoice Date' in bulk_disp_df.columns:
                        bulk_disp_df['Invoice Date'] = pd.to_datetime(bulk_disp_df['Invoice Date'], errors='coerce').dt.strftime('%d-%b-%Y')

                    for ec in editable_rto_cols:
                        if ec in ["TR Date", "PR REGISTRATION DATE", "PR Ordered Date"]:
                            bulk_disp_df[ec] = bulk_disp_df[ec].apply(lambda x: format_rto_date_val(x, is_mgf=False))
                        elif ec not in ['TR Amount', 'PR Ordered Amount']:
                            bulk_disp_df[ec] = bulk_disp_df[ec].fillna('').astype(str).replace({'nan': '', 'None': '', 'NaT': ''})

                    edited_bulk_df = st.data_editor(
                        bulk_disp_df,
                        disabled=readonly_cols,
                        hide_index=True,
                        use_container_width=True,
                        num_rows="fixed",
                        key="rto_bulk_editor"
                    )

                    if st.button("💾 Save All Bulk TR/PR Updates to Excel & SQL", type="primary"):
                        bulk_updates_dict = {}
                        for idx_row, edited_row in edited_bulk_df.iterrows():
                            ch_key = str(edited_row['Chassis No.']).strip()
                            orig_row = bulk_disp_df.loc[idx_row]
                            row_diff = {}
                            for ec in editable_rto_cols:
                                if str(edited_row[ec]).strip() != str(orig_row[ec]).strip():
                                    row_diff[ec] = edited_row[ec]
                            if row_diff:
                                bulk_updates_dict[ch_key] = row_diff

                        if not bulk_updates_dict:
                            st.info("ℹ️ No changes detected in the table.")
                        else:
                            with st.spinner(f"Updating {len(bulk_updates_dict)} vehicle(s) in SQL & Original Excel files..."):
                                ok_b, mod_xl_b = update_rto_in_sql_and_excel(bulk_updates_dict)
                                if ok_b:
                                    st.success(f"✅ Updated **{len(bulk_updates_dict)}** vehicle(s) in SQL Database and Excel file(s): `{', '.join(mod_xl_b) if mod_xl_b else 'SQL Synced'}`!")
                                    time.sleep(0.6)
                                    st.rerun()

            # =========================================================================
            # SUB-TAB 3: DYNAMIC RTO SUMMARY REPORTS (CURRENT MONTH + MONTH-BY-MONTH SEP, AUG, JUL BREAKDOWN)
            # =========================================================================
            with rto_t3:
                st.subheader("📊 Multi-Dimensional RTO & Compliance Summary Generator")
                st.write("Group by **Outlet, RTA Office, Sales Consultant, ASM, SM, Segment, Model, Retail Type, TR Date, PR Registration Date, or Invoice Month** to answer any question from Management or RTA Officials on the spot.")

                base_t3_df = df.copy()
                for col in rto_tr_cols + rto_pr_cols:
                    if col not in base_t3_df.columns:
                        base_t3_df[col] = ""

                base_t3_df['TR Amount'] = pd.to_numeric(base_t3_df['TR Amount'], errors='coerce').fillna(0.0)
                base_t3_df['PR Ordered Amount'] = pd.to_numeric(base_t3_df['PR Ordered Amount'], errors='coerce').fillna(0.0)
                base_t3_df['TR_Date_Parsed'] = pd.to_datetime(base_t3_df['TR Date'], errors='coerce')
                base_t3_df['PR_Reg_Date_Parsed'] = pd.to_datetime(base_t3_df['PR REGISTRATION DATE'], errors='coerce')

                base_t3_df['TR_Date_Filter_Str'] = np.where(
                    base_t3_df['TR_Date_Parsed'].notna(),
                    base_t3_df['TR_Date_Parsed'].dt.strftime('%d-%b-%Y'),
                    base_t3_df['TR Date'].fillna('').astype(str).str.strip().replace({'': 'Missing / Blank', 'nan': 'Missing / Blank', 'None': 'Missing / Blank', 'NaT': 'Missing / Blank'})
                )
                base_t3_df['PR_Reg_Date_Filter_Str'] = np.where(
                    base_t3_df['PR_Reg_Date_Parsed'].notna(),
                    base_t3_df['PR_Reg_Date_Parsed'].dt.strftime('%d-%b-%Y'),
                    base_t3_df['PR REGISTRATION DATE'].fillna('').astype(str).str.strip().replace({'': 'Missing / Blank', 'nan': 'Missing / Blank', 'None': 'Missing / Blank', 'NaT': 'Missing / Blank'})
                )

                base_t3_df['TR_Status'] = np.where(is_valid_reg_value(base_t3_df['TR Number']), "TR Issued", "TR Pending")
                base_t3_df['PR_Status'] = np.where(is_valid_reg_value(base_t3_df['PR Number']), "PR Registered", "PR Pending")
                base_t3_df['HSRP_Plate_Status'] = base_t3_df['PR Ordered Status'].fillna('').astype(str).str.strip()

                if 'Invoice Date' in base_t3_df.columns:
                    base_t3_df['Days_Since_Invoice'] = (pd.to_datetime('today') - base_t3_df['Invoice Date']).dt.days.fillna(0).astype(int)
                    base_t3_df['Invoice_Month'] = base_t3_df['Invoice Date'].dt.strftime('%Y-%m (%b)')
                    base_t3_df['YM_Period'] = base_t3_df['Invoice Date'].dt.to_period('M')
                else:
                    base_t3_df['Days_Since_Invoice'] = 0
                    base_t3_df['Invoice_Month'] = "Unknown"
                    base_t3_df['YM_Period'] = pd.NaT

                base_t3_df['TR_Gen_Period'] = base_t3_df['TR_Date_Parsed'].dt.to_period('M')
                base_t3_df['PR_Gen_Period'] = base_t3_df['PR_Reg_Date_Parsed'].dt.to_period('M')
                base_t3_df['RTO_Aging_Bucket'] = pd.cut(base_t3_df['Days_Since_Invoice'], bins=aging_bins, labels=aging_labels).astype(str)

                with st.expander("🔍 Universal RTO Multi-Filter Bar (Slice Summary by Outlet, Segment, Retail Type, RTA Office, Consultant, TR/PR Status, TR Date, PR Registration Date, Aging Bucket)", expanded=True):
                    t3_c1, t3_c2, t3_c3, t3_c4 = st.columns(4)
                    with t3_c1:
                        t3_seg = st.multiselect("🚗 Segment:", sorted(base_t3_df['Segment'].dropna().astype(str).unique()) if 'Segment' in base_t3_df.columns else [], key="t3_rf_seg")
                        t3_tr = st.multiselect("🪪 TR Status:", ["TR Issued", "TR Pending"], key="t3_rf_tr")
                        t3_tr_dates = st.multiselect("📅 TR Date (Select Dates):", sorted(base_t3_df['TR_Date_Filter_Str'].dropna().astype(str).unique()), key="t3_rf_tr_dates")
                    with t3_c2:
                        t3_out = st.multiselect("🏢 Outlet:", sorted(base_t3_df['Outlet'].dropna().astype(str).unique()) if 'Outlet' in base_t3_df.columns else [], key="t3_rf_out")
                        t3_pr = st.multiselect("🔢 PR Status:", ["PR Registered", "PR Pending"], key="t3_rf_pr")
                        t3_pr_dates = st.multiselect("📅 PR REGISTRATION DATE (Select Dates):", sorted(base_t3_df['PR_Reg_Date_Filter_Str'].dropna().astype(str).unique()), key="t3_rf_pr_dates")
                    with t3_c3:
                        t3_rta = st.multiselect("🏛️ RTA Office (RTA NAME):", sorted([x for x in base_t3_df['RTA NAME'].dropna().astype(str).unique() if x.strip() not in ['', 'nan', 'None']]), key="t3_rf_rta")
                        t3_age = st.multiselect("⏳ Aging Bucket:", aging_labels, key="t3_rf_age")
                        t3_ret = st.multiselect("🏷️ Retail Type:", sorted(base_t3_df[ret_col_rto].dropna().astype(str).unique()) if ret_col_rto else [], key="t3_rf_ret")
                    with t3_c4:
                        t3_fsc = st.multiselect("👨‍💼 Sales Consultant:", sorted(base_t3_df['Sales Consultant Name'].dropna().astype(str).unique()) if 'Sales Consultant Name' in base_t3_df.columns else [], key="t3_rf_fsc")
                        all_avail_months = sorted(base_t3_df['Invoice_Month'].dropna().astype(str).unique())
                        t3_mon = st.multiselect("📅 Select Current Month(s):", all_avail_months, key="t3_rf_mon", help="Select Current Month (e.g. Oct). Previous months (Sep, Aug, Jul...) will automatically be shown in the breakdown!")
                        show_month_wise_cols = st.checkbox("📊 Expand Previous Months (Sep, Aug, Jul...) as Separate Columns in Main Table", value=False, key="t3_exp_m_cols")

                    t3_dr1, t3_dr2 = st.columns(2)
                    with t3_dr1:
                        t3_use_tr_range = st.checkbox("📆 Filter Summary by TR Date Range (From ➔ To)", value=False, key="t3_chk_tr_rng")
                        if t3_use_tr_range:
                            valid_tr_t3 = base_t3_df['TR_Date_Parsed'].dropna()
                            min_tr_t3 = valid_tr_t3.min().date() if not valid_tr_t3.empty else g_start_date
                            max_tr_t3 = valid_tr_t3.max().date() if not valid_tr_t3.empty else g_end_date
                            t3_tr_d1, t3_tr_d2 = st.columns(2)
                            t3_tr_start_d = t3_tr_d1.date_input("TR From Date:", value=min_tr_t3, key="t3_tr_from_d")
                            t3_tr_end_d = t3_tr_d2.date_input("TR To Date:", value=max_tr_t3, key="t3_tr_to_d")
                    with t3_dr2:
                        t3_use_pr_range = st.checkbox("📆 Filter Summary by PR REGISTRATION DATE Range (From ➔ To)", value=False, key="t3_chk_pr_rng")
                        if t3_use_pr_range:
                            valid_pr_t3 = base_t3_df['PR_Reg_Date_Parsed'].dropna()
                            min_pr_t3 = valid_pr_t3.min().date() if not valid_pr_t3.empty else g_start_date
                            max_pr_t3 = valid_pr_t3.max().date() if not valid_pr_t3.empty else g_end_date
                            t3_pr_d1, t3_pr_d2 = st.columns(2)
                            t3_pr_start_d = t3_pr_d1.date_input("PR Reg From Date:", value=min_pr_t3, key="t3_pr_from_d")
                            t3_pr_end_d = t3_pr_d2.date_input("PR Reg To Date:", value=max_pr_t3, key="t3_pr_to_d")

                eff_seg = t3_seg if t3_seg else (rf_seg if 'rf_seg' in locals() and rf_seg else [])
                eff_out = t3_out if t3_out else (rf_out if 'rf_out' in locals() and rf_out else [])
                eff_rta = t3_rta if t3_rta else (rf_rta if 'rf_rta' in locals() and rf_rta else [])
                eff_fsc = t3_fsc if t3_fsc else (rf_fsc if 'rf_fsc' in locals() and rf_fsc else [])
                eff_tr = t3_tr if t3_tr else (rf_tr if 'rf_tr' in locals() and rf_tr else [])
                eff_pr = t3_pr if t3_pr else (rf_pr if 'rf_pr' in locals() and rf_pr else [])
                eff_age = t3_age if t3_age else (rf_age if 'rf_age' in locals() and rf_age else [])
                eff_ret = t3_ret if t3_ret else (rf_ret if 'rf_ret' in locals() and rf_ret else [])
                eff_tr_dates = t3_tr_dates if t3_tr_dates else (rf_tr_dates if 'rf_tr_dates' in locals() and rf_tr_dates else [])
                eff_pr_dates = t3_pr_dates if t3_pr_dates else (rf_pr_dates if 'rf_pr_dates' in locals() and rf_pr_dates else [])
                eff_mon = t3_mon if t3_mon else (rf_mon if 'rf_mon' in locals() and rf_mon else [])

                filtered_all_months_df = base_t3_df.copy()
                if eff_seg: filtered_all_months_df = filtered_all_months_df[filtered_all_months_df['Segment'].astype(str).isin(eff_seg)]
                if eff_out: filtered_all_months_df = filtered_all_months_df[filtered_all_months_df['Outlet'].astype(str).isin(eff_out)]
                if eff_rta: filtered_all_months_df = filtered_all_months_df[filtered_all_months_df['RTA NAME'].astype(str).isin(eff_rta)]
                if eff_fsc: filtered_all_months_df = filtered_all_months_df[filtered_all_months_df['Sales Consultant Name'].astype(str).isin(eff_fsc)]
                if eff_tr: filtered_all_months_df = filtered_all_months_df[filtered_all_months_df['TR_Status'].isin(eff_tr)]
                if eff_pr: filtered_all_months_df = filtered_all_months_df[filtered_all_months_df['PR_Status'].isin(eff_pr)]
                if eff_age: filtered_all_months_df = filtered_all_months_df[filtered_all_months_df['RTO_Aging_Bucket'].isin(eff_age)]
                if eff_ret and ret_col_rto: filtered_all_months_df = filtered_all_months_df[filtered_all_months_df[ret_col_rto].astype(str).isin(eff_ret)]
                if eff_tr_dates: filtered_all_months_df = filtered_all_months_df[filtered_all_months_df['TR_Date_Filter_Str'].isin(eff_tr_dates)]
                if eff_pr_dates: filtered_all_months_df = filtered_all_months_df[filtered_all_months_df['PR_Reg_Date_Filter_Str'].isin(eff_pr_dates)]
                if t3_use_tr_range:
                    filtered_all_months_df = filtered_all_months_df[filtered_all_months_df['TR_Date_Parsed'].notna() & (filtered_all_months_df['TR_Date_Parsed'].dt.date >= t3_tr_start_d) & (filtered_all_months_df['TR_Date_Parsed'].dt.date <= t3_tr_end_d)]
                if t3_use_pr_range:
                    filtered_all_months_df = filtered_all_months_df[filtered_all_months_df['PR_Reg_Date_Parsed'].notna() & (filtered_all_months_df['PR_Reg_Date_Parsed'].dt.date >= t3_pr_start_d) & (filtered_all_months_df['PR_Reg_Date_Parsed'].dt.date <= t3_pr_end_d)]

                if eff_mon:
                    current_months_list = eff_mon
                else:
                    avail_m = sorted(filtered_all_months_df['Invoice_Month'].dropna().astype(str).unique())
                    current_months_list = [avail_m[-1]] if avail_m else []

                earliest_curr_period = None
                if current_months_list:
                    parsed_periods = [pd.Period(m[:7], freq='M') for m in current_months_list if len(m) >= 7]
                    if parsed_periods:
                        earliest_curr_period = min(parsed_periods)

                curr_m_df = filtered_all_months_df[filtered_all_months_df['Invoice_Month'].isin(current_months_list)].copy()
                if earliest_curr_period is not None:
                    prev_m_df = filtered_all_months_df[filtered_all_months_df['YM_Period'].notna() & (filtered_all_months_df['YM_Period'] < earliest_curr_period)].copy()
                else:
                    prev_m_df = pd.DataFrame(columns=filtered_all_months_df.columns)

                rg_c1, rg_c2, rg_c3 = st.columns([1.3, 1.2, 1.5])
                with rg_c1:
                    rto_grp_preset = st.selectbox("📌 Select RTO Grouping View:", [
                        "Outlet Wise Compliance",
                        "Segment Wise",
                        "Retail Type Wise",
                        "RTA Office Wise (RTA NAME)",
                        "Sales Consultant Wise",
                        "ASM Wise",
                        "SM Wise",
                        "Model Wise",
                        "TR Date Wise",
                        "PR REGISTRATION DATE Wise",
                        "Invoice Month Wise",
                        "Outlet vs Segment",
                        "Outlet vs Segment vs Retail Type",
                        "Outlet vs RTA NAME",
                        "Team Hierarchy (Segment ➔ SM ➔ ASM ➔ FSC)",
                        "Custom Multi-Level Grouping"
                    ])
                with rg_c2:
                    avail_rto_dims = [c for c in ["Outlet", "Segment", ret_col_rto, "RTA NAME", "Sales Consultant Name", "ASM", "SM", "Model", "Variant", "Invoice_Month", "TR_Date_Filter_Str", "PR_Reg_Date_Filter_Str", "FUEL", "VEHICLE CLASS", "HSRP_Plate_Status"] if c and c in filtered_all_months_df.columns]
                    if rto_grp_preset == "Custom Multi-Level Grouping":
                        rto_grp_cols = st.multiselect("Select Custom Grouping Columns:", avail_rto_dims, default=["Outlet", "Segment"])
                    else:
                        preset_map_rto = {
                            "Outlet Wise Compliance": ["Outlet"],
                            "Segment Wise": ["Segment"],
                            "Retail Type Wise": [ret_col_rto] if ret_col_rto else ["Outlet"],
                            "RTA Office Wise (RTA NAME)": ["RTA NAME"],
                            "Sales Consultant Wise": ["Sales Consultant Name", "Outlet"],
                            "ASM Wise": ["ASM", "Segment"],
                            "SM Wise": ["SM", "Segment"],
                            "Model Wise": ["Segment", "Model"],
                            "TR Date Wise": ["TR_Date_Filter_Str"],
                            "PR REGISTRATION DATE Wise": ["PR_Reg_Date_Filter_Str"],
                            "Invoice Month Wise": ["Invoice_Month"],
                            "Outlet vs Segment": ["Outlet", "Segment"],
                            "Outlet vs Segment vs Retail Type": [c for c in ["Outlet", "Segment", ret_col_rto] if c],
                            "Outlet vs RTA NAME": ["Outlet", "RTA NAME"],
                            "Team Hierarchy (Segment ➔ SM ➔ ASM ➔ FSC)": ["Segment", "SM", "ASM", "Sales Consultant Name", "Outlet"]
                        }
                        rto_grp_cols = [c for c in preset_map_rto.get(rto_grp_preset, ["Outlet"]) if c and c in filtered_all_months_df.columns]
                with rg_c3:
                    month_calc_basis = st.radio(
                        "📌 Month Calculation Basis for TR/PR Generated:",
                        ["By Invoice Month (Sales Cohort)", "By Actual TR Date / PR Reg Date (Activity Month)"],
                        index=0,
                        key="t3_calc_basis",
                        help="Choose whether 'Oct TR/PR Generated' means vehicles invoiced in Oct that got TR/PR, OR any vehicle whose TR Date / PR Registration Date fell in Oct!"
                    )

                if rto_grp_cols and (not curr_m_df.empty or not prev_m_df.empty):
                    for gc in rto_grp_cols:
                        filtered_all_months_df[gc] = filtered_all_months_df[gc].fillna("Unknown").astype(str).replace({'': 'Unknown', 'nan': 'Unknown'})
                        if not curr_m_df.empty:
                            curr_m_df[gc] = curr_m_df[gc].fillna("Unknown").astype(str).replace({'': 'Unknown', 'nan': 'Unknown'})
                        if not prev_m_df.empty:
                            prev_m_df[gc] = prev_m_df[gc].fillna("Unknown").astype(str).replace({'': 'Unknown', 'nan': 'Unknown'})

                    curr_periods_set = {pd.Period(m[:7], freq='M') for m in current_months_list if len(m) >= 7}

                    if not curr_m_df.empty:
                        tmp_curr = curr_m_df.copy()
                        tmp_curr['Curr_TR_Done'] = (tmp_curr['TR_Status'] == "TR Issued").astype(int)
                        tmp_curr['Curr_TR_Pend'] = (tmp_curr['TR_Status'] == "TR Pending").astype(int)
                        tmp_curr['Curr_PR_Gen'] = (tmp_curr['PR_Status'] == "PR Registered").astype(int)
                        tmp_curr['Curr_PR_Pend'] = (tmp_curr['PR_Status'] == "PR Pending").astype(int)

                        curr_agg = tmp_curr.groupby(rto_grp_cols, as_index=False).agg(
                            Curr_Month_Vehicles=('Chassis No.', 'count'),
                            Curr_Month_TR_Issued=('Curr_TR_Done', 'sum'),
                            Curr_Month_TR_Pending=('Curr_TR_Pend', 'sum'),
                            Curr_Month_PR_Generated=('Curr_PR_Gen', 'sum'),
                            Curr_Month_PR_Pending=('Curr_PR_Pend', 'sum')
                        )
                    else:
                        curr_agg = pd.DataFrame(columns=rto_grp_cols + ['Curr_Month_Vehicles', 'Curr_Month_TR_Issued', 'Curr_Month_TR_Pending', 'Curr_Month_PR_Generated', 'Curr_Month_PR_Pending'])

                    if curr_periods_set:
                        tr_act_curr = filtered_all_months_df[
                            filtered_all_months_df['TR_Gen_Period'].isin(curr_periods_set) &
                            (filtered_all_months_df['TR_Status'] == "TR Issued")
                        ].groupby(rto_grp_cols).size().reset_index(name='Actual_TR_Generated (By TR Date)')

                        pr_act_curr = filtered_all_months_df[
                            filtered_all_months_df['PR_Gen_Period'].isin(curr_periods_set) &
                            (filtered_all_months_df['PR_Status'] == "PR Registered")
                        ].groupby(rto_grp_cols).size().reset_index(name='Actual_PR_Generated (By PR Reg Date)')
                    else:
                        tr_act_curr = pd.DataFrame(columns=rto_grp_cols + ['Actual_TR_Generated (By TR Date)'])
                        pr_act_curr = pd.DataFrame(columns=rto_grp_cols + ['Actual_PR_Generated (By PR Reg Date)'])

                    curr_agg = pd.merge(curr_agg, tr_act_curr, on=rto_grp_cols, how='outer')
                    curr_agg = pd.merge(curr_agg, pr_act_curr, on=rto_grp_cols, how='outer')

                    if "Actual TR Date" in month_calc_basis and curr_periods_set:
                        curr_agg['Curr_Month_TR_Issued'] = curr_agg['Actual_TR_Generated (By TR Date)'].fillna(0).astype(int)
                        curr_agg['Curr_Month_PR_Generated'] = curr_agg['Actual_PR_Generated (By PR Reg Date)'].fillna(0).astype(int)

                    if not prev_m_df.empty:
                        tmp_prev = prev_m_df.copy()
                        tmp_prev['Prev_TR_Pend'] = (tmp_prev['TR_Status'] == "TR Pending").astype(int)
                        tmp_prev['Prev_PR_Pend'] = (tmp_prev['PR_Status'] == "PR Pending").astype(int)

                        prev_agg = tmp_prev.groupby(rto_grp_cols, as_index=False).agg(
                            Prev_Months_TR_Pending=('Prev_TR_Pend', 'sum'),
                            Prev_Months_PR_Pending=('Prev_PR_Pend', 'sum')
                        )
                    else:
                        prev_agg = pd.DataFrame(columns=rto_grp_cols + ['Prev_Months_TR_Pending', 'Prev_Months_PR_Pending'])

                    rto_summary_tbl = pd.merge(curr_agg, prev_agg, on=rto_grp_cols, how='outer')
                    for gc in rto_grp_cols:
                        rto_summary_tbl[gc] = rto_summary_tbl[gc].fillna("Unknown")

                    metric_cols_order = [
                        'Curr_Month_Vehicles',
                        'Curr_Month_TR_Issued',
                        'Curr_Month_TR_Pending',
                        'Prev_Months_TR_Pending',
                        'Curr_Month_PR_Generated',
                        'Curr_Month_PR_Pending',
                        'Prev_Months_PR_Pending',
                        'Actual_TR_Generated (By TR Date)',
                        'Actual_PR_Generated (By PR Reg Date)'
                    ]

                    prev_month_dynamic_cols = []
                    if show_month_wise_cols and not prev_m_df.empty and 'YM_Period' in prev_m_df.columns:
                        unique_prev_periods = sorted(prev_m_df['YM_Period'].dropna().unique(), reverse=True)
                        for p_per in unique_prev_periods:
                            m_lbl = p_per.strftime('%b_%Y')
                            p_slice = prev_m_df[prev_m_df['YM_Period'] == p_per].copy()

                            if "Actual TR Date" in month_calc_basis:
                                tr_gen_s = filtered_all_months_df[(filtered_all_months_df['TR_Gen_Period'] == p_per) & (filtered_all_months_df['TR_Status'] == "TR Issued")].groupby(rto_grp_cols).size().reset_index(name=f'{m_lbl}_TR_Issued')
                                pr_gen_s = filtered_all_months_df[(filtered_all_months_df['PR_Gen_Period'] == p_per) & (filtered_all_months_df['PR_Status'] == "PR Registered")].groupby(rto_grp_cols).size().reset_index(name=f'{m_lbl}_PR_Generated')
                            else:
                                tr_gen_s = p_slice[p_slice['TR_Status'] == "TR Issued"].groupby(rto_grp_cols).size().reset_index(name=f'{m_lbl}_TR_Issued')
                                pr_gen_s = p_slice[p_slice['PR_Status'] == "PR Registered"].groupby(rto_grp_cols).size().reset_index(name=f'{m_lbl}_PR_Generated')

                            tr_pend_s = p_slice[p_slice['TR_Status'] == "TR Pending"].groupby(rto_grp_cols).size().reset_index(name=f'{m_lbl}_TR_Pending')
                            pr_pend_s = p_slice[p_slice['PR_Status'] == "PR Pending"].groupby(rto_grp_cols).size().reset_index(name=f'{m_lbl}_PR_Pending')

                            for sub_df_m in [tr_gen_s, tr_pend_s, pr_gen_s, pr_pend_s]:
                                rto_summary_tbl = pd.merge(rto_summary_tbl, sub_df_m, on=rto_grp_cols, how='left')

                            prev_month_dynamic_cols.extend([
                                f'{m_lbl}_TR_Issued', f'{m_lbl}_TR_Pending',
                                f'{m_lbl}_PR_Generated', f'{m_lbl}_PR_Pending'
                            ])

                    all_num_cols = metric_cols_order + prev_month_dynamic_cols
                    for mc in all_num_cols:
                        if mc not in rto_summary_tbl.columns:
                            rto_summary_tbl[mc] = 0
                        rto_summary_tbl[mc] = rto_summary_tbl[mc].fillna(0).astype(int)

                    rto_summary_tbl = rto_summary_tbl[rto_grp_cols + all_num_cols].sort_values(
                        ['Curr_Month_Vehicles', 'Curr_Month_PR_Pending', 'Prev_Months_PR_Pending'], ascending=False
                    )

                    gt_rto = {c: "" for c in rto_grp_cols}
                    gt_rto[rto_grp_cols[0]] = "GRAND TOTAL"
                    for mc in all_num_cols:
                        gt_rto[mc] = int(rto_summary_tbl[mc].sum())

                    rto_summary_final = pd.concat([rto_summary_tbl, pd.DataFrame([gt_rto])], ignore_index=True)

                    curr_label_str = ", ".join(current_months_list) if current_months_list else "Current Month"
                    st.markdown(f"""
                    <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap:10px; margin:10px 0 14px 0;">
                        <div style="background:#fff7ed; border:1px solid #fdba74; border-left:4px solid #ea580c; border-radius:8px; padding:10px 12px;">
                            <div style="font-size:11px; color:#9a3412; font-weight:700;">🪪 CURR MONTH TR ({curr_label_str})</div>
                            <div style="font-size:16px; font-weight:800; color:#14532d;">Gen: {format_lakhs(gt_rto['Curr_Month_TR_Issued'])} &nbsp;|&nbsp; <span style="color:#dc2626;">Pend: {format_lakhs(gt_rto['Curr_Month_TR_Pending'])}</span></div>
                            <div style="font-size:11px; color:#9a3412;">Actual TR Gen (By TR Date): <b>{format_lakhs(gt_rto['Actual_TR_Generated (By TR Date)'])}</b></div>
                        </div>
                        <div style="background:#fef2f2; border:1px solid #fca5a5; border-left:4px solid #dc2626; border-radius:8px; padding:10px 12px;">
                            <div style="font-size:11px; color:#991b1b; font-weight:700;">⏪ PREV MONTHS TR PENDING</div>
                            <div style="font-size:20px; font-weight:800; color:#7f1d1d;">{format_lakhs(gt_rto['Prev_Months_TR_Pending'])}</div>
                        </div>
                        <div style="background:#f0fdf4; border:1px solid #86efac; border-left:4px solid #16a34a; border-radius:8px; padding:10px 12px;">
                            <div style="font-size:11px; color:#166534; font-weight:700;">✅ CURR MONTH PR ({curr_label_str})</div>
                            <div style="font-size:16px; font-weight:800; color:#14532d;">Gen: {format_lakhs(gt_rto['Curr_Month_PR_Generated'])} &nbsp;|&nbsp; <span style="color:#dc2626;">Pend: {format_lakhs(gt_rto['Curr_Month_PR_Pending'])}</span></div>
                            <div style="font-size:11px; color:#166534;">Actual PR Gen (By PR Date): <b>{format_lakhs(gt_rto['Actual_PR_Generated (By PR Reg Date)'])}</b></div>
                        </div>
                        <div style="background:#eff6ff; border:1px solid #93c5fd; border-left:4px solid #2563eb; border-radius:8px; padding:10px 12px;">
                            <div style="font-size:11px; color:#1e40af; font-weight:700;">⏪ PREV MONTHS PR PENDING</div>
                            <div style="font-size:20px; font-weight:800; color:#1e3a8a;">{format_lakhs(gt_rto['Prev_Months_PR_Pending'])}</div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    def hl_rto_gt(row):
                        return ['background-color: #1E3A8A; color: white; font-weight: bold' if str(row[rto_grp_cols[0]]) == 'GRAND TOTAL' else '' for _ in row]

                    rto_fmt_dict = {mc: format_lakhs for mc in all_num_cols}

                    st.dataframe(rto_summary_final.style.apply(hl_rto_gt, axis=1).format(rto_fmt_dict), use_container_width=True)
                    st.download_button("📥 Download Current RTO Summary Table (Excel)", data=to_excel(rto_summary_final), file_name="RTO_Compliance_Summary.xlsx", key="dl_rto_sum")

                    st.markdown("---")
                    st.markdown(f"#### 📅 Month-by-Month (e.g., Oct, Sep, Aug, Jul...) TR & PR Generated vs Pending Breakdown — Grouped by `{' ➔ '.join(rto_grp_cols)}`")

                    all_periods_Set = set()
                    if 'YM_Period' in filtered_all_months_df.columns:
                        all_periods_Set.update(filtered_all_months_df['YM_Period'].dropna().unique())
                    if 'TR_Gen_Period' in filtered_all_months_df.columns:
                        all_periods_Set.update(filtered_all_months_df['TR_Gen_Period'].dropna().unique())
                    if 'PR_Gen_Period' in filtered_all_months_df.columns:
                        all_periods_Set.update(filtered_all_months_df['PR_Gen_Period'].dropna().unique())

                    min_g_per = pd.Period(g_start_date, freq='M')
                    max_g_per = pd.Period(g_end_date, freq='M')
                    valid_periods = sorted([p for p in all_periods_Set if min_g_per <= p <= max_g_per], reverse=True)

                    if valid_periods:
                        mom_grp_frames = []
                        for p_m in valid_periods:
                            m_name = p_m.strftime('%b-%Y (%Y-%m)')
                            m_slice = filtered_all_months_df[filtered_all_months_df['YM_Period'] == p_m].copy()
                            if not m_slice.empty:
                                m_slice['TR_Gen_Fl'] = (m_slice['TR_Status'] == "TR Issued").astype(int)
                                m_slice['TR_Pend_Fl'] = (m_slice['TR_Status'] == "TR Pending").astype(int)
                                m_slice['PR_Gen_Fl'] = (m_slice['PR_Status'] == "PR Registered").astype(int)
                                m_slice['PR_Pend_Fl'] = (m_slice['PR_Status'] == "PR Pending").astype(int)
                                inv_grp = m_slice.groupby(rto_grp_cols, as_index=False).agg(
                                    Vehicles_Invoiced=('Chassis No.', 'count'),
                                    **{
                                        'TR_Generated (By Inv Month)': ('TR_Gen_Fl', 'sum'),
                                        'TR_Pending (By Inv Month)': ('TR_Pend_Fl', 'sum'),
                                        'PR_Generated (By Inv Month)': ('PR_Gen_Fl', 'sum'),
                                        'PR_Pending (By Inv Month)': ('PR_Pend_Fl', 'sum')
                                    }
                                )
                            else:
                                inv_grp = pd.DataFrame(columns=rto_grp_cols + [
                                    'Vehicles_Invoiced', 'TR_Generated (By Inv Month)',
                                    'TR_Pending (By Inv Month)', 'PR_Generated (By Inv Month)', 'PR_Pending (By Inv Month)'
                                ])

                            tr_dt_slice = filtered_all_months_df[
                                (filtered_all_months_df['TR_Gen_Period'] == p_m) &
                                (filtered_all_months_df['TR_Status'] == "TR Issued")
                            ]
                            if not tr_dt_slice.empty:
                                tr_dt_grp = tr_dt_slice.groupby(rto_grp_cols).size().reset_index(name='Actual_TR_Generated (By TR Date)')
                            else:
                                tr_dt_grp = pd.DataFrame(columns=rto_grp_cols + ['Actual_TR_Generated (By TR Date)'])

                            pr_dt_slice = filtered_all_months_df[
                                (filtered_all_months_df['PR_Gen_Period'] == p_m) &
                                (filtered_all_months_df['PR_Status'] == "PR Registered")
                            ]
                            if not pr_dt_slice.empty:
                                pr_dt_grp = pr_dt_slice.groupby(rto_grp_cols).size().reset_index(name='Actual_PR_Generated (By PR Reg Date)')
                            else:
                                pr_dt_grp = pd.DataFrame(columns=rto_grp_cols + ['Actual_PR_Generated (By PR Reg Date)'])

                            merged_m = pd.merge(inv_grp, tr_dt_grp, on=rto_grp_cols, how='outer')
                            merged_m = pd.merge(merged_m, pr_dt_grp, on=rto_grp_cols, how='outer')
                            if not merged_m.empty:
                                merged_m.insert(0, 'Month', m_name)
                                mom_grp_frames.append(merged_m)

                        if mom_grp_frames:
                            m_wise_df = pd.concat(mom_grp_frames, ignore_index=True)
                            for gc in rto_grp_cols:
                                m_wise_df[gc] = m_wise_df[gc].fillna("Unknown")

                            mom_metric_cols = [
                                "Vehicles_Invoiced",
                                "TR_Generated (By Inv Month)",
                                "TR_Pending (By Inv Month)",
                                "PR_Generated (By Inv Month)",
                                "PR_Pending (By Inv Month)",
                                "Actual_TR_Generated (By TR Date)",
                                "Actual_PR_Generated (By PR Reg Date)"
                            ]
                            for mc in mom_metric_cols:
                                m_wise_df[mc] = m_wise_df[mc].fillna(0).astype(int)

                            disp_grp_cols_mom = [c for c in rto_grp_cols if c != 'Month']
                            m_wise_df = m_wise_df[['Month'] + disp_grp_cols_mom + mom_metric_cols]

                            gt_m_row = {"Month": "GRAND TOTAL"}
                            for gc in disp_grp_cols_mom:
                                gt_m_row[gc] = ""
                            for mc in mom_metric_cols:
                                gt_m_row[mc] = int(m_wise_df[mc].sum())

                            m_wise_df = pd.concat([m_wise_df, pd.DataFrame([gt_m_row])], ignore_index=True)

                            def hl_m_gt(r):
                                return ['background-color: #1E3A8A; color: white; font-weight: bold' if str(r['Month']) == 'GRAND TOTAL' else '' for _ in r]

                            m_fmt = {mc: format_lakhs for mc in mom_metric_cols}
                            st.dataframe(m_wise_df.style.apply(hl_m_gt, axis=1).format(m_fmt), use_container_width=True)

                            dl_m1, dl_m2 = st.columns(2)
                            with dl_m1:
                                st.download_button(
                                    "📥 Download Month-by-Month Breakdown (Excel)",
                                    data=to_excel(m_wise_df),
                                    file_name="Month_By_Month_TR_PR_Breakdown.xlsx",
                                    key="dl_m_by_m_rto",
                                    use_container_width=True
                                )
                            with dl_m2:
                                def to_combined_rto_excel(df_sum, df_mom):
                                    out_b = io.BytesIO()
                                    with pd.ExcelWriter(out_b, engine='openpyxl') as writer:
                                        df_sum.to_excel(writer, index=False, sheet_name='1_RTO_Compliance_Summary')
                                        df_mom.to_excel(writer, index=False, sheet_name='2_Month_By_Month_Breakdown')
                                    return out_b.getvalue()

                                st.download_button(
                                    "📊 Download Both Tables in One Excel (Summary + Month-by-Month)",
                                    data=to_combined_rto_excel(rto_summary_final, m_wise_df),
                                    file_name="Complete_RTO_Summary_And_Month_Wise.xlsx",
                                    type="primary",
                                    key="dl_both_rto_t3",
                                    use_container_width=True
                                )
                else:
                    st.warning("⚠️ No vehicles match your selected filters in the Summary Generator.")

            # =========================================================================
            # SUB-TAB 4: AGING RADAR & ESCALATION TRACKER
            # =========================================================================
            with rto_t4:
                st.subheader("⏳ Pending PR & TR Aging Radar")
                pend_pr_only = rto_df[rto_df['PR_Status'] == "PR Pending"].copy()

                if pend_pr_only.empty:
                    st.success("🎉 Zero Pending PR vehicles in the selected period!")
                else:
                    ag_c1, ag_c2 = st.columns([1.2, 1.8])
                    age_grp = pend_pr_only.groupby('RTO_Aging_Bucket', as_index=False).agg(
                        Pending_PR_Vehicles=('Chassis No.', 'count'),
                        TR_Also_Pending=('TR_Status', lambda s: (s == "TR Pending").sum())
                    )
                    with ag_c1:
                        st.markdown("**Pending PR by Aging Bucket**")
                        st.dataframe(age_grp, use_container_width=True)
                    with ag_c2:
                        fig_rto_age = px.bar(
                            age_grp, x='RTO_Aging_Bucket', y='Pending_PR_Vehicles',
                            color='RTO_Aging_Bucket', text_auto=True,
                            title="Pending PR Vehicles by Days Since Invoice",
                            color_discrete_sequence=px.colors.sequential.Reds_r
                        )
                        st.plotly_chart(fig_rto_age, use_container_width=True)

                    st.markdown("---")
                    st.markdown("#### 🚨 Escalation List: Vehicles Pending PR > 30 Days")
                    high_risk_df = pend_pr_only[pend_pr_only['Days_Since_Invoice'] > 30].sort_values('Days_Since_Invoice', ascending=False)
                    if not high_risk_df.empty:
                        esc_cols = [c for c in [
                            'Chassis No.', 'Customer Name', 'Invoice Date', 'Days_Since_Invoice', 'RTO_Aging_Bucket',
                            'Outlet', 'Segment', ret_col_rto, 'Model', 'Sales Consultant Name', 'ASM', 'SM',
                            'TR_Status', 'TR Number', 'TR Date', 'Application Number', 'RTA NAME',
                            'PR_Status', 'PR Ordered Status', 'PR STATUS REMARKS'
                        ] if c and c in high_risk_df.columns]
                        st.dataframe(high_risk_df[esc_cols], use_container_width=True)
                        st.download_button("📥 Download >30 Days Escalation List (Excel)", data=to_excel(high_risk_df[esc_cols]), file_name="RTO_High_Risk_Over_30Days.xlsx", key="dl_rto_esc")
                    else:
                        st.success("✅ No vehicles are overdue beyond 30 days!")

            # =========================================================================
            # SUB-TAB 5: COMPLETE RTO AUDIT LEDGER & 6-SHEET MASTER WORKBOOK
            # =========================================================================
            with rto_t5:
                st.subheader("📥 Complete Vehicle-wise RTO Audit Ledger & Multi-Sheet Export")
                q_ledger_mode = st.selectbox("Filter Audit Ledger View:", [
                    "All Vehicles (Complete TR & PR Status)",
                    "🔴 Only PR Pending Vehicles",
                    "🟠 Only TR Pending Vehicles",
                    "🟡 TR Issued but PR Pending Vehicles",
                    "🟢 Fully Registered (Both TR & PR Done)",
                    "🚨 Critical Overdue (>30 Days Pending PR)"
                ])

                ledger_df = rto_df.copy()
                if "Only PR Pending" in q_ledger_mode:
                    ledger_df = ledger_df[ledger_df['PR_Status'] == "PR Pending"]
                elif "Only TR Pending" in q_ledger_mode:
                    ledger_df = ledger_df[ledger_df['TR_Status'] == "TR Pending"]
                elif "TR Issued but PR Pending" in q_ledger_mode:
                    ledger_df = ledger_df[(ledger_df['TR_Status'] == "TR Issued") & (ledger_df['PR_Status'] == "PR Pending")]
                elif "Fully Registered" in q_ledger_mode:
                    ledger_df = ledger_df[(ledger_df['TR_Status'] == "TR Issued") & (ledger_df['PR_Status'] == "PR Registered")]
                elif "Critical Overdue" in q_ledger_mode:
                    ledger_df = ledger_df[(ledger_df['PR_Status'] == "PR Pending") & (ledger_df['Days_Since_Invoice'] > 30)]

                for d_c in ["TR Date", "PR REGISTRATION DATE", "PR Ordered Date"]:
                    if d_c in ledger_df.columns:
                        ledger_df[d_c] = ledger_df[d_c].apply(lambda x: format_rto_date_val(x, is_mgf=False))
                if "MGF DATE" in ledger_df.columns:
                    ledger_df["MGF DATE"] = ledger_df["MGF DATE"].apply(lambda x: format_rto_date_val(x, is_mgf=True))

                full_rto_cols = [c for c in [
                    'Invoice Date', 'Invoice No.', 'Chassis No.', 'Engine No', 'Customer Name',
                    'Segment', 'Outlet', ret_col_rto, 'Model', 'Variant', 'Colour',
                    'Sales Consultant Name', 'ASM', 'SM',
                    'TR_Status', 'TR Number', 'TR Date', 'Application Number', 'RTA NAME', 'TR Amount',
                    'PR_Status', 'PR Number', 'PR REGISTRATION DATE', 'MGF DATE', 'FUEL', 'VEHICLE CLASS',
                    'PR Ordered Date', 'PR Ordered Status', 'PR Ordered Amount', 'PR STATUS REMARKS',
                    'Days_Since_Invoice', 'RTO_Aging_Bucket'
                ] if c and c in ledger_df.columns]

                st.markdown(f"**Showing `{len(ledger_df)}` vehicles** in current ledger selection.")
                st.dataframe(ledger_df[full_rto_cols], use_container_width=True)

                dl_c1, dl_c2 = st.columns(2)
                with dl_c1:
                    st.download_button(
                        "📥 Download Filtered RTO Ledger (Excel)",
                        data=to_excel(ledger_df[full_rto_cols]),
                        file_name="Filtered_RTO_Compliance_Ledger.xlsx",
                        use_container_width=True
                    )
                with dl_c2:
                    def build_master_rto_workbook():
                        bio = io.BytesIO()
                        with pd.ExcelWriter(bio, engine='openpyxl') as writer:
                            if 'rto_summary_final' in locals():
                                rto_summary_final.to_excel(writer, index=False, sheet_name='1_Current_Summary')
                            rto_df[(rto_df['PR_Status'] == "PR Pending") & (rto_df['Days_Since_Invoice'] > 30)][full_rto_cols].to_excel(writer, index=False, sheet_name='2_Overdue_PR_30Days')
                            rto_df[rto_df['PR_Status'] == "PR Pending"][full_rto_cols].to_excel(writer, index=False, sheet_name='3_All_PR_Pending')
                            rto_df[rto_df['TR_Status'] == "TR Pending"][full_rto_cols].to_excel(writer, index=False, sheet_name='4_All_TR_Pending')
                            rto_df[(rto_df['TR_Status'] == "TR Issued") & (rto_df['PR_Status'] == "PR Pending")][full_rto_cols].to_excel(writer, index=False, sheet_name='5_TR_Done_PR_Pending')
                            rto_df[full_rto_cols].to_excel(writer, index=False, sheet_name='6_Complete_RTO_Ledger')
                        return bio.getvalue()

                    st.download_button(
                        "📊 Download 6-Sheet Master RTO Workbook (.xlsx)",
                        data=build_master_rto_workbook(),
                        file_name=f"Master_RTO_Compliance_Workbook_{g_start_date}_to_{g_end_date}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        type="primary",
                        use_container_width=True
                    )

                    
        # ==========================================
        # 7. F&I PAYOUT & PENETRATION COMMAND CENTER (ONE REPORT POWERED)
        # ==========================================
        elif selected_tab == "F&I Payout Tracker":
            def _parse_excel_pct_series(series: pd.Series) -> pd.Series:
                """Normalize ONE REPORT percentage columns where values may be decimals
                (0.02 -> 2.0%, 0.65 -> 65.0%), percentage strings ('2.25%', '70%'),
                numbers, or non-numeric markers ('STAFF', '%', blanks)."""
                parsed = []
                for val in series:
                    if pd.isna(val):
                        parsed.append(np.nan)
                        continue
                    if isinstance(val, str):
                        s = val.strip()
                        if not s or s.lower() in {"nan", "none", "na", "n/a", "-", "nil"}:
                            parsed.append(np.nan)
                            continue
                        has_pct = "%" in s
                        s_clean = s.replace("%", "").replace(",", "").strip()
                        try:
                            num = float(s_clean)
                        except ValueError:
                            parsed.append(np.nan)
                            continue
                        parsed.append(num if has_pct else (num * 100.0 if abs(num) <= 1.0 else num))
                    else:
                        try:
                            num = float(val)
                        except (TypeError, ValueError):
                            parsed.append(np.nan)
                            continue
                        parsed.append(num * 100.0 if abs(num) <= 1.0 else num)
                return pd.Series(parsed, index=series.index, dtype="float64")

            def _calc_finance_pct_metrics(d_fin: pd.DataFrame) -> dict:
                pct_s = _parse_excel_pct_series(d_fin["% of payout"]) if "% of payout" in d_fin.columns else pd.Series(np.nan, index=d_fin.index)
                loan_s = pd.to_numeric(d_fin["Loan Amount"], errors="coerce") if "Loan Amount" in d_fin.columns else pd.Series(np.nan, index=d_fin.index)
                pay_s = pd.to_numeric(d_fin["Finance Payout receivable"], errors="coerce") if "Finance Payout receivable" in d_fin.columns else pd.Series(0.0, index=d_fin.index)

                active_mask = pct_s > 0
                avg_decl_active = float(pct_s[active_mask].mean()) if active_mask.any() else 0.0
                avg_decl_all = float(pct_s.mean()) if pct_s.notna().any() else 0.0

                w_mask = active_mask & loan_s.gt(0) & pay_s.notna()
                loan_weighted_pct = (
                    float((pay_s[w_mask].sum() / loan_s[w_mask].sum()) * 100.0)
                    if w_mask.any() and loan_s[w_mask].sum() > 0
                    else 0.0
                )

                return {
                    "pct_clean": pct_s,
                    "avg_decl_active": avg_decl_active,
                    "avg_decl_all": avg_decl_all,
                    "loan_weighted_pct": loan_weighted_pct,
                    "active_cnt": int(active_mask.sum()),
                    "valid_cnt": int(pct_s.notna().sum()),
                }

            def _calc_insurance_pct_metrics(d_ins: pd.DataFrame) -> dict:
                disc_s = _parse_excel_pct_series(d_ins["INS DISCOUNT %"]) if "INS DISCOUNT %" in d_ins.columns else pd.Series(np.nan, index=d_ins.index)
                active_mask = disc_s > 0
                return {
                    "disc_clean": disc_s,
                    "avg_disc_active": float(disc_s[active_mask].mean()) if active_mask.any() else 0.0,
                    "avg_disc_all": float(disc_s.mean()) if disc_s.notna().any() else 0.0,
                    "active_cnt": int(active_mask.sum()),
                    "valid_cnt": int(disc_s.notna().sum()),
                }

            st.header("🏦 Finance & Insurance Command Center — Penetration, Payouts & Premium Analytics")
            st.info("💡 Powered directly by **ONE REPORT** (`FINANCE IN/OUT`, `Loan Amount`, `% of payout`, `Finance Payout receivable`, `INSURANCE IN/OUT`, `IDV`, `OD PREMIUM`, `PREMIUM`, `INS DISCOUNT %`) across Outlets, Banks, Insurers, and Sales Teams.")

            fi_base = df.copy()
            fi_base["Month_Lbl"] = fi_base["Invoice Date"].dt.strftime("%b-%Y") if "Invoice Date" in fi_base.columns else "Unknown"
            fi_base["Month_Sort"] = fi_base["Invoice Date"].dt.to_period("M").astype(str) if "Invoice Date" in fi_base.columns else "Unknown"

            for cat_c, def_s in [
                ("Segment", "PV"), ("Outlet", "Unknown"), ("SM", "Unknown"), ("ASM", "Unknown"),
                ("Sales Consultant Name", "Unknown"), ("Model", "Unknown"),
                ("FINANCE IN/OUT", "UNKNOWN"), ("Name of the Financier", "UNKNOWN"),
                ("INSURANCE IN/OUT", "UNKNOWN"), ("Insurance Company Name", "UNKNOWN"),
                ("Policy NO", "")
            ]:
                if cat_c not in fi_base.columns:
                    fi_base[cat_c] = def_s
                fi_base[cat_c] = fi_base[cat_c].fillna(def_s).astype(str).str.strip().replace({"": def_s, "nan": def_s, "None": def_s, "NAN": def_s})

            for num_c in [
                "Sale Invoice Amount With GST", "Loan Amount", "% of payout",
                "Finance Payout receivable", "IDV", "OD PREMIUM", "PREMIUM", "INS DISCOUNT %"
            ]:
                if num_c not in fi_base.columns:
                    fi_base[num_c] = 0.0
                fi_base[num_c] = pd.to_numeric(fi_base[num_c], errors="coerce").fillna(0.0)

            fi_base["Fin_Type_Norm"] = fi_base["FINANCE IN/OUT"].str.upper()
            fi_base["Ins_Type_Norm"] = fi_base["INSURANCE IN/OUT"].str.upper()

            fi_base["Is_Fin_In"] = (fi_base["Fin_Type_Norm"] == "IN HOUSE").astype(int)
            fi_base["Is_Fin_Out"] = (fi_base["Fin_Type_Norm"] == "OUT HOUSE").astype(int)
            fi_base["Is_Fin_Cash"] = fi_base["Fin_Type_Norm"].isin(["OWN FUNDS", "LEASE"]).astype(int)
            fi_base["Is_Fin_Eligible"] = (fi_base["Is_Fin_In"] + fi_base["Is_Fin_Out"]).astype(int)

            fi_base["Is_Ins_In"] = (fi_base["Ins_Type_Norm"] == "IN HOUSE").astype(int)
            fi_base["Is_Ins_Out"] = (fi_base["Ins_Type_Norm"] == "OUT HOUSE").astype(int)
            fi_base["Is_Ins_Eligible"] = (fi_base["Is_Ins_In"] + fi_base["Is_Ins_Out"]).astype(int)

            with st.expander("🔍 F&I Multi-Dimensional Slicer (Month, Outlet, Segment, SM, ASM, Consultant, Model, Bank, Insurer)", expanded=True):
                fs1, fs2, fs3, fs4 = st.columns(4)
                with fs1:
                    sel_fi_months = st.multiselect("📅 Invoice Month:", sorted(fi_base["Month_Lbl"].unique().tolist()), key="fi_m_sel")
                    sel_fi_segs = st.multiselect("🚗 Segment:", sorted(fi_base["Segment"].unique().tolist()), key="fi_seg_sel")
                with fs2:
                    sel_fi_outs = st.multiselect("🏢 Outlet:", sorted(fi_base["Outlet"].unique().tolist()), key="fi_out_sel")
                    sel_fi_mods = st.multiselect("🚙 Model:", sorted(fi_base["Model"].unique().tolist()), key="fi_mod_sel")
                with fs3:
                    sel_fi_sms = st.multiselect("🕴️ Sales Manager (SM):", sorted(fi_base["SM"].unique().tolist()), key="fi_sm_sel")
                    sel_fi_asms = st.multiselect("👔 ASM:", sorted(fi_base["ASM"].unique().tolist()), key="fi_asm_sel")
                with fs4:
                    sel_fi_fscs = st.multiselect("👨‍💼 Sales Consultant (FSC):", sorted(fi_base["Sales Consultant Name"].unique().tolist()), key="fi_fsc_sel")
                    sel_fi_banks = st.multiselect("🏦 Financier / Bank:", sorted([b for b in fi_base["Name of the Financier"].unique().tolist() if b != "UNKNOWN"]), key="fi_bank_sel")
                sel_fi_ins_cos = st.multiselect("🛡️ Insurance Company:", sorted([i for i in fi_base["Insurance Company Name"].unique().tolist() if i != "UNKNOWN"]), key="fi_insco_sel")

            fi_df = fi_base.copy()
            if sel_fi_months: fi_df = fi_df[fi_df["Month_Lbl"].isin(sel_fi_months)]
            if sel_fi_segs: fi_df = fi_df[fi_df["Segment"].isin(sel_fi_segs)]
            if sel_fi_outs: fi_df = fi_df[fi_df["Outlet"].isin(sel_fi_outs)]
            if sel_fi_mods: fi_df = fi_df[fi_df["Model"].isin(sel_fi_mods)]
            if sel_fi_sms: fi_df = fi_df[fi_df["SM"].isin(sel_fi_sms)]
            if sel_fi_asms: fi_df = fi_df[fi_df["ASM"].isin(sel_fi_asms)]
            if sel_fi_fscs: fi_df = fi_df[fi_df["Sales Consultant Name"].isin(sel_fi_fscs)]
            if sel_fi_banks: fi_df = fi_df[fi_df["Name of the Financier"].isin(sel_fi_banks)]
            if sel_fi_ins_cos: fi_df = fi_df[fi_df["Insurance Company Name"].isin(sel_fi_ins_cos)]

            tot_cars_fi = len(fi_df)
            fin_in_df = fi_df[fi_df["Is_Fin_In"] == 1].copy()
            fin_out_df = fi_df[fi_df["Is_Fin_Out"] == 1].copy()
            fin_cash_cnt = int(fi_df["Is_Fin_Cash"].sum())
            fin_in_cnt = len(fin_in_df)
            fin_out_cnt = len(fin_out_df)
            fin_elig_cnt = fin_in_cnt + fin_out_cnt
            fin_pen_pct = (fin_in_cnt / fin_elig_cnt * 100.0) if fin_elig_cnt > 0 else 0.0

            fin_stats = _calc_finance_pct_metrics(fin_in_df)
            fin_in_df["Payout_Pct_Clean"] = fin_stats["pct_clean"]

            tot_loan_amt = float(fin_in_df["Loan Amount"].sum())
            tot_inv_fin_in = float(fin_in_df["Sale Invoice Amount With GST"].sum())
            avg_ltv_pct = (tot_loan_amt / tot_inv_fin_in * 100.0) if tot_inv_fin_in > 0 else 0.0
            tot_fin_payout = float(fin_in_df["Finance Payout receivable"].sum())
            eff_payout_pct = (tot_fin_payout / tot_loan_amt * 100.0) if tot_loan_amt > 0 else 0.0
            avg_payout_per_case = (tot_fin_payout / fin_in_cnt) if fin_in_cnt > 0 else 0.0

            ins_in_df = fi_df[fi_df["Is_Ins_In"] == 1].copy()
            ins_out_df = fi_df[fi_df["Is_Ins_Out"] == 1].copy()
            ins_in_cnt = len(ins_in_df)
            ins_out_cnt = len(ins_out_df)
            ins_elig_cnt = ins_in_cnt + ins_out_cnt
            ins_pen_pct = (ins_in_cnt / ins_elig_cnt * 100.0) if ins_elig_cnt > 0 else 0.0

            ins_stats = _calc_insurance_pct_metrics(ins_in_df)
            ins_in_df["Disc_Pct_Clean"] = ins_stats["disc_clean"]

            tot_idv_amt = float(ins_in_df["IDV"].sum())
            tot_od_prem = float(ins_in_df["OD PREMIUM"].sum())
            tot_gross_prem = float(ins_in_df["PREMIUM"].sum())
            avg_prem_per_car = (tot_gross_prem / ins_in_cnt) if ins_in_cnt > 0 else 0.0
            avg_ins_disc = ins_stats["avg_disc_active"]

            st.markdown(f"""
            <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap:12px; margin:10px 0 18px 0;">
                <div style="background:#eff6ff; padding:14px; border-radius:10px; border-left:4px solid #1d4ed8; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#1e40af; font-weight:700;">💳 FINANCE PENETRATION</div>
                    <div style="font-size:22px; font-weight:800; color:#1e3a8a;">{fin_pen_pct:.1f}%</div>
                    <div style="font-size:11px; color:#1d4ed8;">IN: {format_lakhs(fin_in_cnt)} | OUT: {format_lakhs(fin_out_cnt)} | Cash: {format_lakhs(fin_cash_cnt)}</div>
                </div>
                <div style="background:#f0fdf4; padding:14px; border-radius:10px; border-left:4px solid #16a34a; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#166534; font-weight:700;">💰 FINANCE PAYOUT RECEIVABLE</div>
                    <div style="font-size:20px; font-weight:800; color:#14532d;">₹ {format_lakhs(tot_fin_payout)}</div>
                    <div style="font-size:11px; color:#15803d;">Eff. Payout: {eff_payout_pct:.2f}% | Avg/Case: ₹ {format_lakhs(avg_payout_per_case)}</div>
                </div>
                <div style="background:#ffffff; padding:14px; border-radius:10px; border-left:4px solid #0284c7; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#0369a1; font-weight:700;">🏦 IN-HOUSE LOAN VOLUME</div>
                    <div style="font-size:20px; font-weight:800; color:#0f172a;">₹ {format_lakhs(tot_loan_amt)}</div>
                    <div style="font-size:11px; color:#0284c7;">Avg LTV: {avg_ltv_pct:.1f}% of Invoice</div>
                </div>
                <div style="background:#faf5ff; padding:14px; border-radius:10px; border-left:4px solid #7c3aed; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#5b21b6; font-weight:700;">🛡️ INSURANCE PENETRATION</div>
                    <div style="font-size:22px; font-weight:800; color:#4c1d95;">{ins_pen_pct:.1f}%</div>
                    <div style="font-size:11px; color:#6d28d9;">IN: {format_lakhs(ins_in_cnt)} | OUT: {format_lakhs(ins_out_cnt)} (Total: {format_lakhs(tot_cars_fi)})</div>
                </div>
                <div style="background:#fffbeb; padding:14px; border-radius:10px; border-left:4px solid #d97706; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#92400e; font-weight:700;">📄 INSURANCE GROSS PREMIUM</div>
                    <div style="font-size:20px; font-weight:800; color:#78350f;">₹ {format_lakhs(tot_gross_prem)}</div>
                    <div style="font-size:11px; color:#b45309;">OD: ₹ {format_lakhs(tot_od_prem)} | Avg/Car: ₹ {format_lakhs(avg_prem_per_car)}</div>
                </div>
                <div style="background:#f8fafc; padding:14px; border-radius:10px; border-left:4px solid #475569; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                    <div style="font-size:11px; color:#334155; font-weight:700;">🏷️ TOTAL IDV & AVG DISC</div>
                    <div style="font-size:20px; font-weight:800; color:#0f172a;">₹ {format_lakhs(tot_idv_amt)}</div>
                    <div style="font-size:11px; color:#475569;">Avg Ins Disc (>0): {avg_ins_disc:.1f}% (All: {ins_stats['avg_disc_all']:.1f}%)</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            fi_sub_names = get_allowed_subtabs(
                "F&I Payout Tracker",
                [
                    "💳 1. Finance & Bank Payout Command",
                    "🛡️ 2. Insurance & Policy Analytics",
                    "🏆 3. Team & Outlet F&I Scorecard (Rankings)",
                    "📈 4. Month-on-Month F&I Trend",
                    "🔍 5. Vehicle Audit Ledger & Master Workbook"
                ]
            )
            fi_tabs = st.tabs(fi_sub_names)
            fi_tab_map = dict(zip(fi_sub_names, fi_tabs))

            # =========================================================================
            # SUB-TAB 1: FINANCE & BANK PAYOUT COMMAND
            # =========================================================================
            if "💳 1. Finance & Bank Payout Command" in fi_tab_map:
                with fi_tab_map["💳 1. Finance & Bank Payout Command"]:
                    st.subheader("💳 Bank / Financier-Wise In-House Volume, LTV & Commission Receivable")
                    if fin_in_df.empty:
                        st.warning("⚠️ No In-House Finance cases found for the selected filters.")
                    else:
                        bank_grp = fin_in_df.groupby("Name of the Financier", as_index=False).agg(
                            Cases=("Chassis No.", "count"),
                            Invoice_Value=("Sale Invoice Amount With GST", "sum"),
                            Loan_Amount=("Loan Amount", "sum"),
                            Active_Payout_Pct_Avg=("Payout_Pct_Clean", lambda s: float(s[s > 0].mean()) if (s > 0).any() else 0.0),
                            All_Valid_Payout_Pct_Avg=("Payout_Pct_Clean", lambda s: float(s.mean()) if s.notna().any() else 0.0),
                            Payout_Receivable=("Finance Payout receivable", "sum"),
                            Missing_Payout_Cases=("Finance Payout receivable", lambda s: int((s <= 0).sum()))
                        ).sort_values("Payout_Receivable", ascending=False)

                        bank_grp["Share_%"] = (bank_grp["Cases"] / fin_in_cnt * 100.0) if fin_in_cnt > 0 else 0.0
                        bank_grp["Avg_Loan_Size"] = np.where(bank_grp["Cases"] > 0, bank_grp["Loan_Amount"] / bank_grp["Cases"], 0.0)
                        bank_grp["Loan_Weighted_Pct"] = np.where(
                            bank_grp["Loan_Amount"] > 0,
                            (bank_grp["Payout_Receivable"] / bank_grp["Loan_Amount"]) * 100.0,
                            0.0
                        )
                        bank_grp["Avg_Payout_Case"] = np.where(bank_grp["Cases"] > 0, bank_grp["Payout_Receivable"] / bank_grp["Cases"], 0.0)

                        gt_bk = pd.DataFrame([{
                            "Name of the Financier": "GRAND TOTAL",
                            "Cases": bank_grp["Cases"].sum(),
                            "Share_%": 100.0,
                            "Invoice_Value": bank_grp["Invoice_Value"].sum(),
                            "Loan_Amount": bank_grp["Loan_Amount"].sum(),
                            "Avg_Loan_Size": (bank_grp["Loan_Amount"].sum() / bank_grp["Cases"].sum()) if bank_grp["Cases"].sum() > 0 else 0.0,
                            "Active_Payout_Pct_Avg": fin_stats["avg_decl_active"],
                            "All_Valid_Payout_Pct_Avg": fin_stats["avg_decl_all"],
                            "Loan_Weighted_Pct": (bank_grp["Payout_Receivable"].sum() / bank_grp["Loan_Amount"].sum() * 100.0) if bank_grp["Loan_Amount"].sum() > 0 else 0.0,
                            "Payout_Receivable": bank_grp["Payout_Receivable"].sum(),
                            "Avg_Payout_Case": (bank_grp["Payout_Receivable"].sum() / bank_grp["Cases"].sum()) if bank_grp["Cases"].sum() > 0 else 0.0,
                            "Missing_Payout_Cases": bank_grp["Missing_Payout_Cases"].sum()
                        }])
                        bank_disp = pd.concat([bank_grp, gt_bk], ignore_index=True)

                        st.dataframe(
                            bank_disp.style.apply(
                                lambda r: ["background-color: #1E3A8A; color: white; font-weight: bold" if str(r.get("Name of the Financier", "")) == "GRAND TOTAL" else "" for _ in r],
                                axis=1
                            ).format({
                                "Cases": "{:.0f}", "Share_%": "{:.1f}%",
                                "Invoice_Value": lambda x: f"₹ {format_lakhs(x)}",
                                "Loan_Amount": lambda x: f"₹ {format_lakhs(x)}",
                                "Avg_Loan_Size": lambda x: f"₹ {format_lakhs(x)}",
                                "Active_Payout_Pct_Avg": "{:.2f}%",
                                "All_Valid_Payout_Pct_Avg": "{:.2f}%",
                                "Loan_Weighted_Pct": "{:.2f}%",
                                "Payout_Receivable": lambda x: f"₹ {format_lakhs(x)}",
                                "Avg_Payout_Case": lambda x: f"₹ {format_lakhs(x)}",
                                "Missing_Payout_Cases": "{:.0f}"
                            }),
                            use_container_width=True
                        )

                        bc1, bc2 = st.columns(2)
                        with bc1:
                            fig_bk1 = px.bar(bank_grp, x="Name of the Financier", y="Payout_Receivable", text_auto=True, title="💰 Payout Receivable by Financier (₹)", color="Loan_Weighted_Pct", color_continuous_scale="Blues")
                            st.plotly_chart(fig_bk1, use_container_width=True)
                        with bc2:
                            fig_bk2 = px.pie(bank_grp, values="Cases", names="Name of the Financier", hole=0.45, title="🏦 Bank Market Share (In-House Cases)")
                            st.plotly_chart(fig_bk2, use_container_width=True)

                        miss_pay_df = fin_in_df[fin_in_df["Finance Payout receivable"] <= 0].copy()
                        if not miss_pay_df.empty:
                            st.warning(f"🚨 **{len(miss_pay_df)} In-House Finance vehicles** have `₹ 0` / missing `Finance Payout receivable`! Review below:")
                            mp_cols = [c for c in ["Invoice Date", "Chassis No.", "Customer Name", "Outlet", "Segment", "Model", "Sales Consultant Name", "Name of the Financier", "Loan Amount", "% of payout", "Finance Payout receivable"] if c in miss_pay_df.columns]
                            st.dataframe(miss_pay_df[mp_cols], use_container_width=True)

            # =========================================================================
            # SUB-TAB 2: INSURANCE & POLICY ANALYTICS
            # =========================================================================
            if "🛡️ 2. Insurance & Policy Analytics" in fi_tab_map:
                with fi_tab_map["🛡️ 2. Insurance & Policy Analytics"]:
                    st.subheader("🛡️ Insurance Company-Wise Policies, IDV, OD Premium & Gross Premium")
                    if ins_in_df.empty:
                        st.warning("⚠️ No In-House Insurance policies found for the selected filters.")
                    else:
                        ins_grp = ins_in_df.groupby("Insurance Company Name", as_index=False).agg(
                            Policies=("Chassis No.", "count"),
                            Total_IDV=("IDV", "sum"),
                            Total_OD_Premium=("OD PREMIUM", "sum"),
                            Total_Gross_Premium=("PREMIUM", "sum"),
                            Active_Discount_Pct_Avg=("Disc_Pct_Clean", lambda s: float(s[s > 0].mean()) if (s > 0).any() else 0.0),
                            All_Valid_Discount_Pct_Avg=("Disc_Pct_Clean", lambda s: float(s.mean()) if s.notna().any() else 0.0),
                            Missing_Policy_No=("Policy NO", lambda s: int(s.astype(str).str.strip().isin(["", "0", "0.0", "NAN", "NONE"]).sum()))
                        ).sort_values("Policies", ascending=False)

                        ins_grp["Share_%"] = (ins_grp["Policies"] / ins_in_cnt * 100.0) if ins_in_cnt > 0 else 0.0
                        ins_grp["Avg_IDV"] = np.where(ins_grp["Policies"] > 0, ins_grp["Total_IDV"] / ins_grp["Policies"], 0.0)
                        ins_grp["Avg_Premium"] = np.where(ins_grp["Policies"] > 0, ins_grp["Total_Gross_Premium"] / ins_grp["Policies"], 0.0)

                        gt_ins = pd.DataFrame([{
                            "Insurance Company Name": "GRAND TOTAL",
                            "Policies": ins_grp["Policies"].sum(),
                            "Share_%": 100.0,
                            "Total_IDV": ins_grp["Total_IDV"].sum(),
                            "Avg_IDV": (ins_grp["Total_IDV"].sum() / ins_grp["Policies"].sum()) if ins_grp["Policies"].sum() > 0 else 0.0,
                            "Total_OD_Premium": ins_grp["Total_OD_Premium"].sum(),
                            "Total_Gross_Premium": ins_grp["Total_Gross_Premium"].sum(),
                            "Avg_Premium": (ins_grp["Total_Gross_Premium"].sum() / ins_grp["Policies"].sum()) if ins_grp["Policies"].sum() > 0 else 0.0,
                            "Active_Discount_Pct_Avg": ins_stats["avg_disc_active"],
                            "All_Valid_Discount_Pct_Avg": ins_stats["avg_disc_all"],
                            "Missing_Policy_No": ins_grp["Missing_Policy_No"].sum()
                        }])
                        ins_disp = pd.concat([ins_grp, gt_ins], ignore_index=True)

                        st.dataframe(
                            ins_disp.style.apply(
                                lambda r: ["background-color: #1E3A8A; color: white; font-weight: bold" if str(r.get("Insurance Company Name", "")) == "GRAND TOTAL" else "" for _ in r],
                                axis=1
                            ).format({
                                "Policies": "{:.0f}", "Share_%": "{:.1f}%",
                                "Total_IDV": lambda x: f"₹ {format_lakhs(x)}",
                                "Avg_IDV": lambda x: f"₹ {format_lakhs(x)}",
                                "Total_OD_Premium": lambda x: f"₹ {format_lakhs(x)}",
                                "Total_Gross_Premium": lambda x: f"₹ {format_lakhs(x)}",
                                "Avg_Premium": lambda x: f"₹ {format_lakhs(x)}",
                                "Active_Discount_Pct_Avg": "{:.2f}%",
                                "All_Valid_Discount_Pct_Avg": "{:.2f}%",
                                "Missing_Policy_No": "{:.0f}"
                            }),
                            use_container_width=True
                        )

                        ic1, ic2 = st.columns(2)
                        with ic1:
                            fig_ic1 = px.bar(ins_grp, x="Insurance Company Name", y="Policies", text_auto=True, title="🛡️ Policies Issued by Insurance Company", color="Policies", color_continuous_scale="Purples")
                            st.plotly_chart(fig_ic1, use_container_width=True)
                        with ic2:
                            fig_ic2 = px.bar(ins_grp, x="Insurance Company Name", y=["Total_OD_Premium", "Total_Gross_Premium"], barmode="group", title="📄 OD Premium vs Total Gross Premium (₹)")
                            st.plotly_chart(fig_ic2, use_container_width=True)

            # =========================================================================
            # SUB-TAB 3: TEAM & OUTLET F&I SCORECARD (RANKINGS)
            # =========================================================================
            if "🏆 3. Team & Outlet F&I Scorecard (Rankings)" in fi_tab_map:
                with fi_tab_map["🏆 3. Team & Outlet F&I Scorecard (Rankings)"]:
                    st.subheader("🏆 Team, Outlet & Model F&I Penetration & Commission Leaderboard")
                    sc_dim_choice = st.radio(
                        "Group Scorecard By:",
                        ["🏢 Outlet Wise", "🚗 Segment Wise", "🕴️ SM Wise", "👔 ASM Wise", "👨‍💼 FSC Wise", "🚙 Model Wise"],
                        horizontal=True, key="fi_sc_dim_rad"
                    )
                    dim_map_fi = {
                        "🏢 Outlet Wise": ["Outlet"],
                        "🚗 Segment Wise": ["Segment"],
                        "🕴️ SM Wise": ["SM", "Segment"],
                        "👔 ASM Wise": ["ASM", "SM", "Segment"],
                        "👨‍💼 FSC Wise": ["Sales Consultant Name", "Outlet", "ASM", "Segment"],
                        "🚙 Model Wise": ["Model", "Segment"]
                    }
                    g_fi_cols = dim_map_fi[sc_dim_choice]

                    if fi_df.empty:
                        st.info("ℹ️ No records in current filter.")
                    else:
                        sc_fi = fi_df.groupby(g_fi_cols, as_index=False).agg(
                            Total_Cars=("Chassis No.", "count"),
                            Fin_In=("Is_Fin_In", "sum"),
                            Fin_Out=("Is_Fin_Out", "sum"),
                            Fin_Elig=("Is_Fin_Eligible", "sum"),
                            Loan_Volume=("Loan Amount", "sum"),
                            Fin_Payout=("Finance Payout receivable", "sum"),
                            Ins_In=("Is_Ins_In", "sum"),
                            Ins_Out=("Is_Ins_Out", "sum"),
                            Ins_Elig=("Is_Ins_Eligible", "sum"),
                            Gross_Premium=("PREMIUM", "sum")
                        )
                        sc_fi["Fin_In_%"] = np.where(sc_fi["Fin_Elig"] > 0, sc_fi["Fin_In"] / sc_fi["Fin_Elig"] * 100.0, 0.0)
                        sc_fi["Ins_In_%"] = np.where(sc_fi["Ins_Elig"] > 0, sc_fi["Ins_In"] / sc_fi["Ins_Elig"] * 100.0, 0.0)
                        sc_fi["Loan_Weighted_Payout_%"] = np.where(sc_fi["Loan_Volume"] > 0, sc_fi["Fin_Payout"] / sc_fi["Loan_Volume"] * 100.0, 0.0)
                        sc_fi["Avg_Payout_Car"] = np.where(sc_fi["Fin_In"] > 0, sc_fi["Fin_Payout"] / sc_fi["Fin_In"], 0.0)
                        sc_fi = sc_fi.sort_values(["Fin_Payout", "Fin_In", "Ins_In"], ascending=[False, False, False]).reset_index(drop=True)
                        sc_fi.insert(0, "Rank", range(1, len(sc_fi) + 1))

                        disp_fi_sc_cols = ["Rank"] + g_fi_cols + ["Total_Cars", "Fin_In", "Fin_Out", "Fin_In_%", "Loan_Volume", "Fin_Payout", "Loan_Weighted_Payout_%", "Avg_Payout_Car", "Ins_In", "Ins_Out", "Ins_In_%", "Gross_Premium"]
                        gt_fisc = {c: "" for c in disp_fi_sc_cols}
                        gt_fisc["Rank"] = "TOTAL"
                        gt_fisc[g_fi_cols[0]] = "GRAND TOTAL"
                        for c_s in ["Total_Cars", "Fin_In", "Fin_Out", "Loan_Volume", "Fin_Payout", "Ins_In", "Ins_Out", "Gross_Premium"]:
                            gt_fisc[c_s] = sc_fi[c_s].sum()
                        gt_fisc["Fin_In_%"] = (sc_fi["Fin_In"].sum() / sc_fi["Fin_Elig"].sum() * 100.0) if sc_fi["Fin_Elig"].sum() > 0 else 0.0
                        gt_fisc["Ins_In_%"] = (sc_fi["Ins_In"].sum() / sc_fi["Ins_Elig"].sum() * 100.0) if sc_fi["Ins_Elig"].sum() > 0 else 0.0
                        gt_fisc["Loan_Weighted_Payout_%"] = (sc_fi["Fin_Payout"].sum() / sc_fi["Loan_Volume"].sum() * 100.0) if sc_fi["Loan_Volume"].sum() > 0 else 0.0
                        gt_fisc["Avg_Payout_Car"] = (sc_fi["Fin_Payout"].sum() / sc_fi["Fin_In"].sum()) if sc_fi["Fin_In"].sum() > 0 else 0.0

                        sc_fi_final = pd.concat([sc_fi[disp_fi_sc_cols], pd.DataFrame([gt_fisc])], ignore_index=True)
                        st.dataframe(
                            sc_fi_final.style.apply(
                                lambda r: ["background-color: #1E3A8A; color: white; font-weight: bold" if str(r.get("Rank", "")) == "TOTAL" else "" for _ in r],
                                axis=1
                            ).format({
                                "Total_Cars": "{:.0f}", "Fin_In": "{:.0f}", "Fin_Out": "{:.0f}", "Fin_In_%": "{:.1f}%",
                                "Loan_Volume": lambda x: f"₹ {format_lakhs(x)}",
                                "Fin_Payout": lambda x: f"₹ {format_lakhs(x)}",
                                "Loan_Weighted_Payout_%": "{:.2f}%",
                                "Avg_Payout_Car": lambda x: f"₹ {format_lakhs(x)}",
                                "Ins_In": "{:.0f}", "Ins_Out": "{:.0f}", "Ins_In_%": "{:.1f}%",
                                "Gross_Premium": lambda x: f"₹ {format_lakhs(x)}"
                            }),
                            use_container_width=True, height=520
                        )
                        st.download_button(
                            f"📥 Download {sc_dim_choice} F&I Scorecard (.xlsx)",
                            data=to_excel(sc_fi_final),
                            file_name=f"FI_Scorecard_{sc_dim_choice.split()[1]}.xlsx",
                            key="dl_fi_sc_btn"
                        )

            # =========================================================================
            # SUB-TAB 4: MONTH-ON-MONTH F&I TREND
            # =========================================================================
            if "📈 4. Month-on-Month F&I Trend" in fi_tab_map:
                with fi_tab_map["📈 4. Month-on-Month F&I Trend"]:
                    st.subheader("📈 Month-on-Month Finance & Insurance Penetration, Payouts & Premium")
                    if fi_df.empty:
                        st.info("ℹ️ No data available for current filters.")
                    else:
                        mom_fi = fi_df.groupby(["Month_Sort", "Month_Lbl"], as_index=False).agg(
                            Total_Cars=("Chassis No.", "count"),
                            Fin_In=("Is_Fin_In", "sum"),
                            Fin_Out=("Is_Fin_Out", "sum"),
                            Fin_Elig=("Is_Fin_Eligible", "sum"),
                            Loan_Volume=("Loan Amount", "sum"),
                            Fin_Payout=("Finance Payout receivable", "sum"),
                            Ins_In=("Is_Ins_In", "sum"),
                            Ins_Out=("Is_Ins_Out", "sum"),
                            Ins_Elig=("Is_Ins_Eligible", "sum"),
                            Gross_Premium=("PREMIUM", "sum")
                        ).sort_values("Month_Sort")

                        mom_fi["Fin_In_%"] = np.where(mom_fi["Fin_Elig"] > 0, mom_fi["Fin_In"] / mom_fi["Fin_Elig"] * 100.0, 0.0)
                        mom_fi["Ins_In_%"] = np.where(mom_fi["Ins_Elig"] > 0, mom_fi["Ins_In"] / mom_fi["Ins_Elig"] * 100.0, 0.0)
                        mom_fi["Loan_Weighted_Payout_%"] = np.where(mom_fi["Loan_Volume"] > 0, mom_fi["Fin_Payout"] / mom_fi["Loan_Volume"] * 100.0, 0.0)

                        mom_fi_disp = mom_fi[["Month_Lbl", "Total_Cars", "Fin_In", "Fin_Out", "Fin_In_%", "Loan_Volume", "Fin_Payout", "Loan_Weighted_Payout_%", "Ins_In", "Ins_Out", "Ins_In_%", "Gross_Premium"]].copy()
                        st.dataframe(
                            mom_fi_disp.style.format({
                                "Total_Cars": "{:.0f}", "Fin_In": "{:.0f}", "Fin_Out": "{:.0f}", "Fin_In_%": "{:.1f}%",
                                "Loan_Volume": lambda x: f"₹ {format_lakhs(x)}",
                                "Fin_Payout": lambda x: f"₹ {format_lakhs(x)}",
                                "Loan_Weighted_Payout_%": "{:.2f}%",
                                "Ins_In": "{:.0f}", "Ins_Out": "{:.0f}", "Ins_In_%": "{:.1f}%",
                                "Gross_Premium": lambda x: f"₹ {format_lakhs(x)}"
                            }),
                            use_container_width=True
                        )

                        mt1, mt2 = st.columns(2)
                        with mt1:
                            st.plotly_chart(px.line(mom_fi_disp, x="Month_Lbl", y=["Fin_In_%", "Ins_In_%"], markers=True, title="📈 Month-Wise Finance In-House % vs Insurance In-House %"), use_container_width=True)
                        with mt2:
                            st.plotly_chart(px.bar(mom_fi_disp, x="Month_Lbl", y=["Fin_Payout", "Gross_Premium"], barmode="group", title="💰 Month-Wise Finance Payout vs Insurance Gross Premium"), use_container_width=True)

            # =========================================================================
            # SUB-TAB 5: VEHICLE AUDIT LEDGER & MASTER WORKBOOK
            # =========================================================================
            if "🔍 5. Vehicle Audit Ledger & Master Workbook" in fi_tab_map:
                with fi_tab_map["🔍 5. Vehicle Audit Ledger & Master Workbook"]:
                    st.subheader("🔍 Vehicle-Level F&I Audit Ledger & Multi-Sheet Excel Export")
                    audit_mode = st.selectbox("Filter Audit Vehicles:", [
                        "All Filtered Vehicles",
                        "💳 In-House Finance Cases Only",
                        "🚨 In-House Finance with Zero/Missing Payout (₹ 0)",
                        "🔴 Out-House Finance Cases (Lost Bank Opportunity)",
                        "🛡️ In-House Insurance Cases Only",
                        "⚠️ In-House Insurance Missing Policy Number",
                        "🟠 Out-House Insurance Cases (Lost Policy Opportunity)"
                    ], key="fi_audit_mode_sel")

                    aud_df = fi_df.copy()
                    if "In-House Finance Cases Only" in audit_mode:
                        aud_df = aud_df[aud_df["Is_Fin_In"] == 1]
                    elif "Zero/Missing Payout" in audit_mode:
                        aud_df = aud_df[(aud_df["Is_Fin_In"] == 1) & (aud_df["Finance Payout receivable"] <= 0)]
                    elif "Out-House Finance Cases" in audit_mode:
                        aud_df = aud_df[aud_df["Is_Fin_Out"] == 1]
                    elif "In-House Insurance Cases Only" in audit_mode:
                        aud_df = aud_df[aud_df["Is_Ins_In"] == 1]
                    elif "Missing Policy Number" in audit_mode:
                        aud_df = aud_df[(aud_df["Is_Ins_In"] == 1) & (aud_df["Policy NO"].str.upper().isin(["", "0", "0.0", "NAN", "NONE"]))]
                    elif "Out-House Insurance Cases" in audit_mode:
                        aud_df = aud_df[aud_df["Is_Ins_Out"] == 1]

                    aud_cols = [c for c in [
                        "Invoice Date", "Chassis No.", "Customer Name", "Outlet", "Segment", "Model",
                        "Sales Consultant Name", "ASM", "SM", "Sale Invoice Amount With GST",
                        "FINANCE IN/OUT", "Name of the Financier", "Loan Amount", "% of payout", "Finance Payout receivable",
                        "INSURANCE IN/OUT", "Insurance Company Name", "Policy NO", "IDV", "OD PREMIUM", "PREMIUM", "INS DISCOUNT %"
                    ] if c in aud_df.columns]

                    st.markdown(f"**Showing `{len(aud_df)}` vehicles** | Payout Receivable: **`₹ {format_lakhs(aud_df['Finance Payout receivable'].sum())}`** | Gross Insurance Premium: **`₹ {format_lakhs(aud_df['PREMIUM'].sum())}`**")
                    st.dataframe(aud_df[aud_cols], use_container_width=True)

                    dl_fi1, dl_fi2 = st.columns(2)
                    with dl_fi1:
                        st.download_button(
                            "📥 Download Filtered F&I Ledger (.xlsx)",
                            data=to_excel(aud_df[aud_cols]),
                            file_name="Filtered_FI_Audit_Ledger.xlsx",
                            use_container_width=True, key="dl_fi_aud_1"
                        )
                    with dl_fi2:
                        def _build_master_fi_workbook():
                            bio_fi = io.BytesIO()
                            with pd.ExcelWriter(bio_fi, engine="openpyxl") as writer:
                                if not fin_in_df.empty:
                                    fin_in_df.groupby("Name of the Financier", as_index=False).agg(
                                        Cases=("Chassis No.", "count"), Loan_Amount=("Loan Amount", "sum"),
                                        Payout_Receivable=("Finance Payout receivable", "sum")
                                    ).to_excel(writer, index=False, sheet_name="1_Bank_Wise_Payouts")
                                if not ins_in_df.empty:
                                    ins_in_df.groupby("Insurance Company Name", as_index=False).agg(
                                        Policies=("Chassis No.", "count"), Total_IDV=("IDV", "sum"),
                                        OD_Premium=("OD PREMIUM", "sum"), Gross_Premium=("PREMIUM", "sum")
                                    ).to_excel(writer, index=False, sheet_name="2_Insurer_Wise_Summary")
                                fi_df.groupby(["Outlet", "Segment"], as_index=False).agg(
                                    Total_Cars=("Chassis No.", "count"), Fin_In=("Is_Fin_In", "sum"), Fin_Out=("Is_Fin_Out", "sum"),
                                    Fin_Payout=("Finance Payout receivable", "sum"), Ins_In=("Is_Ins_In", "sum"),
                                    Ins_Out=("Is_Ins_Out", "sum"), Gross_Premium=("PREMIUM", "sum")
                                ).to_excel(writer, index=False, sheet_name="3_Outlet_Segment_FI")
                                fi_df.groupby(["Sales Consultant Name", "Outlet"], as_index=False).agg(
                                    Total_Cars=("Chassis No.", "count"), Fin_In=("Is_Fin_In", "sum"),
                                    Fin_Payout=("Finance Payout receivable", "sum"), Ins_In=("Is_Ins_In", "sum"),
                                    Gross_Premium=("PREMIUM", "sum")
                                ).to_excel(writer, index=False, sheet_name="4_Consultant_Wise_FI")
                                fi_df[(fi_df["Is_Fin_In"] == 1) & (fi_df["Finance Payout receivable"] <= 0)][aud_cols].to_excel(writer, index=False, sheet_name="5_Missing_Payout_Alert")
                                fi_df[aud_cols].to_excel(writer, index=False, sheet_name="6_Complete_FI_Ledger")
                            return bio_fi.getvalue()

                        st.download_button(
                            "📊 Download 6-Sheet Master F&I Workbook (.xlsx)",
                            data=_build_master_fi_workbook(),
                            file_name=f"Master_FI_Command_Workbook_{g_start_date}_to_{g_end_date}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            type="primary", use_container_width=True, key="dl_fi_master_wb"
                        )
                        
        # ==========================================
        # 8. AI SMART SEARCH
        # ==========================================
        elif selected_tab == "AI Smart Search":
            st.header("🤖 AI Smart Search (Ask Your Data)")
            st.write("Meeru adige vidhananni batti system answer isthundi. (Ex: *'sabari enni cars ammadu'*, *'highest margin models'*, *'top 5 branches by sales'*).")
            
            user_q = st.text_input("🔍 Type your question here:", placeholder="Ex: sabari enni ammadu? leda Top models by count?")
            
            if user_q:
                q = user_q.lower()
                ai_df = df.copy()
                
                matched_filter = None
                filter_col = None
                filter_val = None
                
                check_cols = ['Sales Consultant Name', 'Model', 'Outlet', 'Segment', 'Chassis No.', 'Customer Name']
                for col in check_cols:
                    if col in ai_df.columns:
                        unique_vals = ai_df[col].dropna().astype(str).unique()
                        for val in unique_vals:
                            if len(val) > 2 and val.lower() in q:
                                filter_col = col
                                filter_val = val
                                matched_filter = f"{col} = {val}"
                                ai_df = ai_df[ai_df[col].astype(str).str.lower().str.contains(val.lower())]
                                break
                    if matched_filter: break

                grp_col = None
                if any(w in q for w in ['consultant', 'fsc', 'executive', 'person']): grp_col = 'Sales Consultant Name'
                elif any(w in q for w in ['model', 'car', 'vehicle']): grp_col = 'Model'
                elif any(w in q for w in ['segment', 'category']): grp_col = 'Segment'
                elif any(w in q for w in ['outlet', 'branch', 'showroom']): grp_col = 'Outlet'

                metric_col = 'Chassis No.' 
                agg_func = 'count'
                metric_name = "Vehicles Sold (Count)"
                is_count = True 

                if any(w in q for w in ['margin', 'profit', 'net']): 
                    metric_col = 'FINAL MARGIN'; agg_func = 'sum'; metric_name = "Total Net Margin"; is_count = False
                elif any(w in q for w in ['expected']): 
                    metric_col = 'Expected Final Margin'; agg_func = 'sum'; metric_name = "Expected Margin"; is_count = False
                elif any(w in q for w in ['discount', 'leakage', 'loss']): 
                    metric_col = 'TOTAL INTERNAL NET DISCOUNTS'; agg_func = 'sum'; metric_name = "Total Internal Discount"; is_count = False
                    if metric_col not in ai_df.columns: ai_df[metric_col] = 0
                elif any(w in q for w in ['revenue', 'sales', 'turnover', 'amount']): 
                    metric_col = 'Sale Invoice Amount With GST'; agg_func = 'sum'; metric_name = "Total Revenue"; is_count = False
                elif any(w in q for w in ['enni', 'how many', 'count', 'number']):
                    metric_col = 'Chassis No.'; agg_func = 'count'; metric_name = "Vehicles Sold (Count)"; is_count = True

                ascending = False
                if any(w in q for w in ['bottom', 'lowest', 'least', 'worst', 'thakkuva']): ascending = True

                if grp_col and grp_col in ai_df.columns and not matched_filter:
                    if metric_col in ai_df.columns:
                        ai_df[grp_col] = ai_df[grp_col].fillna('Unknown')
                        res = ai_df.groupby(grp_col)[metric_col].agg(agg_func).reset_index()
                        res = res.sort_values(metric_col, ascending=ascending).head(10)
                        
                        st.success(f"✅ Displaying {'Lowest/Bottom' if ascending else 'Top'} 10 {grp_col}s by {metric_name}:")
                        
                        if is_count:
                            fig = px.pie(res, values=metric_col, names=grp_col, hole=0.4, title=f"{metric_name} by {grp_col}")
                            st.plotly_chart(fig, use_container_width=True)
                            st.dataframe(res.style.format({metric_col: "{:.0f}"}))
                        else:
                            fig = px.bar(res, x=grp_col, y=metric_col, text_auto=True, color=metric_col, color_continuous_scale='Viridis' if not ascending else 'Reds', title=f"{metric_name} by {grp_col}")
                            st.plotly_chart(fig, use_container_width=True)
                            st.dataframe(res.style.format({metric_col: lambda x: f"₹ {format_lakhs(x)}"}))
                
                elif matched_filter:
                    st.success(f"✅ Found Data for: **{filter_val}** ({filter_col})")
                    
                    if is_count:
                        total_val = len(ai_df)
                        st.markdown(f"### 🎯 Total {metric_name}: {total_val}")
                    else:
                        total_val = ai_df[metric_col].sum() if metric_col in ai_df.columns else 0
                        st.markdown(f"### 💰 Total {metric_name}: ₹ {format_lakhs(total_val)}")
                    
                    show_cols = [c for c in ['Invoice Date', 'Customer Name', 'Chassis No.', 'Model', 'Outlet', 'Sales Consultant Name', metric_col] if c in ai_df.columns]
                    st.markdown("**Recent Invoices:**")
                    
                    if is_count:
                        st.dataframe(ai_df[show_cols], use_container_width=True)
                    else:
                        st.dataframe(ai_df[show_cols].style.format({metric_col: lambda x: f"₹ {format_lakhs(x)}" if isinstance(x, (int,float)) else x}), use_container_width=True)
                
                else:
                    st.info(f"💡 Standard Keyword Search for '{user_q}':")
                    try:
                        search_term = q.split()[0]
                        mask = df.astype(str).apply(lambda x: x.str.lower().str.replace(" ", "").str.contains(search_term, na=False)).any(axis=1)
                        res = df[mask]
                        if not res.empty:
                            st.success(f"Found {len(res)} results.")
                            st.dataframe(res)
                        else:
                            st.warning("No matches found. Try asking 'top models', 'sabari count', or 'outlet margin'.")
                    except:
                        st.warning("Please type a valid search query.")

        # ==========================================
        # 9. ALL REPORTS 
        # ==========================================
        elif selected_tab == "All Report":
            st.header("📋 Consolidated Management Reports")
            st.info("💡 Dates are controlled by the Global Filter in the Sidebar.")
            all_rep_df = df.copy(); st.markdown("---")
            
            sub_t1, sub_t2, sub_t3, sub_t4, sub_t5 = st.tabs(["🏆 Leaderboard", "👨‍💼 Consultant", "🚗 Segment", "👔 ASM", "📅 Month-wise"])
            
            with sub_t1:
                st.subheader("🏆 Top 10 Sales Consultants")
                if 'Sales Consultant Name' in all_rep_df.columns:
                    top_performers = all_rep_df.groupby("Sales Consultant Name").agg(
                        Vehicles_Sold=('Chassis No.', 'count'), Total_Margin=('FINAL MARGIN', 'sum')
                    ).reset_index().sort_values(by='Vehicles_Sold', ascending=False).head(10)
                    top_performers['Rank'] = range(1, len(top_performers) + 1)
                    top_performers = top_performers[['Rank', 'Sales Consultant Name', 'Vehicles_Sold', 'Total_Margin']]
                    st.dataframe(top_performers.style.format({'Total_Margin': lambda x: f"₹ {format_lakhs(x)}"}).hide(axis="index"), use_container_width=True)

            with sub_t2:
                cols = ["Sales Consultant Name", "Segment", "ASM", "Sales Manager", "SM", "Outlet"]; valid = [c for c in cols if c in all_rep_df.columns]
                if "Sales Consultant Name" in valid: valid.insert(0, valid.pop(valid.index("Sales Consultant Name")))
                generate_all_report(all_rep_df, valid, "Detailed Consultant Report")
            with sub_t3: generate_all_report(all_rep_df, "Segment", "Segment Analysis")
            with sub_t4: generate_all_report(all_rep_df, "ASM", "ASM Performance")
            with sub_t5:
                st.subheader("📅 Month-wise Financial Analysis")
                def create_consolidated_report(grp_cols):
                    if not grp_cols: return pd.DataFrame()
                    df_cons = all_rep_df.copy(); [df_cons[col].fillna("Unknown", inplace=True) for col in grp_cols]
                    if "FINANCE IN/OUT" in df_cons.columns:
                        df_cons['Fin_Type'] = df_cons["FINANCE IN/OUT"].astype(str).str.strip().str.upper()
                        df_cons['Fin_Name'] = df_cons['Name of the Financier'].astype(str).str.strip().str.upper() if 'Name of the Financier' in df_cons.columns else ''
                        is_in_house = df_cons['Fin_Type'] == 'IN HOUSE'; is_mmfsl = is_in_house & df_cons['Fin_Name'].str.contains('MAHINDRA', case=False)
                        df_cons['Other_Fin_In'], df_cons['MMFSL_Fin_In'], df_cons['Total_In_House'], df_cons['Own_Lease'], df_cons['Total_Out_House'] = (is_in_house & ~is_mmfsl).astype(int), is_mmfsl.astype(int), is_in_house.astype(int), df_cons['Fin_Type'].isin(['OWN FUNDS', 'LEASE']).astype(int), (df_cons['Fin_Type'] == 'OUT HOUSE').astype(int)
                        df_cons['Total_Fin_InOut'] = (is_in_house | (df_cons['Fin_Type'] == 'OUT HOUSE')).astype(int)
                    if "INSURANCE IN/OUT" in df_cons.columns:
                        df_cons['Ins_Type'] = df_cons["INSURANCE IN/OUT"].astype(str).str.strip().str.upper()
                        df_cons['Ins_In'], df_cons['Ins_Out'] = (df_cons['Ins_Type'] == 'IN HOUSE').astype(int), (df_cons['Ins_Type'] == 'OUT HOUSE').astype(int)
                    df_cons['Tally_Sale_Count'] = 1
                    agg_dict = {k: 'sum' for k in ['Other_Fin_In', 'MMFSL_Fin_In', 'Total_In_House', 'Own_Lease', 'Total_Out_House', 'Total_Fin_InOut', 'Tally_Sale_Count', 'Ins_In', 'Ins_Out'] if k in df_cons.columns}
                    grouped_res = df_cons.groupby(grp_cols).agg(agg_dict)
                    if 'Total_In_House' in grouped_res.columns: grouped_res['Finance Grand Total'] = (grouped_res['Total_In_House'] + grouped_res.get('Own_Lease', 0) + grouped_res.get('Total_Out_House', 0))
                    if 'Tally_Sale_Count' in grouped_res.columns and 'Finance Grand Total' in grouped_res.columns: grouped_res['Difference'] = grouped_res['Tally_Sale_Count'] - grouped_res['Finance Grand Total']
                    if 'Ins_In' in grouped_res.columns: grouped_res['Insurance Grand Total'] = grouped_res['Ins_In'] + grouped_res.get('Ins_Out', 0)
                    if 'Total_In_House' in grouped_res.columns and 'Total_Fin_InOut' in grouped_res.columns: grouped_res['Fin_In_House_Pct'] = (grouped_res['Total_In_House'] / grouped_res['Total_Fin_InOut'] * 100).fillna(0)
                    if 'MMFSL_Fin_In' in grouped_res.columns and 'Total_In_House' in grouped_res.columns: grouped_res['MMFSL_Share_Pct'] = (grouped_res['MMFSL_Fin_In'] / grouped_res['Total_In_House'] * 100).fillna(0)
                    if 'Ins_In' in grouped_res.columns and 'Tally_Sale_Count' in grouped_res.columns: grouped_res['Ins_Pen_Pct'] = (grouped_res['Ins_In'] / grouped_res['Tally_Sale_Count'] * 100).fillna(0)
                    gt = grouped_res.sum(numeric_only=True); gt['Fin_In_House_Pct'] = (gt['Total_In_House'] / gt['Total_Fin_InOut'] * 100) if 'Total_Fin_InOut' in gt and gt['Total_Fin_InOut'] > 0 else 0
                    gt['MMFSL_Share_Pct'] = (gt['MMFSL_Fin_In'] / gt['Total_In_House'] * 100) if 'Total_In_House' in gt and gt['Total_In_House'] > 0 else 0
                    gt['Ins_Pen_Pct'] = (gt['Ins_In'] / gt['Tally_Sale_Count'] * 100) if 'Tally_Sale_Count' in gt and gt['Tally_Sale_Count'] > 0 else 0
                    gt_name = tuple(['GRAND TOTAL'] + [''] * (len(grp_cols) - 1)) if len(grp_cols) > 1 else 'GRAND TOTAL'; grouped_res.loc[gt_name] = gt
                    pivot_m = generate_month_wise_pivot(all_rep_df, grp_cols, start_date=g_start_date, end_date=g_end_date).iloc[:-1].drop(columns=['Total', 'Average'], errors='ignore')
                    final_report = pd.merge(grouped_res, pivot_m, left_index=True, right_index=True, how='left'); month_cols = list(pivot_m.columns)
                    if month_cols: final_report.loc[gt_name, month_cols] = final_report[month_cols].sum(numeric_only=True)
                    col_map = {'Other_Fin_In': 'Other Fin In-House', 'MMFSL_Fin_In': 'MMFSL Fin In-House', 'Total_In_House': 'Total IN HOUSE', 'Own_Lease': 'OWN FUNDS / LEASING', 'Total_Out_House': 'Total OUT HOUSE', 'Total_Fin_InOut': 'Total Fin (In+Out)', 'Finance Grand Total': 'Finance Grand Total', 'Tally_Sale_Count': 'Tally Sales Count', 'Difference': 'Difference', 'Fin_In_House_Pct': 'Fin In-House %', 'MMFSL Share %': 'MMFSL Share %', 'Ins_In': 'Total In-House (Ins)', 'Ins_Out': 'Total Out-House (Ins)', 'Insurance Grand Total': 'Insurance Grand Total', 'Ins_Pen_Pct': 'Ins In-House %'}
                    final_report.rename(columns=col_map, inplace=True); desired_order = ['Other Fin In-House', 'MMFSL Fin In-House', 'Total IN HOUSE', 'OWN FUNDS / LEASING', 'Total OUT HOUSE', 'Total Fin (In+Out)', 'Finance Grand Total', 'Tally Sales Count', 'Difference', 'Fin In-House %', 'MMFSL Share %', 'Total In-House (Ins)', 'Total Out-House (Ins)', 'Insurance Grand Total', 'Ins In-House %']
                    return final_report[[c for c in desired_order if c in final_report.columns] + month_cols]
                
                report_select = st.selectbox("Select Report Type:", ["Incentive Report", "Incentive Report ASM", "Incentive Report SM", "1. Consultant & Segment", "2. ASM Performance", "3. Model Wise Performance", "4. Consultant Wise Sale Report", "5. Consultant Consolidate Report", "6. Consultant Consolidate Report (Model Wise)", "7. Consultant Wise Sale, Fin & Ins Report"])

                if report_select == "Incentive Report":
                    report_df = all_rep_df.copy()
                    
                    row_fields = ['Segment', 'SM', 'ASM', 'Sales Consultant Name', 'Employee Code (HRMS)', 'Outlet']
                    for col in row_fields:
                        if col in report_df.columns:
                            report_df[col] = report_df[col].fillna("Unknown").astype(str).str.strip()
                            report_df[col] = report_df[col].replace({'': 'Unknown', 'nan': 'Unknown', 'NaN': 'Unknown', 'NAN': 'Unknown', 'None': 'Unknown'})
                    valid_row_fields = [c for c in row_fields if c in report_df.columns]

                    if 'FINANCE IN/OUT' in report_df.columns:
                        report_df['FINANCE IN/OUT'] = report_df['FINANCE IN/OUT'].fillna('Unknown').astype(str).str.strip().str.upper()
                        fin_piv = pd.pivot_table(report_df, values='Chassis No.', index=valid_row_fields, columns=['FINANCE IN/OUT'], aggfunc='count', fill_value=0)
                        if not fin_piv.empty:
                            fin_piv['Finance Total'] = fin_piv.sum(axis=1)
                        fin_piv.columns = pd.MultiIndex.from_product([['Finance'], fin_piv.columns])
                    else:
                        fin_piv = pd.DataFrame()

                    if 'INSURANCE IN/OUT' in report_df.columns:
                        report_df['INSURANCE IN/OUT'] = report_df['INSURANCE IN/OUT'].fillna('Unknown').astype(str).str.strip().str.upper()
                        ins_piv = pd.pivot_table(report_df, values='Chassis No.', index=valid_row_fields, columns=['INSURANCE IN/OUT'], aggfunc='count', fill_value=0)
                        if not ins_piv.empty:
                            ins_piv['Insurance Total'] = ins_piv.sum(axis=1)
                        ins_piv.columns = pd.MultiIndex.from_product([['Insurance'], ins_piv.columns])
                    else:
                        ins_piv = pd.DataFrame()

                    if not fin_piv.empty and not ins_piv.empty:
                        combined_piv = pd.merge(fin_piv, ins_piv, left_index=True, right_index=True, how='outer').fillna(0).astype(int)
                    elif not fin_piv.empty:
                        combined_piv = fin_piv
                    elif not ins_piv.empty:
                        combined_piv = ins_piv
                    else:
                        combined_piv = pd.DataFrame()

                    if not combined_piv.empty:
                        if ('Finance', 'Finance Total') in combined_piv.columns:
                            combined_piv[('Overall', 'Grand Total')] = combined_piv[('Finance', 'Finance Total')]
                        elif ('Insurance', 'Insurance Total') in combined_piv.columns:
                            combined_piv[('Overall', 'Grand Total')] = combined_piv[('Insurance', 'Insurance Total')]

                        gt_row = combined_piv.sum(axis=0)
                        gt_name = tuple(['GRAND TOTAL'] + [''] * (len(valid_row_fields) - 1)) if len(valid_row_fields) > 1 else 'GRAND TOTAL'
                        combined_piv.loc[gt_name, :] = gt_row
                        
                        st.subheader("Incentive Report (Pivot: Segment -> SM -> ASM -> FSC -> Emp Code -> Outlet)")
                        st.dataframe(combined_piv, use_container_width=True)
                    else:
                        st.warning("Finance or Insurance columns not available for this report.")
                
                elif report_select == "Incentive Report ASM":
                    report_df = all_rep_df.copy()
                    
                    row_fields = ['Segment', 'SM', 'ASM', 'Outlet']
                    for col in row_fields:
                        if col in report_df.columns:
                            report_df[col] = report_df[col].fillna("Unknown").astype(str).str.strip()
                            report_df[col] = report_df[col].replace({'': 'Unknown', 'nan': 'Unknown', 'NaN': 'Unknown', 'NAN': 'Unknown', 'None': 'Unknown'})
                    valid_row_fields = [c for c in row_fields if c in report_df.columns]

                    if 'FINANCE IN/OUT' in report_df.columns:
                        report_df['FINANCE IN/OUT'] = report_df['FINANCE IN/OUT'].fillna('Unknown').astype(str).str.strip().str.upper()
                        fin_piv = pd.pivot_table(report_df, values='Chassis No.', index=valid_row_fields, columns=['FINANCE IN/OUT'], aggfunc='count', fill_value=0)
                        if not fin_piv.empty:
                            fin_piv['Finance Total'] = fin_piv.sum(axis=1)
                        fin_piv.columns = pd.MultiIndex.from_product([['Finance'], fin_piv.columns])
                    else:
                        fin_piv = pd.DataFrame()

                    if 'INSURANCE IN/OUT' in report_df.columns:
                        report_df['INSURANCE IN/OUT'] = report_df['INSURANCE IN/OUT'].fillna('Unknown').astype(str).str.strip().str.upper()
                        ins_piv = pd.pivot_table(report_df, values='Chassis No.', index=valid_row_fields, columns=['INSURANCE IN/OUT'], aggfunc='count', fill_value=0)
                        if not ins_piv.empty:
                            ins_piv['Insurance Total'] = ins_piv.sum(axis=1)
                        ins_piv.columns = pd.MultiIndex.from_product([['Insurance'], ins_piv.columns])
                    else:
                        ins_piv = pd.DataFrame()

                    if not fin_piv.empty and not ins_piv.empty:
                        combined_piv = pd.merge(fin_piv, ins_piv, left_index=True, right_index=True, how='outer').fillna(0).astype(int)
                    elif not fin_piv.empty:
                        combined_piv = fin_piv
                    elif not ins_piv.empty:
                        combined_piv = ins_piv
                    else:
                        combined_piv = pd.DataFrame()

                    if not combined_piv.empty:
                        if ('Finance', 'Finance Total') in combined_piv.columns:
                            combined_piv[('Overall', 'Grand Total')] = combined_piv[('Finance', 'Finance Total')]
                        elif ('Insurance', 'Insurance Total') in combined_piv.columns:
                            combined_piv[('Overall', 'Grand Total')] = combined_piv[('Insurance', 'Insurance Total')]

                        gt_row = combined_piv.sum(axis=0)
                        gt_name = tuple(['GRAND TOTAL'] + [''] * (len(valid_row_fields) - 1)) if len(valid_row_fields) > 1 else 'GRAND TOTAL'
                        combined_piv.loc[gt_name, :] = gt_row
                        
                        st.subheader("Incentive Report ASM (Pivot: Segment -> SM -> ASM -> Outlet)")
                        st.dataframe(combined_piv, use_container_width=True)
                    else:
                        st.warning("Finance or Insurance columns not available for this report.")

                elif report_select == "Incentive Report SM":
                    report_df = all_rep_df.copy()
                    
                    row_fields = ['Segment', 'SM', 'Outlet']
                    for col in row_fields:
                        if col in report_df.columns:
                            report_df[col] = report_df[col].fillna("Unknown").astype(str).str.strip()
                            report_df[col] = report_df[col].replace({'': 'Unknown', 'nan': 'Unknown', 'NaN': 'Unknown', 'NAN': 'Unknown', 'None': 'Unknown'})
                    valid_row_fields = [c for c in row_fields if c in report_df.columns]

                    if 'FINANCE IN/OUT' in report_df.columns:
                        report_df['FINANCE IN/OUT'] = report_df['FINANCE IN/OUT'].fillna('Unknown').astype(str).str.strip().str.upper()
                        fin_piv = pd.pivot_table(report_df, values='Chassis No.', index=valid_row_fields, columns=['FINANCE IN/OUT'], aggfunc='count', fill_value=0)
                        if not fin_piv.empty:
                            fin_piv['Finance Total'] = fin_piv.sum(axis=1)
                        fin_piv.columns = pd.MultiIndex.from_product([['Finance'], fin_piv.columns])
                    else:
                        fin_piv = pd.DataFrame()

                    if 'INSURANCE IN/OUT' in report_df.columns:
                        report_df['INSURANCE IN/OUT'] = report_df['INSURANCE IN/OUT'].fillna('Unknown').astype(str).str.strip().str.upper()
                        ins_piv = pd.pivot_table(report_df, values='Chassis No.', index=valid_row_fields, columns=['INSURANCE IN/OUT'], aggfunc='count', fill_value=0)
                        if not ins_piv.empty:
                            ins_piv['Insurance Total'] = ins_piv.sum(axis=1)
                        ins_piv.columns = pd.MultiIndex.from_product([['Insurance'], ins_piv.columns])
                    else:
                        ins_piv = pd.DataFrame()

                    if not fin_piv.empty and not ins_piv.empty:
                        combined_piv = pd.merge(fin_piv, ins_piv, left_index=True, right_index=True, how='outer').fillna(0).astype(int)
                    elif not fin_piv.empty:
                        combined_piv = fin_piv
                    elif not ins_piv.empty:
                        combined_piv = ins_piv
                    else:
                        combined_piv = pd.DataFrame()

                    if not combined_piv.empty:
                        if ('Finance', 'Finance Total') in combined_piv.columns:
                            combined_piv[('Overall', 'Grand Total')] = combined_piv[('Finance', 'Finance Total')]
                        elif ('Insurance', 'Insurance Total') in combined_piv.columns:
                            combined_piv[('Overall', 'Grand Total')] = combined_piv[('Insurance', 'Insurance Total')]

                        gt_row = combined_piv.sum(axis=0)
                        gt_name = tuple(['GRAND TOTAL'] + [''] * (len(valid_row_fields) - 1)) if len(valid_row_fields) > 1 else 'GRAND TOTAL'
                        combined_piv.loc[gt_name, :] = gt_row
                        
                        st.subheader("Incentive Report SM (Pivot: Segment -> SM -> Outlet)")
                        st.dataframe(combined_piv, use_container_width=True)
                    else:
                        st.warning("Finance or Insurance columns not available for this report.")

                elif report_select == "1. Consultant & Segment":
                    grp = [c for c in ["Sales Consultant Name", "ASM", "Sales Manager", "Segment"] if c in all_rep_df.columns]
                    if grp: st.dataframe(generate_month_wise_pivot(all_rep_df, grp, start_date=g_start_date, end_date=g_end_date).style.format(format_lakhs).format(subset=["Average"], formatter="{:.1f}"))
                elif report_select == "2. ASM Performance":
                    asm_grp = [c for c in ["ASM", "Segment"] if c in all_rep_df.columns]
                    if asm_grp: st.dataframe(generate_month_wise_pivot(all_rep_df, asm_grp, start_date=g_start_date, end_date=g_end_date).style.format(format_lakhs).format(subset=["Average"], formatter="{:.1f}"))
                elif report_select == "3. Model Wise Performance":
                    model_grp = [c for c in ["Model", "Segment"] if c in all_rep_df.columns]
                    if model_grp: st.dataframe(generate_month_wise_pivot(all_rep_df, model_grp, start_date=g_start_date, end_date=g_end_date).style.format(format_lakhs).format(subset=["Average"], formatter="{:.1f}"))
                elif report_select == "4. Consultant Wise Sale Report":
                    if "Sales Consultant Name" in all_rep_df.columns: st.dataframe(generate_month_wise_pivot(all_rep_df, ["Sales Consultant Name"], start_date=g_start_date, end_date=g_end_date).style.format(format_lakhs).format(subset=["Average"], formatter="{:.1f}"))
                elif report_select == "5. Consultant Consolidate Report":
                    grp = [c for c in ["Sales Consultant Name", "Segment", "ASM", "Sales Manager", "SM", "Outlet"] if c in all_rep_df.columns]
                    if grp: st.dataframe(create_consolidated_report(grp).style.format(format_lakhs).format(subset=['Fin In-House %', 'MMFSL Share %', 'Ins In-House %'], formatter="{:.1f}"))
                elif report_select == "6. Consultant Consolidate Report (Model Wise)":
                    grp = [c for c in ["Sales Consultant Name", "Segment", "Model", "ASM", "Sales Manager", "SM", "Outlet"] if c in all_rep_df.columns]
                    if grp: st.dataframe(create_consolidated_report(grp).style.format(format_lakhs).format(subset=['Fin In-House %', 'MMFSL Share %', 'Ins In-House %'], formatter="{:.1f}"))
                elif report_select == "7. Consultant Wise Sale, Fin & Ins Report":
                    grp = [c for c in ["Sales Consultant Name"] if c in all_rep_df.columns]
                    if grp: st.dataframe(create_consolidated_report(grp).style.format(format_lakhs).format(subset=['Fin In-House %', 'MMFSL Share %', 'Ins In-House %'], formatter="{:.1f}"))

        # ==========================================
        # 10. SALE ANALYSIS (Targets vs Achievement)
        # ==========================================
        elif selected_tab == "Sale Analysis":
            st.header("🎯 Target vs Achievement Analysis")
            st.info("💡 Uses external target files in 'Targets_Data' folder OR auto-calculates from 'Month Wise FSC Target' column in ONE REPORT Excel.")
            
            # Auto-fallback: if fsc_tgt_df is None, build it directly from 'Month Wise FSC Target' in df!
            if fsc_tgt_df is None and 'Month Wise FSC Target' in df.columns and 'Sales Consultant Name' in df.columns and 'Invoice Date' in df.columns:
                tmp_t = df.dropna(subset=['Invoice Date', 'Sales Consultant Name']).copy()
                tmp_t['Month'] = tmp_t['Invoice Date'].dt.strftime('%b').str.upper()
                tmp_t['Entity'] = tmp_t['Sales Consultant Name'].astype(str).str.strip().str.upper()
                fsc_tgt_df = tmp_t.groupby(['Entity', 'Month'], as_index=False)['Month Wise FSC Target'].max().rename(columns={'Month Wise FSC Target': 'Target'})

            if fsc_tgt_df is None and mod_tgt_df is None:
                st.warning("⚠️ No Target data found in 'Targets_Data' folder or 'Month Wise FSC Target' column.")
            else:
                c_sa1, c_sa2 = st.columns(2)
                with c_sa1:
                    months_list = ['APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC', 'JAN', 'FEB', 'MAR']
                    selected_month_str = st.selectbox("📅 Select Month", months_list, index=3) # Defaulting to July for now
                with c_sa2:
                    target_view = st.radio("Select View:", ["FSC / Consultant Targets", "Model Targets"])

                st.markdown("---")
                st.subheader(f"📊 Performance Report for {selected_month_str}")

                if target_view == "FSC / Consultant Targets" and fsc_tgt_df is not None:
                    tgt_month_data = fsc_tgt_df[fsc_tgt_df['Month'] == selected_month_str].copy()
                    
                    if not tgt_month_data.empty:
                        actual_df = df.copy()
                        if 'Invoice Date' in actual_df.columns:
                            actual_df['Month_Str'] = actual_df['Invoice Date'].dt.strftime('%b').str.upper()
                            actual_month_data = actual_df[actual_df['Month_Str'] == selected_month_str].copy()
                        else:
                            actual_month_data = pd.DataFrame()

                        if 'Sales Consultant Name' in actual_month_data.columns:
                            actual_month_data['Entity_Match'] = actual_month_data['Sales Consultant Name'].astype(str).str.strip().str.upper()
                            actuals_agg = actual_month_data.groupby(['Segment', 'SM', 'ASM', 'Outlet', 'Sales Consultant Name', 'Entity_Match']).size().reset_index(name='Actual')
                        else:
                            actuals_agg = pd.DataFrame(columns=['Segment', 'SM', 'ASM', 'Outlet', 'Sales Consultant Name', 'Entity_Match', 'Actual'])

                        perf_df = pd.merge(actuals_agg, tgt_month_data, left_on='Entity_Match', right_on='Entity', how='outer')
                        
                        perf_df['Target'] = perf_df['Target'].fillna(0)
                        perf_df['Actual'] = perf_df['Actual'].fillna(0)
                        
                        perf_df['Sales Consultant Name'] = perf_df['Sales Consultant Name'].fillna(perf_df['Entity'].str.title())
                        for col in ['Segment', 'SM', 'ASM', 'Outlet']:
                            perf_df[col] = perf_df[col].fillna("Unknown")

                        def show_perf_table(data, group_by_col):
                            if group_by_col not in data.columns: return
                            grp = data.groupby(group_by_col)[["Target", "Actual"]].sum().reset_index()
                            grp["Difference"] = grp["Actual"] - grp["Target"]
                            grp["Achievement %"] = np.where(grp["Target"] > 0, (grp["Actual"] / grp["Target"]) * 100, 0)
                            
                            tr = {group_by_col: "GRAND TOTAL", "Target": grp["Target"].sum(), "Actual": grp["Actual"].sum(), "Difference": grp["Actual"].sum() - grp["Target"].sum(), "Achievement %": (grp["Actual"].sum() / grp["Target"].sum() * 100) if grp["Target"].sum() > 0 else 0}
                            final_df = pd.concat([grp, pd.DataFrame([tr])], ignore_index=True)
                            
                            st.dataframe(final_df.style.format({
                                "Target": "{:.0f}", "Actual": "{:.0f}", "Difference": "{:.0f}", "Achievement %": "{:.1f}%"
                            }).applymap(
                                lambda x: 'background-color: #1E3A8A; color: white; font-weight: bold' if x == "GRAND TOTAL" else '', subset=[group_by_col]
                            ).applymap(
                                lambda x: 'color: green; font-weight: bold' if isinstance(x, (int, float)) and x >= 0 else ('color: red; font-weight: bold' if isinstance(x, (int, float)) and x < 0 else ''), subset=['Difference']
                            ).bar(subset=["Achievement %"], color=["#d65f5f", "#5fba7d"], vmin=0, vmax=100), use_container_width=True)

                        def show_perf_table_multi(data, group_cols_list):
                            valid_grps = [c for c in group_cols_list if c in data.columns]
                            if not valid_grps: return
                            grp = data.groupby(valid_grps)[["Target", "Actual"]].sum().reset_index()
                            grp["Difference"] = grp["Actual"] - grp["Target"]
                            grp["Achievement %"] = np.where(grp["Target"] > 0, (grp["Actual"] / grp["Target"]) * 100, 0)
                            
                            tr = {c: "" for c in valid_grps}
                            tr[valid_grps[0]] = "GRAND TOTAL"
                            tr["Target"] = grp["Target"].sum()
                            tr["Actual"] = grp["Actual"].sum()
                            tr["Difference"] = grp["Actual"].sum() - grp["Target"].sum()
                            tr["Achievement %"] = (grp["Actual"].sum() / grp["Target"].sum() * 100) if grp["Target"].sum() > 0 else 0
                            
                            final_df = pd.concat([grp, pd.DataFrame([tr])], ignore_index=True)
                            
                            st.dataframe(final_df.style.format({
                                "Target": "{:.0f}", "Actual": "{:.0f}", "Difference": "{:.0f}", "Achievement %": "{:.1f}%"
                            }).applymap(
                                lambda x: 'background-color: #1E3A8A; color: white; font-weight: bold' if str(x) == "GRAND TOTAL" else '', subset=[valid_grps[0]]
                            ).applymap(
                                lambda x: 'color: green; font-weight: bold' if isinstance(x, (int, float)) and x >= 0 else ('color: red; font-weight: bold' if isinstance(x, (int, float)) and x < 0 else ''), subset=['Difference']
                            ).bar(subset=["Achievement %"], color=["#d65f5f", "#5fba7d"], vmin=0, vmax=100), use_container_width=True)

                        tbs = st.tabs(["👤 Consultant Wise", "👔 ASM Wise", "🕴️ SM Wise", "🏢 Outlet Wise", "🚗 Segment Wise", "🔗 Hierarchy Wise", "📅 Month on Month"])
                        for i, c in enumerate(["Sales Consultant Name", "ASM", "SM", "Outlet", "Segment"]): 
                            with tbs[i]: show_perf_table(perf_df, c)
                        
                        with tbs[5]:
                            st.markdown("**Hierarchy: Segment ➔ SM ➔ ASM ➔ FSC ➔ Outlet**")
                            show_perf_table_multi(perf_df, ["Segment", "SM", "ASM", "Sales Consultant Name", "Outlet"])
                            
                        with tbs[6]:
                            st.markdown("**📅 Hierarchy: Segment ➔ SM ➔ ASM ➔ FSC ➔ Outlet (Month on Month Trend)**")
                            if 'Invoice Date' in df.columns:
                                temp_df = df.copy()
                                temp_df['Month_Sort'] = temp_df['Invoice Date'].dt.strftime('%Y-%m')
                                temp_df['Month_Year'] = temp_df['Invoice Date'].dt.strftime('%b-%Y')
                                temp_df['Month_Str'] = temp_df['Invoice Date'].dt.strftime('%b').str.upper()
                                
                                mom_group_cols = ["Segment", "SM", "ASM", "Sales Consultant Name", "Outlet"]
                                valid_mom_cols = [c for c in mom_group_cols if c in temp_df.columns]
                                
                                if "Sales Consultant Name" in valid_mom_cols:
                                    temp_df['Entity_Match'] = temp_df['Sales Consultant Name'].astype(str).str.strip().str.upper()
                                    actuals_mom = temp_df.groupby(valid_mom_cols + ['Entity_Match', 'Month_Sort', 'Month_Year', 'Month_Str']).size().reset_index(name='Actual')
                                    
                                    perf_mom = pd.merge(actuals_mom, fsc_tgt_df, left_on=['Entity_Match', 'Month_Str'], right_on=['Entity', 'Month'], how='outer').fillna(0)
                                    
                                    perf_mom['Target'] = pd.to_numeric(perf_mom['Target'], errors='coerce').fillna(0)
                                    for col in valid_mom_cols: perf_mom[col] = perf_mom[col].replace(0, "Unknown")
                                    
                                    month_order = ['APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC', 'JAN', 'FEB', 'MAR']
                                    available_months = perf_mom['Month'].unique()
                                    months_sorted = [m for m in month_order if m in available_months]
                                    
                                    res_rows = []
                                    if not perf_mom.empty:
                                        grouped = perf_mom.groupby(valid_mom_cols)
                                        for name, group in grouped:
                                            row = {col: val for col, val in zip(valid_mom_cols, name if isinstance(name, tuple) else (name,))}
                                            for m_str in months_sorted:
                                                m_data = group[group['Month'] == m_str]
                                                t = m_data['Target'].sum() if not m_data.empty else 0
                                                a = m_data['Actual'].sum() if not m_data.empty else 0
                                                achv = (a / t * 100) if t > 0 else 0
                                                row[f"{m_str} Target"] = t
                                                row[f"{m_str} Actual"] = a
                                                row[f"{m_str} Achv %"] = achv
                                            res_rows.append(row)
                                        
                                    final_mom_df = pd.DataFrame(res_rows)
                                    
                                    if not final_mom_df.empty:
                                        gt_row = {col: "" for col in valid_mom_cols}
                                        gt_row[valid_mom_cols[0]] = "GRAND TOTAL"
                                        for m_str in months_sorted:
                                            t = final_mom_df[f"{m_str} Target"].sum()
                                            a = final_mom_df[f"{m_str} Actual"].sum()
                                            achv = (a / t * 100) if t > 0 else 0
                                            gt_row[f"{m_str} Target"] = t
                                            gt_row[f"{m_str} Actual"] = a
                                            gt_row[f"{m_str} Achv %"] = achv
                                            
                                        final_mom_df = pd.concat([final_mom_df, pd.DataFrame([gt_row])], ignore_index=True)
                                        
                                        format_dict = {}
                                        for m_str in months_sorted:
                                            format_dict[f"{m_str} Target"] = "{:.0f}"
                                            format_dict[f"{m_str} Actual"] = "{:.0f}"
                                            format_dict[f"{m_str} Achv %"] = "{:.1f}%"
                                            
                                        st.dataframe(final_mom_df.style.format(format_dict).applymap(
                                            lambda x: 'background-color: #1E3A8A; color: white; font-weight: bold' if str(x) == "GRAND TOTAL" else '', subset=[valid_mom_cols[0]]
                                        ), use_container_width=True)
                                    else:
                                        st.info("No data available for Month on Month Trend.")
                                else:
                                    st.warning("Cannot calculate Month on Month target because Consultant Name is missing.")
                            else:
                                st.warning("Invoice Date column is missing. Cannot generate Month on Month report.")
                    else:
                        st.info(f"No target data found for {selected_month_str}.")

                elif target_view == "Model Targets" and mod_tgt_df is not None:
                     tgt_month_data = mod_tgt_df[mod_tgt_df['Month'] == selected_month_str].copy()
                     
                     if not tgt_month_data.empty:
                         actual_df = df.copy()
                         if 'Invoice Date' in actual_df.columns:
                             actual_df['Month_Str'] = actual_df['Invoice Date'].dt.strftime('%b').str.upper()
                             actual_month_data = actual_df[actual_df['Month_Str'] == selected_month_str].copy()
                         else:
                             actual_month_data = pd.DataFrame()
                             
                         if 'Model' in actual_month_data.columns:
                             actual_month_data['Model_Match'] = actual_month_data['Model'].astype(str).str.strip().str.upper()
                             actuals_agg = actual_month_data.groupby(['Segment', 'Model', 'Model_Match']).size().reset_index(name='Actual')
                         else:
                             actuals_agg = pd.DataFrame(columns=['Segment', 'Model', 'Model_Match', 'Actual'])
                             
                         perf_df = pd.merge(actuals_agg, tgt_month_data, left_on='Model_Match', right_on='Model', how='outer')
                         
                         perf_df['Target'] = perf_df['Target'].fillna(0)
                         perf_df['Actual'] = perf_df['Actual'].fillna(0)
                         perf_df['Model'] = perf_df['Model_x'].fillna(perf_df['Model_y'])
                         perf_df['Segment'] = perf_df['Segment'].fillna('Unknown')
                         
                         def show_model_perf_table(data, group_by_col):
                            if group_by_col not in data.columns: return
                            grp = data.groupby(group_by_col)[["Target", "Actual"]].sum().reset_index()
                            grp["Difference"] = grp["Actual"] - grp["Target"]
                            grp["Achievement %"] = np.where(grp["Target"] > 0, (grp["Actual"] / grp["Target"]) * 100, 0)
                            
                            tr = {group_by_col: "GRAND TOTAL", "Target": grp["Target"].sum(), "Actual": grp["Actual"].sum(), "Difference": grp["Actual"].sum() - grp["Target"].sum(), "Achievement %": (grp["Actual"].sum() / grp["Target"].sum() * 100) if grp["Target"].sum() > 0 else 0}
                            final_df = pd.concat([grp, pd.DataFrame([tr])], ignore_index=True)
                            
                            st.dataframe(final_df.style.format({
                                "Target": "{:.0f}", "Actual": "{:.0f}", "Difference": "{:.0f}", "Achievement %": "{:.1f}%"
                            }).applymap(
                                lambda x: 'background-color: #1E3A8A; color: white; font-weight: bold' if x == "GRAND TOTAL" else '', subset=[group_by_col]
                            ).applymap(
                                lambda x: 'color: green; font-weight: bold' if isinstance(x, (int, float)) and x >= 0 else ('color: red; font-weight: bold' if isinstance(x, (int, float)) and x < 0 else ''), subset=['Difference']
                            ).bar(subset=["Achievement %"], color=["#d65f5f", "#5fba7d"], vmin=0, vmax=100), use_container_width=True)

                         tbs = st.tabs(["🚙 Model Wise", "🚗 Segment Wise"])
                         with tbs[0]: show_model_perf_table(perf_df, "Model")
                         with tbs[1]: show_model_perf_table(perf_df, "Segment")
                     else:
                         st.info(f"No target data found for {selected_month_str}.")

        # ==========================================
        # 11. MASTER REPORT BUILDER (AUTO-DETECTS ALL EXCEL COLUMNS!)
        # ==========================================
        elif selected_tab == "Master Report Builder":
            st.header("🛠️ Master Custom Report Builder (Advanced & Auto-Schema Enabled)")
            st.info("💡 Create powerful dynamic reports! Any new column you insert or update in ONE REPORT Excel is automatically detected and available here.")
            
            builder_df = df.copy()
            if 'Invoice Date' in builder_df.columns:
                builder_df['Invoice Month'] = builder_df['Invoice Date'].dt.strftime('%b-%Y')
                builder_df['Invoice Year'] = builder_df['Invoice Date'].dt.strftime('%Y')
                
            priority_dims = [
                "Segment", "Model", "Variant", "Colour", "Sales Consultant Name", 
                "Month Wise FSC Target", "ASM", "SM", "General Manager", "CEO Name", 
                "FSC Tenure (Months)", "Outlet", "Source", "Retail Type (New/Demo)", 
                "FINANCE IN/OUT", "INSURANCE IN/OUT", "Name of the Financier", 
                "Insurance Company Name", "Invoice Month", "Invoice Year", "OEM STATUS", 
                "Sale StockAging", "Model Year", "Mfg Year", "Sales Point", "Customer Name"
            ]
            priority_metrics = [
                "Chassis No.", "Sale Invoice Amount With GST", "Sale Invoice Amount Basic Value",
                "Purchase With GST Value", "Purchase Basic Value",
                "Expected Final Margin", "MARGIN", "FINAL MARGIN", "Negitive / Heigh Margin Gap",
                "TOTAL OEM NET DISCOUNTS", "TOTAL OEM DISCOUNTS", "TOTAL INTERNAL NET DISCOUNTS", 
                "TOTAL OEM & INTERNAL NET DISCOUNTS", "TOTAL RECEIVED OEM NET DISCOUNTS", "PENDING_TOTAL",
                "TOTAL Credit Note Amount OEM", "TOTAL Credit Note Amount INTERNAL", "TOTAL Credit Note NET DISCOUNT",
                "OEM - RETAIL SCHEME", "OEM - CORPORATE SCHEME", "OEM - EXCHANGE SCHEME", "OEM - SPECIAL SCHEME", 
                "OEM - WHOLESALE SUPPORT", "OEM - LOYALTY BONUS", "OEM - OTHERS",
                "INTERNAL - RETAIL SCHEME", "INTERNAL - CORPORATE SCHEME", "INTERNAL - EXCHANGE SUPPORT", 
                "INTERNAL - Accessories Discount", "INTERNAL - Dealer Cash Discount", "INTERNAL - Employee Discount", 
                "INTERNAL - Referral Bonus", "INTERNAL - EW Scheme", "INTERNAL - Depreciation",
                "INTERNAL - Other discounts", "INTERNAL - Additional Special discount", "INTERNAL - Loyalty Scheme",
                "Accessories Basic Value", "IDV", "OD PREMIUM", "PREMIUM", "Sale AgingDays",
                "Finance Payout receivable", "Loan Amount", "TR Amount", "PR Ordered Amount"
            ]
            
            # Auto-detect ANY newly inserted column in Excel so nothing is ever missed!
            avail_dims = [c for c in priority_dims if c in builder_df.columns]
            avail_metrics = [c for c in priority_metrics if c in builder_df.columns]
            for col in builder_df.columns:
                if col in ['S.No.', 'Unnamed: 0'] or col.startswith('Unnamed:'): continue
                if col not in avail_dims and col not in avail_metrics:
                    if pd.api.types.is_numeric_dtype(builder_df[col]):
                        avail_metrics.append(col)
                    else:
                        avail_dims.append(col)
                elif col in avail_dims and col not in avail_metrics and pd.api.types.is_numeric_dtype(builder_df[col]):
                    avail_metrics.append(col)
            
            st.markdown("#### 🔍 Step 1: Data Filter")
            f_col1, f_col2 = st.columns(2)
            filter_dim = f_col1.selectbox("Filter By Category:", ["None"] + avail_dims)
            filter_vals = []
            if filter_dim != "None":
                unique_vals = sorted(builder_df[filter_dim].dropna().astype(str).unique().tolist())
                filter_vals = f_col2.multiselect(f"Select values for {filter_dim}:", unique_vals, default=unique_vals)
                
            st.markdown("#### 📊 Step 2: Build Report Structure")
            c_b1, c_b2, c_b3, c_b4 = st.columns(4)
            with c_b1:
                sel_rows = st.multiselect("1. Select Rows (Group By) *Required*:", avail_dims, default=["Sales Consultant Name"] if "Sales Consultant Name" in avail_dims else [])
            with c_b2:
                sel_cols = st.multiselect("2. Select Columns (Pivot By):", [d for d in avail_dims if d not in sel_rows])
            with c_b3:
                sel_vals = st.multiselect("3. Select Values (Metrics) [Optional]:", avail_metrics, help="Leave blank to just count the Vehicles.")
            with c_b4:
                agg_type = st.selectbox("4. Aggregation Type:", ["sum", "count", "mean", "max", "min"])
                
            if st.button("🚀 Generate Magic Report", type="primary"):
                if not sel_rows:
                    st.warning("⚠️ Please select at least one Row (Group By) dimension.")
                else:
                    try:
                        filtered_df = builder_df.copy()
                        if filter_dim != "None" and filter_vals:
                            filtered_df = filtered_df[filtered_df[filter_dim].astype(str).isin(filter_vals)]

                        active_vals = sel_vals if len(sel_vals) > 0 else ["Chassis No."]
                        active_agg = agg_type if len(sel_vals) > 0 else "count"

                        for col in sel_rows + sel_cols:
                            filtered_df[col] = filtered_df[col].fillna("Unknown").astype(str)
                            
                        agg_dict = {}
                        for val in active_vals:
                            if val == 'Chassis No.' or str(filtered_df[val].dtype) == 'object':
                                agg_dict[val] = 'count' if active_agg in ['sum', 'mean'] else active_agg
                            else:
                                agg_dict[val] = active_agg
                                
                        if sel_cols:
                            final_rep = pd.pivot_table(filtered_df, index=sel_rows, columns=sel_cols, values=active_vals, aggfunc=agg_dict, fill_value=0)
                            if isinstance(final_rep.columns, pd.MultiIndex):
                                final_rep.columns = ['_'.join(map(str, col)).strip() for col in final_rep.columns.values]
                            else:
                                final_rep.columns = [str(c) for c in final_rep.columns]
                            
                            num_c = [c for c in final_rep.columns if pd.api.types.is_numeric_dtype(final_rep[c])]
                            if num_c:
                                final_rep['Row_Total'] = final_rep[num_c].sum(axis=1)
                            
                            final_rep = final_rep.reset_index()
                            
                            gt_row = {c: ("GRAND TOTAL" if c == sel_rows[0] else ("" if c in sel_rows else (final_rep[c].sum() if pd.api.types.is_numeric_dtype(final_rep[c]) else ""))) for c in final_rep.columns}
                            final_rep = pd.concat([final_rep, pd.DataFrame([gt_row])], ignore_index=True)
                            
                        else:
                            final_rep = filtered_df.groupby(sel_rows, as_index=False).agg(agg_dict)
                            if 'Chassis No.' in final_rep.columns and len(sel_vals) == 0:
                                final_rep.rename(columns={'Chassis No.': 'Vehicles Sold (Count)'}, inplace=True)
                            gt_row = {c: ("GRAND TOTAL" if c == sel_rows[0] else ("" if c in sel_rows else (final_rep[c].sum() if pd.api.types.is_numeric_dtype(final_rep[c]) else ""))) for c in final_rep.columns}
                            final_rep = pd.concat([final_rep, pd.DataFrame([gt_row])], ignore_index=True)
                            
                        st.success(f"✅ Custom Report Generated! ({len(final_rep)-1} groups + Grand Total)")
                        
                        fmt_map = {}
                        for c in final_rep.columns:
                            if c not in sel_rows and pd.api.types.is_numeric_dtype(final_rep[c]):
                                if any(k in c for k in ['Count', 'Chassis', 'Target', 'Tenure', 'AgingDays']):
                                    fmt_map[c] = lambda x: f"{format_lakhs(x)}"
                                else:
                                    fmt_map[c] = lambda x: f"₹ {format_lakhs(x)}"

                        def highlight_gt(x):
                            return ['background-color: #1E3A8A; color: white; font-weight:bold' if str(x.get(sel_rows[0], '')) == 'GRAND TOTAL' else '' for _ in x]
                        
                        st.dataframe(final_rep.style.apply(highlight_gt, axis=1).format(fmt_map), use_container_width=True)
                        
                        excel_data = to_excel(final_rep)
                        st.download_button("📥 Download Custom Report (Excel)", data=excel_data, file_name="Master_Custom_Report.xlsx", use_container_width=True)
                        
                    except Exception as e:
                        st.error(f"Error generating report: {e}")

        # ==========================================
        # 12. DSR EXECUTIVE VIEW (LIVE + PASSKEY HTML EXPORT)
        # ==========================================
        elif selected_tab == "DSR Executive View":
            st.header("📊 DSR Executive Dashboard — Budget vs Actuals & Margin Confirmation")
            st.info("💡 Live DSR Executive View with Passkey-Protected Standalone HTML Export (Default Passkey: N-R9KG3A)")

            dsr_c1, dsr_c2, dsr_c3, dsr_c4 = st.columns([1.2, 1.2, 1.2, 1.4])
            with dsr_c1:
                dsr_mode = st.radio("Period Mode:", ["Daily", "MTD", "YTD"], index=1, horizontal=True)
            with dsr_c2:
                max_inv_d = df['Invoice Date'].max().date() if 'Invoice Date' in df.columns and not df['Invoice Date'].dropna().empty else g_end_date
                as_of_date = st.date_input("As of Date:", value=max_inv_d)
            with dsr_c3:
                export_passkey = st.text_input("🔑 Set HTML Passkey:", value="N-R9KG3A").strip().upper()

            dsr_df = raw_df.copy() if raw_df is not None else df.copy()
            if 'Invoice Date' in dsr_df.columns:
                if dsr_mode == "Daily":
                    dsr_df = dsr_df[dsr_df['Invoice Date'].dt.date == as_of_date].copy()
                elif dsr_mode == "MTD":
                    dsr_df = dsr_df[(dsr_df['Invoice Date'].dt.year == as_of_date.year) & (dsr_df['Invoice Date'].dt.month == as_of_date.month) & (dsr_df['Invoice Date'].dt.date <= as_of_date)].copy()
                else:
                    fy_start_yr = as_of_date.year if as_of_date.month >= 4 else as_of_date.year - 1
                    fy_start_dt = pd.to_datetime(f"{fy_start_yr}-04-01").date()
                    dsr_df = dsr_df[(dsr_df['Invoice Date'].dt.date >= fy_start_dt) & (dsr_df['Invoice Date'].dt.date <= as_of_date)].copy()

            # Compute metrics for DSR
            dsr_actual_units = len(dsr_df)
            if 'Month Wise FSC Target' in dsr_df.columns and 'Sales Consultant Name' in dsr_df.columns and not dsr_df.empty:
                dsr_budget_units = int(dsr_df.groupby('Sales Consultant Name')['Month Wise FSC Target'].max().sum())
            else:
                dsr_budget_units = 0
            if dsr_budget_units == 0 and fsc_tgt_df is not None and not fsc_tgt_df.empty:
                m_abbr = as_of_date.strftime('%b').upper()
                dsr_budget_units = int(fsc_tgt_df[fsc_tgt_df['Month'] == m_abbr]['Target'].sum())

            dsr_ach_pct = (dsr_actual_units / dsr_budget_units * 100) if dsr_budget_units > 0 else 0.0
            dsr_exp_mgn = dsr_df['Expected Final Margin'].sum() if 'Expected Final Margin' in dsr_df.columns else 0.0
            dsr_act_mgn = dsr_df['FINAL MARGIN'].sum() if 'FINAL MARGIN' in dsr_df.columns else 0.0
            dsr_oem_dsc = dsr_df['TOTAL OEM DISCOUNTS'].sum() if 'TOTAL OEM DISCOUNTS' in dsr_df.columns else 0.0
            dsr_int_dsc = dsr_df['TOTAL INTERNAL NET DISCOUNTS'].sum() if 'TOTAL INTERNAL NET DISCOUNTS' in dsr_df.columns else 0.0

            bud_mgn_per_car = (dsr_exp_mgn / dsr_actual_units) if dsr_actual_units > 0 else 0.0
            act_mgn_per_car = (dsr_act_mgn / dsr_actual_units) if dsr_actual_units > 0 else 0.0
            vol_opp_lost = (dsr_budget_units - dsr_actual_units) * bud_mgn_per_car if dsr_budget_units > 0 else 0.0
            mgn_opp_lost = (bud_mgn_per_car - act_mgn_per_car) * dsr_actual_units

            neg_df_dsr = dsr_df[dsr_df.get('FINAL MARGIN', pd.Series([0]*len(dsr_df))) <= 0].copy() if not dsr_df.empty else pd.DataFrame()

            # Build Safe Standalone Passkey HTML String (NO f-string curly brace syntax errors)
            def build_passkey_dsr_html():
                seg_tbl = dsr_df.groupby('Segment').agg(
                    Actual_Units=('Chassis No.', 'count'),
                    Expected_Margin=('Expected Final Margin', 'sum'),
                    Actual_Net_Margin=('FINAL MARGIN', 'sum'),
                    OEM_Discount=('TOTAL OEM DISCOUNTS', 'sum'),
                    Internal_Discount=('TOTAL INTERNAL NET DISCOUNTS', 'sum')
                ).reset_index() if 'Segment' in dsr_df.columns and not dsr_df.empty else pd.DataFrame()

                out_tbl = dsr_df.groupby(['Outlet', 'Segment']).agg(
                    Actual_Units=('Chassis No.', 'count'),
                    Expected_Margin=('Expected Final Margin', 'sum'),
                    Actual_Net_Margin=('FINAL MARGIN', 'sum'),
                    Internal_Discount=('TOTAL INTERNAL NET DISCOUNTS', 'sum')
                ).reset_index() if 'Outlet' in dsr_df.columns and 'Segment' in dsr_df.columns and not dsr_df.empty else pd.DataFrame()

                mod_tbl = dsr_df.groupby('Model').agg(
                    Actual_Units=('Chassis No.', 'count'),
                    Expected_Margin=('Expected Final Margin', 'sum'),
                    Actual_Net_Margin=('FINAL MARGIN', 'sum'),
                    OEM_Discount=('TOTAL OEM DISCOUNTS', 'sum'),
                    Internal_Discount=('TOTAL INTERNAL NET DISCOUNTS', 'sum')
                ).reset_index() if 'Model' in dsr_df.columns and not dsr_df.empty else pd.DataFrame()

                neg_cols = [c for c in ['Chassis No.', 'Customer Name', 'Outlet', 'Model', 'Sales Consultant Name', 'Purchase Basic Value', 'Expected Final Margin', 'TOTAL INTERNAL NET DISCOUNTS', 'FINAL MARGIN'] if c in neg_df_dsr.columns]
                neg_html = neg_df_dsr[neg_cols].to_html(index=False, classes='disctbl') if not neg_df_dsr.empty and neg_cols else "<p>No negative margin vehicles in this period.</p>"

                seg_html = seg_tbl.to_html(index=False, classes='tmtbl') if not seg_tbl.empty else "<p>No data</p>"
                out_html = out_tbl.to_html(index=False, classes='tmtbl') if not out_tbl.empty else "<p>No data</p>"
                mod_html = mod_tbl.to_html(index=False, classes='disctbl') if not mod_tbl.empty else "<p>No data</p>"

                payload_dict = {
                    "as_of": str(as_of_date),
                    "mode": dsr_mode,
                    "bud": int(dsr_budget_units),
                    "act": int(dsr_actual_units),
                    "ach": f"{dsr_ach_pct:.1f}%",
                    "exp_mgn": f"₹ {format_lakhs(dsr_exp_mgn)}",
                    "act_mgn": f"₹ {format_lakhs(dsr_act_mgn)}",
                    "int_dsc": f"₹ {format_lakhs(dsr_int_dsc)}",
                    "oem_dsc": f"₹ {format_lakhs(dsr_oem_dsc)}",
                    "vol_opp": f"₹ {format_lakhs(vol_opp_lost)}",
                    "mgn_opp": f"₹ {format_lakhs(mgn_opp_lost)}",
                    "neg_cnt": len(neg_df_dsr),
                    "seg_html": seg_html,
                    "out_html": out_html,
                    "mod_html": mod_html,
                    "neg_html": neg_html
                }
                b64_payload = base64.b64encode(json.dumps(payload_dict).encode('utf-8')).decode('utf-8')

                template = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>DSR Dashboard — Budget vs Actuals</title>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{--ink:#0e1217;--ink2:#141a22;--panel:#171e27;--line:#2a3542;--line2:#36434f;--text:#e9eef3;--muted:#93a2b1;--faint:#64727f;--brass:#d8b15a;--green:#3fb27f;--amber:#e0a13c;--red:#e0625b;}
*{box-sizing:border-box} body{margin:0;background:var(--ink);color:var(--text);font-family:'IBM Plex Sans',sans-serif;font-size:14px;}
#login{min-height:100vh;display:flex;align-items:center;justify-content:center;padding:30px}
#login .panel{width:min(440px,94vw);border:1px solid var(--line2);border-top:3px solid var(--brass);border-radius:18px;padding:42px;background:var(--panel);text-align:center}
.eyebrow{font-family:'IBM Plex Mono',monospace;font-size:11px;letter-spacing:.28em;text-transform:uppercase;color:var(--brass)}
h1,h2,h3{font-family:'Fraunces',serif;margin:6px 0}
.keyrow{display:flex;gap:10px;margin:18px 0}
#keyInput{flex:1;background:var(--ink);border:1px solid var(--line2);border-radius:10px;color:var(--text);font-family:'IBM Plex Mono';font-size:14px;padding:12px;text-transform:uppercase}
#openBtn{cursor:pointer;border:none;border-radius:10px;background:linear-gradient(180deg,#e7c26b,#c89a3f);color:#1b1300;font-weight:700;padding:12px 22px}
.wrap{max-width:1360px;margin:0 auto;padding:26px}
.tabs{display:flex;gap:8px;flex-wrap:wrap;margin:20px 0}
.tabbtn{background:none;border:2px solid var(--line2);color:var(--text);border-radius:10px;padding:10px 20px;cursor:pointer;font-family:'IBM Plex Mono';font-weight:700}
.tabbtn.active{color:#1a1610;background:linear-gradient(180deg,#e3c06a,#c6a45c);border-color:#e3c06a}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:16px 0}
.kpi{background:var(--panel);border:1px solid var(--line);border-left:3px solid var(--brass);border-radius:12px;padding:14px}
.k-label{font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:var(--faint);font-family:'IBM Plex Mono'}
.k-val{font-family:'Fraunces',serif;font-size:24px;margin-top:6px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:18px;margin-bottom:16px;overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:13px}
th{background:#1b242e;color:var(--muted);padding:10px;text-align:left;border-bottom:1px solid var(--line2);font-family:'IBM Plex Mono';font-size:11px;text-transform:uppercase}
td{padding:9px 10px;border-bottom:1px solid var(--line);font-family:'IBM Plex Mono'}
</style>
</head>
<body>
<div id="login"><div class="panel">
  <div class="eyebrow">Executive Performance Review</div>
  <h2>Budget <span style="color:var(--muted);font-style:italic">vs</span> Actuals</h2>
  <p style="color:var(--muted);font-size:13px">Protected DSR Distribution · Enter your passkey to unlock</p>
  <div class="keyrow">
    <input id="keyInput" type="password" placeholder="ACCESS KEY">
    <button id="openBtn" onclick="unlock()">Open</button>
  </div>
  <div id="loginErr" style="color:var(--red);font-family:'IBM Plex Mono';font-size:12px"></div>
</div></div>
<div class="wrap" id="app" style="display:none">
  <div class="eyebrow">Executive Performance Review</div>
  <h1>DSR Dashboard <span id="hdrSub" style="font-size:18px;color:var(--muted)"></span></h1>
  <div class="tabs">
    <button class="tabbtn active" onclick="showTab('tm',this)">Top Management View</button>
    <button class="tabbtn" onclick="showTab('bva',this)">Budget vs Actuals</button>
    <button class="tabbtn" onclick="showTab('mgn',this)">Margin & Opportunity Lost</button>
    <button class="tabbtn" onclick="showTab('conf',this)">Negative Margin Confirmation</button>
  </div>
  <div id="kpis" class="kpis"></div>
  <div id="tab_tm" class="tabpane"><div class="card"><h3>Segment Summary</h3><div id="segBox"></div></div><div class="card"><h3>Outlet & Segment Breakdown</h3><div id="outBox"></div></div></div>
  <div id="tab_bva" class="tabpane" style="display:none"><div class="card"><h3>Model Wise Performance</h3><div id="modBox"></div></div></div>
  <div id="tab_mgn" class="tabpane" style="display:none"><div class="card"><h3>Opportunity Lost vs Budget</h3><div id="oppBox"></div></div></div>
  <div id="tab_conf" class="tabpane" style="display:none"><div class="card"><h3>Vehicles Sold at Zero / Negative Margin (Action Required)</h3><div id="negBox"></div></div></div>
</div>
<script>
const PASSKEY = "__PASSKEY__";
const PAYLOAD = "__PAYLOAD__";
function unlock(){
  const val = document.getElementById('keyInput').value.trim().toUpperCase();
  if(val !== PASSKEY){
    document.getElementById('loginErr').innerText = "Invalid Passkey. Access Denied.";
    return;
  }
  const d = JSON.parse(atob(PAYLOAD));
  document.getElementById('login').style.display = 'none';
  document.getElementById('app').style.display = 'block';
  document.getElementById('hdrSub').innerText = "(" + d.mode + " as of " + d.as_of + ")";
  document.getElementById('kpis').innerHTML = `
    <div class="kpi"><div class="k-label">Budget Target</div><div class="k-val">${d.bud}</div></div>
    <div class="kpi"><div class="k-label">Actual Sold</div><div class="k-val">${d.act}</div></div>
    <div class="kpi"><div class="k-label">Achievement %</div><div class="k-val">${d.ach}</div></div>
    <div class="kpi"><div class="k-label">Expected Margin</div><div class="k-val">${d.exp_mgn}</div></div>
    <div class="kpi"><div class="k-label">Actual Net Margin</div><div class="k-val">${d.act_mgn}</div></div>
    <div class="kpi"><div class="k-label">Internal Discount</div><div class="k-val" style="color:var(--red)">${d.int_dsc}</div></div>
  `;
  document.getElementById('segBox').innerHTML = d.seg_html;
  document.getElementById('outBox').innerHTML = d.out_html;
  document.getElementById('modBox').innerHTML = d.mod_html;
  document.getElementById('oppBox').innerHTML = `<p><b>Volume Opportunity Lost:</b> ${d.vol_opp} &nbsp;|&nbsp; <b>Margin Opportunity Lost:</b> ${d.mgn_opp}</p>`;
  document.getElementById('negBox').innerHTML = d.neg_html;
}
function showTab(id, btn){
  document.querySelectorAll('.tabpane').forEach(e=>e.style.display='none');
  document.querySelectorAll('.tabbtn').forEach(b=>b.classList.remove('active'));
  document.getElementById('tab_'+id).style.display='block';
  btn.classList.add('active');
}
</script>
</body></html>"""
                return template.replace("__PASSKEY__", export_passkey).replace("__PAYLOAD__", b64_payload)

            with dsr_c4:
                st.write("")
                dsr_html_bytes = build_passkey_dsr_html().encode('utf-8')
                st.download_button(
                    label="🔒 Download Passkey DSR (HTML)",
                    data=dsr_html_bytes,
                    file_name=f"DSR_Dashboard_{as_of_date}.html",
                    mime="text/html",
                    type="primary",
                    use_container_width=True
                )

            st.markdown("---")
            k1, k2, k3, k4, k5, k6 = st.columns(6)
            k1.metric("🎯 Budget Target", f"{dsr_budget_units}")
            k2.metric("🚘 Actual Sold", f"{dsr_actual_units}")
            k3.metric("📈 Achievement %", f"{dsr_ach_pct:.1f}%")
            k4.metric("🔵 Expected Margin", f"₹ {format_lakhs(dsr_exp_mgn)}")
            k5.metric("🟢 Actual Net Margin", f"₹ {format_lakhs(dsr_act_mgn)}")
            k6.metric("🔴 Internal Discounts", f"₹ {format_lakhs(dsr_int_dsc)}")

            dsr_t1, dsr_t2, dsr_t3, dsr_t4, dsr_t5 = st.tabs([
                "🏛️ Top Management View",
                "📊 Budget vs Actuals",
                "💵 Margin & Opportunity Lost",
                "🏷️ Discount Details",
                "🚨 Negative & High Margin Confirmation"
            ])

            with dsr_t1:
                st.subheader("Top Management Summary (Across Segments & Outlets)")
                if 'Segment' in dsr_df.columns and not dsr_df.empty:
                    tm_seg = dsr_df.groupby('Segment').agg(
                        Actual_Units=('Chassis No.', 'count'),
                        Expected_Margin=('Expected Final Margin', 'sum'),
                        Actual_Net_Margin=('FINAL MARGIN', 'sum'),
                        OEM_Discounts=('TOTAL OEM DISCOUNTS', 'sum'),
                        Internal_Discounts=('TOTAL INTERNAL NET DISCOUNTS', 'sum')
                    ).reset_index()
                    st.dataframe(tm_seg.style.format({
                        'Expected_Margin': lambda x: f"₹ {format_lakhs(x)}",
                        'Actual_Net_Margin': lambda x: f"₹ {format_lakhs(x)}",
                        'OEM_Discounts': lambda x: f"₹ {format_lakhs(x)}",
                        'Internal_Discounts': lambda x: f"₹ {format_lakhs(x)}"
                    }), use_container_width=True)
                else:
                    st.info("No records for selected period.")

            with dsr_t2:
                st.subheader("Budget vs Actuals Breakdown")
                if 'Outlet' in dsr_df.columns and not dsr_df.empty:
                    bva_out = dsr_df.groupby(['Outlet', 'Segment']).size().reset_index(name='Actual Sold')
                    st.dataframe(bva_out, use_container_width=True)
                else:
                    st.info("No records for selected period.")

            with dsr_t3:
                st.subheader("Opportunity Lost Analysis")
                oc1, oc2, oc3 = st.columns(3)
                oc1.metric("📉 Volume Opportunity Lost", f"₹ {format_lakhs(vol_opp_lost)}")
                oc2.metric("💸 Margin Opportunity Lost", f"₹ {format_lakhs(mgn_opp_lost)}")
                oc3.metric("⚖️ Total Opportunity Impact", f"₹ {format_lakhs(vol_opp_lost + mgn_opp_lost)}")
                st.caption("Volume = (Budget − Actual Units) × Budgeted Margin/Veh  |  Margin = (Expected − Actual Margin/Veh) × Vehicles Sold")

            with dsr_t4:
                st.subheader("Model & VIN-wise Discount Details")
                if 'Model' in dsr_df.columns and not dsr_df.empty:
                    dsc_mod = dsr_df.groupby(['Segment', 'Model']).agg(
                        Sold=('Chassis No.', 'count'),
                        OEM_Discount=('TOTAL OEM DISCOUNTS', 'sum'),
                        Internal_Discount=('TOTAL INTERNAL NET DISCOUNTS', 'sum'),
                        Net_Margin=('FINAL MARGIN', 'sum')
                    ).reset_index()
                    st.dataframe(dsc_mod.style.format({
                        'OEM_Discount': lambda x: f"₹ {format_lakhs(x)}",
                        'Internal_Discount': lambda x: f"₹ {format_lakhs(x)}",
                        'Net_Margin': lambda x: f"₹ {format_lakhs(x)}"
                    }), use_container_width=True)

            with dsr_t5:
                st.subheader("🚨 Vehicles Needing Margin Confirmation (Negative / Zero Margin)")
                st.write("Confirm each vehicle below (`AGREED` or `NOT AGREED`) and enter Remarks / Corrected Purchase Cost to save directly to the database.")
                if not neg_df_dsr.empty:
                    if 'Margin_Confirmation_Status' not in raw_df.columns:
                        raw_df['Margin_Confirmation_Status'] = "PENDING"
                    if 'Corrected_Purchase_Cost' not in raw_df.columns:
                        raw_df['Corrected_Purchase_Cost'] = 0.0
                    if 'Confirmation_Remarks' not in raw_df.columns:
                        raw_df['Confirmation_Remarks'] = ""

                    conf_cols = [c for c in ['Chassis No.', 'Customer Name', 'Outlet', 'Model', 'Sales Consultant Name', 'Purchase Basic Value', 'FINAL MARGIN'] if c in neg_df_dsr.columns]
                    conf_edit_df = neg_df_dsr[conf_cols].copy()
                    conf_edit_df['Decision'] = neg_df_dsr.get('Margin_Confirmation_Status', pd.Series(["PENDING"]*len(neg_df_dsr))).values
                    conf_edit_df['Corrected Cost (₹)'] = pd.to_numeric(neg_df_dsr.get('Corrected_Purchase_Cost', pd.Series([0.0]*len(neg_df_dsr))), errors='coerce').fillna(0.0).values
                    conf_edit_df['Remarks'] = neg_df_dsr.get('Confirmation_Remarks', pd.Series([""]*len(neg_df_dsr))).fillna("").astype(str).values

                    edited_conf = st.data_editor(
                        conf_edit_df,
                        column_config={
                            "Decision": st.column_config.SelectboxColumn("Decision", options=["PENDING", "AGREED", "NOT AGREED"], required=True),
                            "Corrected Cost (₹)": st.column_config.NumberColumn("Corrected Cost (₹)", min_value=0.0, step=1000.0),
                            "Remarks": st.column_config.TextColumn("Remarks (Required)")
                        },
                        disabled=conf_cols,
                        hide_index=True,
                        use_container_width=True
                    )

                    if st.button("✅ Save Margin Confirmations to SQL", type="primary"):
                        for _, r_val in edited_conf.iterrows():
                            ch_no = str(r_val['Chassis No.'])
                            m_idx = raw_df[raw_df['Chassis No.'].astype(str) == ch_no].index
                            if not m_idx.empty:
                                raw_df.loc[m_idx, 'Margin_Confirmation_Status'] = r_val['Decision']
                                raw_df.loc[m_idx, 'Corrected_Purchase_Cost'] = r_val['Corrected Cost (₹)']
                                raw_df.loc[m_idx, 'Confirmation_Remarks'] = r_val['Remarks']
                        df_safe = sanitize_df_for_sql(raw_df)
                        conn = sqlite3.connect(DB_NAME)
                        df_safe.to_sql('sales_data', conn, if_exists='replace', index=False)
                        conn.close()
                        st.cache_data.clear()
                        st.success("✅ Margin Confirmations Saved to SQL Database!")
                        time.sleep(1)
                        st.rerun()
                else:
                    st.success("🎉 No negative margin vehicles pending confirmation in this period!")

        # ==========================================
        # 13. MULTI-YEAR TARGET VS ACHIEVEMENT HUB (BILLING + MODEL RETAIL + FSC RETAIL MANAGER)
        # ==========================================
        elif selected_tab == "Multi-Year Target vs Achv Hub":
            st.header("🎯 Multi-Year Target vs Achievement Hub (Billing, Model Retail & FSC Retail)")
            st.info("💡 **100% Clean Slate & Exact Overwrite Manager**: Billing, Model Retail, and **FSC-Wise Retail** manual targets will use **Exact Overwrite (`=`)**. Achievement for Model Retail and FSC Retail will be calculated automatically and directly from **ONE REPORT**, considering only **Pure Retail** entries under `Retail Type (New/Demo)`.")

            import openpyxl

            FY_MONTHS_ORDER = ['APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC', 'JAN', 'FEB', 'MAR']
            BILLING_MANUAL_DB_FILE = "billing_tgt_achv_clean_db.json"
            ALL_CONTINUOUS_FYS = [f"FY {y}-{str(y+1)[-2:]}" for y in range(2023, 2035)]

            def resolve_renamed_model(m_name, renames_dict):
                s = str(m_name or '').strip()
                if not s:
                    return ""
                visited = set()
                while s.upper() in renames_dict and s.upper() not in visited:
                    visited.add(s.upper())
                    s = str(renames_dict[s.upper()]).strip()
                u_raw = s.upper().strip()
                u_norm = re.sub(r'[\s\-]+', ' ', u_raw).strip()
                alias_map = {
                    'SCORPIO - N': 'SCORPIO-N',
                    'SCORPIO N': 'SCORPIO-N',
                    'XUV 7XO': 'XUV7XO',
                    'XUV3XO EV': '3XO EV',
                    'XUV 3XO EV': '3XO EV',
                    'BE6 FE': 'BE 6 FE',
                    'PICK-UP': 'PICK UP',
                    'ALFA PLUS': 'ALFA LOAD',
                }
                if u_raw in alias_map and u_raw not in renames_dict:
                    s = alias_map[u_raw]
                elif u_norm in alias_map and u_norm not in renames_dict:
                    s = alias_map[u_norm]
                while s.upper() in renames_dict and s.upper() not in visited:
                    visited.add(s.upper())
                    s = str(renames_dict[s.upper()]).strip()
                return s

            def resolve_renamed_fsc(f_name, fsc_renames_dict):
                """Resolves New Joinee FSC renames -> Official ONE REPORT FSC Name (including chained renames)."""
                s = str(f_name or '').strip()
                if not s:
                    return ""
                visited = set()
                while s.upper() in fsc_renames_dict and s.upper() not in visited:
                    visited.add(s.upper())
                    s = str(fsc_renames_dict[s.upper()]).strip()
                return s

            def sanitize_and_deduplicate_billing_db(data):
                if not isinstance(data, dict):
                    return {
                        "fy_data": {}, "retail_fy_data": {}, "fsc_fy_data": {},
                        "custom_models": [], "model_renames": {}, "deleted_models": [],
                        "custom_fscs": [], "fsc_renames": {}, "deleted_fscs": []
                    }
                for k_dict in ["fy_data", "retail_fy_data", "fsc_fy_data", "model_renames", "fsc_renames"]:
                    if k_dict not in data or not isinstance(data[k_dict], dict):
                        data[k_dict] = {}
                for k_list in ["custom_models", "deleted_models", "custom_fscs", "deleted_fscs"]:
                    if k_list not in data or not isinstance(data[k_list], list):
                        data[k_list] = []

                renames_map = data["model_renames"]
                deleted_set = {str(x).upper().strip() for x in data["deleted_models"]}

                # 1. Clean Billing (fy_data) and Model Retail Manual (retail_fy_data) with STRICT OVERWRITE (=)
                for db_section, val_keys in [("fy_data", ["TGT", "ACH"]), ("retail_fy_data", ["TGT", "ACH_DMS"])]:
                    cleaned_sec = {}
                    for fy_k, mod_dict in data[db_section].items():
                        if not isinstance(mod_dict, dict):
                            continue
                        new_mod_dict = {}
                        items_sorted = sorted(
                            mod_dict.items(),
                            key=lambda kv: 1 if str(kv[0]).upper().strip() == resolve_renamed_model(kv[1].get("Model", kv[0]), renames_map).upper().strip() else 0
                        )
                        for orig_k, rec in items_sorted:
                            if not isinstance(rec, dict):
                                continue
                            raw_m_name = rec.get("Model", orig_k)
                            canon_name = resolve_renamed_model(raw_m_name, renames_map)
                            canon_key = canon_name.upper().strip()
                            if not canon_key or canon_key == 'NAN' or canon_key in deleted_set:
                                continue
                            seg_val = str(rec.get("Segment", "PV")).strip().upper()
                            if seg_val == 'PERSONAL': seg_val = 'PV'
                            elif seg_val == 'MEAL': seg_val = 'BEV'
                            elif seg_val == 'UVS': seg_val = 'CV'

                            if canon_key not in new_mod_dict:
                                new_mod_dict[canon_key] = {'Segment': seg_val, 'Model': canon_name}
                                for m_s in FY_MONTHS_ORDER:
                                    for vk in val_keys:
                                        new_mod_dict[canon_key][f'{m_s}_{vk}'] = float(pd.to_numeric(rec.get(f'{m_s}_{vk}', 0.0), errors='coerce') or 0.0)
                            else:
                                new_mod_dict[canon_key]['Segment'] = seg_val
                                new_mod_dict[canon_key]['Model'] = canon_name
                                for m_s in FY_MONTHS_ORDER:
                                    for vk in val_keys:
                                        v_num = float(pd.to_numeric(rec.get(f'{m_s}_{vk}', 0.0), errors='coerce') or 0.0)
                                        if str(orig_k).upper().strip() == canon_key or new_mod_dict[canon_key][f'{m_s}_{vk}'] == 0.0:
                                            new_mod_dict[canon_key][f'{m_s}_{vk}'] = v_num
                        cleaned_sec[fy_k] = new_mod_dict
                    data[db_section] = cleaned_sec

                seen_cm = set()
                cleaned_cm = []
                for cm in data["custom_models"]:
                    if not isinstance(cm, dict):
                        continue
                    c_fy = str(cm.get("fy", "ALL")).strip()
                    c_seg = str(cm.get("segment", "PV")).strip().upper()
                    c_mod = resolve_renamed_model(cm.get("model", ""), renames_map)
                    c_key = c_mod.upper().strip()
                    if c_key and c_key not in deleted_set and (c_fy, c_key) not in seen_cm:
                        seen_cm.add((c_fy, c_key))
                        cleaned_cm.append({"fy": c_fy, "segment": c_seg, "model": c_mod})
                data["custom_models"] = cleaned_cm

                # 2. Clean FSC Retail Targets (fsc_fy_data) & custom_fscs with STRICT OVERWRITE (=)
                fsc_renames_map = data["fsc_renames"]
                deleted_fsc_set = {str(x).upper().strip() for x in data["deleted_fscs"]}
                cleaned_fsc_sec = {}
                for fy_k, fsc_dict in data["fsc_fy_data"].items():
                    if not isinstance(fsc_dict, dict):
                        continue
                    new_fsc_dict = {}
                    items_sorted = sorted(
                        fsc_dict.items(),
                        key=lambda kv: 1 if str(kv[0]).upper().strip() == resolve_renamed_fsc(kv[1].get("FSC", kv[0]), fsc_renames_map).upper().strip() else 0
                    )
                    for orig_k, rec in items_sorted:
                        if not isinstance(rec, dict):
                            continue
                        raw_f_name = rec.get("FSC", orig_k)
                        canon_f_name = resolve_renamed_fsc(raw_f_name, fsc_renames_map)
                        canon_f_key = canon_f_name.upper().strip()
                        if not canon_f_key or canon_f_key == 'NAN' or canon_f_key in deleted_fsc_set:
                            continue
                        seg_v = str(rec.get("Segment", "PV")).strip().upper()
                        if seg_v == 'PERSONAL': seg_v = 'PV'
                        elif seg_v == 'MEAL': seg_v = 'BEV'
                        elif seg_v == 'UVS': seg_v = 'CV'
                        sm_v = str(rec.get("SM", "Unknown")).strip() or "Unknown"
                        asm_v = str(rec.get("ASM", "Unknown")).strip() or "Unknown"
                        out_v = str(rec.get("Outlet", "Unknown")).strip() or "Unknown"

                        if canon_f_key not in new_fsc_dict:
                            new_fsc_dict[canon_f_key] = {
                                'Segment': seg_v, 'SM': sm_v, 'ASM': asm_v, 'Outlet': out_v, 'FSC': canon_f_name
                            }
                            for m_s in FY_MONTHS_ORDER:
                                new_fsc_dict[canon_f_key][f'{m_s}_TGT'] = float(pd.to_numeric(rec.get(f'{m_s}_TGT', 0.0), errors='coerce') or 0.0)
                        else:
                            if sm_v != "Unknown": new_fsc_dict[canon_f_key]['SM'] = sm_v
                            if asm_v != "Unknown": new_fsc_dict[canon_f_key]['ASM'] = asm_v
                            if out_v != "Unknown": new_fsc_dict[canon_f_key]['Outlet'] = out_v
                            new_fsc_dict[canon_f_key]['Segment'] = seg_v
                            new_fsc_dict[canon_f_key]['FSC'] = canon_f_name
                            for m_s in FY_MONTHS_ORDER:
                                v_t = float(pd.to_numeric(rec.get(f'{m_s}_TGT', 0.0), errors='coerce') or 0.0)
                                if str(orig_k).upper().strip() == canon_f_key or new_fsc_dict[canon_f_key][f'{m_s}_TGT'] == 0.0:
                                    new_fsc_dict[canon_f_key][f'{m_s}_TGT'] = v_t
                    cleaned_fsc_sec[fy_k] = new_fsc_dict
                data["fsc_fy_data"] = cleaned_fsc_sec

                seen_cf = set()
                cleaned_cf = []
                for cf in data["custom_fscs"]:
                    if not isinstance(cf, dict):
                        continue
                    c_fy = str(cf.get("fy", "ALL")).strip()
                    c_fsc = resolve_renamed_fsc(cf.get("fsc", ""), fsc_renames_map)
                    c_fk = c_fsc.upper().strip()
                    if c_fk and c_fk not in deleted_fsc_set and (c_fy, c_fk) not in seen_cf:
                        seen_cf.add((c_fy, c_fk))
                        cleaned_cf.append({
                            "fy": c_fy,
                            "segment": str(cf.get("segment", "PV")).strip().upper(),
                            "sm": str(cf.get("sm", "Unknown")).strip() or "Unknown",
                            "asm": str(cf.get("asm", "Unknown")).strip() or "Unknown",
                            "outlet": str(cf.get("outlet", "Unknown")).strip() or "Unknown",
                            "fsc": c_fsc
                        })
                data["custom_fscs"] = cleaned_cf
                return data

            def load_billing_clean_db():
                if not os.path.exists(BILLING_MANUAL_DB_FILE):
                    return {
                        "fy_data": {}, "retail_fy_data": {}, "fsc_fy_data": {},
                        "custom_models": [], "model_renames": {}, "deleted_models": [],
                        "custom_fscs": [], "fsc_renames": {}, "deleted_fscs": []
                    }
                try:
                    with open(BILLING_MANUAL_DB_FILE, "r") as f:
                        data = json.load(f)
                    return sanitize_and_deduplicate_billing_db(data)
                except Exception:
                    return {
                        "fy_data": {}, "retail_fy_data": {}, "fsc_fy_data": {},
                        "custom_models": [], "model_renames": {}, "deleted_models": [],
                        "custom_fscs": [], "fsc_renames": {}, "deleted_fscs": []
                    }

            def save_billing_clean_db(data):
                try:
                    clean_d = sanitize_and_deduplicate_billing_db(data)
                    with open(BILLING_MANUAL_DB_FILE, "w") as f:
                        json.dump(clean_d, f, indent=2)
                except Exception as e:
                    st.error(f"Error saving Hub DB: {e}")

            billing_db = load_billing_clean_db()
            model_renames = billing_db.get("model_renames", {})
            deleted_models_set = {str(x).upper().strip() for x in billing_db.get("deleted_models", [])}
            fsc_renames = billing_db.get("fsc_renames", {})
            deleted_fscs_set = {str(x).upper().strip() for x in billing_db.get("deleted_fscs", [])}

            def apply_model_rename(m_name):
                return resolve_renamed_model(m_name, model_renames)

            def apply_fsc_rename(f_name):
                return resolve_renamed_fsc(f_name, fsc_renames)

            # --- PARSE UPLOADED BILLING, MODEL RETAIL OR FSC RETAIL EXCEL SHEET ---
            def parse_uploaded_hub_excel(file_obj, mode="BILLING"):
                try:
                    xls = pd.ExcelFile(file_obj)
                    if mode == "RETAIL":
                        target_sh = next((s for s in xls.sheet_names if "RETAIL" in s.upper() and "BILLING" not in s.upper()), xls.sheet_names[-1])
                    elif mode == "FSC":
                        target_sh = next((s for s in xls.sheet_names if "FSC" in s.upper() or "CONSULTANT" in s.upper()), xls.sheet_names[0])
                    else:
                        target_sh = next((s for s in xls.sheet_names if "BILLING" in s.upper()), xls.sheet_names[0])
                    df_sh = pd.read_excel(file_obj, sheet_name=target_sh, header=None)
                except Exception as e:
                    st.error(f"Error reading Excel: {e}")
                    return pd.DataFrame()

                if df_sh.empty or len(df_sh) < 3:
                    return pd.DataFrame()

                # Special parser for FSC Target Excel (e.g. FSC Target Vs Achv July 2627.xlsx)
                if mode == "FSC":
                    r0 = df_sh.iloc[0]
                    r1 = df_sh.iloc[1].fillna('').astype(str).str.strip().str.upper()
                    month_tgt_cols = []
                    for c_idx in range(1, df_sh.shape[1]):
                        if r1.iloc[c_idx] == 'TGT':
                            m_raw = r0.iloc[c_idx] if pd.notna(r0.iloc[c_idx]) else r0.iloc[c_idx - 1]
                            if isinstance(m_raw, (pd.Timestamp,)) or 'datetime' in str(type(m_raw)):
                                m_s = m_raw.strftime('%b').upper()
                            else:
                                m_s = str(m_raw).strip().upper()[:3]
                            if m_s in FY_MONTHS_ORDER:
                                month_tgt_cols.append((c_idx, m_s))
                    if not month_tgt_cols:
                        return pd.DataFrame()

                    fsc_rows = {}
                    for r_idx in range(2, len(df_sh)):
                        raw_f = str(df_sh.iloc[r_idx, 0] if pd.notna(df_sh.iloc[r_idx, 0]) else '').strip()
                        if not raw_f or raw_f.upper() in ['NAN', 'GRAND TOTAL', 'TOTAL', 'ROW LABELS', 'SALES CONSULTANT NAME', 'FSC NAME']:
                            continue
                        if 'TOTAL' in raw_f.upper():
                            continue
                        f_disp = apply_fsc_rename(raw_f)
                        fk = f_disp.upper().strip()
                        rec = {'FSC': f_disp}
                        for m_s in FY_MONTHS_ORDER:
                            rec[f'{m_s}_TGT'] = 0.0
                        for c_i, m_s in month_tgt_cols:
                            val = pd.to_numeric(df_sh.iloc[r_idx, c_i], errors='coerce')
                            rec[f'{m_s}_TGT'] = 0.0 if pd.isna(val) else float(val)
                        fsc_rows[fk] = rec
                    return pd.DataFrame(list(fsc_rows.values()))

                hdr_idx = None
                for idx in range(min(10, len(df_sh) - 1)):
                    row_str = " ".join(df_sh.iloc[idx].fillna('').astype(str).str.upper().tolist())
                    next_str = " ".join(df_sh.iloc[idx+1].fillna('').astype(str).str.upper().tolist())
                    if ('APR' in row_str or 'MODEL GROUP' in row_str) and 'TGT' in next_str:
                        hdr_idx = idx
                        break
                if hdr_idx is None:
                    return pd.DataFrame()

                r0 = df_sh.iloc[hdr_idx].fillna('').astype(str).str.strip()
                r1 = df_sh.iloc[hdr_idx + 1].fillna('').astype(str).str.strip()

                month_map = []
                cur_m = None
                month_prefixes = set(FY_MONTHS_ORDER)

                for c_idx in range(1, df_sh.shape[1]):
                    v0 = r0.iloc[c_idx].upper()
                    v1 = r1.iloc[c_idx].upper()
                    if v0:
                        if 'GRAND' in v0 or 'TOTAL' in v0:
                            cur_m = 'TOTAL'
                        elif v0[:3] in month_prefixes:
                            cur_m = v0[:3]
                    if cur_m and cur_m != 'TOTAL':
                        if mode == "RETAIL":
                            if v1 == 'TGT':
                                month_map.append((c_idx, cur_m, 'TGT'))
                            elif 'DMS' in v1 or v1 == 'ACH':
                                month_map.append((c_idx, cur_m, 'ACH_DMS'))
                        else:
                            if v1 in ['TGT', 'ACH']:
                                month_map.append((c_idx, cur_m, v1))

                raw_rows = []
                for r_idx in range(hdr_idx + 2, len(df_sh)):
                    m_name = str(df_sh.iloc[r_idx, 0] if pd.notna(df_sh.iloc[r_idx, 0]) else '').strip()
                    if not m_name or m_name.upper() in ['NAN', 'MODEL GROUP', '2023-24', '2024-25', '2025-26', '2026-27', '2027-28', '2028-29', '2029-30']:
                        continue
                    raw_rows.append((r_idx, m_name))

                row_segments = {}
                pending_indices = []
                for r_idx, m_name in raw_rows:
                    u_name = m_name.upper()
                    if 'TOTAL' in u_name:
                        if 'PV + MEAL' in u_name or 'GRAND TOTAL' in u_name or 'G TOTAL' in u_name:
                            row_segments[r_idx] = ('SUMMARY', u_name)
                        else:
                            seg_lbl = u_name.replace('TOTAL', '').strip()
                            if seg_lbl == 'PERSONAL': seg_lbl = 'PV'
                            elif seg_lbl == 'UVS': seg_lbl = 'CV'
                            elif seg_lbl == 'MEAL': seg_lbl = 'BEV'
                            for p_i in pending_indices:
                                row_segments[p_i] = ('MODEL', seg_lbl)
                            row_segments[r_idx] = ('SUBTOTAL', seg_lbl)
                            pending_indices = []
                    else:
                        pending_indices.append(r_idx)
                for p_i in pending_indices:
                    row_segments[p_i] = ('MODEL', 'PV')

                model_rows_dict = {}
                second_col_key = 'ACH_DMS' if mode == "RETAIL" else 'ACH'
                for r_idx, m_name in raw_rows:
                    r_type, seg_lbl = row_segments.get(r_idx, ('MODEL', 'PV'))
                    if r_type != 'MODEL':
                        continue
                    m_disp = apply_model_rename(m_name)
                    m_k = m_disp.upper().strip()
                    row_dict = {'Segment': seg_lbl, 'Model': m_disp}
                    for m_short in FY_MONTHS_ORDER:
                        tgt_v = 0.0
                        ach_v = 0.0
                        for c_i, m_s, sub_t in month_map:
                            if m_s == m_short:
                                val = pd.to_numeric(df_sh.iloc[r_idx, c_i], errors='coerce')
                                val = 0.0 if pd.isna(val) else float(val)
                                if sub_t == 'TGT': tgt_v = val
                                elif sub_t == second_col_key: ach_v = val
                        row_dict[f'{m_short}_TGT'] = tgt_v
                        row_dict[f'{m_short}_{second_col_key}'] = ach_v
                    model_rows_dict[m_k] = row_dict

                return pd.DataFrame(list(model_rows_dict.values()))

            def get_last_3m_active_models_from_one_report():
                if raw_df is None or raw_df.empty or 'Model' not in raw_df.columns:
                    return []
                tmp = raw_df.copy()
                if 'Invoice Date' in tmp.columns:
                    tmp['Invoice Date'] = pd.to_datetime(tmp['Invoice Date'], errors='coerce')
                    tmp = tmp[tmp['Invoice Date'].notna()]
                    if not tmp.empty:
                        tmp['YM'] = tmp['Invoice Date'].dt.to_period('M')
                        last_3_p = sorted(tmp['YM'].unique())[-3:]
                        tmp = tmp[tmp['YM'].isin(last_3_p)]
                out_list = []
                seen_m = set()
                for _, r in tmp[['Segment', 'Model']].drop_duplicates().iterrows():
                    s_v = str(r['Segment']).strip().upper() if pd.notna(r['Segment']) else 'PV'
                    m_v = str(r['Model']).strip() if pd.notna(r['Model']) else ''
                    if m_v and m_v.upper() != 'NAN':
                        if s_v in ['PERSONAL']: s_v = 'PV'
                        elif s_v in ['MEAL']: s_v = 'BEV'
                        elif s_v in ['UVS']: s_v = 'CV'
                        m_renamed = apply_model_rename(m_v)
                        m_k = m_renamed.upper().strip()
                        if m_k not in seen_m and m_k not in deleted_models_set:
                            seen_m.add(m_k)
                            out_list.append((s_v, m_renamed))
                return out_list

            # --- AUTOMATIC TALLY COUNTS FROM ONE REPORT (BY FY, MODEL & MONTH) ---
            def get_auto_tally_counts_for_fy(fy_label):
                tally_lookup = {}
                fy_models_seg = {}
                if raw_df is None or raw_df.empty or 'Invoice Date' not in raw_df.columns or 'Model' not in raw_df.columns:
                    return tally_lookup, fy_models_seg

                try:
                    fy_start_yr = int(fy_label.split()[1].split('-')[0])
                except Exception:
                    return tally_lookup, fy_models_seg

                start_dt = pd.Timestamp(f"{fy_start_yr}-04-01")
                end_dt = pd.Timestamp(f"{fy_start_yr+1}-03-31 23:59:59")

                tmp = raw_df.copy()
                tmp['Invoice Date'] = pd.to_datetime(tmp['Invoice Date'], errors='coerce')
                tmp = tmp[(tmp['Invoice Date'] >= start_dt) & (tmp['Invoice Date'] <= end_dt)].copy()
                if tmp.empty:
                    return tally_lookup, fy_models_seg

                ret_col = 'Retail Type (New/Demo)' if 'Retail Type (New/Demo)' in tmp.columns else None
                if ret_col:
                    r_up = tmp[ret_col].fillna('').astype(str).str.strip().str.upper()
                    tmp['Sale_Cat'] = np.where(
                        r_up.str.contains('DEMO', na=False), 'DEMO',
                        np.where(r_up.str.contains('CO-DEALER|CO DEALER|CODEALER', na=False, regex=True), 'CO_DEALER', 'RETAIL')
                    )
                else:
                    tmp['Sale_Cat'] = 'RETAIL'

                tmp['M_Short'] = tmp['Invoice Date'].dt.strftime('%b').str.upper()
                tmp['Canon_Model'] = tmp['Model'].apply(apply_model_rename)
                tmp['Canon_Key'] = tmp['Canon_Model'].astype(str).str.upper().str.strip()

                for _, r in tmp[['Segment', 'Canon_Model', 'Canon_Key']].drop_duplicates().iterrows():
                    ck = r['Canon_Key']
                    if not ck or ck == 'NAN' or ck in deleted_models_set:
                        continue
                    sv = str(r['Segment']).strip().upper() if pd.notna(r['Segment']) else 'PV'
                    if sv == 'PERSONAL': sv = 'PV'
                    elif sv == 'MEAL': sv = 'BEV'
                    elif sv == 'UVS': sv = 'CV'
                    fy_models_seg[ck] = (sv, r['Canon_Model'])

                grp = tmp.groupby(['Canon_Key', 'M_Short', 'Sale_Cat']).size().reset_index(name='Cnt')
                for _, r in grp.iterrows():
                    ck = r['Canon_Key']
                    ms = r['M_Short']
                    sc = r['Sale_Cat']
                    cnt_v = int(r['Cnt'])
                    if ck not in tally_lookup:
                        tally_lookup[ck] = {}
                    if ms not in tally_lookup[ck]:
                        tally_lookup[ck][ms] = {'RETAIL': 0, 'DEMO': 0, 'CO_DEALER': 0}
                    tally_lookup[ck][ms][sc] = cnt_v

                return tally_lookup, fy_models_seg

            # --- AUTOMATIC PURE-RETAIL ACHIEVEMENT COUNTS FOR FSCs FROM ONE REPORT ---
            def get_auto_fsc_retail_counts_for_fy(fy_label):
                """
                Calculates Pure Customer Retail Achievement (Retail Type = NEW CAR / RETAIL / CSD;
                strictly EXCLUDING DEMO and CO-DEALER) for every Sales Consultant (`FSC`) in `fy_label`,
                and builds the official ONE REPORT hierarchy metadata (Segment, SM, ASM, Outlet, Display Name).
                """
                fsc_ach_lookup = {}
                fsc_meta_lookup = {}
                if raw_df is None or raw_df.empty or 'Invoice Date' not in raw_df.columns or 'Sales Consultant Name' not in raw_df.columns:
                    return fsc_ach_lookup, fsc_meta_lookup

                try:
                    fy_start_yr = int(fy_label.split()[1].split('-')[0])
                except Exception:
                    return fsc_ach_lookup, fsc_meta_lookup

                start_dt = pd.Timestamp(f"{fy_start_yr}-04-01")
                end_dt = pd.Timestamp(f"{fy_start_yr+1}-03-31 23:59:59")

                tmp_all = raw_df.copy()
                tmp_all['Invoice Date'] = pd.to_datetime(tmp_all['Invoice Date'], errors='coerce')
                tmp_fy = tmp_all[(tmp_all['Invoice Date'] >= start_dt) & (tmp_all['Invoice Date'] <= end_dt)].copy()
                if tmp_fy.empty:
                    return fsc_ach_lookup, fsc_meta_lookup

                tmp_fy['Canon_FSC'] = tmp_fy['Sales Consultant Name'].fillna('').astype(str).str.strip().apply(apply_fsc_rename)
                tmp_fy['Canon_FSC_Key'] = tmp_fy['Canon_FSC'].str.upper().str.strip()
                tmp_fy = tmp_fy[(tmp_fy['Canon_FSC_Key'] != '') & (tmp_fy['Canon_FSC_Key'] != 'NAN') & (~tmp_fy['Canon_FSC_Key'].isin(deleted_fscs_set))].copy()
                if tmp_fy.empty:
                    return fsc_ach_lookup, fsc_meta_lookup

                # Build latest/most-frequent hierarchy metadata per FSC from ONE REPORT
                tmp_sorted = tmp_fy.sort_values('Invoice Date', ascending=False)
                for fk, grp_f in tmp_sorted.groupby('Canon_FSC_Key', sort=False):
                    disp_f = grp_f['Canon_FSC'].iloc[0]
                    seg_v = str(grp_f['Segment'].dropna().iloc[0]).strip().upper() if 'Segment' in grp_f.columns and not grp_f['Segment'].dropna().empty else 'PV'
                    if seg_v == 'PERSONAL': seg_v = 'PV'
                    elif seg_v == 'MEAL': seg_v = 'BEV'
                    elif seg_v == 'UVS': seg_v = 'CV'
                    sm_v = str(grp_f['SM'].dropna().iloc[0]).strip() if 'SM' in grp_f.columns and not grp_f['SM'].dropna().empty else 'Unknown'
                    asm_v = str(grp_f['ASM'].dropna().iloc[0]).strip() if 'ASM' in grp_f.columns and not grp_f['ASM'].dropna().empty else 'Unknown'
                    out_v = str(grp_f['Outlet'].dropna().iloc[0]).strip() if 'Outlet' in grp_f.columns and not grp_f['Outlet'].dropna().empty else 'Unknown'
                    fsc_meta_lookup[fk] = {
                        'Segment': seg_v,
                        'SM': sm_v or 'Unknown',
                        'ASM': asm_v or 'Unknown',
                        'Outlet': out_v or 'Unknown',
                        'FSC': disp_f
                    }

                # Strictly filter ONLY Pure Retail (`Retail Type (New/Demo)` excluding DEMO and CO-DEALER)
                ret_col = 'Retail Type (New/Demo)' if 'Retail Type (New/Demo)' in tmp_fy.columns else None
                if ret_col:
                    r_up = tmp_fy[ret_col].fillna('').astype(str).str.strip().str.upper()
                    pure_retail_mask = (~r_up.str.contains('DEMO', na=False)) & (~r_up.str.contains('CO-DEALER|CO DEALER|CODEALER', na=False, regex=True))
                    tmp_ret = tmp_fy[pure_retail_mask].copy()
                else:
                    tmp_ret = tmp_fy.copy()

                tmp_ret['M_Short'] = tmp_ret['Invoice Date'].dt.strftime('%b').str.upper()
                grp_cnt = tmp_ret.groupby(['Canon_FSC_Key', 'M_Short']).size().reset_index(name='Cnt')
                for _, r in grp_cnt.iterrows():
                    fk = r['Canon_FSC_Key']
                    ms = r['M_Short']
                    if fk not in fsc_ach_lookup:
                        fsc_ach_lookup[fk] = {}
                    fsc_ach_lookup[fk][ms] = int(r['Cnt'])

                return fsc_ach_lookup, fsc_meta_lookup

            def get_last_3m_active_fscs_from_one_report():
                if raw_df is None or raw_df.empty or 'Sales Consultant Name' not in raw_df.columns:
                    return []
                tmp = raw_df.copy()
                if 'Invoice Date' in tmp.columns:
                    tmp['Invoice Date'] = pd.to_datetime(tmp['Invoice Date'], errors='coerce')
                    tmp = tmp[tmp['Invoice Date'].notna()]
                    if not tmp.empty:
                        tmp['YM'] = tmp['Invoice Date'].dt.to_period('M')
                        last_3_p = sorted(tmp['YM'].unique())[-3:]
                        tmp = tmp[tmp['YM'].isin(last_3_p)]
                tmp = tmp.sort_values('Invoice Date', ascending=False) if 'Invoice Date' in tmp.columns else tmp
                out_list = []
                seen_fk = set()
                for _, r in tmp.iterrows():
                    raw_f = str(r['Sales Consultant Name']).strip() if pd.notna(r['Sales Consultant Name']) else ''
                    if not raw_f or raw_f.upper() == 'NAN':
                        continue
                    f_disp = apply_fsc_rename(raw_f)
                    fk = f_disp.upper().strip()
                    if fk in seen_fk or fk in deleted_fscs_set:
                        continue
                    seen_fk.add(fk)
                    seg_v = str(r['Segment']).strip().upper() if 'Segment' in r and pd.notna(r['Segment']) else 'PV'
                    if seg_v == 'PERSONAL': seg_v = 'PV'
                    elif seg_v == 'MEAL': seg_v = 'BEV'
                    elif seg_v == 'UVS': seg_v = 'CV'
                    sm_v = str(r['SM']).strip() if 'SM' in r and pd.notna(r['SM']) else 'Unknown'
                    asm_v = str(r['ASM']).strip() if 'ASM' in r and pd.notna(r['ASM']) else 'Unknown'
                    out_v = str(r['Outlet']).strip() if 'Outlet' in r and pd.notna(r['Outlet']) else 'Unknown'
                    out_list.append({
                        'Segment': seg_v, 'SM': sm_v or 'Unknown', 'ASM': asm_v or 'Unknown',
                        'Outlet': out_v or 'Unknown', 'FSC': f_disp
                    })
                return out_list

            def get_auto_fsc_targets_from_one_report_for_fy(fy_label):
                """
                Automatically extracts monthly FSC Targets from the `'Month Wise FSC Target'` column
                in `ONE REPORT` (`raw_df`) for `fy_label` (taking max per FSC per month).
                Also honors `fsc_renames` so if a New Joinee FSC is synced to an official ONE REPORT name,
                any targets in ONE REPORT or manual DB align automatically!
                """
                fsc_one_tgt_lookup = {}
                if raw_df is None or raw_df.empty or 'Invoice Date' not in raw_df.columns or 'Sales Consultant Name' not in raw_df.columns or 'Month Wise FSC Target' not in raw_df.columns:
                    return fsc_one_tgt_lookup

                try:
                    fy_start_yr = int(fy_label.split()[1].split('-')[0])
                except Exception:
                    return fsc_one_tgt_lookup

                start_dt = pd.Timestamp(f"{fy_start_yr}-04-01")
                end_dt = pd.Timestamp(f"{fy_start_yr+1}-03-31 23:59:59")

                tmp_t = raw_df.copy()
                tmp_t['Invoice Date'] = pd.to_datetime(tmp_t['Invoice Date'], errors='coerce')
                tmp_t = tmp_t[(tmp_t['Invoice Date'] >= start_dt) & (tmp_t['Invoice Date'] <= end_dt)].copy()
                if tmp_t.empty:
                    return fsc_one_tgt_lookup

                tmp_t['Month Wise FSC Target'] = pd.to_numeric(tmp_t['Month Wise FSC Target'], errors='coerce').fillna(0.0)
                tmp_t['Canon_FSC'] = tmp_t['Sales Consultant Name'].fillna('').astype(str).str.strip().apply(apply_fsc_rename)
                tmp_t['Canon_FSC_Key'] = tmp_t['Canon_FSC'].str.upper().str.strip()
                tmp_t = tmp_t[(tmp_t['Canon_FSC_Key'] != '') & (tmp_t['Canon_FSC_Key'] != 'NAN') & (~tmp_t['Canon_FSC_Key'].isin(deleted_fscs_set))].copy()
                if tmp_t.empty:
                    return fsc_one_tgt_lookup

                tmp_t['M_Short'] = tmp_t['Invoice Date'].dt.strftime('%b').str.upper()
                grp_t = tmp_t.groupby(['Canon_FSC_Key', 'M_Short'])['Month Wise FSC Target'].max().reset_index()
                for _, r in grp_t.iterrows():
                    fk = r['Canon_FSC_Key']
                    ms = r['M_Short']
                    t_val = float(r['Month Wise FSC Target'])
                    if t_val > 0:
                        if fk not in fsc_one_tgt_lookup:
                            fsc_one_tgt_lookup[fk] = {}
                        fsc_one_tgt_lookup[fk][ms] = t_val

                return fsc_one_tgt_lookup

            def get_clean_fsc_retail_df_for_fy(fy_label, auto_load_3m_fscs=True):
                """
                Builds the unified FSC-Wise Retail Target vs Achievement DataFrame for `fy_label`:
                - Auto-loads monthly Targets (`{M}_TGT`) directly from `ONE REPORT`'s `'Month Wise FSC Target'` column!
                - Allows manual Target entry/override (`billing_db["fsc_fy_data"][fy_label]`) for New Joinee FSCs or any month where user enters/edits a Target manually (with STRICT OVERWRITE `=`).
                - Automatic Pure-Retail Achievements (`{M}_ACH`) calculated live from `ONE REPORT` (`Retail Type (New/Demo)` = Retail only).
                - Automatically aligns hierarchy (Segment, SM, ASM, Outlet) with ONE REPORT when a New Joinee FSC is renamed to match ONE REPORT!
                """
                base_fsc_dict = {}
                fsc_ach_lookup, fsc_meta_lookup = get_auto_fsc_retail_counts_for_fy(fy_label)
                fsc_one_tgt_lookup = get_auto_fsc_targets_from_one_report_for_fy(fy_label)

                # 1. Include all FSCs active in ONE REPORT during `fy_label` and pre-populate `{M}_TGT` from ONE REPORT's `'Month Wise FSC Target'` column!
                for fk_one, meta_one in fsc_meta_lookup.items():
                    if fk_one not in deleted_fscs_set:
                        base_fsc_dict[fk_one] = dict(meta_one)
                        one_t_map = fsc_one_tgt_lookup.get(fk_one, {})
                        for m_s in FY_MONTHS_ORDER:
                            base_fsc_dict[fk_one][f'{m_s}_TGT'] = float(one_t_map.get(m_s, 0.0))

                # 2. Overlay saved manual FSC targets from billing_db["fsc_fy_data"] (STRICT OVERWRITE for manual edits & New Joinees, while preserving ONE REPORT's Month Wise FSC Target if saved value is 0.0)
                saved_fsc_dict = billing_db.get("fsc_fy_data", {}).get(fy_label, {})
                for f_key_saved, vals_dict in saved_fsc_dict.items():
                    f_disp = apply_fsc_rename(vals_dict.get("FSC", f_key_saved))
                    canon_fk = f_disp.upper().strip()
                    if not canon_fk or canon_fk in deleted_fscs_set:
                        continue
                    one_meta = fsc_meta_lookup.get(canon_fk, {})
                    one_t_map = fsc_one_tgt_lookup.get(canon_fk, {})
                    seg_v = one_meta.get("Segment") or str(vals_dict.get("Segment", "PV")).strip().upper()
                    if seg_v == 'PERSONAL': seg_v = 'PV'
                    elif seg_v == 'MEAL': seg_v = 'BEV'
                    elif seg_v == 'UVS': seg_v = 'CV'
                    sm_v = one_meta.get("SM") if one_meta.get("SM") and one_meta.get("SM") != "Unknown" else (str(vals_dict.get("SM", "Unknown")).strip() or "Unknown")
                    asm_v = one_meta.get("ASM") if one_meta.get("ASM") and one_meta.get("ASM") != "Unknown" else (str(vals_dict.get("ASM", "Unknown")).strip() or "Unknown")
                    out_v = one_meta.get("Outlet") if one_meta.get("Outlet") and one_meta.get("Outlet") != "Unknown" else (str(vals_dict.get("Outlet", "Unknown")).strip() or "Unknown")
                    official_name = one_meta.get("FSC") or f_disp

                    base_fsc_dict[canon_fk] = {
                        'Segment': seg_v, 'SM': sm_v, 'ASM': asm_v, 'Outlet': out_v, 'FSC': official_name
                    }
                    for m_s in FY_MONTHS_ORDER:
                        saved_v = float(pd.to_numeric(vals_dict.get(f'{m_s}_TGT', 0.0), errors='coerce') or 0.0)
                        one_v = float(one_t_map.get(m_s, 0.0))
                        # If user manually entered a target (>0), use it; otherwise auto-populate from ONE REPORT's 'Month Wise FSC Target' column!
                        base_fsc_dict[canon_fk][f'{m_s}_TGT'] = saved_v if saved_v > 0.0 else one_v

                # 3. For FY 2026-27+, also include Last 3M Active FSCs from ONE REPORT if not already present
                fy_start_yr = int(fy_label.split()[1].split('-')[0]) if ' ' in fy_label and '-' in fy_label else 2026
                if auto_load_3m_fscs and fy_start_yr >= 2026:
                    for item_f in get_last_3m_active_fscs_from_one_report():
                        fk_3m = item_f['FSC'].upper().strip()
                        if fk_3m not in base_fsc_dict and fk_3m not in deleted_fscs_set:
                            base_fsc_dict[fk_3m] = dict(item_f)
                            one_t_map = fsc_one_tgt_lookup.get(fk_3m, {})
                            for m_s in FY_MONTHS_ORDER:
                                base_fsc_dict[fk_3m][f'{m_s}_TGT'] = float(one_t_map.get(m_s, 0.0))

                # 4. Include any New Joinee FSCs added manually in `custom_fscs`
                for cf in billing_db.get("custom_fscs", []):
                    cf_fy = cf.get("fy", "ALL")
                    if cf_fy in ["ALL", fy_label]:
                        f_disp = apply_fsc_rename(cf.get("fsc", ""))
                        fk_c = f_disp.upper().strip()
                        if fk_c and fk_c not in base_fsc_dict and fk_c not in deleted_fscs_set:
                            one_meta = fsc_meta_lookup.get(fk_c, {})
                            one_t_map = fsc_one_tgt_lookup.get(fk_c, {})
                            base_fsc_dict[fk_c] = {
                                'Segment': one_meta.get("Segment") or cf.get("segment", "PV"),
                                'SM': one_meta.get("SM") or cf.get("sm", "Unknown"),
                                'ASM': one_meta.get("ASM") or cf.get("asm", "Unknown"),
                                'Outlet': one_meta.get("Outlet") or cf.get("outlet", "Unknown"),
                                'FSC': one_meta.get("FSC") or f_disp
                            }
                            for m_s in FY_MONTHS_ORDER:
                                base_fsc_dict[fk_c][f'{m_s}_TGT'] = float(one_t_map.get(m_s, 0.0))

                # 5. Populate Automatic Pure-Retail Achievement (`{M}_ACH`) from ONE REPORT for every FSC & month
                for canon_fk, rec in base_fsc_dict.items():
                    m_ach_map = fsc_ach_lookup.get(canon_fk, {})
                    for m_s in FY_MONTHS_ORDER:
                        rec[f'{m_s}_ACH'] = float(m_ach_map.get(m_s, 0))

                if not base_fsc_dict:
                    cols_empty = ['Segment', 'SM', 'ASM', 'Outlet', 'FSC'] + [f'{m}_{k}' for m in FY_MONTHS_ORDER for k in ['TGT', 'ACH']]
                    return pd.DataFrame(columns=cols_empty)

                res_df = pd.DataFrame(list(base_fsc_dict.values()))
                seg_order_map = {'PV': 1, 'BEV': 2, 'MEAL': 2, 'CV': 3, 'UVS': 3, 'LMM': 4}
                res_df['_sort_seg'] = res_df['Segment'].map(lambda x: seg_order_map.get(str(x).upper(), 9))
                res_df = res_df.sort_values(['_sort_seg', 'SM', 'ASM', 'FSC']).drop(columns=['_sort_seg']).reset_index(drop=True)
                return res_df

            def get_clean_billing_df_for_fy(fy_label, auto_load_3m_roster=True):
                base_models_dict = {}
                saved_fy_dict = billing_db.get("fy_data", {}).get(fy_label, {})
                for m_key_saved, vals_dict in saved_fy_dict.items():
                    m_disp = apply_model_rename(vals_dict.get("Model", m_key_saved))
                    canon_key = m_disp.upper().strip()
                    if not canon_key or canon_key in deleted_models_set:
                        continue
                    seg_v = str(vals_dict.get("Segment", "PV")).strip().upper()
                    if seg_v == 'PERSONAL': seg_v = 'PV'
                    elif seg_v == 'MEAL': seg_v = 'BEV'
                    elif seg_v == 'UVS': seg_v = 'CV'

                    base_models_dict[canon_key] = {'Segment': seg_v, 'Model': m_disp}
                    for m_s in FY_MONTHS_ORDER:
                        base_models_dict[canon_key][f'{m_s}_TGT'] = float(pd.to_numeric(vals_dict.get(f'{m_s}_TGT', 0.0), errors='coerce') or 0.0)
                        base_models_dict[canon_key][f'{m_s}_ACH'] = float(pd.to_numeric(vals_dict.get(f'{m_s}_ACH', 0.0), errors='coerce') or 0.0)

                fy_start_yr = int(fy_label.split()[1].split('-')[0]) if ' ' in fy_label and '-' in fy_label else 2026
                if auto_load_3m_roster and fy_start_yr >= 2026:
                    for seg_v, mod_v in get_last_3m_active_models_from_one_report():
                        m_key = mod_v.upper().strip()
                        if m_key not in base_models_dict and m_key not in deleted_models_set:
                            base_models_dict[m_key] = {'Segment': seg_v, 'Model': mod_v}
                            for m_s in FY_MONTHS_ORDER:
                                base_models_dict[m_key][f'{m_s}_TGT'] = 0.0
                                base_models_dict[m_key][f'{m_s}_ACH'] = 0.0

                for cm in billing_db.get("custom_models", []):
                    cm_fy = cm.get("fy", "ALL")
                    if cm_fy in ["ALL", fy_label]:
                        m_disp = apply_model_rename(cm.get("model", ""))
                        m_key = m_disp.upper().strip()
                        if m_key and m_key not in base_models_dict and m_key not in deleted_models_set:
                            base_models_dict[m_key] = {'Segment': cm.get("segment", "PV"), 'Model': m_disp}
                            for m_s in FY_MONTHS_ORDER:
                                base_models_dict[m_key][f'{m_s}_TGT'] = 0.0
                                base_models_dict[m_key][f'{m_s}_ACH'] = 0.0

                if not base_models_dict:
                    return pd.DataFrame(columns=['Segment', 'Model'] + [f'{m}_{k}' for m in FY_MONTHS_ORDER for k in ['TGT', 'ACH']])

                res_df = pd.DataFrame(list(base_models_dict.values()))
                seg_order_map = {'PV': 1, 'BEV': 2, 'MEAL': 2, 'CV': 3, 'UVS': 3, 'LMM': 4}
                res_df['_sort_seg'] = res_df['Segment'].map(lambda x: seg_order_map.get(str(x).upper(), 9))
                res_df = res_df.sort_values(['_sort_seg', 'Model']).drop(columns=['_sort_seg']).reset_index(drop=True)
                return res_df

            # --- BUILD MODEL RETAIL DATAFRAME (MANUAL TGT & ACH DMS + 4 AUTO TALLY COLUMNS FROM ONE REPORT) ---
            def get_clean_retail_df_for_fy(fy_label, auto_load_3m_roster=True):
                base_models_dict = {}
                tally_lookup, fy_models_seg = get_auto_tally_counts_for_fy(fy_label)

                saved_ret_dict = billing_db.get("retail_fy_data", {}).get(fy_label, {})
                for m_key_saved, vals_dict in saved_ret_dict.items():
                    m_disp = apply_model_rename(vals_dict.get("Model", m_key_saved))
                    canon_key = m_disp.upper().strip()
                    if not canon_key or canon_key in deleted_models_set:
                        continue
                    seg_v = str(vals_dict.get("Segment", "PV")).strip().upper()
                    if seg_v == 'PERSONAL': seg_v = 'PV'
                    elif seg_v == 'MEAL': seg_v = 'BEV'
                    elif seg_v == 'UVS': seg_v = 'CV'

                    base_models_dict[canon_key] = {'Segment': seg_v, 'Model': m_disp}
                    for m_s in FY_MONTHS_ORDER:
                        base_models_dict[canon_key][f'{m_s}_TGT'] = float(pd.to_numeric(vals_dict.get(f'{m_s}_TGT', 0.0), errors='coerce') or 0.0)
                        base_models_dict[canon_key][f'{m_s}_ACH_DMS'] = float(pd.to_numeric(vals_dict.get(f'{m_s}_ACH_DMS', 0.0), errors='coerce') or 0.0)

                for ck_one, (sv_one, disp_one) in fy_models_seg.items():
                    if ck_one not in base_models_dict and ck_one not in deleted_models_set:
                        base_models_dict[ck_one] = {'Segment': sv_one, 'Model': disp_one}
                        for m_s in FY_MONTHS_ORDER:
                            base_models_dict[ck_one][f'{m_s}_TGT'] = 0.0
                            base_models_dict[ck_one][f'{m_s}_ACH_DMS'] = 0.0

                fy_start_yr = int(fy_label.split()[1].split('-')[0]) if ' ' in fy_label and '-' in fy_label else 2026
                if auto_load_3m_roster and fy_start_yr >= 2026:
                    for seg_v, mod_v in get_last_3m_active_models_from_one_report():
                        m_key = mod_v.upper().strip()
                        if m_key not in base_models_dict and m_key not in deleted_models_set:
                            base_models_dict[m_key] = {'Segment': seg_v, 'Model': mod_v}
                            for m_s in FY_MONTHS_ORDER:
                                base_models_dict[m_key][f'{m_s}_TGT'] = 0.0
                                base_models_dict[m_key][f'{m_s}_ACH_DMS'] = 0.0

                for cm in billing_db.get("custom_models", []):
                    cm_fy = cm.get("fy", "ALL")
                    if cm_fy in ["ALL", fy_label]:
                        m_disp = apply_model_rename(cm.get("model", ""))
                        m_key = m_disp.upper().strip()
                        if m_key and m_key not in base_models_dict and m_key not in deleted_models_set:
                            base_models_dict[m_key] = {'Segment': cm.get("segment", "PV"), 'Model': m_disp}
                            for m_s in FY_MONTHS_ORDER:
                                base_models_dict[m_key][f'{m_s}_TGT'] = 0.0
                                base_models_dict[m_key][f'{m_s}_ACH_DMS'] = 0.0

                for canon_key, rec in base_models_dict.items():
                    m_tally = tally_lookup.get(canon_key, {})
                    for m_s in FY_MONTHS_ORDER:
                        c_dict = m_tally.get(m_s, {'RETAIL': 0, 'DEMO': 0, 'CO_DEALER': 0})
                        ret_only = float(c_dict.get('RETAIL', 0))
                        demo_only = float(c_dict.get('DEMO', 0))
                        codealer_only = float(c_dict.get('CO_DEALER', 0))
                        rec[f'{m_s}_TALLY_CUST'] = ret_only
                        rec[f'{m_s}_TALLY_CUST_DEMO'] = ret_only + demo_only
                        rec[f'{m_s}_TALLY_CUST_CODEALER'] = ret_only + codealer_only
                        rec[f'{m_s}_TALLY_ALL'] = ret_only + demo_only + codealer_only

                if not base_models_dict:
                    cols_empty = ['Segment', 'Model'] + [
                        f'{m}_{k}' for m in FY_MONTHS_ORDER
                        for k in ['TGT', 'ACH_DMS', 'TALLY_CUST', 'TALLY_CUST_DEMO', 'TALLY_CUST_CODEALER', 'TALLY_ALL']
                    ]
                    return pd.DataFrame(columns=cols_empty)

                res_df = pd.DataFrame(list(base_models_dict.values()))
                seg_order_map = {'PV': 1, 'BEV': 2, 'MEAL': 2, 'CV': 3, 'UVS': 3, 'LMM': 4}
                res_df['_sort_seg'] = res_df['Segment'].map(lambda x: seg_order_map.get(str(x).upper(), 9))
                res_df = res_df.sort_values(['_sort_seg', 'Model']).drop(columns=['_sort_seg']).reset_index(drop=True)
                return res_df

            # =====================================================================
            # TOP BAR: FRESH EXCEL UPLOADER (BILLING, MODEL RETAIL OR FSC TARGETS) & CLEAR DATA
            # =====================================================================
            with st.expander("📂 Fresh Upload Target vs Achv Excel Sheet (Billing, Model Retail OR FSC Retail Targets) OR Reset Data", expanded=True):
                u_c0, u_c1, u_c2, u_c3, u_c4 = st.columns([1.4, 1.1, 1.5, 1.1, 0.9])
                with u_c0:
                    upload_sheet_type = st.radio("1. Upload Sheet Type:", ["Billing Sheet", "Retail (DMS) Sheet", "Both (Billing+Retail)", "FSC Target Sheet"], index=2, horizontal=True, key="up_sh_type")
                with u_c1:
                    target_upload_fy = st.selectbox("2. Select FY:", ALL_CONTINUOUS_FYS, index=3, key="up_target_fy")
                with u_c2:
                    fresh_xl_file = st.file_uploader(f"3. Choose Excel File for {target_upload_fy}:", type=['xlsx'], key="fresh_billing_xl")
                with u_c3:
                    st.write("")
                    st.write("")
                    if st.button(f"📥 Import into {target_upload_fy}", type="primary", use_container_width=True, key="btn_imp_b_xl"):
                        if fresh_xl_file is None:
                            st.warning("⚠️ Please select an Excel file first.")
                        else:
                            imp_msg = []
                            if upload_sheet_type in ["Billing Sheet", "Both (Billing+Retail)"]:
                                parsed_b = parse_uploaded_hub_excel(fresh_xl_file, mode="BILLING")
                                if not parsed_b.empty:
                                    billing_db["fy_data"][target_upload_fy] = {}
                                    for _, r in parsed_b.iterrows():
                                        m_disp = apply_model_rename(r['Model'])
                                        m_k = m_disp.upper().strip()
                                        rec_d = {'Segment': r['Segment'], 'Model': m_disp}
                                        for m_s in FY_MONTHS_ORDER:
                                            rec_d[f'{m_s}_TGT'] = float(r.get(f'{m_s}_TGT', 0.0))
                                            rec_d[f'{m_s}_ACH'] = float(r.get(f'{m_s}_ACH', 0.0))
                                        billing_db["fy_data"][target_upload_fy][m_k] = rec_d
                                    imp_msg.append(f"Billing ({len(parsed_b)} models)")

                            if upload_sheet_type in ["Retail (DMS) Sheet", "Both (Billing+Retail)"]:
                                parsed_r = parse_uploaded_hub_excel(fresh_xl_file, mode="RETAIL")
                                if not parsed_r.empty:
                                    billing_db["retail_fy_data"][target_upload_fy] = {}
                                    for _, r in parsed_r.iterrows():
                                        m_disp = apply_model_rename(r['Model'])
                                        m_k = m_disp.upper().strip()
                                        rec_d = {'Segment': r['Segment'], 'Model': m_disp}
                                        for m_s in FY_MONTHS_ORDER:
                                            rec_d[f'{m_s}_TGT'] = float(r.get(f'{m_s}_TGT', 0.0))
                                            rec_d[f'{m_s}_ACH_DMS'] = float(r.get(f'{m_s}_ACH_DMS', 0.0))
                                        billing_db["retail_fy_data"][target_upload_fy][m_k] = rec_d
                                    imp_msg.append(f"Retail DMS ({len(parsed_r)} models)")

                            if upload_sheet_type == "FSC Target Sheet":
                                parsed_f = parse_uploaded_hub_excel(fresh_xl_file, mode="FSC")
                                if not parsed_f.empty:
                                    if target_upload_fy not in billing_db["fsc_fy_data"]:
                                        billing_db["fsc_fy_data"][target_upload_fy] = {}
                                    _, fsc_meta_one = get_auto_fsc_retail_counts_for_fy(target_upload_fy)
                                    for _, r in parsed_f.iterrows():
                                        f_disp = apply_fsc_rename(r['FSC'])
                                        fk = f_disp.upper().strip()
                                        meta_o = fsc_meta_one.get(fk, {})
                                        rec_f = {
                                            'Segment': meta_o.get('Segment', 'PV'),
                                            'SM': meta_o.get('SM', 'Unknown'),
                                            'ASM': meta_o.get('ASM', 'Unknown'),
                                            'Outlet': meta_o.get('Outlet', 'Unknown'),
                                            'FSC': meta_o.get('FSC', f_disp)
                                        }
                                        for m_s in FY_MONTHS_ORDER:
                                            rec_f[f'{m_s}_TGT'] = float(r.get(f'{m_s}_TGT', 0.0))
                                        billing_db["fsc_fy_data"][target_upload_fy][fk] = rec_f
                                    imp_msg.append(f"FSC Targets ({len(parsed_f)} consultants)")

                            if imp_msg:
                                save_billing_clean_db(billing_db)
                                st.success(f"✅ Imported {', '.join(imp_msg)} into **{target_upload_fy}**!")
                                time.sleep(0.8)
                                st.rerun()
                            else:
                                st.error("❌ Could not find valid target structure in this Excel file.")
                with u_c4:
                    st.write("")
                    st.write("")
                    if st.button("🗑️ Clear All Hub Data", use_container_width=True, key="btn_clr_all_hub"):
                        if os.path.exists(BILLING_MANUAL_DB_FILE):
                            os.remove(BILLING_MANUAL_DB_FILE)
                        st.cache_data.clear()
                        st.success("✅ Hub completely cleared!")
                        time.sleep(0.8)
                        st.rerun()

            b_tab1, b_tab_ret, b_tab_fsc, b_tab2, b_tab3 = st.tabs([
                "✏️ 1. Billing Tgt Vs Achv",
                "🚗 2. Model-Wise Retail Tgt Vs Achv (DMS + 4 Auto-Tally)",
                "👨‍💼 3. FSC-Wise Retail Tgt Vs Achv (Manual TGT + Auto Pure-Retail ACH & New Joinee Sync)",
                "➕ 4. Add / Rename Models & New Joinee FSCs",
                "📊 5. Multi-Year YoY Comparison (Billing, Model Retail & FSC Retail)"
            ])

            # =====================================================================
            # SUB-TAB 1: BILLING TGT VS ACHV — MANUAL EDITOR & REPORT
            # =====================================================================
            with b_tab1:
                c_top1, c_top2, c_top3, c_top4 = st.columns([1.3, 1.3, 1.3, 1.3])
                with c_top1:
                    sel_b_fy = st.selectbox("📅 1. Select Financial Year:", ALL_CONTINUOUS_FYS, index=3, key="b_sel_fy")
                with c_top2:
                    auto_3m_toggle = st.checkbox(
                        "🔄 Auto-Load Last 3M Active Models (From ONE REPORT) for FY 26-27+",
                        value=True,
                        key="b_auto_3m_chk"
                    )
                    fy_df_raw = get_clean_billing_df_for_fy(sel_b_fy, auto_load_3m_roster=auto_3m_toggle)
                    avail_b_segs = sorted(fy_df_raw['Segment'].dropna().unique()) if not fy_df_raw.empty else ['PV', 'BEV', 'CV', 'LMM']
                    sel_b_segs = st.multiselect("🚗 2. Filter Segment:", avail_b_segs, default=[], key="b_sel_segs")
                with c_top3:
                    sel_b_months = st.multiselect("📆 3. Filter Month(s) (Apr ➔ Mar):", FY_MONTHS_ORDER, default=[], key="b_sel_mons")
                with c_top4:
                    edit_mode_toggle = st.radio("🛠️ Mode:", ["✏️ Manual Edit Mode", "📋 Formatted View Mode"], index=0, horizontal=True, key="b_mode_rad")
                    if st.button(f"🗑️ Clear Only {sel_b_fy} Billing Data", key=f"clr_single_{sel_b_fy}"):
                        if sel_b_fy in billing_db.get("fy_data", {}):
                            del billing_db["fy_data"][sel_b_fy]
                            save_billing_clean_db(billing_db)
                            st.success(f"✅ Cleared {sel_b_fy} Billing Data!")
                            time.sleep(0.5)
                            st.rerun()

                if fy_df_raw.empty:
                    st.info(f"ℹ️ **{sel_b_fy}** is currently empty. Upload an Excel file or add models in Sub-Tab 4!")
                else:
                    work_df = fy_df_raw.copy()
                    if sel_b_segs:
                        work_df = work_df[work_df['Segment'].isin(sel_b_segs)].copy()

                    active_m_list = sel_b_months if sel_b_months else FY_MONTHS_ORDER
                    m_interleaved_cols, t_c_list, a_c_list = [], [], []
                    for m_s in active_m_list:
                        m_interleaved_cols.extend([f'{m_s}_TGT', f'{m_s}_ACH'])
                        t_c_list.append(f'{m_s}_TGT')
                        a_c_list.append(f'{m_s}_ACH')

                    work_df['Total_TGT'] = work_df[t_c_list].sum(axis=1)
                    work_df['Total_ACH'] = work_df[a_c_list].sum(axis=1)
                    work_df['Variance'] = work_df['Total_ACH'] - work_df['Total_TGT']
                    work_df['Achv_%'] = np.where(work_df['Total_TGT'] > 0, (work_df['Total_ACH'] / work_df['Total_TGT']) * 100.0, 0.0)

                    tot_b_tgt = work_df['Total_TGT'].sum()
                    tot_b_ach = work_df['Total_ACH'].sum()
                    tot_b_var = tot_b_ach - tot_b_tgt
                    tot_b_pct = (tot_b_ach / tot_b_tgt * 100.0) if tot_b_tgt > 0 else 0.0

                    st.markdown(f"""
                    <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap:12px; margin:10px 0 16px 0;">
                        <div style="background:#ffffff; padding:14px; border-radius:10px; border-left:4px solid #1E3A8A; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                            <div style="font-size:11px; color:#64748b; font-weight:700;">🎯 BILLING TARGET ({sel_b_fy})</div>
                            <div style="font-size:24px; font-weight:800; color:#0f172a;">{format_lakhs(tot_b_tgt)}</div>
                        </div>
                        <div style="background:#f0fdf4; padding:14px; border-radius:10px; border-left:4px solid #16a34a; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                            <div style="font-size:11px; color:#166534; font-weight:700;">✅ BILLING ACHIEVED ({sel_b_fy})</div>
                            <div style="font-size:24px; font-weight:800; color:#14532d;">{format_lakhs(tot_b_ach)}</div>
                        </div>
                        <div style="background:#fff7ed; padding:14px; border-radius:10px; border-left:4px solid #ea580c; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                            <div style="font-size:11px; color:#9a3412; font-weight:700;">⚖️ VARIANCE (ACH - TGT)</div>
                            <div style="font-size:24px; font-weight:800; color:{'#16a34a' if tot_b_var>=0 else '#dc2626'};">{tot_b_var:+.0f}</div>
                        </div>
                        <div style="background:#eff6ff; padding:14px; border-radius:10px; border-left:4px solid #2563eb; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                            <div style="font-size:11px; color:#1e40af; font-weight:700;">📈 BILLING ACHIEVEMENT %</div>
                            <div style="font-size:24px; font-weight:800; color:#1e3a8a;">{tot_b_pct:.1f}%</div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    if "Manual Edit Mode" in edit_mode_toggle:
                        st.markdown(f"#### ✏️ Manual Billing Target & Achievement Editor — `{sel_b_fy}`")
                        edit_cols = ['Segment', 'Model'] + m_interleaved_cols + ['Total_TGT', 'Total_ACH', 'Variance', 'Achv_%']
                        editor_df = work_df[edit_cols].copy().reset_index(drop=True)

                        col_cfg = {
                            "Segment": st.column_config.SelectboxColumn("Segment", options=["PV", "BEV", "CV", "LMM"], required=True),
                            "Model": st.column_config.TextColumn("Model Name", required=True),
                            "Total_TGT": st.column_config.NumberColumn("Total TGT", disabled=True, format="%.0f"),
                            "Total_ACH": st.column_config.NumberColumn("Total ACH", disabled=True, format="%.0f"),
                            "Variance": st.column_config.NumberColumn("Variance", disabled=True, format="%+.0f"),
                            "Achv_%": st.column_config.NumberColumn("Achv %", disabled=True, format="%.1f%%")
                        }
                        for mc in m_interleaved_cols:
                            col_cfg[mc] = st.column_config.NumberColumn(mc.replace('_', ' '), min_value=0.0, step=1.0, format="%.0f")

                        editor_state_key = f"billing_editor_{sel_b_fy}_{'_'.join(active_m_list)}_{'_'.join(sel_b_segs)}"
                        edited_b_table = st.data_editor(
                            editor_df,
                            column_config=col_cfg,
                            disabled=['Total_TGT', 'Total_ACH', 'Variance', 'Achv_%'],
                            num_rows="dynamic",
                            hide_index=True,
                            use_container_width=True,
                            height=560,
                            key=editor_state_key
                        )

                        btn_c1, btn_c2 = st.columns([1.5, 1.5])
                        with btn_c1:
                            if st.button(f"💾 Save Manual Billing Tgt & Achv for {sel_b_fy}", type="primary", use_container_width=True, key="save_b_manual_btn"):
                                orig_lookup = {apply_model_rename(r['Model']).upper().strip(): r.to_dict() for _, r in fy_df_raw.iterrows()}
                                if sel_b_segs:
                                    new_fy_dict = {k: v for k, v in orig_lookup.items() if str(v.get('Segment', '')).upper() not in set(sel_b_segs)}
                                else:
                                    new_fy_dict = {}

                                for row_pos, er in edited_b_table.iterrows():
                                    raw_m_n = str(er.get('Model', '')).strip()
                                    if not raw_m_n or raw_m_n.upper() == 'NAN' or 'TOTAL' in raw_m_n.upper():
                                        continue
                                    m_n = apply_model_rename(raw_m_n)
                                    seg_n = str(er.get('Segment', 'PV')).strip().upper()
                                    m_k = m_n.upper().strip()

                                    if m_k in orig_lookup:
                                        base_rec = dict(orig_lookup[m_k])
                                    elif isinstance(row_pos, int) and row_pos < len(editor_df):
                                        prev_row_model = apply_model_rename(editor_df.iloc[row_pos]['Model']).upper().strip()
                                        base_rec = dict(orig_lookup.get(prev_row_model, {'Segment': seg_n, 'Model': m_n}))
                                    else:
                                        base_rec = {'Segment': seg_n, 'Model': m_n}
                                        for m_s in FY_MONTHS_ORDER:
                                            base_rec[f'{m_s}_TGT'] = 0.0
                                            base_rec[f'{m_s}_ACH'] = 0.0

                                    base_rec['Segment'] = seg_n
                                    base_rec['Model'] = m_n
                                    for m_s in active_m_list:
                                        if f'{m_s}_TGT' in er:
                                            val_t = pd.to_numeric(er[f'{m_s}_TGT'], errors='coerce')
                                            base_rec[f'{m_s}_TGT'] = 0.0 if pd.isna(val_t) else float(val_t)
                                        if f'{m_s}_ACH' in er:
                                            val_a = pd.to_numeric(er[f'{m_s}_ACH'], errors='coerce')
                                            base_rec[f'{m_s}_ACH'] = 0.0 if pd.isna(val_a) else float(val_a)
                                    new_fy_dict[m_k] = base_rec

                                billing_db["fy_data"][sel_b_fy] = new_fy_dict
                                save_billing_clean_db(billing_db)
                                st.success(f"✅ Saved! Exact Billing values updated for **{sel_b_fy}**.")
                                time.sleep(0.6)
                                st.rerun()

                        with btn_c2:
                            blocks_exp = []
                            for seg_k, grp_s in work_df.groupby('Segment', sort=False):
                                blocks_exp.append(grp_s[['Segment', 'Model'] + m_interleaved_cols + ['Total_TGT', 'Total_ACH', 'Variance', 'Achv_%']])
                                sub_r = {'Segment': seg_k, 'Model': f'{seg_k} TOTAL'}
                                for mc in m_interleaved_cols + ['Total_TGT', 'Total_ACH', 'Variance']:
                                    sub_r[mc] = grp_s[mc].sum()
                                sub_r['Achv_%'] = (sub_r['Total_ACH'] / sub_r['Total_TGT'] * 100.0) if sub_r['Total_TGT'] > 0 else 0.0
                                blocks_exp.append(pd.DataFrame([sub_r]))
                            gt_r = {'Segment': 'ALL', 'Model': 'GRAND TOTAL'}
                            for mc in m_interleaved_cols + ['Total_TGT', 'Total_ACH', 'Variance']:
                                gt_r[mc] = work_df[mc].sum()
                            gt_r['Achv_%'] = (gt_r['Total_ACH'] / gt_r['Total_TGT'] * 100.0) if gt_r['Total_TGT'] > 0 else 0.0
                            blocks_exp.append(pd.DataFrame([gt_r]))
                            export_b_df = pd.concat(blocks_exp, ignore_index=True)

                            st.download_button(
                                f"📥 Download {sel_b_fy} Billing Tgt Vs Achv (Excel)",
                                data=to_excel(export_b_df),
                                file_name=f"Billing_Tgt_Vs_Achv_{sel_b_fy.replace(' ', '_')}.xlsx",
                                use_container_width=True,
                                key="dl_b_manual_xl"
                            )
                    else:
                        st.markdown(f"#### 📋 Formatted Billing Tgt Vs Achv Statement — `{sel_b_fy}`")
                        blocks_view = []
                        for seg_k, grp_s in work_df.groupby('Segment', sort=False):
                            blocks_view.append(grp_s[['Segment', 'Model'] + m_interleaved_cols + ['Total_TGT', 'Total_ACH', 'Variance', 'Achv_%']])
                            sub_r = {'Segment': seg_k, 'Model': f'{seg_k} TOTAL'}
                            for mc in m_interleaved_cols + ['Total_TGT', 'Total_ACH', 'Variance']:
                                sub_r[mc] = grp_s[mc].sum()
                            sub_r['Achv_%'] = (sub_r['Total_ACH'] / sub_r['Total_TGT'] * 100.0) if sub_r['Total_TGT'] > 0 else 0.0
                            blocks_view.append(pd.DataFrame([sub_r]))

                        if 'PV' in work_df['Segment'].values and 'BEV' in work_df['Segment'].values:
                            pv_bev_slice = work_df[work_df['Segment'].isin(['PV', 'BEV'])]
                            pb_r = {'Segment': 'PV+BEV', 'Model': 'PV + MEAL TOTAL'}
                            for mc in m_interleaved_cols + ['Total_TGT', 'Total_ACH', 'Variance']:
                                pb_r[mc] = pv_bev_slice[mc].sum()
                            pb_r['Achv_%'] = (pb_r['Total_ACH'] / pb_r['Total_TGT'] * 100.0) if pb_r['Total_TGT'] > 0 else 0.0
                            blocks_view.append(pd.DataFrame([pb_r]))

                        gt_r = {'Segment': 'ALL', 'Model': 'GRAND TOTAL'}
                        for mc in m_interleaved_cols + ['Total_TGT', 'Total_ACH', 'Variance']:
                            gt_r[mc] = work_df[mc].sum()
                        gt_r['Achv_%'] = (gt_r['Total_ACH'] / gt_r['Total_TGT'] * 100.0) if gt_r['Total_TGT'] > 0 else 0.0
                        blocks_view.append(pd.DataFrame([gt_r]))
                        view_b_df = pd.concat(blocks_view, ignore_index=True)

                        def hl_b_view(r):
                            mv = str(r['Model']).upper()
                            if mv == 'GRAND TOTAL':
                                return ['background-color: #1E3A8A; color: white; font-weight: bold'] * len(r)
                            if 'TOTAL' in mv:
                                return ['background-color: #dbeafe; color: #1e3a8a; font-weight: bold'] * len(r)
                            return [''] * len(r)

                        fmt_b_v = {mc: '{:.0f}' for mc in m_interleaved_cols + ['Total_TGT', 'Total_ACH']}
                        fmt_b_v['Variance'] = '{:+.0f}'
                        fmt_b_v['Achv_%'] = '{:.1f}%'
                        st.dataframe(view_b_df.style.apply(hl_b_view, axis=1).format(fmt_b_v), use_container_width=True, height=600)
                        st.download_button(
                            f"📥 Download Formatted {sel_b_fy} Billing Tgt Vs Achv (Excel)",
                            data=to_excel(view_b_df),
                            file_name=f"Billing_Tgt_Vs_Achv_{sel_b_fy.replace(' ', '_')}.xlsx",
                            type="primary",
                            key="dl_b_view_xl"
                        )

            # =====================================================================
            # SUB-TAB 2: MODEL-WISE RETAIL TGT VS ACHV (DMS MANUAL + 4 AUTO-TALLY COLUMNS)
            # =====================================================================
            with b_tab_ret:
                st.subheader("🚗 Model-Wise Retail Tgt Vs Achv — Manual `TGT` & `ACH DMS` + 4 Automatic `ONE REPORT` Tally Columns")
                st.caption("🔹 **`TGT`** & **`ACH DMS`**: Manual Entry (Exact Overwrite `=`)  |  🟢 **4 Tally Columns**: `ONE REPORT` loni `Retail Type (New/Demo)` ఆధారంగా ఆటోమేటిక్‌గా లెక్కించబడతాయి!")

                rc_top1, rc_top2, rc_top3, rc_top4 = st.columns([1.2, 1.2, 1.3, 1.3])
                with rc_top1:
                    sel_r_fy = st.selectbox("📅 1. Select Financial Year:", ALL_CONTINUOUS_FYS, index=3, key="r_sel_fy")
                with rc_top2:
                    r_auto_3m = st.checkbox("🔄 Auto-Load Active Models (From ONE REPORT)", value=True, key="r_auto_3m_chk")
                    ret_df_raw = get_clean_retail_df_for_fy(sel_r_fy, auto_load_3m_roster=r_auto_3m)
                    avail_r_segs = sorted(ret_df_raw['Segment'].dropna().unique()) if not ret_df_raw.empty else ['PV', 'BEV', 'CV', 'LMM']
                    sel_r_segs = st.multiselect("🚗 2. Filter Segment:", avail_r_segs, default=[], key="r_sel_segs")
                with rc_top3:
                    sel_r_months = st.multiselect("📆 3. Filter Month(s) (Apr ➔ Mar):", FY_MONTHS_ORDER, default=['APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT'], key="r_sel_mons")
                with rc_top4:
                    ret_mode_toggle = st.radio("🛠️ View / Edit Mode:", ["✏️ Manual Edit (TGT & ACH DMS) + Live Tally", "📋 Formatted Executive Statement"], index=0, horizontal=True, key="r_mode_rad")
                    if st.button(f"🗑️ Clear Only {sel_r_fy} Retail Manual Data", key=f"clr_ret_{sel_r_fy}"):
                        if sel_r_fy in billing_db.get("retail_fy_data", {}):
                            del billing_db["retail_fy_data"][sel_r_fy]
                            save_billing_clean_db(billing_db)
                            st.success(f"✅ Cleared {sel_r_fy} Retail Manual Data!")
                            time.sleep(0.5)
                            st.rerun()

                if ret_df_raw.empty:
                    st.info(f"ℹ️ No models found for **{sel_r_fy}**. Upload a Retail Excel sheet above or select a Financial Year with ONE REPORT data!")
                else:
                    r_work = ret_df_raw.copy()
                    if sel_r_segs:
                        r_work = r_work[r_work['Segment'].isin(sel_r_segs)].copy()

                    active_rm = sel_r_months if sel_r_months else FY_MONTHS_ORDER
                    r_interleaved_cols = []
                    rt_cols, rdms_cols, rcust_cols, rdemo_cols, rcod_cols, rall_cols = [], [], [], [], [], []
                    for m_s in active_rm:
                        r_interleaved_cols.extend([
                            f'{m_s}_TGT',
                            f'{m_s}_ACH_DMS',
                            f'{m_s}_TALLY_CUST',
                            f'{m_s}_TALLY_CUST_DEMO',
                            f'{m_s}_TALLY_CUST_CODEALER',
                            f'{m_s}_TALLY_ALL'
                        ])
                        rt_cols.append(f'{m_s}_TGT')
                        rdms_cols.append(f'{m_s}_ACH_DMS')
                        rcust_cols.append(f'{m_s}_TALLY_CUST')
                        rdemo_cols.append(f'{m_s}_TALLY_CUST_DEMO')
                        rcod_cols.append(f'{m_s}_TALLY_CUST_CODEALER')
                        rall_cols.append(f'{m_s}_TALLY_ALL')

                    r_work['Total_TGT'] = r_work[rt_cols].sum(axis=1)
                    r_work['Total_ACH_DMS'] = r_work[rdms_cols].sum(axis=1)
                    r_work['Total_TALLY_CUST'] = r_work[rcust_cols].sum(axis=1)
                    r_work['Total_TALLY_CUST_DEMO'] = r_work[rdemo_cols].sum(axis=1)
                    r_work['Total_TALLY_CUST_CODEALER'] = r_work[rcod_cols].sum(axis=1)
                    r_work['Total_TALLY_ALL'] = r_work[rall_cols].sum(axis=1)
                    r_work['DMS_Achv_%'] = np.where(r_work['Total_TGT'] > 0, (r_work['Total_ACH_DMS'] / r_work['Total_TGT']) * 100.0, 0.0)
                    r_work['Tally_Cust_Achv_%'] = np.where(r_work['Total_TGT'] > 0, (r_work['Total_TALLY_CUST'] / r_work['Total_TGT']) * 100.0, 0.0)

                    kt_tgt = r_work['Total_TGT'].sum()
                    kt_dms = r_work['Total_ACH_DMS'].sum()
                    kt_cust = r_work['Total_TALLY_CUST'].sum()
                    kt_cdemo = r_work['Total_TALLY_CUST_DEMO'].sum()
                    kt_ccod = r_work['Total_TALLY_CUST_CODEALER'].sum()
                    kt_all = r_work['Total_TALLY_ALL'].sum()

                    st.markdown(f"""
                    <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap:10px; margin:8px 0 16px 0;">
                        <div style="background:#ffffff; padding:12px; border-radius:10px; border-left:4px solid #1E3A8A; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                            <div style="font-size:10px; color:#64748b; font-weight:700;">🎯 RETAIL TARGET (MANUAL)</div>
                            <div style="font-size:22px; font-weight:800; color:#0f172a;">{format_lakhs(kt_tgt)}</div>
                        </div>
                        <div style="background:#eff6ff; padding:12px; border-radius:10px; border-left:4px solid #2563eb; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                            <div style="font-size:10px; color:#1e40af; font-weight:700;">💻 ACH DMS (MANUAL)</div>
                            <div style="font-size:22px; font-weight:800; color:#1e3a8a;">{format_lakhs(kt_dms)}</div>
                        </div>
                        <div style="background:#f0fdf4; padding:12px; border-radius:10px; border-left:4px solid #16a34a; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                            <div style="font-size:10px; color:#166534; font-weight:700;">🟢 ACH TALLY CUSTOMER SALE (RETAIL ONLY)</div>
                            <div style="font-size:22px; font-weight:800; color:#14532d;">{format_lakhs(kt_cust)}</div>
                        </div>
                        <div style="background:#fefce8; padding:12px; border-radius:10px; border-left:4px solid #ca8a04; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                            <div style="font-size:10px; color:#854d0e; font-weight:700;">🚗 TALLY CUST + DEMO SALE</div>
                            <div style="font-size:22px; font-weight:800; color:#713f12;">{format_lakhs(kt_cdemo)}</div>
                        </div>
                        <div style="background:#fff7ed; padding:12px; border-radius:10px; border-left:4px solid #ea580c; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                            <div style="font-size:10px; color:#9a3412; font-weight:700;">🤝 TALLY CUST + CO-DEALER SALE</div>
                            <div style="font-size:22px; font-weight:800; color:#7c2d12;">{format_lakhs(kt_ccod)}</div>
                        </div>
                        <div style="background:#faf5ff; padding:12px; border-radius:10px; border-left:4px solid #9333ea; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                            <div style="font-size:10px; color:#6b21a8; font-weight:700;">🚀 TALLY CUST + DEMO + CO-DEALER</div>
                            <div style="font-size:22px; font-weight:800; color:#581c87;">{format_lakhs(kt_all)}</div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    tot_summary_cols = [
                        'Total_TGT', 'Total_ACH_DMS', 'Total_TALLY_CUST',
                        'Total_TALLY_CUST_DEMO', 'Total_TALLY_CUST_CODEALER', 'Total_TALLY_ALL',
                        'DMS_Achv_%', 'Tally_Cust_Achv_%'
                    ]

                    if "Manual Edit" in ret_mode_toggle:
                        st.markdown(f"#### ✏️ Retail Manual Editor (`TGT` & `ACH DMS` Editable | 4 Tally Columns Auto-Calculated from ONE REPORT) — `{sel_r_fy}`")
                        r_edit_cols = ['Segment', 'Model'] + r_interleaved_cols + tot_summary_cols
                        r_editor_df = r_work[r_edit_cols].copy().reset_index(drop=True)

                        r_col_cfg = {
                            "Segment": st.column_config.SelectboxColumn("Segment", options=["PV", "BEV", "CV", "LMM"], required=True),
                            "Model": st.column_config.TextColumn("Model Name", required=True),
                            "Total_TGT": st.column_config.NumberColumn("Total TGT", disabled=True, format="%.0f"),
                            "Total_ACH_DMS": st.column_config.NumberColumn("Total ACH DMS", disabled=True, format="%.0f"),
                            "Total_TALLY_CUST": st.column_config.NumberColumn("Total ACH TALLY CUSTOMER SALE", disabled=True, format="%.0f"),
                            "Total_TALLY_CUST_DEMO": st.column_config.NumberColumn("Total TALLY CUST + DEMO", disabled=True, format="%.0f"),
                            "Total_TALLY_CUST_CODEALER": st.column_config.NumberColumn("Total TALLY CUST + CO-DEALER", disabled=True, format="%.0f"),
                            "Total_TALLY_ALL": st.column_config.NumberColumn("Total TALLY CUST + DEMO + CO-DEALER", disabled=True, format="%.0f"),
                            "DMS_Achv_%": st.column_config.NumberColumn("DMS Achv %", disabled=True, format="%.1f%%"),
                            "Tally_Cust_Achv_%": st.column_config.NumberColumn("Tally Achv %", disabled=True, format="%.1f%%"),
                        }
                        auto_disabled_cols = list(tot_summary_cols)
                        for m_s in active_rm:
                            r_col_cfg[f'{m_s}_TGT'] = st.column_config.NumberColumn(f"{m_s} TGT (Manual)", min_value=0.0, step=1.0, format="%.0f")
                            r_col_cfg[f'{m_s}_ACH_DMS'] = st.column_config.NumberColumn(f"{m_s} ACH DMS (Manual)", min_value=0.0, step=1.0, format="%.0f")
                            r_col_cfg[f'{m_s}_TALLY_CUST'] = st.column_config.NumberColumn(f"{m_s} ACH TALLY CUSTOMER SALE", disabled=True, format="%.0f")
                            r_col_cfg[f'{m_s}_TALLY_CUST_DEMO'] = st.column_config.NumberColumn(f"{m_s} TALLY CUST + DEMO SALE", disabled=True, format="%.0f")
                            r_col_cfg[f'{m_s}_TALLY_CUST_CODEALER'] = st.column_config.NumberColumn(f"{m_s} TALLY CUST + CO-DEALER SALE", disabled=True, format="%.0f")
                            r_col_cfg[f'{m_s}_TALLY_ALL'] = st.column_config.NumberColumn(f"{m_s} TALLY CUST + DEMO + CO-DEALER", disabled=True, format="%.0f")
                            auto_disabled_cols.extend([
                                f'{m_s}_TALLY_CUST', f'{m_s}_TALLY_CUST_DEMO',
                                f'{m_s}_TALLY_CUST_CODEALER', f'{m_s}_TALLY_ALL'
                            ])

                        r_editor_key = f"retail_editor_{sel_r_fy}_{'_'.join(active_rm)}_{'_'.join(sel_r_segs)}"
                        edited_r_table = st.data_editor(
                            r_editor_df,
                            column_config=r_col_cfg,
                            disabled=auto_disabled_cols,
                            num_rows="dynamic",
                            hide_index=True,
                            use_container_width=True,
                            height=560,
                            key=r_editor_key
                        )

                        rb_c1, rb_c2 = st.columns([1.5, 1.5])
                        with rb_c1:
                            if st.button(f"💾 Save Manual Retail TGT & ACH DMS for {sel_r_fy}", type="primary", use_container_width=True, key="save_r_manual_btn"):
                                orig_r_lookup = {apply_model_rename(r['Model']).upper().strip(): r.to_dict() for _, r in ret_df_raw.iterrows()}
                                if sel_r_segs:
                                    new_ret_fy_dict = {k: v for k, v in orig_r_lookup.items() if str(v.get('Segment', '')).upper() not in set(sel_r_segs)}
                                else:
                                    new_ret_fy_dict = {}

                                for row_pos, er in edited_r_table.iterrows():
                                    raw_m_n = str(er.get('Model', '')).strip()
                                    if not raw_m_n or raw_m_n.upper() == 'NAN' or 'TOTAL' in raw_m_n.upper():
                                        continue
                                    m_n = apply_model_rename(raw_m_n)
                                    seg_n = str(er.get('Segment', 'PV')).strip().upper()
                                    m_k = m_n.upper().strip()

                                    if m_k in orig_r_lookup:
                                        base_rec = dict(orig_r_lookup[m_k])
                                    elif isinstance(row_pos, int) and row_pos < len(r_editor_df):
                                        prev_row_model = apply_model_rename(r_editor_df.iloc[row_pos]['Model']).upper().strip()
                                        base_rec = dict(orig_r_lookup.get(prev_row_model, {'Segment': seg_n, 'Model': m_n}))
                                    else:
                                        base_rec = {'Segment': seg_n, 'Model': m_n}
                                        for m_s in FY_MONTHS_ORDER:
                                            base_rec[f'{m_s}_TGT'] = 0.0
                                            base_rec[f'{m_s}_ACH_DMS'] = 0.0

                                    clean_save_rec = {'Segment': seg_n, 'Model': m_n}
                                    for m_s in FY_MONTHS_ORDER:
                                        clean_save_rec[f'{m_s}_TGT'] = float(pd.to_numeric(base_rec.get(f'{m_s}_TGT', 0.0), errors='coerce') or 0.0)
                                        clean_save_rec[f'{m_s}_ACH_DMS'] = float(pd.to_numeric(base_rec.get(f'{m_s}_ACH_DMS', 0.0), errors='coerce') or 0.0)

                                    for m_s in active_rm:
                                        if f'{m_s}_TGT' in er:
                                            val_t = pd.to_numeric(er[f'{m_s}_TGT'], errors='coerce')
                                            clean_save_rec[f'{m_s}_TGT'] = 0.0 if pd.isna(val_t) else float(val_t)
                                        if f'{m_s}_ACH_DMS' in er:
                                            val_d = pd.to_numeric(er[f'{m_s}_ACH_DMS'], errors='coerce')
                                            clean_save_rec[f'{m_s}_ACH_DMS'] = 0.0 if pd.isna(val_d) else float(val_d)

                                    new_ret_fy_dict[m_k] = clean_save_rec

                                billing_db["retail_fy_data"][sel_r_fy] = new_ret_fy_dict
                                save_billing_clean_db(billing_db)
                                st.success(f"✅ Saved! Exact Retail TGT & ACH DMS updated for **{sel_r_fy}**.")
                                time.sleep(0.6)
                                st.rerun()

                    r_sum_num_cols = r_interleaved_cols + ['Total_TGT', 'Total_ACH_DMS', 'Total_TALLY_CUST', 'Total_TALLY_CUST_DEMO', 'Total_TALLY_CUST_CODEALER', 'Total_TALLY_ALL']
                    r_blocks_view = []
                    for seg_k, grp_s in r_work.groupby('Segment', sort=False):
                        r_blocks_view.append(grp_s[['Segment', 'Model'] + r_interleaved_cols + tot_summary_cols])
                        sub_r = {'Segment': seg_k, 'Model': f'{seg_k} TOTAL'}
                        for mc in r_sum_num_cols:
                            sub_r[mc] = grp_s[mc].sum()
                        sub_r['DMS_Achv_%'] = (sub_r['Total_ACH_DMS'] / sub_r['Total_TGT'] * 100.0) if sub_r['Total_TGT'] > 0 else 0.0
                        sub_r['Tally_Cust_Achv_%'] = (sub_r['Total_TALLY_CUST'] / sub_r['Total_TGT'] * 100.0) if sub_r['Total_TGT'] > 0 else 0.0
                        r_blocks_view.append(pd.DataFrame([sub_r]))

                        if seg_k == 'BEV' and 'PV' in r_work['Segment'].values:
                            pv_bev_s = r_work[r_work['Segment'].isin(['PV', 'BEV'])]
                            pb_r = {'Segment': 'PV+BEV', 'Model': 'PV + MEAL TOTAL'}
                            for mc in r_sum_num_cols:
                                pb_r[mc] = pv_bev_s[mc].sum()
                            pb_r['DMS_Achv_%'] = (pb_r['Total_ACH_DMS'] / pb_r['Total_TGT'] * 100.0) if pb_r['Total_TGT'] > 0 else 0.0
                            pb_r['Tally_Cust_Achv_%'] = (pb_r['Total_TALLY_CUST'] / pb_r['Total_TGT'] * 100.0) if pb_r['Total_TGT'] > 0 else 0.0
                            r_blocks_view.append(pd.DataFrame([pb_r]))

                        if seg_k == 'CV' and any(x in r_work['Segment'].values for x in ['PV', 'BEV']):
                            g_slice = r_work[r_work['Segment'].isin(['PV', 'BEV', 'CV'])]
                            g_r = {'Segment': 'PV+BEV+CV', 'Model': 'G TOTAL'}
                            for mc in r_sum_num_cols:
                                g_r[mc] = g_slice[mc].sum()
                            g_r['DMS_Achv_%'] = (g_r['Total_ACH_DMS'] / g_r['Total_TGT'] * 100.0) if g_r['Total_TGT'] > 0 else 0.0
                            g_r['Tally_Cust_Achv_%'] = (g_r['Total_TALLY_CUST'] / g_r['Total_TGT'] * 100.0) if g_r['Total_TGT'] > 0 else 0.0
                            r_blocks_view.append(pd.DataFrame([g_r]))

                    gt_ret = {'Segment': 'ALL', 'Model': 'GRAND TOTAL'}
                    for mc in r_sum_num_cols:
                        gt_ret[mc] = r_work[mc].sum()
                    gt_ret['DMS_Achv_%'] = (gt_ret['Total_ACH_DMS'] / gt_ret['Total_TGT'] * 100.0) if gt_ret['Total_TGT'] > 0 else 0.0
                    gt_ret['Tally_Cust_Achv_%'] = (gt_ret['Total_TALLY_CUST'] / gt_ret['Total_TGT'] * 100.0) if gt_ret['Total_TGT'] > 0 else 0.0
                    r_blocks_view.append(pd.DataFrame([gt_ret]))

                    view_ret_df = pd.concat(r_blocks_view, ignore_index=True)

                    rename_ret_disp = {}
                    for m_s in active_rm:
                        rename_ret_disp[f'{m_s}_TGT'] = f'{m_s} TGT'
                        rename_ret_disp[f'{m_s}_ACH_DMS'] = f'{m_s} ACH DMS'
                        rename_ret_disp[f'{m_s}_TALLY_CUST'] = f'{m_s} ACH TALLY CUSTOMER SALE'
                        rename_ret_disp[f'{m_s}_TALLY_CUST_DEMO'] = f'{m_s} TALLY CUSTOMER SALE + DEMO SALE'
                        rename_ret_disp[f'{m_s}_TALLY_CUST_CODEALER'] = f'{m_s} TALLY CUSTOMER SALE + CO-DEALER SALE'
                        rename_ret_disp[f'{m_s}_TALLY_ALL'] = f'{m_s} TALLY CUSTOMER SALE + DEMO SALE + CO-DEALER SALE'
                    rename_ret_disp.update({
                        'Total_TGT': 'Grand Total TGT',
                        'Total_ACH_DMS': 'Total ACH DMS',
                        'Total_TALLY_CUST': 'Total ACH TALLY CUSTOMER SALE',
                        'Total_TALLY_CUST_DEMO': 'Total TALLY CUSTOMER SALE + DEMO SALE',
                        'Total_TALLY_CUST_CODEALER': 'Total TALLY CUSTOMER SALE + CO-DEALER SALE',
                        'Total_TALLY_ALL': 'Total TALLY CUSTOMER SALE + DEMO SALE + CO-DEALER SALE',
                        'DMS_Achv_%': 'DMS Achv %',
                        'Tally_Cust_Achv_%': 'Tally Achv %'
                    })
                    view_ret_disp_df = view_ret_df.rename(columns=rename_ret_disp)

                    if "Manual Edit" in ret_mode_toggle:
                        with rb_c2:
                            st.download_button(
                                f"📥 Download {sel_r_fy} Retail DMS & Tally Report (Excel)",
                                data=to_excel(view_ret_disp_df),
                                file_name=f"Retail_Tgt_Vs_Achv_DMS_Tally_{sel_r_fy.replace(' ', '_')}.xlsx",
                                use_container_width=True,
                                key="dl_r_manual_xl"
                            )
                    else:
                        st.markdown(f"#### 📋 Formatted Retail DMS & Tally Target vs Achievement Statement — `{sel_r_fy}`")
                        def hl_ret_view(r):
                            mv = str(r['Model']).upper()
                            if mv in ['GRAND TOTAL', 'G TOTAL']:
                                return ['background-color: #1E3A8A; color: white; font-weight: bold'] * len(r)
                            if 'TOTAL' in mv:
                                return ['background-color: #dbeafe; color: #1e3a8a; font-weight: bold'] * len(r)
                            return [''] * len(r)

                        fmt_ret_v = {rename_ret_disp[mc]: '{:.0f}' for mc in r_sum_num_cols}
                        fmt_ret_v['DMS Achv %'] = '{:.1f}%'
                        fmt_ret_v['Tally Achv %'] = '{:.1f}%'
                        st.dataframe(view_ret_disp_df.style.apply(hl_ret_view, axis=1).format(fmt_ret_v), use_container_width=True, height=600)
                        st.download_button(
                            f"📥 Download Formatted {sel_r_fy} Retail DMS & Tally Statement (Excel)",
                            data=to_excel(view_ret_disp_df),
                            file_name=f"Retail_Tgt_Vs_Achv_DMS_Tally_{sel_r_fy.replace(' ', '_')}.xlsx",
                            type="primary",
                            key="dl_r_view_xl"
                        )

            # =====================================================================
            # SUB-TAB 3: FSC-WISE RETAIL TGT VS ACHV (MANUAL TGT + AUTO PURE-RETAIL ACH & NEW JOINEE SYNC)
            # =====================================================================
            with b_tab_fsc:
                st.markdown("#### 👨‍💼 3. FSC-Wise Retail Target vs Achievement (`FSC TGT Vs ACH` Format + Live `ONE REPORT` Pure-Retail ACH)")
                st.caption("Upload `FSC TGT Vs ACH F2627.xlsx` (`Monthly_Entry` / `FSC_Cumulative_Tracker` / Segment sheets) or add/edit rows directly — `TGT` & team hierarchy (`Month, Segment, GM, SM, ASM, FSC, OUTLET, STATUS`) come from your Excel/manual entry, while **`ACH`** & **`ACH%`** are calculated strictly from **`ONE REPORT`** Pure Retail (`NEW CAR` / Retail, excluding `DEMO` & `CO-DEALER`).")

                import openpyxl as _xl_fsc

                FSC_HUB_STORE_FILE = "fsc_retail_hub_entries.json"

                def _norm_fsc_seg(val):
                    s = str(val or "PV").strip().upper()
                    if s in ["PERSONAL", "PV"]: return "PV"
                    if s in ["MEAL", "BEV"]: return "BEV"
                    if s in ["UVS", "CV"]: return "CV"
                    if s in ["LMM"]: return "LMM"
                    return s or "PV"

                def _norm_month_str(val, fy_start_yr=2026):
                    if val is None or pd.isna(val):
                        return None
                    if isinstance(val, (pd.Timestamp,)) or "datetime" in str(type(val)):
                        ts_m = pd.to_datetime(val, errors="coerce")
                        return ts_m.strftime("%b-%Y") if pd.notna(ts_m) else None
                    txt = str(val).strip()
                    if not txt or txt.upper() in ["NAN", "NONE", "ALL", "ROW LABELS", "MONTH"]:
                        return None
                    dt_p = pd.to_datetime(txt, errors="coerce")
                    if pd.notna(dt_p) and ("-" in txt or "/" in txt or len(txt) > 3):
                        return dt_p.strftime("%b-%Y")
                    m3 = txt.upper()[:3]
                    m_map = {
                        "APR": f"Apr-{fy_start_yr}", "MAY": f"May-{fy_start_yr}", "JUN": f"Jun-{fy_start_yr}",
                        "JUL": f"Jul-{fy_start_yr}", "AUG": f"Aug-{fy_start_yr}", "SEP": f"Sep-{fy_start_yr}",
                        "OCT": f"Oct-{fy_start_yr}", "NOV": f"Nov-{fy_start_yr}", "DEC": f"Dec-{fy_start_yr}",
                        "JAN": f"Jan-{fy_start_yr+1}", "FEB": f"Feb-{fy_start_yr+1}", "MAR": f"Mar-{fy_start_yr+1}"
                    }
                    return m_map.get(m3, txt)

                def _load_fsc_hub_store():
                    if not os.path.exists(FSC_HUB_STORE_FILE):
                        return {}
                    try:
                        with open(FSC_HUB_STORE_FILE, "r", encoding="utf-8") as f_json:
                            d = json.load(f_json)
                        return d if isinstance(d, dict) else {}
                    except Exception:
                        return {}

                def _save_fsc_hub_store(d):
                    try:
                        with open(FSC_HUB_STORE_FILE, "w", encoding="utf-8") as f_json:
                            json.dump(d, f_json, indent=2)
                    except Exception as ex_s:
                        st.error(f"Error saving FSC Hub data: {ex_s}")

                def _parse_fsc_tgt_excel(uploaded_xl, fy_start_yr=2026):
                    try:
                        wb_in = _xl_fsc.load_workbook(uploaded_xl, data_only=True)
                    except Exception as ex_wb:
                        st.error(f"Could not open Excel file: {ex_wb}")
                        return [], {}

                    dropdown_lists = {"status": ["Active", "New Joinee", "Transferred", "Left"], "fscs": [], "outlets": [], "gms": [], "sms": [], "asms": [], "segments": ["PV", "CV", "BEV", "LMM"]}
                    if "Dropdown_Lists" in wb_in.sheetnames:
                        ws_dd = wb_in["Dropdown_Lists"]
                        for col_i in range(1, ws_dd.max_column + 1):
                            hdr_dd = str(ws_dd.cell(1, col_i).value or "").strip().lower()
                            col_vals = [str(ws_dd.cell(r_i, col_i).value).strip() for r_i in range(2, ws_dd.max_row + 1) if ws_dd.cell(r_i, col_i).value is not None and str(ws_dd.cell(r_i, col_i).value).strip() != ""]
                            if "status" in hdr_dd and col_vals: dropdown_lists["status"] = col_vals
                            elif "fsc" in hdr_dd and col_vals: dropdown_lists["fscs"] = col_vals
                            elif "outlet" in hdr_dd and col_vals: dropdown_lists["outlets"] = col_vals
                            elif "gm" in hdr_dd and col_vals: dropdown_lists["gms"] = col_vals
                            elif "sm" in hdr_dd and col_vals: dropdown_lists["sms"] = col_vals
                            elif "asm" in hdr_dd and col_vals: dropdown_lists["asms"] = col_vals
                            elif "segment" in hdr_dd and col_vals: dropdown_lists["segments"] = col_vals

                    parsed_entries = []
                    if "Monthly_Entry" in wb_in.sheetnames:
                        ws_me = wb_in["Monthly_Entry"]
                        headers = [str(ws_me.cell(1, c_i).value or "").strip().upper() for c_i in range(1, ws_me.max_column + 1)]
                        h_idx = {h: idx + 1 for idx, h in enumerate(headers) if h}
                        if "FSC" in h_idx and "TGT" in h_idx:
                            for r_i in range(2, ws_me.max_row + 1):
                                fsc_v = str(ws_me.cell(r_i, h_idx["FSC"]).value or "").strip()
                                m_raw = ws_me.cell(r_i, h_idx["MONTH"]).value if "MONTH" in h_idx else None
                                m_norm = _norm_month_str(m_raw, fy_start_yr)
                                if not fsc_v or not m_norm or fsc_v.upper() in ["NAN", "NONE", "TOTAL", "GRAND TOTAL"]:
                                    continue
                                tgt_raw = ws_me.cell(r_i, h_idx["TGT"]).value if "TGT" in h_idx else 0.0
                                tgt_num = pd.to_numeric(tgt_raw, errors="coerce")
                                tgt_f = 0.0 if pd.isna(tgt_num) else float(tgt_num)
                                seg_v = _norm_fsc_seg(ws_me.cell(r_i, h_idx["SEGMENT"]).value if "SEGMENT" in h_idx else "PV")
                                gm_v = str(ws_me.cell(r_i, h_idx["GM"]).value or "").strip() if "GM" in h_idx else ""
                                agm_v = str(ws_me.cell(r_i, h_idx["AGM"]).value or "").strip() if "AGM" in h_idx else ""
                                sm_v = str(ws_me.cell(r_i, h_idx["SM"]).value or "").strip() if "SM" in h_idx else ""
                                asm_v = str(ws_me.cell(r_i, h_idx["ASM"]).value or "").strip() if "ASM" in h_idx else ""
                                out_v = str(ws_me.cell(r_i, h_idx["OUTLET"]).value or "").strip() if "OUTLET" in h_idx else ""
                                st_v = str(ws_me.cell(r_i, h_idx["STATUS"]).value or "Active").strip() if "STATUS" in h_idx else "Active"
                                parsed_entries.append({
                                    "Month": m_norm, "Segment": seg_v,
                                    "GM": gm_v if gm_v.upper() != "NAN" else "",
                                    "AGM": agm_v if agm_v.upper() not in ["NAN", "NONE", "0", "NOT AVAILABLE"] else "",
                                    "SM": sm_v if sm_v.upper() != "NAN" else "",
                                    "ASM": asm_v if asm_v.upper() != "NAN" else "",
                                    "FSC": apply_fsc_rename(fsc_v),
                                    "OUTLET": out_v if out_v.upper() != "NAN" else "",
                                    "STATUS": st_v if st_v.upper() != "NAN" else "Active",
                                    "TGT": tgt_f
                                })

                    if not parsed_entries and "FSC_Cumulative_Tracker" in wb_in.sheetnames:
                        ws_ct = wb_in["FSC_Cumulative_Tracker"]
                        for r_i in range(5, ws_ct.max_row + 1):
                            fsc_v = str(ws_ct.cell(r_i, 5).value or "").strip()
                            if not fsc_v or fsc_v.upper() in ["NAN", "NONE", "TOTAL", "GRAND TOTAL"]:
                                continue
                            seg_v = _norm_fsc_seg(ws_ct.cell(r_i, 1).value or "PV")
                            gm_v = str(ws_ct.cell(r_i, 2).value or "").strip()
                            sm_v = str(ws_ct.cell(r_i, 3).value or "").strip()
                            asm_v = str(ws_ct.cell(r_i, 4).value or "").strip()
                            out_v = str(ws_ct.cell(r_i, 6).value or "").strip()
                            st_v = str(ws_ct.cell(r_i, 7).value or "Active").strip()
                            for m_offset in range(12):
                                m_lbl_col = 8 + m_offset * 2
                                tgt_col_i = 8 + m_offset * 2
                                m_norm = _norm_month_str(ws_ct.cell(3, m_lbl_col).value, fy_start_yr)
                                if not m_norm:
                                    continue
                                tgt_num = pd.to_numeric(ws_ct.cell(r_i, tgt_col_i).value, errors="coerce")
                                tgt_f = 0.0 if pd.isna(tgt_num) else float(tgt_num)
                                if tgt_f > 0:
                                    parsed_entries.append({
                                        "Month": m_norm, "Segment": seg_v, "GM": gm_v, "SM": sm_v,
                                        "ASM": asm_v, "FSC": apply_fsc_rename(fsc_v), "OUTLET": out_v,
                                        "STATUS": st_v or "Active", "TGT": tgt_f
                                    })

                    wb_in.close()
                    return parsed_entries, dropdown_lists

                def _compute_one_report_pure_retail_map(fy_label):
                    ach_map = {}
                    if raw_df is None or raw_df.empty or "Invoice Date" not in raw_df.columns or "Sales Consultant Name" not in raw_df.columns:
                        return ach_map
                    try:
                        fy_yr = int(fy_label.split()[1].split("-")[0])
                    except Exception:
                        fy_yr = 2026
                    dt_start = pd.Timestamp(f"{fy_yr}-04-01")
                    dt_end = pd.Timestamp(f"{fy_yr+1}-03-31 23:59:59")
                    df_o = raw_df.copy()
                    df_o["Invoice Date"] = pd.to_datetime(df_o["Invoice Date"], errors="coerce")
                    df_o = df_o[(df_o["Invoice Date"] >= dt_start) & (df_o["Invoice Date"] <= dt_end)].copy()
                    if df_o.empty:
                        return ach_map

                    ret_c = "Retail Type (New/Demo)" if "Retail Type (New/Demo)" in df_o.columns else None
                    if ret_c:
                        r_u = df_o[ret_c].fillna("").astype(str).str.strip().str.upper()
                        pure_m = (~r_u.str.contains("DEMO", na=False)) & (~r_u.str.contains("CO-DEALER|CO DEALER|CODEALER", na=False, regex=True))
                        df_o = df_o[pure_m].copy()
                    if df_o.empty:
                        return ach_map

                    df_o["M_Str"] = df_o["Invoice Date"].dt.strftime("%b-%Y")
                    df_o["FSC_Key"] = df_o["Sales Consultant Name"].fillna("").astype(str).str.strip().apply(apply_fsc_rename).str.upper().str.strip()
                    df_o = df_o[(df_o["FSC_Key"] != "") & (df_o["FSC_Key"] != "NAN")].copy()
                    if df_o.empty:
                        return ach_map

                    grp_o = df_o.groupby(["M_Str", "FSC_Key"]).size().reset_index(name="Cnt")
                    for _, rr in grp_o.iterrows():
                        ach_map[(str(rr["M_Str"]).strip(), str(rr["FSC_Key"]).strip())] = int(rr["Cnt"])
                    return ach_map

                fsc_store = _load_fsc_hub_store()

                with st.expander("📤 1. Upload `FSC TGT Vs ACH` Excel File & Sync Targets (ACH Auto-Calculated from ONE REPORT)", expanded=True):
                    up_c1, up_c2, up_c3, up_c4 = st.columns([1.2, 2.2, 1.1, 1.0])
                    with up_c1:
                        up_fy_sel = st.selectbox("Financial Year:", ALL_CONTINUOUS_FYS, index=3, key="fsc_v2_up_fy")
                    with up_c2:
                        up_fsc_file = st.file_uploader("Upload `FSC TGT Vs ACH F2627.xlsx`:", type=["xlsx"], key="fsc_v2_xl_file")
                    with up_c3:
                        st.write("")
                        st.write("")
                        if st.button("📥 Upload & Update", type="primary", use_container_width=True, key="fsc_v2_imp_btn"):
                            if up_fsc_file is None:
                                st.warning("⚠️ Please select an Excel file first.")
                            else:
                                try:
                                    fy_y_u = int(up_fy_sel.split()[1].split("-")[0])
                                except Exception:
                                    fy_y_u = 2026
                                parsed_list, dd_meta = _parse_fsc_tgt_excel(up_fsc_file, fy_start_yr=fy_y_u)
                                if not parsed_list:
                                    st.error("❌ Could not find valid FSC target rows in the Excel file.")
                                else:
                                    fsc_store[up_fy_sel] = {"entries": parsed_list, "dropdowns": dd_meta}
                                    _save_fsc_hub_store(fsc_store)
                                    st.success(f"✅ Imported {len(parsed_list)} monthly FSC rows into **{up_fy_sel}**! ACH is calculated live from **ONE REPORT**.")
                                    time.sleep(0.6)
                                    st.rerun()
                    with up_c4:
                        st.write("")
                        st.write("")
                        if st.button("🗑️ Clear FY", use_container_width=True, key="fsc_v2_clr_btn"):
                            if up_fy_sel in fsc_store:
                                del fsc_store[up_fy_sel]
                                _save_fsc_hub_store(fsc_store)
                                st.success(f"✅ Cleared **{up_fy_sel}** FSC Hub data.")
                                time.sleep(0.5)
                                st.rerun()

                fl1, fl2, fl3, fl4, fl5 = st.columns(5)
                with fl1:
                    act_fsc_fy = st.selectbox("📅 Select FY:", ALL_CONTINUOUS_FYS, index=3, key="fsc_v2_view_fy")
                try:
                    fy_y_v = int(act_fsc_fy.split()[1].split("-")[0])
                except Exception:
                    fy_y_v = 2026

                fy_month_labels = [
                    f"Apr-{fy_y_v}", f"May-{fy_y_v}", f"Jun-{fy_y_v}", f"Jul-{fy_y_v}",
                    f"Aug-{fy_y_v}", f"Sep-{fy_y_v}", f"Oct-{fy_y_v}", f"Nov-{fy_y_v}",
                    f"Dec-{fy_y_v}", f"Jan-{fy_y_v+1}", f"Feb-{fy_y_v+1}", f"Mar-{fy_y_v+1}"
                ]

                fy_bundle = fsc_store.get(act_fsc_fy, {})
                raw_entries = list(fy_bundle.get("entries", [])) if isinstance(fy_bundle, dict) else []
                dd_lists = fy_bundle.get("dropdowns", {}) if isinstance(fy_bundle, dict) else {}

                if not raw_entries and raw_df is not None and not raw_df.empty and "Sales Consultant Name" in raw_df.columns:
                    d_st = pd.Timestamp(f"{fy_y_v}-04-01")
                    d_en = pd.Timestamp(f"{fy_y_v+1}-03-31 23:59:59")
                    df_seed = raw_df.copy()
                    df_seed["Invoice Date"] = pd.to_datetime(df_seed["Invoice Date"], errors="coerce")
                    df_seed = df_seed[(df_seed["Invoice Date"] >= d_st) & (df_seed["Invoice Date"] <= d_en)].copy()
                    if not df_seed.empty:
                        df_seed["M_Str"] = df_seed["Invoice Date"].dt.strftime("%b-%Y")
                        df_seed["FSC_N"] = df_seed["Sales Consultant Name"].fillna("").astype(str).str.strip().apply(apply_fsc_rename)
                        df_seed = df_seed[(df_seed["FSC_N"] != "") & (df_seed["FSC_N"].str.upper() != "NAN")].copy()
                        if "Month Wise FSC Target" in df_seed.columns:
                            df_seed["Month Wise FSC Target"] = pd.to_numeric(df_seed["Month Wise FSC Target"], errors="coerce").fillna(0.0)
                        grp_seed = df_seed.groupby(["M_Str", "Segment", "SM", "ASM", "Outlet", "FSC_N"], as_index=False).agg(
                            TGT=("Month Wise FSC Target", "max") if "Month Wise FSC Target" in df_seed.columns else ("Chassis No.", "count")
                        )
                        for _, sr in grp_seed.iterrows():
                            raw_entries.append({
                                "Month": str(sr["M_Str"]), "Segment": _norm_fsc_seg(sr.get("Segment", "PV")),
                                "GM": "", "SM": str(sr.get("SM") or "").strip(), "ASM": str(sr.get("ASM") or "").strip(),
                                "FSC": str(sr.get("FSC_N") or "").strip(), "OUTLET": str(sr.get("Outlet") or "").strip(),
                                "STATUS": "Active", "TGT": float(sr.get("TGT", 0.0) or 0.0)
                            })

                one_ach_map = _compute_one_report_pure_retail_map(act_fsc_fy)
                me_df = pd.DataFrame(raw_entries) if raw_entries else pd.DataFrame(columns=["Month", "Segment", "GM", "SM", "ASM", "FSC", "OUTLET", "STATUS", "TGT"])
                for col_req, def_v in [("Month", fy_month_labels[0]), ("Segment", "PV"), ("GM", ""), ("SM", ""), ("ASM", ""), ("FSC", ""), ("OUTLET", ""), ("STATUS", "Active"), ("TGT", 0.0)]:
                    if col_req not in me_df.columns:
                        me_df[col_req] = def_v

                me_df["Month"] = me_df["Month"].apply(lambda x: _norm_month_str(x, fy_y_v) or fy_month_labels[0])
                me_df["Segment"] = me_df["Segment"].apply(_norm_fsc_seg)
                me_df["FSC"] = me_df["FSC"].fillna("").astype(str).str.strip().apply(apply_fsc_rename)
                me_df = me_df[me_df["FSC"] != ""].copy()
                me_df["TGT"] = pd.to_numeric(me_df["TGT"], errors="coerce").fillna(0.0)
                me_df["ACH"] = [int(one_ach_map.get((str(m_v).strip(), str(f_v).strip().upper()), 0)) for m_v, f_v in zip(me_df["Month"], me_df["FSC"])]
                me_df["VAR"] = me_df["ACH"] - me_df["TGT"]
                me_df["ACH%"] = np.where(me_df["TGT"] > 0, (me_df["ACH"] / me_df["TGT"]) * 100.0, 0.0)

                present_months = [m for m in fy_month_labels if m in set(me_df["Month"].unique())] + sorted([m for m in me_df["Month"].unique() if m not in fy_month_labels])
                with fl2: sel_m_filt = st.multiselect("📆 Month:", present_months, default=[], key="fsc_v2_f_m")
                with fl3: sel_s_filt = st.multiselect("🚗 Segment:", sorted(me_df["Segment"].dropna().unique().tolist()), default=[], key="fsc_v2_f_s")
                with fl4: sel_o_filt = st.multiselect("🏢 Outlet:", sorted([x for x in me_df["OUTLET"].dropna().astype(str).unique() if x.strip()]), default=[], key="fsc_v2_f_o")
                with fl5: sel_st_filt = st.multiselect("📌 Status:", sorted([x for x in me_df["STATUS"].dropna().astype(str).unique() if x.strip()]), default=[], key="fsc_v2_f_st")

                f_me = me_df.copy()
                if "AGM" not in f_me.columns:
                    f_me["AGM"] = ""
                if sel_m_filt: f_me = f_me[f_me["Month"].isin(sel_m_filt)]
                if sel_s_filt: f_me = f_me[f_me["Segment"].isin(sel_s_filt)]
                if sel_o_filt: f_me = f_me[f_me["OUTLET"].astype(str).isin(sel_o_filt)]
                if sel_st_filt: f_me = f_me[f_me["STATUS"].astype(str).isin(sel_st_filt)]

                k_tgt = float(f_me["TGT"].sum()) if not f_me.empty else 0.0
                k_ach = float(f_me["ACH"].sum()) if not f_me.empty else 0.0
                k_var = k_ach - k_tgt
                k_pct = (k_ach / k_tgt * 100.0) if k_tgt > 0 else 0.0

                st.markdown(f"""
                <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap:12px; margin:10px 0 14px 0;">
                    <div style="background:#ffffff; padding:14px; border-radius:10px; border-left:4px solid #1E3A8A; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#64748b; font-weight:700;">🎯 TOTAL TGT ({act_fsc_fy})</div>
                        <div style="font-size:24px; font-weight:800; color:#0f172a;">{format_lakhs(k_tgt)}</div>
                    </div>
                    <div style="background:#f0fdf4; padding:14px; border-radius:10px; border-left:4px solid #16a34a; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#166534; font-weight:700;">✅ PURE RETAIL ACH (ONE REPORT)</div>
                        <div style="font-size:24px; font-weight:800; color:#14532d;">{format_lakhs(k_ach)}</div>
                    </div>
                    <div style="background:#fff7ed; padding:14px; border-radius:10px; border-left:4px solid #ea580c; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#9a3412; font-weight:700;">⚖️ VARIANCE (ACH - TGT)</div>
                        <div style="font-size:24px; font-weight:800; color:{'#16a34a' if k_var>=0 else '#dc2626'};">{k_var:+.0f}</div>
                    </div>
                    <div style="background:#eff6ff; padding:14px; border-radius:10px; border-left:4px solid #2563eb; box-shadow:0 2px 6px rgba(0,0,0,0.06);">
                        <div style="font-size:11px; color:#1e40af; font-weight:700;">📈 ACHIEVEMENT %</div>
                        <div style="font-size:24px; font-weight:800; color:#1e3a8a;">{k_pct:.1f}%</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                if not f_me.empty:
                    try:
                        f_me = _enrich_agm_from_one_report(f_me, raw_df if "raw_df" in locals() else None)
                    except Exception:
                        pass
                rep_sub1, rep_sub2, rep_sub3, rep_sub4 = st.tabs([
                    "📋 Monthly_Entry Report (ONE REPORT ACH)",
                    "📈 FSC_Cumulative_Tracker (MoM)",
                    "📊 Segment & Outlet Summary",
                    "✏️ Add / Edit Monthly Entries"
                ])

                with rep_sub1:
                    if f_me.empty:
                        st.info("ℹ️ No records match the current filter.")
                    else:
                        _me_cols = ["Month", "Segment", "GM", "AGM", "SM", "ASM", "FSC", "OUTLET", "STATUS", "TGT", "ACH", "VAR", "ACH%"]
                        for _mc in _me_cols:
                            if _mc not in f_me.columns:
                                f_me[_mc] = ""
                        show_me = f_me[_me_cols].copy()
                        gt_row_me = pd.DataFrame([{
                            "Month": "GRAND TOTAL", "Segment": "", "GM": "", "AGM": "", "SM": "", "ASM": "",
                            "FSC": "", "OUTLET": "", "STATUS": "",
                            "TGT": show_me["TGT"].sum(), "ACH": show_me["ACH"].sum(), "VAR": show_me["VAR"].sum(),
                            "ACH%": (show_me["ACH"].sum() / show_me["TGT"].sum() * 100.0) if show_me["TGT"].sum() > 0 else 0.0
                        }])
                        show_me_gt = pd.concat([show_me, gt_row_me], ignore_index=True)
                        st.dataframe(
                            show_me_gt.style.apply(
                                lambda r: ["background-color: #1E3A8A; color: white; font-weight: bold" if str(r.get("Month", "")) == "GRAND TOTAL" else "" for _ in r],
                                axis=1
                            ).format({"TGT": "{:.0f}", "ACH": "{:.0f}", "VAR": "{:+.0f}", "ACH%": "{:.1f}%"}),
                            use_container_width=True, height=520
                        )

                with rep_sub2:
                    if f_me.empty:
                        st.info("ℹ️ No records available for Cumulative MoM Tracker.")
                    else:
                        use_m_cols = sel_m_filt if sel_m_filt else present_months
                        cum_rows_list = []
                        for f_n in sorted(f_me["FSC"].unique().tolist()):
                            sub_fn = f_me[f_me["FSC"] == f_n].sort_values("Month")
                            last_r = sub_fn.iloc[-1]
                            row_obj = {"Segment": last_r["Segment"], "GM": last_r["GM"], "AGM": last_r.get("AGM", ""), "SM": last_r["SM"], "ASM": last_r["ASM"], "FSC": f_n, "OUTLET": last_r["OUTLET"], "STATUS": last_r["STATUS"]}
                            t_tot_f = a_tot_f = 0.0
                            for m_c in use_m_cols:
                                m_sub = sub_fn[sub_fn["Month"] == m_c]
                                t_m = float(m_sub["TGT"].sum()) if not m_sub.empty else 0.0
                                a_m = float(m_sub["ACH"].sum()) if not m_sub.empty else 0.0
                                row_obj[f"{m_c} TGT"] = t_m
                                row_obj[f"{m_c} ACH"] = a_m
                                t_tot_f += t_m
                                a_tot_f += a_m
                            row_obj["Total TGT"] = t_tot_f
                            row_obj["Total ACH"] = a_tot_f
                            row_obj["ACH %"] = (a_tot_f / t_tot_f * 100.0) if t_tot_f > 0 else 0.0
                            cum_rows_list.append(row_obj)

                        cum_df = pd.DataFrame(cum_rows_list)
                        num_c_cols = [c for c in cum_df.columns if c not in ["Segment", "GM", "AGM", "SM", "ASM", "FSC", "OUTLET", "STATUS", "ACH %"]]
                        gt_cum = {c: "" for c in ["Segment", "GM", "AGM", "SM", "ASM", "FSC", "OUTLET", "STATUS"]}
                        gt_cum["Segment"] = "GRAND TOTAL"
                        for nc in num_c_cols: gt_cum[nc] = cum_df[nc].sum()
                        gt_cum["ACH %"] = (gt_cum["Total ACH"] / gt_cum["Total TGT"] * 100.0) if gt_cum["Total TGT"] > 0 else 0.0
                        cum_df_gt = pd.concat([cum_df, pd.DataFrame([gt_cum])], ignore_index=True)
                        fmt_cum = {nc: "{:.0f}" for nc in num_c_cols}
                        fmt_cum["ACH %"] = "{:.1f}%"
                        st.dataframe(
                            cum_df_gt.style.apply(
                                lambda r: ["background-color: #1E3A8A; color: white; font-weight: bold" if str(r.get("Segment", "")) == "GRAND TOTAL" else "" for _ in r],
                                axis=1
                            ).format(fmt_cum),
                            use_container_width=True, height=520
                        )

                with rep_sub3:
                    if f_me.empty:
                        st.info("ℹ️ No summary data available.")
                    else:
                        sc1, sc2 = st.columns(2)
                        with sc1:
                            st.markdown("**Segment-Wise Summary (`TGT` vs `ONE REPORT ACH`)**")
                            seg_s = f_me.groupby("Segment", as_index=False)[["TGT", "ACH"]].sum()
                            seg_s["Variance"] = seg_s["ACH"] - seg_s["TGT"]
                            seg_s["ACH%"] = np.where(seg_s["TGT"] > 0, seg_s["ACH"] / seg_s["TGT"] * 100.0, 0.0)
                            st.dataframe(seg_s.style.format({"TGT": "{:.0f}", "ACH": "{:.0f}", "Variance": "{:+.0f}", "ACH%": "{:.1f}%"}), use_container_width=True)
                        with sc2:
                            st.markdown("**Outlet-Wise Summary (`TGT` vs `ONE REPORT ACH`)**")
                            out_s = f_me.groupby("OUTLET", as_index=False)[["TGT", "ACH"]].sum().sort_values("ACH", ascending=False)
                            out_s["Variance"] = out_s["ACH"] - out_s["TGT"]
                            out_s["ACH%"] = np.where(out_s["TGT"] > 0, out_s["ACH"] / out_s["TGT"] * 100.0, 0.0)
                            st.dataframe(out_s.style.format({"TGT": "{:.0f}", "ACH": "{:.0f}", "Variance": "{:+.0f}", "ACH%": "{:.1f}%"}), use_container_width=True)

                with rep_sub4:
                    _ed_cols = [c for c in ["Month", "Segment", "GM", "AGM", "SM", "ASM", "FSC", "OUTLET", "STATUS", "TGT", "ACH"] if c in f_me.columns]
                    ed_src = f_me[_ed_cols].copy().reset_index(drop=True)
                    status_opts = dd_lists.get("status") or ["Active", "New Joinee", "Transferred", "Left"]
                    edited_me = st.data_editor(
                        ed_src,
                        column_config={
                            "Month": st.column_config.TextColumn("Month", required=True),
                            "Segment": st.column_config.SelectboxColumn("Segment", options=["PV", "CV", "BEV", "LMM"], required=True),
                            "GM": st.column_config.TextColumn("GM"), "SM": st.column_config.TextColumn("SM"),
                            "ASM": st.column_config.TextColumn("ASM"), "FSC": st.column_config.TextColumn("FSC", required=True),
                            "OUTLET": st.column_config.TextColumn("OUTLET"),
                            "STATUS": st.column_config.SelectboxColumn("STATUS", options=status_opts, required=True),
                            "TGT": st.column_config.NumberColumn("TGT", min_value=0.0, step=1.0, format="%.0f"),
                            "ACH": st.column_config.NumberColumn("ACH (ONE REPORT)", disabled=True, format="%.0f")
                        },
                        disabled=["ACH"], num_rows="dynamic", hide_index=True, use_container_width=True, height=480,
                        key=f"fsc_v2_data_editor_{act_fsc_fy}"
                    )
                    if st.button("💾 Save FSC Entries & Recalculate ONE REPORT ACH", type="primary", use_container_width=True, key="fsc_v2_save_ed_btn"):
                        cleaned_save = []
                        for _, er_r in edited_me.iterrows():
                            f_val = apply_fsc_rename(str(er_r.get("FSC") or "").strip())
                            m_val = _norm_month_str(er_r.get("Month"), fy_y_v)
                            if not f_val or not m_val or f_val.upper() in ["NAN", "NONE", "GRAND TOTAL", "TOTAL"]:
                                continue
                            t_num = pd.to_numeric(er_r.get("TGT"), errors="coerce")
                            cleaned_save.append({
                                "Month": m_val, "Segment": _norm_fsc_seg(er_r.get("Segment", "PV")),
                                "GM": str(er_r.get("GM") or "").strip(), "AGM": str(er_r.get("AGM") or "").strip(), "SM": str(er_r.get("SM") or "").strip(),
                                "ASM": str(er_r.get("ASM") or "").strip(), "FSC": f_val,
                                "OUTLET": str(er_r.get("OUTLET") or "").strip(),
                                "STATUS": str(er_r.get("STATUS") or "Active").strip() or "Active",
                                "TGT": 0.0 if pd.isna(t_num) else float(t_num)
                            })
                        fsc_store[act_fsc_fy] = {"entries": cleaned_save, "dropdowns": dd_lists}
                        _save_fsc_hub_store(fsc_store)
                        st.success(f"✅ Saved {len(cleaned_save)} rows for **{act_fsc_fy}**!")
                        time.sleep(0.5); st.rerun()

                
                def _enrich_agm_from_one_report(df_in, raw_df_in):
                    if df_in is None or df_in.empty:
                        return df_in
                    out = df_in.copy()
                    if "AGM" not in out.columns:
                        out["AGM"] = ""
                    if raw_df_in is not None and not raw_df_in.empty and "AGM" in raw_df_in.columns and "SM" in raw_df_in.columns:
                        tmp = raw_df_in.copy()
                        tmp["_agm_clean"] = tmp["AGM"].astype(str).str.strip()
                        tmp = tmp[tmp["_agm_clean"].ne("") & ~tmp["_agm_clean"].str.upper().isin(["NAN", "NONE", "0", "NOT AVAILABLE"])]
                        if not tmp.empty:
                            sm_agm = tmp.groupby(tmp["SM"].astype(str).str.strip().str.upper())["_agm_clean"].agg(lambda s: s.mode().iloc[0] if not s.mode().empty else s.iloc[0]).to_dict()
                            mask_blank = out["AGM"].fillna("").astype(str).str.strip().isin(["", "nan", "None", "0", "NOT AVAILABLE"])
                            if "SM" in out.columns:
                                out.loc[mask_blank, "AGM"] = out.loc[mask_blank, "SM"].astype(str).str.strip().str.upper().map(sm_agm).fillna("")
                    return out

                def _export_fsc_hub_excel():
                    _exp_cols = ["Month", "Segment", "GM", "AGM", "SM", "ASM", "FSC", "OUTLET", "STATUS", "TGT", "ACH", "VAR", "ACH%"]
                    _base_me = f_me.copy() if ("f_me" in locals() and isinstance(f_me, pd.DataFrame)) else pd.DataFrame()
                    if _base_me.empty and "me_df" in locals() and isinstance(me_df, pd.DataFrame) and not me_df.empty:
                        _base_me = me_df.copy()

                    if _base_me.empty and os.path.exists(FSC_HUB_STORE_FILE):
                        try:
                            with open(FSC_HUB_STORE_FILE, "r", encoding="utf-8") as _fj_exp:
                                _st_exp = json.load(_fj_exp)
                            _ents_exp = (_st_exp.get(act_fsc_fy, {}) or {}).get("entries", []) or []
                            if _ents_exp:
                                _base_me = pd.DataFrame(_ents_exp)
                        except Exception:
                            pass

                    if not _base_me.empty:
                        if "OUTLET" not in _base_me.columns and "Outlet" in _base_me.columns:
                            _base_me["OUTLET"] = _base_me["Outlet"]
                        _base_me = _enrich_agm_from_one_report(_base_me, raw_df if "raw_df" in locals() else None)
                        _base_me["TGT"] = pd.to_numeric(_base_me["TGT"] if "TGT" in _base_me.columns else 0.0, errors="coerce"); _base_me["TGT"] = _base_me["TGT"].fillna(0.0) if hasattr(_base_me["TGT"], "fillna") else float(_base_me["TGT"])
                        _base_me["ACH"] = pd.to_numeric(_base_me["ACH"] if "ACH" in _base_me.columns else 0.0, errors="coerce"); _base_me["ACH"] = _base_me["ACH"].fillna(0.0) if hasattr(_base_me["ACH"], "fillna") else float(_base_me["ACH"])
                        if "VAR" not in _base_me.columns:
                            _base_me["VAR"] = _base_me["ACH"] - _base_me["TGT"]
                        if "ACH%" not in _base_me.columns:
                            _base_me["ACH%"] = np.where(_base_me["TGT"] > 0, (_base_me["ACH"] / _base_me["TGT"]) * 100.0, 0.0)
                        for _c_miss in _exp_cols:
                            if _c_miss not in _base_me.columns:
                                _base_me[_c_miss] = ""
                        exp_me_df = _base_me[_exp_cols].copy()
                    else:
                        exp_me_df = pd.DataFrame(columns=_exp_cols)

                    _full_fy_df = me_df.copy() if ("me_df" in locals() and isinstance(me_df, pd.DataFrame) and not me_df.empty) else pd.DataFrame()
                    if not _full_fy_df.empty:
                        if "OUTLET" not in _full_fy_df.columns and "Outlet" in _full_fy_df.columns:
                            _full_fy_df["OUTLET"] = _full_fy_df["Outlet"]
                        _full_fy_df = _enrich_agm_from_one_report(_full_fy_df, raw_df if "raw_df" in locals() else None)
                        _full_fy_df["TGT"] = pd.to_numeric(_full_fy_df["TGT"] if "TGT" in _full_fy_df.columns else 0.0, errors="coerce"); _full_fy_df["TGT"] = _full_fy_df["TGT"].fillna(0.0) if hasattr(_full_fy_df["TGT"], "fillna") else float(_full_fy_df["TGT"])
                        _full_fy_df["ACH"] = pd.to_numeric(_full_fy_df["ACH"] if "ACH" in _full_fy_df.columns else 0.0, errors="coerce"); _full_fy_df["ACH"] = _full_fy_df["ACH"].fillna(0.0) if hasattr(_full_fy_df["ACH"], "fillna") else float(_full_fy_df["ACH"])
                        if "VAR" not in _full_fy_df.columns:
                            _full_fy_df["VAR"] = _full_fy_df["ACH"] - _full_fy_df["TGT"]
                        if "ACH%" not in _full_fy_df.columns:
                            _full_fy_df["ACH%"] = np.where(_full_fy_df["TGT"] > 0, (_full_fy_df["ACH"] / _full_fy_df["TGT"]) * 100.0, 0.0)
                        for _c_miss in _exp_cols:
                            if _c_miss not in _full_fy_df.columns:
                                _full_fy_df[_c_miss] = ""
                        _full_fy_df = _full_fy_df[_exp_cols].copy()

                    bio_x = io.BytesIO()
                    with pd.ExcelWriter(bio_x, engine="openpyxl") as writer:
                        exp_me_df.to_excel(writer, index=False, sheet_name="Monthly_Entry")
                        if not _full_fy_df.empty:
                            _full_fy_df.to_excel(writer, index=False, sheet_name="Full_FY_Monthly_Entry")
                        if "cum_df_gt" in locals() and isinstance(cum_df_gt, pd.DataFrame) and not cum_df_gt.empty:
                            cum_df_gt.to_excel(writer, index=False, sheet_name="FSC_Cumulative_Tracker")
                        for _ws in writer.book.worksheets:
                            _ws.sheet_state = "visible"
                    return bio_x.getvalue()

                st.download_button(
                    label=f"📥 Download {act_fsc_fy} FSC TGT Vs ACH Report (ONE REPORT ACH) (.xlsx)",
                    data=_export_fsc_hub_excel(),
                    file_name=f"FSC_TGT_Vs_ACH_{act_fsc_fy.replace(' ', '_')}_OneReport.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True, key="fsc_v2_dl_xl_btn"
                )

            with b_tab2:
                st.subheader("➕ Add New Models & New Joinee FSCs | 🔗 Rename & Synchronize Names with ONE REPORT")

                # --- SECTION A: NEW JOINEE FSC ADDITION & RENAME/SYNC WITH ONE REPORT ---
                st.markdown("### 👨‍💼 Part A: New Joinee FSC Management & Synchronization with ONE REPORT")
                col_add_f, col_map_f = st.columns(2)
                one_rep_fscs = sorted(raw_df['Sales Consultant Name'].dropna().astype(str).str.strip().unique()) if (raw_df is not None and not raw_df.empty and 'Sales Consultant Name' in raw_df.columns) else []
                one_rep_sms = sorted(raw_df['SM'].dropna().astype(str).str.strip().unique()) if (raw_df is not None and not raw_df.empty and 'SM' in raw_df.columns) else []
                one_rep_asms = sorted(raw_df['ASM'].dropna().astype(str).str.strip().unique()) if (raw_df is not None and not raw_df.empty and 'ASM' in raw_df.columns) else []
                one_rep_outlets = sorted(raw_df['Outlet'].dropna().astype(str).str.strip().unique()) if (raw_df is not None and not raw_df.empty and 'Outlet' in raw_df.columns) else []

                with col_add_f:
                    st.markdown("#### ➕ 1. Add New Joinee FSC (Kotha Consultant)")
                    st.write("Kotha ga join ayina FSC (e.g., `PRASANNA (NEW)`, `SIVA KUMAR - NEW`) ni ikkada add cheyandi — ventane Sub-Tab 3 lo vaari Targets enter cheyavacchu.")
                    with st.form("add_new_joinee_fsc_form"):
                        nf_fy = st.selectbox("Apply to Financial Year:", ["ALL (All Financial Years)"] + ALL_CONTINUOUS_FYS, key="nf_fy")
                        nf_c1, nf_c2 = st.columns(2)
                        with nf_c1:
                            nf_seg = st.selectbox("Segment:", ["PV", "BEV", "CV", "LMM"], key="nf_seg")
                            nf_sm_pick = st.selectbox("SM (From ONE REPORT or Custom):", ["-- Type Custom Below --"] + one_rep_sms, key="nf_sm_p")
                            nf_sm_txt = st.text_input("Or Type SM Name:", key="nf_sm_t").strip()
                        with nf_c2:
                            nf_out_pick = st.selectbox("Outlet (From ONE REPORT or Custom):", ["-- Type Custom Below --"] + one_rep_outlets, key="nf_out_p")
                            nf_asm_pick = st.selectbox("ASM (From ONE REPORT or Custom):", ["-- Type Custom Below --"] + one_rep_asms, key="nf_asm_p")
                            nf_asm_txt = st.text_input("Or Type ASM Name:", key="nf_asm_t").strip()

                        nf_pick_one = st.selectbox("Pick FSC Name from ONE REPORT (If already billed):", ["-- Or Type New Joinee Name Below --"] + one_rep_fscs, key="nf_fsc_p")
                        nf_typed_name = st.text_input("Enter New Joinee FSC Name (e.g. PRASANNA (NEW)):", key="nf_fsc_t").strip()
                        sub_nf = st.form_submit_button("➕ Add New Joinee FSC", type="primary")
                        if sub_nf:
                            final_fsc_name = nf_typed_name if nf_typed_name else (nf_pick_one if nf_pick_one != "-- Or Type New Joinee Name Below --" else "")
                            if not final_fsc_name:
                                st.warning("⚠️ Please enter or select an FSC Name.")
                            else:
                                fy_val_f = "ALL" if "ALL" in nf_fy else nf_fy
                                fk_clean = final_fsc_name.upper().strip()
                                if "deleted_fscs" in billing_db and fk_clean in billing_db["deleted_fscs"]:
                                    billing_db["deleted_fscs"].remove(fk_clean)
                                final_sm = nf_sm_txt if nf_sm_txt else (nf_sm_pick if nf_sm_pick != "-- Type Custom Below --" else "Unknown")
                                final_asm = nf_asm_txt if nf_asm_txt else (nf_asm_pick if nf_asm_pick != "-- Type Custom Below --" else "Unknown")
                                final_out = nf_out_pick if nf_out_pick != "-- Type Custom Below --" else "Unknown"

                                billing_db["custom_fscs"].append({
                                    "fy": fy_val_f,
                                    "segment": nf_seg,
                                    "sm": final_sm,
                                    "asm": final_asm,
                                    "outlet": final_out,
                                    "fsc": final_fsc_name
                                })
                                save_billing_clean_db(billing_db)
                                st.success(f"✅ Added New Joinee FSC **{final_fsc_name}** ({nf_seg} | {final_out})! Go to Sub-Tab 3 to enter Targets.")
                                time.sleep(0.8)
                                st.rerun()

                with col_map_f:
                    st.markdown("#### 🔗 2. Modify New Joinee FSC Name ➔ Official ONE REPORT Name (Full Target & Achievement Sync)")
                    st.write("New joinee ki ONE REPORT lo official name vachina taruvatha ikkada select chesi **Sync** nokkandi — **patha Target mariyu kotha Retail Achievement rendu okే పేరు మీదకు ఆటోమేటిక్‌గా సింక్రొనైజ్ అవుతాయి (double avvavu!).**")

                    all_current_fscs = set()
                    for fy_c in ALL_CONTINUOUS_FYS:
                        df_tmp_f = get_clean_fsc_retail_df_for_fy(fy_c, auto_load_3m_fscs=True)
                        if not df_tmp_f.empty:
                            all_current_fscs.update(df_tmp_f['FSC'].dropna().unique())

                    with st.form("rename_fsc_sync_form"):
                        old_fsc_sel = st.selectbox("1. Select Existing / New Joinee FSC Name:", sorted(list(all_current_fscs)) if all_current_fscs else ["No FSCs"], key="old_fsc_sel")
                        new_fsc_target = st.selectbox("2. Select Official ONE REPORT FSC Name:", ["-- Or Type Exact Official Name Below --"] + one_rep_fscs, key="new_fsc_tar")
                        custom_fsc_rename = st.text_input("Or Type Exact Official FSC Name:", key="cust_fsc_ren").strip()
                        sub_fsc_ren = st.form_submit_button("🔗 Modify & Synchronize Target + Achievement", type="primary")
                        if sub_fsc_ren:
                            chosen_official_fsc = custom_fsc_rename if custom_fsc_rename else (new_fsc_target if new_fsc_target != "-- Or Type Exact Official Name Below --" else "")
                            if old_fsc_sel and chosen_official_fsc and old_fsc_sel != "No FSCs":
                                old_fk = old_fsc_sel.upper().strip()
                                new_fk = chosen_official_fsc.upper().strip()
                                if old_fk == new_fk:
                                    st.info("ℹ️ Both FSC names are already identical.")
                                else:
                                    billing_db["fsc_renames"][old_fk] = chosen_official_fsc
                                    # Migrate old_fk -> new_fk inside fsc_fy_data using STRICT OVERWRITE (never +=) so Targets & Achievements synchronize cleanly!
                                    for fy_k, f_dict in billing_db.get("fsc_fy_data", {}).items():
                                        if old_fk in f_dict:
                                            old_rec = f_dict.pop(old_fk)
                                            old_rec["FSC"] = chosen_official_fsc
                                            if new_fk not in f_dict:
                                                f_dict[new_fk] = old_rec
                                            else:
                                                for m_s in FY_MONTHS_ORDER:
                                                    if f_dict[new_fk].get(f'{m_s}_TGT', 0.0) == 0.0 and old_rec.get(f'{m_s}_TGT', 0.0) != 0.0:
                                                        f_dict[new_fk][f'{m_s}_TGT'] = old_rec[f'{m_s}_TGT']
                                    save_billing_clean_db(billing_db)
                                    st.success(f"✅ Synchronized `{old_fsc_sel}` ➔ `{chosen_official_fsc}`! Past Targets & ONE REPORT Retail Achievements are now unified.")
                                    time.sleep(0.8)
                                    st.rerun()

                    if billing_db.get("fsc_renames"):
                        st.markdown("**Active FSC Rename / Sync Rules:**")
                        f_ren_df = pd.DataFrame(list(billing_db["fsc_renames"].items()), columns=["Old / New Joinee FSC Name", "Official ONE REPORT FSC Name"])
                        st.dataframe(f_ren_df, use_container_width=True, hide_index=True)
                        if st.button("🗑️ Clear FSC Rename Rules", key="clr_f_ren"):
                            billing_db["fsc_renames"] = {}
                            save_billing_clean_db(billing_db)
                            st.rerun()

                    del_f_sel = st.selectbox("🗑️ Remove / Hide Unwanted FSC from Roster:", ["-- Select FSC --"] + sorted(list(all_current_fscs)), key="del_f_sel")
                    if st.button("🗑️ Remove Selected FSC", key="btn_del_fsc"):
                        if del_f_sel != "-- Select FSC --":
                            dfk = del_f_sel.upper().strip()
                            if dfk not in billing_db["deleted_fscs"]:
                                billing_db["deleted_fscs"].append(dfk)
                            for fy_k in list(billing_db.get("fsc_fy_data", {}).keys()):
                                if dfk in billing_db["fsc_fy_data"][fy_k]:
                                    del billing_db["fsc_fy_data"][fy_k][dfk]
                            save_billing_clean_db(billing_db)
                            st.success(f"✅ Removed `{del_f_sel}` from FSC Retail roster!")
                            time.sleep(0.6)
                            st.rerun()

                st.markdown("---")
                # --- SECTION B: MODEL ADDITION & RENAME/SYNC WITH ONE REPORT ---
                st.markdown("### 🚙 Part B: Model Management & Synchronization with ONE REPORT")
                col_add_m, col_map_m = st.columns(2)
                one_rep_models = sorted(raw_df['Model'].dropna().astype(str).str.strip().unique()) if (raw_df is not None and not raw_df.empty and 'Model' in raw_df.columns) else []

                with col_add_m:
                    st.markdown("#### ➕ 1. Add a Brand-New Model to Billing & Retail Roster")
                    with st.form("add_new_billing_model_form"):
                        new_m_fy = st.selectbox("Apply to Financial Year:", ["ALL (All Financial Years)"] + ALL_CONTINUOUS_FYS)
                        new_m_seg = st.selectbox("Select Segment:", ["PV", "BEV", "CV", "LMM"])
                        pick_from_one = st.selectbox("Pick Model Name from ONE REPORT (Optional):", ["-- Type Custom Model Name Below --"] + one_rep_models)
                        typed_new_m = st.text_input("Or Enter New Model Name:").strip()
                        sub_new_m = st.form_submit_button("➕ Add Model to Roster", type="primary")
                        if sub_new_m:
                            final_new_m_name = typed_new_m if typed_new_m else (pick_from_one if pick_from_one != "-- Type Custom Model Name Below --" else "")
                            if not final_new_m_name:
                                st.warning("⚠️ Please select or enter a Model Name.")
                            else:
                                fy_val_store = "ALL" if "ALL" in new_m_fy else new_m_fy
                                c_k = final_new_m_name.upper().strip()
                                if "deleted_models" in billing_db and c_k in billing_db["deleted_models"]:
                                    billing_db["deleted_models"].remove(c_k)
                                billing_db["custom_models"].append({
                                    "fy": fy_val_store,
                                    "segment": new_m_seg,
                                    "model": final_new_m_name
                                })
                                save_billing_clean_db(billing_db)
                                st.success(f"✅ Added **{final_new_m_name}** ({new_m_seg})!")
                                time.sleep(0.8)
                                st.rerun()

                    all_current_models = set()
                    for fy_c in ALL_CONTINUOUS_FYS:
                        df_tmp_m = get_clean_billing_df_for_fy(fy_c, auto_load_3m_roster=True)
                        if not df_tmp_m.empty:
                            all_current_models.update(df_tmp_m['Model'].dropna().unique())
                    del_m_sel = st.selectbox("🗑️ Remove / Hide Model from Roster:", ["-- Select Model --"] + sorted(list(all_current_models)), key="del_b_mod_sel")
                    if st.button("🗑️ Remove Selected Model", key="btn_del_b_mod"):
                        if del_m_sel != "-- Select Model --":
                            dk = del_m_sel.upper().strip()
                            if dk not in billing_db["deleted_models"]:
                                billing_db["deleted_models"].append(dk)
                            for sec_k in ["fy_data", "retail_fy_data"]:
                                for fy_k in list(billing_db.get(sec_k, {}).keys()):
                                    if dk in billing_db[sec_k][fy_k]:
                                        del billing_db[sec_k][fy_k][dk]
                            save_billing_clean_db(billing_db)
                            st.success(f"✅ Removed `{del_m_sel}` from Billing & Retail tables!")
                            time.sleep(0.6)
                            st.rerun()

                with col_map_m:
                    st.markdown("#### 🔗 2. Rename / Map Model Name to Match ONE REPORT (Zero Duplication)")
                    with st.form("rename_billing_model_form"):
                        old_m_sel = st.selectbox("Select Existing Model Name to Rename:", sorted(list(all_current_models)) if all_current_models else ["No Models"])
                        new_m_target = st.selectbox("Select Matching ONE REPORT Model Name:", ["-- Or Type Custom Name Below --"] + one_rep_models)
                        custom_rename_str = st.text_input("Or Type Exact Model Name:").strip()
                        sub_ren = st.form_submit_button("🔗 Rename & Migrate Model Name Safely", type="primary")
                        if sub_ren:
                            chosen_new_name = custom_rename_str if custom_rename_str else (new_m_target if new_m_target != "-- Or Type Custom Name Below --" else "")
                            if old_m_sel and chosen_new_name and old_m_sel != "No Models":
                                old_k = old_m_sel.upper().strip()
                                new_k = chosen_new_name.upper().strip()
                                if old_k != new_k:
                                    billing_db["model_renames"][old_k] = chosen_new_name
                                    for sec_k, v_keys in [("fy_data", ["TGT", "ACH"]), ("retail_fy_data", ["TGT", "ACH_DMS"])]:
                                        for fy_k, m_dict in billing_db.get(sec_k, {}).items():
                                            if old_k in m_dict:
                                                old_rec = m_dict.pop(old_k)
                                                old_rec["Model"] = chosen_new_name
                                                if new_k not in m_dict:
                                                    m_dict[new_k] = old_rec
                                                else:
                                                    for m_s in FY_MONTHS_ORDER:
                                                        for vk in v_keys:
                                                            if m_dict[new_k].get(f'{m_s}_{vk}', 0.0) == 0.0 and old_rec.get(f'{m_s}_{vk}', 0.0) != 0.0:
                                                                m_dict[new_k][f'{m_s}_{vk}'] = old_rec[f'{m_s}_{vk}']
                                    save_billing_clean_db(billing_db)
                                    st.success(f"✅ Safely renamed & migrated `{old_m_sel}` ➔ `{chosen_new_name}` across Billing & Retail!")
                                    time.sleep(0.8)
                                    st.rerun()

                    if billing_db.get("model_renames"):
                        st.markdown("**Active Model Rename Rules:**")
                        ren_df = pd.DataFrame(list(billing_db["model_renames"].items()), columns=["Old Model Name", "Renamed To (ONE REPORT Match)"])
                        st.dataframe(ren_df, use_container_width=True, hide_index=True)
                        if st.button("🗑️ Clear Model Rename Rules", key="clr_b_ren"):
                            billing_db["model_renames"] = {}
                            save_billing_clean_db(billing_db)
                            st.rerun()

            # =====================================================================
            # SUB-TAB 5: MULTI-YEAR YoY COMPARISON (BILLING, MODEL RETAIL & FSC RETAIL)
            # =====================================================================
            with b_tab3:
                st.subheader("📊 Multi-Year Target vs Achievement Comparison (YoY)")
                yoy_type_sel = st.radio(
                    "Select YoY Comparison Mode:",
                    ["Billing Tgt Vs Achv (YoY)", "Model Retail Tgt Vs DMS & Auto-Tally (YoY)", "FSC-Wise Retail Tgt Vs Pure-Retail Achv (YoY)"],
                    horizontal=True,
                    key="yoy_type_rad"
                )
                yoy_m_filter = st.multiselect("📆 Filter Months for Apple-to-Apple Comparison (Leave empty for Full Year):", FY_MONTHS_ORDER, default=[], key="b_yoy_mons")
                active_yoy_m = yoy_m_filter if yoy_m_filter else FY_MONTHS_ORDER

                if "Billing" in yoy_type_sel:
                    yoy_frames = []
                    for fy_iter in ALL_CONTINUOUS_FYS:
                        df_fy_i = get_clean_billing_df_for_fy(fy_iter, auto_load_3m_roster=False)
                        if not df_fy_i.empty:
                            df_fy_i['TGT'] = df_fy_i[[f'{m}_TGT' for m in active_yoy_m]].sum(axis=1)
                            df_fy_i['ACH'] = df_fy_i[[f'{m}_ACH' for m in active_yoy_m]].sum(axis=1)
                            if df_fy_i['TGT'].sum() > 0 or df_fy_i['ACH'].sum() > 0:
                                df_fy_i['FY'] = fy_iter
                                yoy_frames.append(df_fy_i[['FY', 'Segment', 'Model', 'TGT', 'ACH']])

                    if yoy_frames:
                        all_yoy = pd.concat(yoy_frames, ignore_index=True)
                        grp_mode_yoy = st.radio("Group YoY By:", ["Segment & Model Wise", "Segment Summary Only"], horizontal=True, key="b_yoy_grp")
                        idx_cols_yoy = ['Segment', 'Model'] if "Model" in grp_mode_yoy else ['Segment']
                        piv_b = all_yoy.pivot_table(index=idx_cols_yoy, columns='FY', values=['TGT', 'ACH'], aggfunc='sum', fill_value=0)
                        fys_present = sorted(all_yoy['FY'].unique())
                        out_yoy = pd.DataFrame(index=piv_b.index)
                        fmt_yoy = {}
                        for fy_p in fys_present:
                            t_s = piv_b[('TGT', fy_p)] if ('TGT', fy_p) in piv_b.columns else 0
                            a_s = piv_b[('ACH', fy_p)] if ('ACH', fy_p) in piv_b.columns else 0
                            out_yoy[f'{fy_p} TGT'] = t_s
                            out_yoy[f'{fy_p} ACH'] = a_s
                            out_yoy[f'{fy_p} Achv %'] = np.where(t_s > 0, a_s / t_s * 100.0, 0.0)
                            fmt_yoy[f'{fy_p} TGT'] = '{:.0f}'
                            fmt_yoy[f'{fy_p} ACH'] = '{:.0f}'
                            fmt_yoy[f'{fy_p} Achv %'] = '{:.1f}%'
                        out_yoy = out_yoy.reset_index()
                        st.dataframe(out_yoy.style.format(fmt_yoy), use_container_width=True)
                    else:
                        st.info("No Billing data saved yet.")

                elif "Model Retail" in yoy_type_sel:
                    yoy_r_frames = []
                    for fy_iter in ALL_CONTINUOUS_FYS:
                        df_r_i = get_clean_retail_df_for_fy(fy_iter, auto_load_3m_roster=False)
                        if not df_r_i.empty:
                            df_r_i['TGT'] = df_r_i[[f'{m}_TGT' for m in active_yoy_m]].sum(axis=1)
                            df_r_i['ACH_DMS'] = df_r_i[[f'{m}_ACH_DMS' for m in active_yoy_m]].sum(axis=1)
                            df_r_i['TALLY_CUST'] = df_r_i[[f'{m}_TALLY_CUST' for m in active_yoy_m]].sum(axis=1)
                            df_r_i['TALLY_ALL'] = df_r_i[[f'{m}_TALLY_ALL' for m in active_yoy_m]].sum(axis=1)
                            if df_r_i['TGT'].sum() > 0 or df_r_i['ACH_DMS'].sum() > 0 or df_r_i['TALLY_ALL'].sum() > 0:
                                df_r_i['FY'] = fy_iter
                                yoy_r_frames.append(df_r_i[['FY', 'Segment', 'Model', 'TGT', 'ACH_DMS', 'TALLY_CUST', 'TALLY_ALL']])
                    if yoy_r_frames:
                        all_ry = pd.concat(yoy_r_frames, ignore_index=True)
                        piv_r = all_ry.pivot_table(index=['Segment', 'Model'], columns='FY', values=['TGT', 'ACH_DMS', 'TALLY_CUST', 'TALLY_ALL'], aggfunc='sum', fill_value=0)
                        fys_r = sorted(all_ry['FY'].unique())
                        out_ry = pd.DataFrame(index=piv_r.index)
                        for fy_p in fys_r:
                            out_ry[f'{fy_p} TGT'] = piv_r[('TGT', fy_p)] if ('TGT', fy_p) in piv_r.columns else 0
                            out_ry[f'{fy_p} ACH DMS'] = piv_r[('ACH_DMS', fy_p)] if ('ACH_DMS', fy_p) in piv_r.columns else 0
                            out_ry[f'{fy_p} TALLY CUST (Retail)'] = piv_r[('TALLY_CUST', fy_p)] if ('TALLY_CUST', fy_p) in piv_r.columns else 0
                            out_ry[f'{fy_p} TALLY ALL (Ret+Demo+CoDlr)'] = piv_r[('TALLY_ALL', fy_p)] if ('TALLY_ALL', fy_p) in piv_r.columns else 0
                        out_ry = out_ry.reset_index()
                        st.dataframe(out_ry, use_container_width=True)
                    else:
                        st.info("No Model Retail data available yet.")

                else:
                    yoy_f_frames = []
                    for fy_iter in ALL_CONTINUOUS_FYS:
                        df_f_i = get_clean_fsc_retail_df_for_fy(fy_iter, auto_load_3m_fscs=False)
                        if not df_f_i.empty:
                            df_f_i['TGT'] = df_f_i[[f'{m}_TGT' for m in active_yoy_m]].sum(axis=1)
                            df_f_i['ACH'] = df_f_i[[f'{m}_ACH' for m in active_yoy_m]].sum(axis=1)
                            if df_f_i['TGT'].sum() > 0 or df_f_i['ACH'].sum() > 0:
                                df_f_i['FY'] = fy_iter
                                yoy_f_frames.append(df_f_i[['FY', 'Segment', 'SM', 'ASM', 'Outlet', 'FSC', 'TGT', 'ACH']])
                    if yoy_f_frames:
                        all_fy_f = pd.concat(yoy_f_frames, ignore_index=True)
                        grp_f_yoy = st.radio("Group FSC YoY By:", ["FSC Wise", "ASM Wise", "SM Wise", "Outlet Wise", "Segment Wise"], horizontal=True, key="f_yoy_grp")
                        idx_f_map = {
                            "FSC Wise": ['Segment', 'SM', 'ASM', 'Outlet', 'FSC'],
                            "ASM Wise": ['Segment', 'SM', 'ASM'],
                            "SM Wise": ['Segment', 'SM'],
                            "Outlet Wise": ['Outlet'],
                            "Segment Wise": ['Segment']
                        }
                        idx_cols_f = idx_f_map[grp_f_yoy]
                        piv_f = all_fy_f.pivot_table(index=idx_cols_f, columns='FY', values=['TGT', 'ACH'], aggfunc='sum', fill_value=0)
                        fys_f = sorted(all_fy_f['FY'].unique())
                        out_fy = pd.DataFrame(index=piv_f.index)
                        fmt_fy = {}
                        for fy_p in fys_f:
                            t_s = piv_f[('TGT', fy_p)] if ('TGT', fy_p) in piv_f.columns else 0
                            a_s = piv_f[('ACH', fy_p)] if ('ACH', fy_p) in piv_f.columns else 0
                            out_fy[f'{fy_p} TGT'] = t_s
                            out_fy[f'{fy_p} Retail ACH'] = a_s
                            out_fy[f'{fy_p} Achv %'] = np.where(t_s > 0, a_s / t_s * 100.0, 0.0)
                            fmt_fy[f'{fy_p} TGT'] = '{:.0f}'
                            fmt_fy[f'{fy_p} Retail ACH'] = '{:.0f}'
                            fmt_fy[f'{fy_p} Achv %'] = '{:.1f}%'
                        out_fy = out_fy.reset_index()
                        st.dataframe(out_fy.style.format(fmt_fy), use_container_width=True)
                        st.download_button(
                            "📥 Download Multi-Year FSC Retail Comparison (Excel)",
                            data=to_excel(out_fy),
                            file_name="Multi_Year_FSC_Retail_YoY.xlsx",
                            type="primary",
                            key="dl_f_yoy_xl"
                        )
                    else:
                        st.info("No FSC Retail Target or Achievement data available yet.")

    # 🚀 SAFE AUTO-REFRESH EXECUTION
    if 'auto_refresh' in locals() and auto_refresh:
        time.sleep(refresh_rate)
        st.rerun()
