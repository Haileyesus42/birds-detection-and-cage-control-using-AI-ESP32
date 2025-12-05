import cv2
import numpy as np
from ultralytics import YOLO
import serial
import serial.tools.list_ports
import time
import threading

# ---------------- CONFIG -----------------
model_path = "../models/birds_class.pt"

bird_classes = [
    "Common_Tailorbird", "Cattle_Egret", "Indian_Spot_Billed_Duck",
    "Common_Myna", "House_Sparrow", "parrot"
]

PET_BIRD_CLASSES = [0, 1, 3, 4, 5] 

# Detection settings
CONFIDENCE_THRESHOLD = 0.65  # Minimum confidence for detection
MIN_CONSECUTIVE_FRAMES = 10  # Minimum frames with pet bird before triggering door
DOOR_OPEN_DURATION = 7       # seconds
COOLDOWN_PERIOD = 30         # seconds between door openings

# -------- Serial Communication --------
def setup_serial():
    ports = list(serial.tools.list_ports.comports())
    for p in ports:
        if "USB" in p.description or "FT232" in p.description:
            try:
                ser = serial.Serial(p.device, 115200, timeout=2)
                time.sleep(2)
                ser.reset_input_buffer()
                print(f"Connected to Arduino on {p.device}")
                return ser
            except Exception as e:
                print(f"Failed {p.device}: {e}")
    print("No Arduino found - running in simulation mode")
    return None

ser = setup_serial()

def open_door():
    if ser and ser.is_open:
        try:
            ser.reset_input_buffer()
            ser.write(b'OPEN_DOOR\n')
            print("Sent OPEN_DOOR command to Arduino")
            return True
        except Exception as e:
            print(f"Serial error: {e}")
    return False

# -------- Load model --------
print("Loading YOLO model...")
model = YOLO(model_path)
print("Model loaded")

