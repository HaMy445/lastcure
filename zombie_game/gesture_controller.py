import cv2
import mediapipe as mp
import time
from settings import CONFIDENCE_THRESHOLD

class GestureController:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        # Initialize MediaPipe Hands model
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=CONFIDENCE_THRESHOLD,
            min_tracking_confidence=CONFIDENCE_THRESHOLD
        )
        self.mp_draw = mp.solutions.drawing_utils
        
        # Tip IDs for Index, Middle, Ring, Pinky
        self.tip_ids = [8, 12, 16, 20]

    def get_gesture(self, img):
        """
        Phân tích frame ảnh và trả về cử chỉ nhận diện được, cùng với ảnh đã vẽ hand landmarks.
        """
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        results = self.hands.process(img_rgb)
        gesture = "NONE"
        hand_center = None
        
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                # Vẽ các điểm khớp trên tay
                self.mp_draw.draw_landmarks(img, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)
                
                lmList = []
                h, w, c = img.shape
                for id, lm in enumerate(hand_landmarks.landmark):
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    lmList.append([id, cx, cy])
                    
                if len(lmList) == 21:
                    import math
                    fingers = []
                    
                    # Kiểm tra 4 ngón (Index, Middle, Ring, Pinky) xem có duỗi thẳng không
                    # So sánh khoảng cách từ ngón tới gốc bàn tay (wrist 0) thay vì trục y để thoải mái xoay tay
                    for id in range(4):
                        tip_id = self.tip_ids[id]
                        pip_id = tip_id - 2
                        
                        dist_tip = math.hypot(lmList[tip_id][1] - lmList[0][1], lmList[tip_id][2] - lmList[0][2])
                        dist_pip = math.hypot(lmList[pip_id][1] - lmList[0][1], lmList[pip_id][2] - lmList[0][2])
                        
                        if dist_tip > dist_pip:
                            fingers.append(1) # Giơ lên
                        else:
                            fingers.append(0) # Gập lại
                            
                    total_fingers = sum(fingers)
                    
                    # Logic nhận diện các cử chỉ
                    
                    # THUMBS_UP: 4 ngón gập, ngón cái chĩa lên
                    # Điều kiện ngón cái chĩa lên: đầu ngón cái (4) cao hơn khớp dưới (3) và cao hơn mấu ngón trỏ (5)
                    thumb_up = (lmList[4][2] < lmList[3][2]) and (lmList[4][2] < lmList[5][2])
                    
                    if fingers == [1, 1, 0, 0] and thumb_up:
                        # Shotgun hand sign: thumb up + index/middle extended
                        gesture = "SHOTGUN_SHOOT"
                    elif fingers == [1, 0, 0, 0] and thumb_up:
                        gesture = "FINGER_GUN"   # Bắn (ngón trỏ + ngón cái giơ, kiểu bắn súng)
                    elif fingers == [1, 1, 0, 0]:
                        gesture = "TWO_FINGERS"  # Đổi sang súng số 2
                    elif fingers == [1, 0, 0, 0] and not thumb_up:
                        gesture = "ONE_FINGER"   # Đổi sang súng số 1
                    elif total_fingers == 0:
                        gesture = "FIST"         # Nạp đạn
                        
                    # Lấy vị trí nhắm bắn (ví dụ dùng gốc ngón giữa - mốc số 9)
                    hand_center = (lmList[9][1] / w, lmList[9][2] / h)  # Lưu dạng tỉ lệ 0.0 -> 1.0 (chuẩn hóa trên camera)
                    
        return img, gesture, hand_center

# Code test độc lập
if __name__ == "__main__":
    cap = cv2.VideoCapture(0)
    controller = GestureController()
    pTime = 0
    
    print("Khởi động camera test Gesture Controller...")
    print("Nhấn 'ESC' để thoát.")
    
    while True:
        success, img = cap.read()
        if not success:
            print("Không thể đọc từ camera.")
            break
            
        # Lật ảnh để như soi gương
        img = cv2.flip(img, 1)
        
        # Nhận diện
        img, gesture, center = controller.get_gesture(img)
        
        if center:
            cx, cy = int(center[0] * img.shape[1]), int(center[1] * img.shape[0])
            cv2.circle(img, (cx, cy), 10, (255, 0, 255), cv2.FILLED)
        
        # Tính FPS
        cTime = time.time()
        fps = 1 / (cTime - pTime) if pTime != 0 else 0
        pTime = cTime
        
        # Hiển thị thông tin lên màn hình
        cv2.putText(img, f'FPS: {int(fps)}', (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)
        
        # Đổi màu text gesture tùy theo kết quả
        color = (0, 0, 255) # Đỏ
        if gesture != "NONE":
            color = (0, 255, 0) # Xanh lá
            
        cv2.putText(img, f'Gesture: {gesture}', (20, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.5, color, 3)
        
        cv2.imshow("Z-Hand Survival: Gesture Test", img)
        
        # ESC để thoát
        if cv2.waitKey(1) & 0xFF == 27:
            break
            
    cap.release()
    cv2.destroyAllWindows()
