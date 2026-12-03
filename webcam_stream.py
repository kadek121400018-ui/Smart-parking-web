import cv2
import os
import time
import base64
import firebase_admin
from firebase_admin import credentials, db

# 1. Inisialisasi Firebase
if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred, {
        'databaseURL': 'https://web-parkir-balam-default-rtdb.firebaseio.com/'
    })

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

last_upload = 0
print("Webcam aktif: Mengirim siaran bersih ke Web & menyuplai frame ke YOLO...")

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            time.sleep(0.05)
            continue

        # 2. Simpan frame mentah secara aman (atomic write) untuk dibaca main_detect.py
        cv2.imwrite("temp_frame.jpg", frame)
        os.replace("temp_frame.jpg", "shared_frame.jpg")

        # 3. Kirim tampilan kamera bersih ke Firebase setiap 1 detik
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
        cv2.imshow("Live Kamera (Clean Feed)", cv2.resize(frame, (640, 360)))
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
finally:
    cap.release()
    cv2.destroyAllWindows()