# -------- Webcam processing --------
class BirdDetector:
    def __init__(self):
        self.door_open = False
        self.last_door_time = 0
        self.consecutive_detections = 0
        self.max_consecutive = 0
        self.detection_history = []
        
    def process_frame(self, frame):
        # Run detection (process every 2nd frame for performance)
        results = model(frame, verbose=False)
        result = results[0]
        
        pet_bird_current = False
        highest_confidence = 0
        detections = []
        
        if result.boxes is not None and len(result.boxes) > 0:
            boxes = result.boxes.xyxy.cpu().numpy()
            cls_ids = result.boxes.cls.cpu().numpy().astype(int)
            confs = result.boxes.conf.cpu().numpy()
            
            for box, cls_id, conf in zip(boxes, cls_ids, confs):
                if 0 <= cls_id < len(bird_classes) and conf >= CONFIDENCE_THRESHOLD:
                    x1, y1, x2, y2 = map(int, box)
                    
                    # Check if it's a pet bird
                    is_pet_bird = cls_id in PET_BIRD_CLASSES
                    if is_pet_bird:
                        pet_bird_current = True
                        highest_confidence = max(highest_confidence, conf)
                    
                    # Set color and label based on pet bird status
                    if is_pet_bird:
                        color = (0, 255, 0)  # Green for pet birds
                        label_type = "Pet Bird"
                    else:
                        color = (255, 0, 0)  # Blue for non-pet birds
                        label_type = "Not Pet Bird"
                    
                    # Draw bounding box
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                    
                    # Create label
                    label = f"{label_type}: {bird_classes[cls_id]} {conf:.2f}"
                    cv2.putText(frame, label, (x1, y1-10), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                    
                    detections.append(f"{label_type}: {bird_classes[cls_id]}")
        
        # Update consecutive detection counter
        if pet_bird_current:
            self.consecutive_detections += 1
            self.max_consecutive = max(self.max_consecutive, self.consecutive_detections)
        else:
            self.consecutive_detections = 0
        
        # Store detection history (last 30 frames)
        self.detection_history.append(1 if pet_bird_current else 0)
        if len(self.detection_history) > 30:
            self.detection_history.pop(0)
        
        # Handle door control
        self.control_door(pet_bird_current, highest_confidence)
        
        return frame, pet_bird_current, highest_confidence, detections
    
    def control_door(self, pet_bird_current, confidence):
        current_time = time.time()
        
        # Check if we can open the door
        can_open_door = (pet_bird_current and 
                        self.consecutive_detections >= MIN_CONSECUTIVE_FRAMES and
                        not self.door_open and 
                        (current_time - self.last_door_time) > COOLDOWN_PERIOD)
        
        if can_open_door:
            print(f"🚨 PET BIRD CONFIRMED - {self.consecutive_detections} consecutive frames (max confidence: {confidence:.2f})")
            print(f"Opening door for {DOOR_OPEN_DURATION} seconds")
            if open_door():
                self.door_open = True
                self.last_door_time = current_time
                # Start timer to close door
                threading.Timer(DOOR_OPEN_DURATION, self.close_door).start()
    
    def close_door(self):
        self.door_open = False
        print("Door closed and ready for next detection")
    
    def get_status(self):
        current_time = time.time()
        cooldown_remaining = max(0, COOLDOWN_PERIOD - (current_time - self.last_door_time))
        
        if self.door_open:
            return "DOOR OPEN", (0, 255, 0)  # Green
        elif cooldown_remaining > 0:
            return f"COOLDOWN: {cooldown_remaining:.1f}s", (0, 255, 255)  # Yellow
        elif self.consecutive_detections >= MIN_CONSECUTIVE_FRAMES:
            return "READY TO OPEN DOOR", (0, 255, 0)  # Green
        elif self.consecutive_detections > 0:
            return f"DETECTING: {self.consecutive_detections}/{MIN_CONSECUTIVE_FRAMES}", (255, 255, 0)  # Yellow
        else:
            return "NO PET BIRD", (255, 255, 255)  # White

# -------- Main webcam loop --------
def main():
    detector = BirdDetector()
    frame_count = 0
    
    # Initialize webcam
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    if not cap.isOpened():
        print("Error: Could not open webcam")
        return
    
    print("\nStarting webcam bird detection...")
    print(f"Confidence threshold: {CONFIDENCE_THRESHOLD}")
    print(f"Minimum consecutive frames: {MIN_CONSECUTIVE_FRAMES}")
    print(f"Door open duration: {DOOR_OPEN_DURATION} seconds")
    print(f"Cooldown period: {COOLDOWN_PERIOD} seconds")
    print("Press 'q' to quit\n")
    
    cv2.namedWindow('Bird Detection - Webcam', cv2.WINDOW_NORMAL)
    cv2.resizeWindow('Bird Detection - Webcam', 1200, 800)
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Error: Could not read frame")
                break
            
            frame_count += 1
            
            # Process frame for bird detection
            processed_frame, pet_bird_detected, confidence, detections = detector.process_frame(frame)
            
            # Get current status
            status_text, status_color = detector.get_status()
            
            # Add detection info overlay
            info_y = 30
            cv2.putText(processed_frame, f"Confidence threshold: {CONFIDENCE_THRESHOLD}", 
                       (10, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            cv2.putText(processed_frame, f"Consecutive frames: {detector.consecutive_detections}/{MIN_CONSECUTIVE_FRAMES}", 
                       (10, info_y + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            cv2.putText(processed_frame, f"Max consecutive: {detector.max_consecutive}", 
                       (10, info_y + 50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            # Add status bar at bottom
            status_bar = np.zeros((60, processed_frame.shape[1], 3), dtype=np.uint8)
            status_bar[:] = status_color
            cv2.putText(status_bar, status_text, 
                       (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
            
            # Combine frame with status bar
            final_frame = np.vstack([processed_frame, status_bar])
            
            # Display
            cv2.imshow('Bird Detection - Webcam', final_frame)
            
            # Check for quit key
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
                
    except KeyboardInterrupt:
        print("\nStopping...")
    
    finally:
        cap.release()
        cv2.destroyAllWindows()
        if ser and ser.is_open:
            ser.close()
        print("Webcam detection stopped")

if __name__ == "__main__":
    main()