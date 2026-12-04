CRICKET PLAYER ANALYTICS DASHBOARD

WINDOWS SETUP
1. Extract this folder.
2. Open PowerShell in the extracted folder.
3. Install dependencies:
   py -m pip install -r requirements.txt
4. Run:
   py -m streamlit run app.py
5. Open http://localhost:8501 in your browser.

SQLITE
Choose SQLite in the sidebar and click Connect / Initialize. The app creates cricket_players.db next to app.py. It seeds sample players only if the table is empty.
To reuse your Lab 9 database, copy your existing cricket_players.db into this folder (replace the starter DB only if you want your own data).

MYSQL
Start MySQL Server. Ensure the database from Lab 9 exists (default: cricket_analysis). Select MySQL in the sidebar and enter host, port, username, password and database. Click Connect / Initialize.
If required, create it once in MySQL:
CREATE DATABASE cricket_analysis;

The expected table is cricket_players with columns:
player_id, player_name, team, role, matches, runs, wickets, batting_average.

Features: dashboard KPIs/charts, create, view/search/filter, update and confirmed delete.
Queries use parameters (? for SQLite and %s for MySQL). Connections and cursors are closed; changes are committed and failures rolled back.

Note: the notebook/app sample statistics are illustrative training data. For public deployment, use secure secrets and a hosted database; do not publish passwords.
