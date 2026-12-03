import cv2
import os
import time
import base64
import firebase_admin
from firebase_admin import credentials, db

# 1. Inisialisasi Firebase (Ganti URL_FIREBASE_ANDA sesuai database Anda)
if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred, {
        'databaseURL': 'https://web-parkir-balam-default-rtdb.firebaseio.com/'
    })

def buka_webcam_jete():
    # Menggunakan backend default Windows (tanpa CAP_DSHOW) agar auto-exposure jalan normal
    urutan_indeks = [1, 2, 3, 0]
    for idx in urutan_indeks:
        cap = cv2.VideoCapture(idx)
        if cap.isOpened():
            # Beri waktu sensor kamera menyala & buang 15 frame pertama agar pencahayaan otomatis menyesuaikan
            ret, frame = False, None
            for _ in range(15):
                ret, frame = cap.read()
                time.sleep(0.05)

            # Pastikan frame valid dan tidak hitam pekat (nilai rata-rata kecerahan piksel > 5)
            if ret and frame is not None and frame.mean() > 5:
                print(f"Webcam JETE berhasil dibuka dengan gambar normal pada indeks: {idx}")
                return cap
        cap.release()
    return None

cap = buka_webcam_jete()
if cap is None:
    print("ERROR: Gambar kamera masih gelap atau webcam JETE tidak terdeteksi! Cek penutup lensa / kabel USB.")
    exit()

last_upload = 0
print("Webcam aktif: Mengirim siaran bersih ke Web & menyuplai frame ke YOLO...")

try:
    while True:
        ret, frame = cap.read()
        if not ret or frame is None:
            time.sleep(0.05)
            continue

        # 2. Simpan frame bersih secara aman (atomic write) untuk dibaca main_detect.py
        cv2.imwrite("temp_frame.jpg", frame)
        os.replace("temp_frame.jpg", "shared_frame.jpg")

        # 3. Kirim tampilan kamera bersih (tanpa kotak YOLO) ke Firebase setiap 1 detik
        if time.time() - last_upload >= 1.0:
            last_upload = time.time()
            clean_small = cv2.resize(frame, (640, 360))
            _, buffer = cv2.imencode('.jpg', clean_small, [cv2.IMWRITE_JPEG_QUALITY, 65])
            b64_str = base64.b64encode(buffer).decode('utf-8')

            try:
                db.reference('camera_feed').set({
                    'image': f"data:image/jpeg;base64,{b64_str}",
                    'updated_at': int(time.time())
                })
            except Exception as e:
                print(f"Gagal mengirim frame ke Firebase: {e}")

        # Preview lokal di laptop (tekan 'q' untuk berhenti)
        cv2.imshow("Live Kamera JETE (Clean Feed)", cv2.resize(frame, (640, 360)))
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
finally:
    cap.release()
    cv2.destroyAllWindows()