from flask import Flask, render_template_string, request, redirect, url_for
import sqlite3
from datetime import datetime

app = Flask(__name__)
DB_FILE = "tagore_final_master.db"

live_assignments = {} 

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>TPS MIS Control Panel</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: 'Segoe UI', Arial, sans-serif; margin: 0; padding: 15px; background-color: #f4f6f9; }
        .container { max-width: 820px; background: white; padding: 25px; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.05); margin: 10px auto; }
        h2, h3 { color: #0d47a1; text-align: center; margin-bottom: 5px; }
        h3 { font-size: 13px; font-weight: 500; color: #1565c0; text-transform: uppercase; letter-spacing: 1px; }
        label { font-weight: 600; display: block; margin-top: 15px; color: #444; }
        select, button { width: 100%; padding: 11px; margin-top: 5px; border: 1px solid #ccc; border-radius: 6px; font-size: 14px; }
        button { background-color: #0d47a1; color: white; border: none; font-weight: bold; cursor: pointer; margin-top: 15px; }
        .period-card { background: #f9fbfd; border: 1px solid #e1e8ed; padding: 12px; border-radius: 8px; margin-top: 12px; }
        .period-header { font-weight: bold; color: #1565c0; border-bottom: 1px solid #e1e8ed; padding-bottom: 4px; }
        .badge-btn { display: inline-block; background: #e3f2fd; color: #0d47a1; border: 1px solid #bbdefb; padding: 4px 10px; border-radius: 4px; margin: 3px; font-size: 12px; font-weight: 500; text-decoration: none; }
        .remove-btn { background-color: #c62828; color: white; border: none; padding: 3px 8px; border-radius: 4px; font-size: 11px; cursor: pointer; margin-left: 10px; text-decoration: none;}
        
        .print-sheet { border: 2px dashed #0d47a1; background: #fff; padding: 25px; margin-top: 30px; border-radius: 8px; }
        .print-table { width: 100%; border-collapse: collapse; margin-top: 12px; }
        .print-table th, .print-table td { border: 1px solid #999; padding: 10px; text-align: left; font-size: 13px; }
        .print-table th { background-color: #f5f5f5; }
        .secondary-btn { display: block; background-color: #2e7d32; color: white; text-align: center; text-decoration: none; border-radius: 6px; padding: 12px; font-weight: bold; margin-top: 15px; border: none; width:100%; font-size:15px; cursor:pointer;}
        
        @media print {
            body * { visibility: hidden; }
            .print-sheet, .print-sheet * { visibility: visible; }
            .print-sheet { position: absolute; left: 0; top: 0; width: 100%; border: none; }
            .no-print { display: none !important; }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="no-print">
            <h2>🏫 TAGORE PUBLIC SCHOOL, NIMBI JODHAN</h2>
            <h3>Active Institutional Session Manager</h3>
            <hr style="border: 0; border-top: 1px solid #ddd;">
            
            <form method="POST" action="/setup_absence">
                <label>Select Week-Day Cluster:</label>
                <select name="current_day">
                    <option value="1-3" {% if current_day == "1-3" %}selected{% endif %}>Mon / Tue / Wed (Days 1-3)</option>
                    <option value="4-6" {% if current_day == "4-6" %}selected{% endif %}>Thu / Fri / Sat (Days 4-6)</option>
                </select>

                <label>Log Faculty Absence Incident:</label>
                <select name="absent_code">
                    {% for code, name in teacher_list %}
                    <option value="{{ code }}">[{{ code }}] {{ name }}</option>
                    {% endfor %}
                </select>
                <button type="submit">➕ Append Absentee to Active Board</button>
            </form>

            {% if current_absentees %}
                <h4 style="margin-top:25px; color:#0d47a1; border-bottom: 2px solid #0d47a1; padding-bottom:5px;">⚡ Active Arrangement Query Workspace</h4>
                {% for abs_code, periods in current_absentees.items() %}
                    <div style="background:#f1f5f9; padding:15px; border-radius:8px; margin-bottom:20px; border-left:5px solid #0d47a1;">
                        <strong>Absent Staff: {{ code_name_map[abs_code] }} [{{ abs_code }}]</strong>
                        <a href="/remove_absentee/{{ abs_code }}" class="remove-btn" style="float:right;">❌ Remove Teacher</a>
                        
                        {% for item in periods %}
                            <div class="period-card">
                                <div class="period-header">🕒 Period {{ item.period }} &mdash; Target Slot: {{ item.current_status }} (📍 {{ item.target_floor }})</div>
                                <div style="margin-top: 8px;">
                                    {% if item.assigned_teacher_name %}
                                        Current Coverage: <strong style="color:#2e7d32;">👤 {{ item.assigned_teacher_name }}</strong>
                                        <a href="/clear_slot/{{ abs_code }}/{{ item.period }}" class="remove-btn" style="background:#555;">膜 Reset Slot</a>
                                    {% else %}
                                        {% if 'FREE' not in item.current_status %}
                                            {% for sub_code, sub_name in item.tier1_subs %}
                                                <a href="/assign/{{ abs_code }}/{{ item.period }}/{{ sub_code }}/{{ sub_name }}" class="badge-btn">🟢 Same Floor: {{ sub_name }}</a>
                                            {% endfor %}
                                            {% for sub_code, sub_name in item.tier2_subs %}
                                                <a href="/assign/{{ abs_code }}/{{ item.period }}/{{ sub_code }}/{{ sub_name }}" class="badge-btn">⚪ Backup Float: {{ sub_name }}</a>
                                            {% endfor %}
                                        {% else %}
                                            <span style="color:#666; font-style:italic;">No cover required.</span>
                                        {% endif %}
                                    {% endif %}
                                </div>
                            </div>
                        {% endfor %}
                    </div>
                {% endfor %}
            {% endif %}
        </div>

        <div class="print-sheet">
            <center>
                <h2 style="margin:0; color:#000;">TAGORE PUBLIC SCHOOL</h2>
                <h5 style="margin:2px 0 15px 0; font-weight:500; text-transform:uppercase;">DAILY ARRANGEMENT REGISTER &mdash; {{ date_str }}</h5>
            </center>
            <table class="print-table">
                <thead>
                    <tr>
                        <th>Absent Staff</th>
                        <th>Period</th>
                        <th>Target Class Slot</th>
                        <th>Floor Location</th>
                        <th>Substitute Faculty Allocation</th>
                    </tr>
                </thead>
                <tbody>
                    {% set count = namespace(value=0) %}
                    {% for abs_code, periods in current_absentees.items() %}
                        {% for item in periods %}
                            {% if 'FREE' not in item.current_status %}
                            {% set count.value = count.value + 1 %}
                            <tr>
                                <td><strong>{{ code_name_map[abs_code] }}</strong></td>
                                <td>Period {{ item.period }}</td>
                                <td>{{ item.current_status }}</td>
                                <td>{{ item.target_floor }}</td>
                                <td>
                                    {% if item.assigned_teacher_name %}
                                        <strong>{{ item.assigned_teacher_name }}</strong>
                                    </td>
                                    {% else %}
                                        <span style="color:#888;">Pending Assignment...</span>
                                    {% endif %}
                            </tr>
                            {% endif %}
                        {% endfor %}
                    {% endfor %}
                    {% if count.value == 0 %}
                    <tr>
                        <td colspan="5" style="text-align:center; color:#777; font-style:italic;">No active substitute sessions registered on data logs. Log an absence event above.</td>
                    </tr>
                    {% endif %}
                </tbody>
            </table>
        </div>
        
        <button onclick="window.print()" class="secondary-btn no-print">🖨️ Print Daily Arrangement Memo</button>
    </div>
</body>
</html>
'''

@app.route("/", methods=["GET"])
def home():
    current_day = request.args.get("current_day", "1-3")
    connection = sqlite3.connect(DB_FILE)
    cursor = connection.cursor()
    cursor.execute("SELECT DISTINCT faculty_code, teacher_name FROM master_schedule ORDER BY teacher_name")
    teacher_list = cursor.fetchall()
    code_name_map = {row[0]: row[1] for row in teacher_list}
    
    current_absentees = {}
    for abs_code in live_assignments.keys():
        current_absentees[abs_code] = []
        for period in range(1, 9):
            cursor.execute('''
                SELECT status FROM master_schedule 
                WHERE faculty_code = ? AND period_num = ? AND (day_range = '1-6' OR day_range = ?)
            ''', (abs_code, period, current_day))
            status_row = cursor.fetchone()
            current_status = status_row[0] if status_row else "FREE"
            
            target_floor = "Unmapped"
            tier1_subs, tier2_subs = [], []
            assigned_teacher_name = live_assignments[abs_code][period].get('sub_name')
            
            if 'FREE' not in current_status.upper():
                cursor.execute("SELECT floor_name FROM class_floors WHERE class_section = ?", (current_status,))
                floor_row = cursor.fetchone()
                target_floor = floor_row[0] if floor_row else "4th Floor"
                
                cursor.execute('''
                    SELECT DISTINCT faculty_code, teacher_name FROM master_schedule 
                    WHERE period_num = ? AND (day_range = '1-6' OR day_range = ?)
                    AND status = 'FREE' AND faculty_code NOT IN ({}) ORDER BY teacher_name
                '''.format(','.join(f"'{k}'" for k in live_assignments.keys())), (period, current_day))
                all_free = cursor.fetchall()
                
                for sub_code, sub_name in all_free:
                    if any(sub_code in live_assignments[k][p].values() for k in live_assignments for p in range(1,9)):
                        continue
                    if "COORDINATOR" in sub_name.upper() or "PTI" in sub_name.upper() or "MRS RASHMI" in sub_name.upper():
                        tier2_subs.append((sub_code, sub_name))
                    else:
                        cursor.execute('''
                            SELECT COUNT(*) FROM master_schedule m
                            JOIN class_floors f ON m.status = f.class_section
                            WHERE m.faculty_code = ? AND f.floor_name = ?
                        ''', (sub_code, target_floor))
                        if cursor.fetchone()[0] > 0:
                            tier1_subs.append((sub_code, sub_name))
                        else:
                            tier2_subs.append((sub_code, sub_name))
                            
            current_absentees[abs_code].append({
                'period': period, 'current_status': current_status, 'target_floor': target_floor,
                'tier1_subs': tier1_subs, 'tier2_subs': tier2_subs, 'assigned_teacher_name': assigned_teacher_name
            })
    connection.close()
    date_str = datetime.now().strftime("%d-%B-%Y")
    return render_template_string(HTML_TEMPLATE, teacher_list=teacher_list, code_name_map=code_name_map, current_day=current_day, current_absentees=current_absentees, date_str=date_str)

@app.route("/setup_absence", methods=["POST"])
def setup_absence():
    absent_code = request.form.get("absent_code")
    current_day = request.form.get("current_day")
    if absent_code not in live_assignments:
        live_assignments[absent_code] = {p: {'sub_code': None, 'sub_name': None} for p in range(1, 9)}
    return redirect(url_for('home', current_day=current_day))

@app.route("/assign/<absent_code>/<int:period>/<sub_code>/<sub_name>")
def assign_slot(absent_code, period, sub_code, sub_name):
    if absent_code in live_assignments and period in live_assignments[absent_code]:
        live_assignments[absent_code][period] = {'sub_code': sub_code, 'sub_name': sub_name}
    return redirect(url_for('home'))

@app.route("/clear_slot/<absent_code>/<int:period>")
def clear_slot(absent_code, period):
    if absent_code in live_assignments and period in live_assignments[absent_code]:
        live_assignments[absent_code][period] = {'sub_code': None, 'sub_name': None}
    return redirect(url_for('home'))

@app.route("/remove_absentee/<absent_code>")
def remove_absentee(absent_code):
    if absent_code in live_assignments:
        del live_assignments[absent_code]
    return redirect(url_for('home'))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
