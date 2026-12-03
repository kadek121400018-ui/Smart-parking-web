import os
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import firebase_admin
from firebase_admin import credentials, db

app = Flask(__name__)
app.secret_key = os.urandom(24)

cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred, {
    'databaseURL': 'https://web-parkir-balam-default-rtdb.firebaseio.com/'
})

ref_slots = db.reference('parking_slots')
ref_history = db.reference('parking_history')

ADMIN_USERS = {
    "admin": "admin123",
    "operator": "parkir2026",
    "supervisor": "super123"
}

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('logged_in'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    return redirect(url_for('user_dashboard'))

@app.route('/user')
def user_dashboard():
    return render_template('user_dashboard.html')

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        data = request.json or {}
        username = data.get('username')
        password = data.get('password')
        
        if username in ADMIN_USERS and ADMIN_USERS[username] == password:
            session['logged_in'] = True
            session['username'] = username
            return jsonify({'status': 'success', 'redirect': url_for('admin_dashboard')})
        
        return jsonify({'status': 'error', 'message': 'Username atau password salah'}), 401
    
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    return redirect(url_for('admin_login'))

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    return render_template('admin_dashboard.html')

@app.route('/admin/manajemen')
@login_required
def admin_manajemen():
    return render_template('admin_manajemen.html')

@app.route('/admin/riwayat')
@login_required
def admin_riwayat():
    return render_template('admin_riwayat.html')

@app.route('/api/parking-data')
def get_parking_data():
    try:
        slots_data = ref_slots.get() or {}
        total = len(slots_data)
        terisi = sum(1 for s in slots_data.values() if isinstance(s, dict) and s.get('status') == 'terisi')
        kosong = total - terisi
        hunian = f"{round((terisi / total * 100), 1)}%" if total > 0 else "0%"
        
        active_vehicles = []
        for slot_id, detail in slots_data.items():
            if isinstance(detail, dict) and detail.get('status') == 'terisi':
                active_vehicles.append({
                    'slot_id': slot_id,
                    'plat_nomor': detail.get('plat_nomor', '-'),
                    'waktu_masuk': detail.get('waktu_masuk', '-')
                })

        return jsonify({
            'status': 'success',
            'stats': {
                'total': total,
                'terisi': terisi,
                'kosong': kosong,
                'hunian': hunian
            },
            'slots': slots_data,
            'active_vehicles': active_vehicles
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/update-slot', methods=['POST'])
def update_slot():
    data = request.json or {}
    slot_id = data.get('slot_id')
    status = data.get('status')
    plat = data.get('plat_nomor', '')

    if not slot_id or not status:
        return jsonify({'error': 'Parameter tidak lengkap'}), 400

    waktu_masuk = datetime.now().strftime("%H:%M:%S") if status == 'terisi' else ''

    slot_ref = ref_slots.child(slot_id)
    slot_ref.update({
        'status': status,
        'plat_nomor': plat if status == 'terisi' else '',
        'waktu_masuk': waktu_masuk,
        'last_updated': db.ServerValue.TIMESTAMP
    })

    return jsonify({'message': 'Success'}), 200

if __name__ == '__main__':
    app.run(debug=True, port=5000)