import cv2
import mediapipe as mp
import math
import time
import os
from collections import deque

MODEL_PATH = "hand_landmarker.task"

# =========================
# CONFIG YANG BOLEH DIUBAH BUAT NGATUR SPEK LAPTOP
# btw yg bingung keluar dr program cuma tekan esc aja lol
# =========================

# Resolusi output program.
# 1280x720 adalah default paling aman dan universal.
# Catatan: ini bukan selalu kualitas asli kamera.
# Kalau kamera cuma support resolusi rendah, gambar akan di-resize/upscale.
# Makin besar resolusi = makin berat buat laptop.
# kesimpulannya gw meski rog zephyrus tp gw ttp pake default krn lbh smooth ama sesuai scale gw lol
WIDTH = 1280
HEIGHT = 720

# Kalau kamera tidak kebuka, coba ganti 0 jadi 1
CAMERA_INDEX = 0

# Jumlah tangan maksimal yang dideteksi
# 2 = satu orang
# 4 = rame-rame
# tapi gk ngaruh seh selama gw testing jadi ya bisa default 2
NUM_HANDS = 2

# Respons blur
# Makin kecil makin cepat, tapi ada chance kedip2
HISTORY_LENGTH = 4
TRIGGER_FRAME_COUNT = 2

# Toleransi jari, 9 biar jempol miss dikit masih aman
CURRENT_FINGER_TOLERANCE = 9

# =========================
# BATAS CONFIG - BAGIAN BAWAH INI SEBAIKNYA JANGAN DIUBAH
# =========================

if not os.path.exists(MODEL_PATH):
    print("File hand_landmarker.task belum ada di folder ini.")
    exit()

BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
VisionRunningMode = mp.tasks.vision.RunningMode


def jarak(a, b):
    return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2)


def sudut(a, b, c):
    """
    Menghitung sudut ABC.
    b adalah titik tengah/sendi.
    """
    ba = (a.x - b.x, a.y - b.y)
    bc = (c.x - b.x, c.y - b.y)

    dot = ba[0] * bc[0] + ba[1] * bc[1]
    mag_ba = math.sqrt(ba[0] ** 2 + ba[1] ** 2)
    mag_bc = math.sqrt(bc[0] ** 2 + bc[1] ** 2)

    if mag_ba * mag_bc == 0:
        return 0

    cos_angle = dot / (mag_ba * mag_bc)
    cos_angle = max(-1, min(1, cos_angle))

    return math.degrees(math.acos(cos_angle))


def finger_open(lm, mcp, pip, dip, tip, palm_size):
    """
    Untuk telunjuk, tengah, manis, kelingking.
    Lebih stabil karena cek:
    1. ruas jari lurus
    2. ujung jari lebih jauh dari wrist daripada sendi tengahnya
    """
    wrist = lm[0]

    angle_pip = sudut(lm[mcp], lm[pip], lm[dip])
    angle_dip = sudut(lm[pip], lm[dip], lm[tip])

    tip_far = jarak(lm[tip], wrist) > jarak(lm[pip], wrist) + palm_size * 0.12
    straight = angle_pip > 145 and angle_dip > 140

    return straight and tip_far


def thumb_open(lm, palm_size):
    """
    note :
    jempol sering bug jadi gk cuma cek buka2an both jempol tapi juga :
    1. ruas jempol cukup lurus
    2. ujung jempol menjauh dari area telapak / pangkal telunjuk
    """
    wrist = lm[0]
    thumb_cmc = lm[1]
    thumb_mcp = lm[2]
    thumb_ip = lm[3]
    thumb_tip = lm[4]

    index_mcp = lm[5]
    middle_mcp = lm[9]

    palm_center_x = (wrist.x + index_mcp.x + middle_mcp.x + lm[17].x) / 4
    palm_center_y = (wrist.y + index_mcp.y + middle_mcp.y + lm[17].y) / 4

    class Point:
        pass

    palm_center = Point()
    palm_center.x = palm_center_x
    palm_center.y = palm_center_y

    angle_mcp = sudut(thumb_cmc, thumb_mcp, thumb_ip)
    angle_ip = sudut(thumb_mcp, thumb_ip, thumb_tip)

    thumb_straight = angle_mcp > 125 and angle_ip > 135

    far_from_index = jarak(thumb_tip, index_mcp) > palm_size * 0.55
    far_from_palm = jarak(thumb_tip, palm_center) > jarak(thumb_ip, palm_center) + palm_size * 0.08
    far_from_wrist = jarak(thumb_tip, wrist) > jarak(thumb_mcp, wrist) + palm_size * 0.05

    return thumb_straight and (far_from_index or far_from_palm or far_from_wrist)



