"""
NHS Appointment Gateway — Streamlit Dashboard

This is the visual front-end of the system.
It connects to the FastAPI backend and displays:
    → appointment metrics (total, by status, by clinic)
    → security alerts (warnings and critical flags from the anomaly detector)
    → audit log activity feed

The flow:
    Step 1 → user opens the dashboard in their browser (default: http://localhost:8501)
    Step 2 → the login form appears — user enters username and password
    Step 3 → dashboard sends credentials to POST /auth/login on the API
    Step 4 → if login succeeds, the JWT token is stored in session state
    Step 5 → dashboard uses the token to call protected API endpoints
    Step 6 → data is fetched and displayed as charts, tables, and alert panels

Running this:
    streamlit run dashboard/app.py
"""

import streamlit as st
import requests
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# --- configuration ---
# the URL where the FastAPI backend is running
API_BASE_URL = "http://localhost:8000"


# =============================================================
# HELPER FUNCTIONS
# =============================================================

def api_request(method: str, endpoint: str, token: str = None, json_data: dict = None) -> dict:
    """
    Making a request to the FastAPI backend.
    Attaches the JWT token to the Authorization header if provided.
    Returns the JSON response or an error dict.
    """
    url = f"{API_BASE_URL}{endpoint}"
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        if method == "GET":
            resp = requests.get(url, headers=headers, timeout=10)
        elif method == "POST":
            resp = requests.post(url, headers=headers, json=json_data, timeout=10)
        elif method == "PATCH":
            resp = requests.patch(url, headers=headers, json=json_data, timeout=10)
        else:
            return {"error": f"Unsupported method: {method}"}

        if resp.status_code == 200 or resp.status_code == 201:
            return resp.json()
        elif resp.status_code == 401:
            return {"error": "Session expired. Please log in again."}
        elif resp.status_code == 403:
            return {"error": "Access denied. Your role does not have permission."}
        elif resp.status_code == 429:
            return {"error": "Too many requests. Please wait and try again."}
        else:
            return {"error": f"API error {resp.status_code}: {resp.text}"}

    except requests.ConnectionError:
        return {"error": "Cannot connect to the API. Is the server running?"}
    except requests.Timeout:
        return {"error": "API request timed out."}


# =============================================================
# PAGE CONFIGURATION
# =============================================================

