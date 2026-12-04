import sqlite3
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Cricket Player Analytics", page_icon="🏏", layout="wide")
DB_FILE = Path(__file__).with_name("cricket_players.db")
SAMPLE = [
    ("Virat Kohli","India","Batter",295,13906,4,58.2),
    ("Rohit Sharma","India","Batter",273,11168,9,48.8),
    ("Jasprit Bumrah","India","Bowler",89,91,149,7.6),
    ("Ravindra Jadeja","India","All-rounder",204,2806,231,32.6),
    ("Kane Williamson","New Zealand","Batter",105,8881,0,54.9),
    ("Ben Stokes","England","All-rounder",114,6742,203,35.8),
]
CREATE_SQLITE = """CREATE TABLE IF NOT EXISTS cricket_players (
 player_id INTEGER PRIMARY KEY AUTOINCREMENT, player_name TEXT NOT NULL,
 team TEXT NOT NULL, role TEXT NOT NULL, matches INTEGER NOT NULL,
 runs INTEGER NOT NULL, wickets INTEGER NOT NULL, batting_average REAL NOT NULL)"""
CREATE_MYSQL = """CREATE TABLE IF NOT EXISTS cricket_players (
 player_id INT AUTO_INCREMENT PRIMARY KEY, player_name VARCHAR(100) NOT NULL,
 team VARCHAR(60) NOT NULL, role VARCHAR(30) NOT NULL, matches INT NOT NULL,
 runs INT NOT NULL, wickets INT NOT NULL, batting_average DECIMAL(7,2) NOT NULL)"""

st.sidebar.title("🏏 Cricket Manager")
db = st.sidebar.selectbox("Database", ["SQLite", "MySQL"])
if db == "MySQL":
    host = st.sidebar.text_input("Host", "localhost")
    port = st.sidebar.number_input("Port", 1, 65535, 3306)
    user = st.sidebar.text_input("Username", "root")
    password = st.sidebar.text_input("Password", type="password")
    database = st.sidebar.text_input("Database name", "cricket_analysis")
    st.session_state["mysql"] = dict(host=host, port=int(port), user=user, password=password, database=database)
else:
    st.sidebar.caption(f"File: {DB_FILE.name}")

def connect():
    if db == "SQLite":
        return sqlite3.connect(DB_FILE)
    try:
        import mysql.connector
    except ImportError:
        raise RuntimeError("Install MySQL driver: pip install mysql-connector-python")
    cfg = st.session_state.get("mysql", {})
    if not cfg.get("user") or not cfg.get("database"):
        raise RuntimeError("Enter MySQL username and database name in the sidebar.")
    return mysql.connector.connect(**cfg, connection_timeout=5)

def mark():
    return "?" if db == "SQLite" else "%s"

def initialize():
    con = connect()
    cur = con.cursor()
    try:
        cur.execute(CREATE_SQLITE if db == "SQLite" else CREATE_MYSQL)
        con.commit()
        cur.execute("SELECT COUNT(*) FROM cricket_players")
        if cur.fetchone()[0] == 0:
            p = mark()
            cur.executemany(f"""INSERT INTO cricket_players
             (player_name,team,role,matches,runs,wickets,batting_average)
             VALUES ({p},{p},{p},{p},{p},{p},{p})""", SAMPLE)
            con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        cur.close()
        con.close()

def read(sql, params=()):
    con = connect()
    cur = con.cursor()
    try:
        cur.execute(sql, params)
        rows = cur.fetchall()
        cols = [x[0] for x in cur.description] if cur.description else []
        return pd.DataFrame(rows, columns=cols)
    finally:
        cur.close()
        con.close()

def change(sql, params=()):
    con = connect()
    cur = con.cursor()
    try:
        cur.execute(sql, params)
        result = (cur.rowcount, getattr(cur, "lastrowid", None))
        con.commit()
        return result
    except Exception:
        con.rollback()
        raise
    finally:
        cur.close()
        con.close()

if st.sidebar.button("Connect / Initialize", use_container_width=True):
    try:
        initialize()
        st.session_state["connected"] = True
        st.session_state.pop("connection_error", None)
    except Exception as e:
        st.session_state["connected"] = False
        st.session_state["connection_error"] = str(e)

if "connected" not in st.session_state:
    try:
        initialize()
        st.session_state["connected"] = True
    except Exception as e:
        st.session_state["connected"] = False
        st.session_state["connection_error"] = str(e)

if st.session_state["connected"]:
    st.sidebar.success(f"{db} connected")
else:
    st.sidebar.error("Not connected")
    st.sidebar.caption(st.session_state.get("connection_error", "Check database settings."))

page = st.sidebar.radio("Navigation", ["Dashboard","Create Player","View & Search","Update Player","Delete Player"])
st.title("🏏 Cricket Player Analytics")
st.caption("Cricket player records • Streamlit + Python DB-API")

if not st.session_state["connected"]:
    st.warning("Connect to your database from the sidebar. For MySQL, enter valid credentials.")
    st.stop()

try:
    df = read("SELECT * FROM cricket_players ORDER BY player_id")
except Exception as e:
    st.error(f"Database read failed: {e}")
    st.stop()