def hitung_jari_terbuka(lm):
    palm_size = max(
        jarak(lm[0], lm[9]),
        jarak(lm[5], lm[17]),
        0.01
    )

    total = 0

    # Telunjuk
    if finger_open(lm, 5, 6, 7, 8, palm_size):
        total += 1

    # Tengah
    if finger_open(lm, 9, 10, 11, 12, palm_size):
        total += 1

    # Manis
    if finger_open(lm, 13, 14, 15, 16, palm_size):
        total += 1

    # Kelingking
    if finger_open(lm, 17, 18, 19, 20, palm_size):
        total += 1

    # Jempol
    if thumb_open(lm, palm_size):
        total += 1

    return total


def make_vignette(w, h):
    kernel_x = cv2.getGaussianKernel(w, w / 2)
    kernel_y = cv2.getGaussianKernel(h, h / 2)
    vignette = kernel_y @ kernel_x.T
    vignette = vignette / vignette.max()
    vignette = 0.78 + 0.22 * vignette
    return vignette.astype("float32")


def cinematic_blur(frame, vignette):
    h, w = frame.shape[:2]

    # Downscale dulu biar blur jauh lebih ringan
    small = cv2.resize(frame, (w // 4, h // 4), interpolation=cv2.INTER_LINEAR)

    # Blur di ukuran kecil
    small_blur = cv2.GaussianBlur(small, (31, 31), 0)

    # Balikin ke ukuran asli
    blur = cv2.resize(small_blur, (w, h), interpolation=cv2.INTER_LINEAR)

    # Soft glow ringan
    glow_small = cv2.resize(frame, (w // 6, h // 6), interpolation=cv2.INTER_LINEAR)
    glow_small = cv2.GaussianBlur(glow_small, (17, 17), 0)
    glow = cv2.resize(glow_small, (w, h), interpolation=cv2.INTER_LINEAR)

    result = cv2.addWeighted(blur, 0.88, glow, 0.12, 0)

    # Vignette sudah diprecompute, bukan dihitung ulang tiap frame
    result = (result.astype("float32") * vignette[:, :, None]).clip(0, 255)

    return result.astype("uint8")


options = HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=MODEL_PATH),
    running_mode=VisionRunningMode.VIDEO,
    num_hands=NUM_HANDS,
    min_hand_detection_confidence=0.55,
    min_hand_presence_confidence=0.55,
    min_tracking_confidence=0.55
)

# CAP_DSHOW biasanya lebih enak di Windows
cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)

if not cap.isOpened():
    print("Kamera gagal dibuka. Coba ubah CAMERA_INDEX di bagian CONFIG dan line 25.")
    exit()

# Naikin kualitas kamera
cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
cap.set(cv2.CAP_PROP_FPS, 30)
cap.set(cv2.CAP_PROP_AUTOFOCUS, 1)

last_timestamp = 0

history = deque(maxlen=HISTORY_LENGTH)
VIGNETTE = make_vignette(WIDTH, HEIGHT)

with HandLandmarker.create_from_options(options) as landmarker:
    while True:
        ret, frame = cap.read()

        if not ret:
            break

        frame = cv2.flip(frame, 1)

        frame = cv2.resize(frame, (WIDTH, HEIGHT))

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        timestamp_ms = int(time.time() * 1000)
        if timestamp_ms <= last_timestamp:
            timestamp_ms = last_timestamp + 1
        last_timestamp = timestamp_ms

        result = landmarker.detect_for_video(mp_image, timestamp_ms)

        total_jari = 0

        if result.hand_landmarks:
            for hand_landmarks in result.hand_landmarks:
                total_jari += hitung_jari_terbuka(hand_landmarks)

        history.append(total_jari)

        jumlah_frame_10 = sum(1 for x in history if x >= CURRENT_FINGER_TOLERANCE)

        if jumlah_frame_10 >= TRIGGER_FRAME_COUNT and total_jari >= CURRENT_FINGER_TOLERANCE:
            output = cinematic_blur(frame, VIGNETTE)
        else:
            output = frame

        cv2.imshow("FotoKitaBlur", output)

        key = cv2.waitKey(1) & 0xFF
        if key == 27:
            break

cap.release()
cv2.destroyAllWindows()

"""
note dari dizy:

ini kode ruwet dan thx to "helper" that i got
i had no fucking clue kyk benerin contrast, vignette, atau apalah intinya,
pokok selamat make tren foto kita blur ini wok

"""