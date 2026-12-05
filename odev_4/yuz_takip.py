import cv2
import time
import os
import urllib.request
from collections import deque

# 1. OpenCV 5 ile uyumlu YuNet yüz tespit modelini otomatik indiriyoruz
model_url = "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
model_path = "face_detection_yunet_2023mar.onnx"

if not os.path.exists(model_path):
    print("Yuz tespit modeli indiriliyor...")
    try:
        urllib.request.urlretrieve(model_url, model_path)
        print("İndirme tamamlandı.")
    except Exception as e:
        print(f"İndirme başarısız: {e}. Lütfen internet bağlantınızı kontrol edin.")
        exit()

# 2. Kamerayı başlatıyoruz
cap = cv2.VideoCapture(0)
success, sample_frame = cap.read()
if not success:
    print("Kameradan görüntü alınamadı!")
    exit()

h_init, w_init, _ = sample_frame.shape

# 3. OpenCV 5 yerleşik yüz tespit dedektörünü oluşturuyoruz
detector = cv2.FaceDetectorYN.create(
    model=model_path,
    config="",
    input_size=(w_init, h_init),
    score_threshold=0.7,
    nms_threshold=0.3,
    top_k=5000
)

# Son 60 merkez koordinatını saklayacak kuyruk ve sayaç başlangıcı
center_points = deque(maxlen=60)
start_time = None

while True:
    success, image = cap.read()
    if not success:
        break

    # Görüntüyü aynalıyoruz ve boyutlarını güncelliyoruz
    image = cv2.flip(image, 1)
    height, width, _ = image.shape
    detector.setInputSize((width, height))

    # Yüz tespiti yapıyoruz
    _, faces = detector.detect(image)

    if faces is not None and len(faces) > 0:
        # En büyük alana sahip yüzü seçiyoruz (ilk 4 değer: x, y, w, h)
        best_face = max(faces, key=lambda f: f[2] * f[3])
        x, y, w, h = int(best_face[0]), int(best_face[1]), int(best_face[2]), int(best_face[3])

        # Yüzün etrafına yeşil bounding box çiziyoruz
        cv2.rectangle(image, (x, y), (x + w, y + h), (0, 255, 0), 2)

        # Merkez koordinatlarını hesaplayıp listeye ekliyoruz
        center_x = x + w // 2
        center_y = y + h // 2
        center_points.append((center_x, center_y))

        # Sol üst köşeye merkez koordinatlarını yazdırıyoruz
        cv2.putText(image, f"Merkez: ({center_x}, {center_y})", (15, 35),
                    cv2.FONT_HERSHEY_COMPLEX, 0.8, (0, 255, 0), 2)

        # Yüz ilk görüldüğünde sayacı başlatıyoruz
        if start_time is None:
            start_time = time.time()
        elapsed_time = time.time() - start_time

        # Sağ üst köşeye geçen süreyi yazdırıyoruz
        cv2.putText(image, f"Sure: {elapsed_time:.1f} sn", (width - 220, 35),
                    cv2.FONT_HERSHEY_COMPLEX, 0.8, (255, 255, 0), 2)
    else:
        # Yüz kaybolduğunda sayacı ve hareket izini sıfırlıyoruz
        start_time = None
        center_points.clear()
        cv2.putText(image, "Sure: 0.0 sn", (width - 220, 35),
                    cv2.FONT_HERSHEY_COMPLEX, 0.8, (0, 0, 255), 2)

    # Son 60 merkez noktasını birleştirerek hareket izini çiziyoruz
    for i in range(1, len(center_points)):
        cv2.line(image, center_points[i - 1], center_points[i], (0, 0, 255), 2)

    cv2.imshow("YODA IHA - Yuz Takip", image)

    # 'q' tuşuna basınca çıkış yapıyoruz
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()