if page == "Dashboard":
    st.subheader("Performance overview")
    a,b,c,d = st.columns(4)
    a.metric("Total Players", len(df))
    b.metric("Total Runs", f"{int(df.runs.sum()):,}" if len(df) else 0)
    c.metric("Total Wickets", f"{int(df.wickets.sum()):,}" if len(df) else 0)
    d.metric("Teams", df.team.nunique() if len(df) else 0)
    x,y = st.columns(2)
    with x:
        st.markdown("#### Top run scorers")
        if len(df): st.bar_chart(df.nlargest(5,"runs").set_index("player_name")[["runs"]])
    with y:
        st.markdown("#### Players by role")
        if len(df): st.bar_chart(df.role.value_counts())
    st.markdown("#### All player records")
    st.dataframe(df, use_container_width=True, hide_index=True)

elif page == "Create Player":
    st.subheader("➕ Add player")
    with st.form("create_form"):
        x,y = st.columns(2)
        name = x.text_input("Player name")
        team = x.text_input("Team")
        role = x.selectbox("Role",["Batter","Bowler","All-rounder","Wicketkeeper"])
        matches = x.number_input("Matches",min_value=0,step=1)
        runs = y.number_input("Runs",min_value=0,step=1)
        wickets = y.number_input("Wickets",min_value=0,step=1)
        avg = y.number_input("Batting average",min_value=0.0,step=0.1)
        submitted = st.form_submit_button("Save player",type="primary")
    if submitted:
        if not name.strip() or not team.strip(): st.error("Name and team are required.")
        else:
            p=mark()
            try:
                _,newid=change(f"INSERT INTO cricket_players (player_name,team,role,matches,runs,wickets,batting_average) VALUES ({p},{p},{p},{p},{p},{p},{p})",(name.strip(),team.strip(),role,int(matches),int(runs),int(wickets),float(avg)))
                st.success(f"Player inserted. ID: {newid}")
                st.rerun()
            except Exception as e: st.error(f"Insert failed: {e}")

elif page == "View & Search":
    st.subheader("📋 Player records")
    kind=st.selectbox("Conditional filter",["All players","Team","Role"])
    val="All"
    if kind=="Team" and len(df): val=st.selectbox("Choose team",["All"]+sorted(df.team.unique().tolist()))
    if kind=="Role" and len(df): val=st.selectbox("Choose role",["All"]+sorted(df.role.unique().tolist()))
    term=st.text_input("Search player name")
    shown=df.copy()
    if kind=="Team" and val!="All": shown=shown[shown.team==val]
    if kind=="Role" and val!="All": shown=shown[shown.role==val]
    if term: shown=shown[shown.player_name.str.contains(term,case=False,na=False)]
    st.caption(f"{len(shown)} matching record(s)")
    if shown.empty: st.info("No matching players found.")
    else: st.dataframe(shown,use_container_width=True,hide_index=True)

elif page == "Update Player":
    st.subheader("✏️ Update player")
    if df.empty: st.info("No records available.")
    else:
        ids=df.player_id.astype(int).tolist()
        pid=st.selectbox("Select player",ids,format_func=lambda i:f"{i} — {df.loc[df.player_id==i,'player_name'].iloc[0]}")
        r=df[df.player_id==pid].iloc[0]
        with st.form("update_form"):
            x,y=st.columns(2)
            name=x.text_input("Player name",str(r.player_name))
            team=x.text_input("Team",str(r.team))
            roles=["Batter","Bowler","All-rounder","Wicketkeeper"]
            role=x.selectbox("Role",roles,index=roles.index(r.role) if r.role in roles else 0)
            matches=x.number_input("Matches",min_value=0,value=int(r.matches),step=1)
            runs=y.number_input("Runs",min_value=0,value=int(r.runs),step=1)
            wickets=y.number_input("Wickets",min_value=0,value=int(r.wickets),step=1)
            avg=y.number_input("Batting average",min_value=0.0,value=float(r.batting_average),step=0.1)
            submit=st.form_submit_button("Update player",type="primary")
        if submit:
            if not name.strip() or not team.strip(): st.error("Name and team are required.")
            else:
                p=mark()
                try:
                    n,_=change(f"UPDATE cricket_players SET player_name={p},team={p},role={p},matches={p},runs={p},wickets={p},batting_average={p} WHERE player_id={p}",(name.strip(),team.strip(),role,int(matches),int(runs),int(wickets),float(avg),int(pid)))
                    if n: st.success("Player updated."); st.rerun()
                    else: st.warning("No record was changed.")
                except Exception as e: st.error(f"Update failed: {e}")

elif page == "Delete Player":
    st.subheader("🗑️ Delete player")
    if df.empty: st.info("No records available.")
    else:
        ids=df.player_id.astype(int).tolist()
        pid=st.selectbox("Select player to delete",ids,format_func=lambda i:f"{i} — {df.loc[df.player_id==i,'player_name'].iloc[0]}")
        r=df[df.player_id==pid].iloc[0]
        st.warning(f"Selected: {r.player_name} ({r.team})")
        confirm=st.checkbox("I confirm this deletion.")
        if st.button("Delete selected player",type="primary",disabled=not confirm):
            p=mark()
            try:
                n,_=change(f"DELETE FROM cricket_players WHERE player_id={p}",(int(pid),))
                if n: st.success("Player deleted."); st.rerun()
                else: st.warning("Player ID not found.")
            except Exception as e: st.error(f"Delete failed: {e}")

st.divider()
st.caption("Cricket Player Analytics | Lab Exercise 10")
