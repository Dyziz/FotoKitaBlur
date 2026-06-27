# FotoKitaBlur

Program webcam Python yang otomatis memberi efek blur ketika mendeteksi jari terbuka dari tangan di kamera.

Project ini dibuat untuk tren foto/video bareng teman. Output-nya bersih: tidak ada garis tracking dan tidak ada teks di layar.

## Isi Repo

```txt
FotoKitaBlur/
├─ foto_kita_blur.py       # File utama program
├─ requirements.txt        # Library Python yang dibutuhkan
├─ download_model.ps1      # Script download model MediaPipe untuk Windows
├─ run.bat                 # Shortcut menjalankan program di Windows
├─ .gitignore              # File yang tidak perlu masuk GitHub
├─ LICENSE                 # Lisensi MIT
└─ README.md               # Panduan penggunaan
```

## Cara Install

Pastikan Python sudah terpasang, lalu install library:

```bash
pip install -r requirements.txt
```

## Download Model

Program membutuhkan file `hand_landmarker.task`.

Di PowerShell, jalankan:

```powershell
./download_model.ps1
```

Atau manual:

```powershell
Invoke-WebRequest -Uri "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task" -OutFile "hand_landmarker.task"
```

Pastikan file `hand_landmarker.task` berada di folder yang sama dengan `foto_kita_blur.py`.

## Cara Menjalankan

```bash
python foto_kita_blur.py
```

Keluar dari program:

```txt
Tekan ESC
```

## Setting yang Boleh Diubah

Ubah bagian `CONFIG - BAGIAN YANG BOLEH DIUBAH` di atas file `foto_kita_blur.py`.

### Kamera

Kalau kamera tidak terbuka, ganti:

```python
CAMERA_INDEX = 0
```

menjadi:

```python
CAMERA_INDEX = 1
```

### Resolusi

Default repo:

```python
WIDTH = 1280
HEIGHT = 720
```

Catatan: `WIDTH` dan `HEIGHT` bukan selalu kualitas asli kamera. Kalau webcam hanya mendukung resolusi rendah, gambar tetap bisa dibesarkan, tapi hasilnya hanya upscale. Semakin besar resolusi, semakin berat prosesnya.

### Rekomendasi Spek

Laptop kentang / webcam biasa:

```python
WIDTH = 960
HEIGHT = 540
NUM_HANDS = 2
HISTORY_LENGTH = 3
TRIGGER_FRAME_COUNT = 1
CURRENT_FINGER_TOLERANCE = 9
```

Laptop normal:

```python
WIDTH = 1280
HEIGHT = 720
NUM_HANDS = 2
HISTORY_LENGTH = 4
TRIGGER_FRAME_COUNT = 2
CURRENT_FINGER_TOLERANCE = 9
```

Laptop kuat / kamera bagus:

```python
WIDTH = 1920
HEIGHT = 1080
NUM_HANDS = 4
HISTORY_LENGTH = 4
TRIGGER_FRAME_COUNT = 2
CURRENT_FINGER_TOLERANCE = 9
```

## Penjelasan Config

`WIDTH` dan `HEIGHT` mengatur ukuran output video.

`CAMERA_INDEX` mengatur kamera yang dipakai. Biasanya `0`, tapi beberapa laptop/webcam eksternal memakai `1`.

`NUM_HANDS` mengatur jumlah tangan maksimal yang dideteksi. Gunakan `2` untuk satu orang dan `4` untuk rame-rame.

`HISTORY_LENGTH` mengatur berapa frame terakhir yang disimpan untuk membantu stabilitas.

`TRIGGER_FRAME_COUNT` mengatur berapa kali kondisi jari harus terbaca sebelum efek blur aktif. Nilai kecil membuat blur lebih responsif, tapi bisa lebih mudah kedip.

`CURRENT_FINGER_TOLERANCE` memberi toleransi kalau jempol kadang tidak terbaca. Nilai `9` berarti efek masih aktif saat jari sempat terbaca 9.

## Troubleshooting

### Program berat atau frame drop

Turunkan resolusi:

```python
WIDTH = 960
HEIGHT = 540
```

Turunkan jumlah tangan:

```python
NUM_HANDS = 2
```

### Blur telat

Ubah:

```python
TRIGGER_FRAME_COUNT = 1
HISTORY_LENGTH = 3
```

### Blur kedip-kedip

Ubah:

```python
TRIGGER_FRAME_COUNT = 2
HISTORY_LENGTH = 5
```

### Jempol sering tidak terbaca

Coba buka jempol lebih lebar, hadapkan telapak ke kamera, dan pastikan cahaya cukup. Kalau tangan terlalu miring atau jempol kepotong frame, deteksi bisa turun ke 8 atau 9.

## Catatan GitHub

File `hand_landmarker.task` tidak wajib dimasukkan ke GitHub karena bisa di-download lewat `download_model.ps1`. Repo jadi lebih ringan dan bersih.