st.set_page_config(
    page_title="NHS Appointment Gateway",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# custom CSS for the security alert styling
st.markdown("""
<style>
    .security-alert-warning {
        background-color: #fff3cd;
        border-left: 5px solid #ffc107;
        padding: 10px 15px;
        margin: 5px 0;
        border-radius: 4px;
    }
    .security-alert-critical {
        background-color: #f8d7da;
        border-left: 5px solid #dc3545;
        padding: 10px 15px;
        margin: 5px 0;
        border-radius: 4px;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 20px;
        border-radius: 8px;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)


# =============================================================
# SESSION STATE — storing login info across page refreshes
# =============================================================

if "token" not in st.session_state:
    st.session_state.token = None
if "role" not in st.session_state:
    st.session_state.role = None
if "username" not in st.session_state:
    st.session_state.username = None


# =============================================================
# LOGIN PAGE
# =============================================================

def show_login_page():
    """Displaying the login form. Sends credentials to the API."""
    st.title("NHS Appointment Gateway")
    st.subheader("Secure Login")

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            submitted = st.form_submit_button("Log In", use_container_width=True)

            if submitted:
                if not username or not password:
                    st.error("Please enter both username and password.")
                    return

                result = api_request(
                    "POST",
                    "/auth/login",
                    json_data={"username": username, "password": password},
                )

                if "error" in result:
                    st.error(result["error"])
                else:
                    st.session_state.token = result["access_token"]
                    st.session_state.role = result["role"]
                    st.session_state.username = result["username"]
                    st.rerun()

        st.divider()
        st.caption("Demo credentials: admin / admin123, dr.jones / doctor123, receptionist1 / reception123")


# =============================================================
# SIDEBAR
# =============================================================

def show_sidebar():
    """Displaying the sidebar with user info and navigation."""
    with st.sidebar:
        st.title("NHS Gateway")
        st.divider()

        # showing logged-in user info
        st.markdown(f"**Logged in as:** {st.session_state.username}")
        st.markdown(f"**Role:** {st.session_state.role}")

        st.divider()

        # navigation menu
        page = st.radio(
            "Navigation",
            options=["Dashboard", "Appointments", "Patients", "Security"],
            index=0,
        )

        st.divider()

        # logout button
        if st.button("Log Out", use_container_width=True):
            st.session_state.token = None
            st.session_state.role = None
            st.session_state.username = None
            st.rerun()

        return page


# =============================================================
# DASHBOARD PAGE — overview metrics and charts
# =============================================================

def show_dashboard():
    """Main dashboard page with appointment metrics and charts."""
    st.title("Appointment Dashboard")

    token = st.session_state.token

    # fetching appointment statistics
    stats = api_request("GET", "/appointments/stats", token=token)

    if "error" in stats:
        st.error(stats["error"])
        return

    # --- metric cards row ---
    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric("Total Appointments", stats.get("total_appointments", 0))
    with col2:
        st.metric("Scheduled", stats.get("scheduled", 0))
    with col3:
        st.metric("Completed", stats.get("completed", 0))
    with col4:
        st.metric("Cancelled", stats.get("cancelled", 0))
    with col5:
        st.metric("No-Show Rate", f"{stats.get('no_show_rate', 0)}%")

    st.divider()

    # --- charts row ---
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("Appointments by Clinic")
        clinic_data = stats.get("appointments_by_clinic", [])
        if clinic_data:
            fig_bar = px.bar(
                clinic_data,
                x="clinic",
                y="count",
                color="clinic",
                title="Appointment Load per Clinic",
                labels={"clinic": "Clinic", "count": "Appointments"},
            )
            fig_bar.update_layout(showlegend=False)
            st.plotly_chart(fig_bar, use_container_width=True)
        else:
            st.info("No clinic data available.")

    with col_right:
        st.subheader("Status Distribution")
        status_data = {
            "Status": ["Scheduled", "Completed", "Cancelled", "No-Show"],
            "Count": [
                stats.get("scheduled", 0),
                stats.get("completed", 0),
                stats.get("cancelled", 0),
                stats.get("no_show", 0),
            ],
        }
        fig_pie = px.pie(
            status_data,
            names="Status",
            values="Count",
            title="Appointment Status Breakdown",
            color_discrete_sequence=["#0d6efd", "#198754", "#ffc107", "#dc3545"],
        )
        st.plotly_chart(fig_pie, use_container_width=True)


# =============================================================
# APPOINTMENTS PAGE — list and manage appointments
# =============================================================

def show_appointments():
    """Appointments list with filters."""
    st.title("Appointments")

    token = st.session_state.token

    # filter controls
    col1, col2, col3 = st.columns(3)
    with col1:
        status_filter = st.selectbox(
            "Filter by Status",
            ["All", "scheduled", "completed", "cancelled", "no_show"],
        )
    with col2:
        page = st.number_input("Page", min_value=1, value=1, step=1)
    with col3:
        page_size = st.selectbox("Per Page", [10, 20, 50], index=1)

    # building the API query
    endpoint = f"/appointments?page={page}&page_size={page_size}"
    if status_filter != "All":
        endpoint += f"&status_filter={status_filter}"

    result = api_request("GET", endpoint, token=token)

    if "error" in result:
        st.error(result["error"])
        return

    appointments = result.get("appointments", [])
    total = result.get("total", 0)

    st.caption(f"Showing {len(appointments)} of {total} appointments")

    if appointments:
        # displaying as a table
        table_data = []
        for appt in appointments:
            table_data.append({
                "ID": appt["id"],
                "Patient ID": appt["patient_id"],
                "Clinic ID": appt["clinic_id"],
                "Date": appt["appointment_date"][:16] if appt["appointment_date"] else "",
                "Type": appt["appointment_type"],
                "Status": appt["status"],
            })
        st.dataframe(table_data, use_container_width=True)
    else:
        st.info("No appointments found for the selected filters.")


# =============================================================
# PATIENTS PAGE — list patients
# =============================================================

def show_patients():
    """Patients list with search."""
    st.title("Patient Records")

    token = st.session_state.token

    if st.session_state.role == "receptionist":
        st.warning("Your role does not have access to patient records.")
        return

    # search and pagination
    col1, col2 = st.columns([3, 1])
    with col1:
        search = st.text_input("Search by name or NHS number", placeholder="Type to search...")
    with col2:
        page = st.number_input("Page", min_value=1, value=1, step=1, key="patient_page")

    endpoint = f"/patients?page={page}&page_size=20"
    if search:
        endpoint += f"&search={search}"

    result = api_request("GET", endpoint, token=token)

    if "error" in result:
        st.error(result["error"])
        return

    patients = result.get("patients", [])
    total = result.get("total", 0)

    st.caption(f"Showing {len(patients)} of {total} patients")

    if patients:
        table_data = []
        for p in patients:
            table_data.append({
                "ID": p["id"],
                "NHS Number": p["nhs_number"],
                "First Name": p["first_name"],
                "Last Name": p["last_name"],
                "Date of Birth": p["date_of_birth"],
                "Postcode": p.get("postcode", ""),
            })
        st.dataframe(table_data, use_container_width=True)
    else:
        st.info("No patients found.")


# =============================================================
# SECURITY PAGE — audit logs and alerts (admin only)
# =============================================================

def show_security():
    """Security monitoring page with alerts and audit log feed."""
    st.title("Security Monitoring")

    token = st.session_state.token

    if st.session_state.role != "admin":
        st.warning("Only administrators can access the security dashboard.")
        return

    # --- security alerts panel ---
    st.subheader("Recent Security Alerts")

    warnings = api_request("GET", "/audit/warnings?limit=10", token=token)

    if "error" in warnings:
        st.error(warnings["error"])
    elif isinstance(warnings, list) and len(warnings) > 0:
        for alert in warnings:
            severity = alert.get("severity", "warning")
            css_class = f"security-alert-{severity}"
            timestamp = alert.get("created_at", "")[:19] if alert.get("created_at") else ""
            st.markdown(
                f'<div class="{css_class}">'
                f'<strong>[{severity.upper()}]</strong> '
                f'{alert.get("action", "")} by <strong>{alert.get("staff_username", "")}</strong> '
                f'| {alert.get("details", "")} '
                f'| <em>{timestamp}</em>'
                f'</div>',
                unsafe_allow_html=True,
            )
    else:
        st.success("No security alerts. All activity is normal.")

    st.divider()

    # --- anomaly scan button ---
    col1, col2 = st.columns([1, 3])
    with col1:
        if st.button("Run Anomaly Scan", use_container_width=True):
            scan_result = api_request("POST", "/audit/scan", token=token)
            if "error" in scan_result:
                st.error(scan_result["error"])
            else:
                total = scan_result.get("total_anomalies_found", 0)
                if total > 0:
                    st.warning(f"Scan complete: {total} anomalies detected.")
                else:
                    st.success("Scan complete: No anomalies detected.")
                st.json(scan_result)

    st.divider()

    # --- audit log stats ---
    st.subheader("Audit Log Statistics")
    stats = api_request("GET", "/audit/stats", token=token)

    if "error" in stats:
        st.error(stats["error"])
    else:
        col1, col2, col3, col4 = st.columns(4)
        by_severity = stats.get("by_severity", {})
        with col1:
            st.metric("Total Entries", stats.get("total_entries", 0))
        with col2:
            st.metric("Normal", by_severity.get("normal", 0))
        with col3:
            st.metric("Warnings", by_severity.get("warning", 0))
        with col4:
            st.metric("Critical", by_severity.get("critical", 0))

        # top actions chart
        top_actions = stats.get("top_actions", [])
        if top_actions:
            fig = px.bar(
                top_actions,
                x="action",
                y="count",
                title="Most Frequent Actions",
                color="count",
                color_continuous_scale="Reds",
            )
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # --- full audit log feed ---
    st.subheader("Audit Log Feed")

    col1, col2 = st.columns(2)
    with col1:
        severity_filter = st.selectbox(
            "Filter by Severity",
            ["All", "normal", "warning", "critical"],
            key="audit_severity",
        )
    with col2:
        hours_back = st.slider("Hours back", min_value=1, max_value=72, value=24)

    endpoint = f"/audit/logs?page=1&page_size=50&hours_back={hours_back}"
    if severity_filter != "All":
        endpoint += f"&severity={severity_filter}"

    logs = api_request("GET", endpoint, token=token)

    if "error" in logs:
        st.error(logs["error"])
    else:
        log_entries = logs.get("logs", [])
        total = logs.get("total", 0)
        st.caption(f"Showing {len(log_entries)} of {total} entries")

        if log_entries:
            table_data = []
            for log in log_entries:
                table_data.append({
                    "Time": log.get("created_at", "")[:19] if log.get("created_at") else "",
                    "User": log.get("staff_username", ""),
                    "Action": log.get("action", ""),
                    "Resource": log.get("resource", ""),
                    "Severity": log.get("severity", ""),
                    "IP": log.get("ip_address", ""),
                })
            st.dataframe(table_data, use_container_width=True)
        else:
            st.info("No audit entries found for the selected filters.")


# =============================================================
# MAIN APP LOGIC — routing between pages
# =============================================================

def main():
    """
    The main entry point.
    If not logged in, show the login page.
    If logged in, show the sidebar and the selected page.
    """
    if st.session_state.token is None:
        show_login_page()
        return

    # showing the sidebar and getting the selected page
    page = show_sidebar()

    # routing to the correct page
    if page == "Dashboard":
        show_dashboard()
    elif page == "Appointments":
        show_appointments()
    elif page == "Patients":
        show_patients()
    elif page == "Security":
        show_security()


if __name__ == "__main__":
    main()
