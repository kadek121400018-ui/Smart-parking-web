import os
from functools import wraps
from flask import Flask, render_template, jsonify, request, redirect, url_for, session
import firebase_admin
from firebase_admin import credentials, db

app = Flask(__name__)
# Secret key wajib ada untuk manajemen sesi (session) login admin
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "kunci-rahasia-smart-parking-2026")

# Kredensial login admin (dapat diubah sesuai kebutuhan atau via Environment Variable)
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

# 1. Inisialisasi Firebase Realtime Database
if not firebase_admin._apps:
    cred_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "serviceAccountKey.json")
    cred = credentials.Certificate(cred_path)
    firebase_admin.initialize_app(cred, {
        'databaseURL': 'https://NAMA-PROJECT-ANDA-default-rtdb.firebaseio.com/'
    })


# Decorator untuk melindungi halaman khusus admin
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function


# ================= HALAMAN UTAMA (USER) =================

@app.route('/')
def index():
    return render_template('user_dashboard.html')


# ================= AUTENTIKASI & HALAMAN ADMIN =================

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if session.get('admin_logged_in'):
        return redirect(url_for('admin_dashboard'))

    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            error = "Username atau password salah!"

    return render_template('admin_login.html', error=error)


@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    return render_template('admin_dashboard.html')


@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('index'))


# ================= API DATA SLOT & KAMERA LIVE =================

@app.route('/api/parking-data')
def get_parking_data():
    try:
        slots_data = db.reference('parking_slots').get() or {}
        total = len(slots_data)
        terisi = sum(1 for s in slots_data.values() if isinstance(s, dict) and s.get('status') == 'terisi')
        kosong = total - terisi

        return jsonify({
            'status': 'success',
            'stats': {
                'total': total,
                'kosong': kosong,
                'terisi': terisi
            },
            'slots': slots_data
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/camera-feed')
def get_camera_feed():
    try:
        image_data = db.reference('camera_feed/image').get()
        if image_data:
            return jsonify({'status': 'success', 'image': image_data})
        return jsonify({'status': 'empty', 'image': None})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


# API opsional bagi admin untuk mengubah status slot secara manual dari dashboard admin
@app.route('/api/update-slot', methods=['POST'])
@admin_required
def update_slot():
    try:
        data = request.get_json()
        slot_id = data.get('slot_id')
        new_status = data.get('status')

        if not slot_id or new_status not in ['kosong', 'terisi']:
            return jsonify({'status': 'error', 'message': 'Data slot tidak valid'}), 400

        db.reference(f'parking_slots/{slot_id}').update({'status': new_status})
        return jsonify({'status': 'success', 'slot_id': slot_id, 'new_status': new_status})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True)