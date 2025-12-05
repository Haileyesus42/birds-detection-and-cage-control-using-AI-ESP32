import os
import random
import cv2
import numpy as np
import matplotlib
matplotlib.use('Agg')
from ultralytics import YOLO
import serial
import serial.tools.list_ports
import time

# ---------------- CONFIG -----------------
test_images_dir = "../test/images"
test_labels_dir = "../test/labels"
model_path = "../models/birds_class.pt"

bird_classes = [
    "Common_Tailorbird", 
    "Cattle_Egret", 
    "Indian_Spot_Billed_Duck", 
    "Common_Myna", 
    "House_Sparrow", 
    "parrot"
]

# Define which birds are pet birds (all except Indian Spot-Billed Duck)
PET_BIRD_CLASSES = [0, 3, 4, 5]  # All except index 2 (Indian_Spot_Billed_Duck)

# -------- Simple Serial Communication --------
def setup_serial():
    ports = list(serial.tools.list_ports.comports())
    for p in ports:
        if "USB" in p.description or "FT232" in p.description:
            try:
                ser = serial.Serial(p.device, 115200, timeout=2)
                time.sleep(2)
                ser.reset_input_buffer()
                return ser
            except Exception as e:
                print(f"Failed {p.device}: {e}")
    return None

ser = setup_serial()

def open_door_simple():
    if ser and ser.is_open:
        try:
            ser.reset_input_buffer()
            ser.write(b'OPEN_DOOR\n')
            print("Sent OPEN_DOOR to Arduino")
        except Exception as e:
            print(f"Serial error: {e}")

# -------- Load model --------
print("Loading YOLO model...")
model = YOLO(model_path)
print("Model loaded")

# -------- Image processing --------
def load_gt(image_filename):
    boxes, cls_ids = [], []
    label_path = os.path.join(test_labels_dir, os.path.splitext(image_filename)[0] + ".txt")
    
    if os.path.exists(label_path):
        img = cv2.imread(os.path.join(test_images_dir, image_filename))
        if img is not None:
            H, W = img.shape[:2]
            with open(label_path, "r") as f:
                for line in f.readlines():
                    parts = line.strip().split()
                    if len(parts) == 5:
                        cid, xc, yc, bw, bh = map(float, parts)
                        x1 = (xc - bw/2) * W
                        y1 = (yc - bh/2) * H
                        x2 = (xc + bw/2) * W
                        y2 = (yc + bh/2) * H
                        boxes.append([x1, y1, x2, y2])
                        cls_ids.append(int(cid))
    return boxes, cls_ids

# Get image files
image_files = [f for f in os.listdir(test_images_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
print(f"Found {len(image_files)} images")

# -------- Clean display using OpenCV --------
current_index = random.randint(0, len(image_files) - 1)
door_triggered = False

def show_image_with_detections(idx):
    global door_triggered
    
    img_name = image_files[idx]
    img_path = os.path.join(test_images_dir, img_name)
    img = cv2.imread(img_path)
    if img is None:
        print(f"Can't load {img_name}")
        return None, False
    
    # Create display image with extra space at bottom for status
    img_height, img_width = img.shape[:2]
    status_bar_height = 60  # Space for status rectangle
    display_height = img_height + status_bar_height
    
    # Create new image with extra space at bottom
    img_display = np.ones((display_height, img_width, 3), dtype=np.uint8) * 0  # Black background
    img_display[0:img_height, 0:img_width] = img  # Place original image at top
    
    # Run detection
    results = model(img, verbose=False)
    result = results[0]
    
    pet_bird_detected = False
    detections = []
    
    if result.boxes is not None and len(result.boxes) > 0:
        boxes = result.boxes.xyxy.cpu().numpy()
        cls_ids = result.boxes.cls.cpu().numpy().astype(int)
        confs = result.boxes.conf.cpu().numpy()
        
        for box, cls_id, conf in zip(boxes, cls_ids, confs):
            if 0 <= cls_id < len(bird_classes):
                x1, y1, x2, y2 = map(int, box)
                
                # Check if it's a pet bird
                is_pet_bird = cls_id in PET_BIRD_CLASSES
                if is_pet_bird:
                    pet_bird_detected = True
                
                # Set color and label based on pet bird status
                if is_pet_bird:
                    color = (0, 255, 0)  # Green for pet birds
                    label_type = "Pet Bird"
                else:
                    color = (255, 0, 0)  # Blue for non-pet birds
                    label_type = "Not Pet Bird"
                
                # Draw bounding box
                cv2.rectangle(img_display, (x1, y1), (x2, y2), color, 2)
                
                # Create label with type and confidence
                label = f"{bird_classes[cls_id]} {conf:.2f}"
                cv2.putText(img_display, label, (x1, y1-10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
                
                detections.append(f"{label_type}: {bird_classes[cls_id]}({conf:.2f})")
    
    # Load and draw ground truth
    gt_boxes, gt_cls_ids = load_gt(img_name)
    for box, cls_id in zip(gt_boxes, gt_cls_ids):
        x1, y1, x2, y2 = map(int, box)
        is_pet_bird = cls_id in PET_BIRD_CLASSES
        gt_color = (0, 255, 255)  # Yellow for ground truth
        
        cv2.rectangle(img_display, (x1, y1), (x2, y2), gt_color, 2)
        cv2.putText(img_display, f"GT: {bird_classes[cls_id]}", 
                   (x1, y2+15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, gt_color, 2)
    
    # -------- SIMPLE STATUS RECTANGLE (OUTSIDE IMAGE) --------
    status_rect_y = img_height + 10  # Position below the image
    status_rect_height = 40
    status_rect_width = 200
    status_rect_x = (img_width - status_rect_width) // 2  # Center horizontally
    
    # Determine status text and color
    if pet_bird_detected:
        status_text = "Pet bird"
        bg_color = (0, 255, 0)  # Green background for pet bird
        text_color = (0, 0, 0)   # Black text
    else:
        status_text = "No pet bird"
        bg_color = (255, 255, 255)  # White background for no pet bird
        text_color = (0, 0, 0)      # Black text
    
    # Draw status rectangle
    cv2.rectangle(img_display, 
                  (status_rect_x, status_rect_y), 
                  (status_rect_x + status_rect_width, status_rect_y + status_rect_height), 
                  bg_color, -1)  # Filled rectangle
    cv2.rectangle(img_display, 
                  (status_rect_x, status_rect_y), 
                  (status_rect_x + status_rect_width, status_rect_y + status_rect_height), 
                  (0, 0, 0), 2)  # Black border
    
    # Calculate text size for centering
    text_size = cv2.getTextSize(status_text, cv2.FONT_HERSHEY_SIMPLEX, 1, 2)[0]
    text_x = status_rect_x + (status_rect_width - text_size[0]) // 2
    text_y = status_rect_y + (status_rect_height + text_size[1]) // 2
    
    # Draw status text
    cv2.putText(img_display, status_text, 
                (text_x, text_y), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, text_color, 2)
    
    # Trigger door only if PET bird detected
    if pet_bird_detected and not door_triggered:
        print(f"🚨 PET BIRD DETECTED: {', '.join([d for d in detections if 'Pet Bird' in d])}")
        open_door_simple()
        door_triggered = True
    elif len(detections) > 0 and not pet_bird_detected:
        print(f"ℹ️  Non-pet bird detected: {', '.join(detections)}")
    
    return img_display, pet_bird_detected

# -------- Main display loop --------
print("\nStarting bird detection system...")
print("Controls: 'n' = next image, 'q' = quit")

cv2.namedWindow('Bird Detection', cv2.WINDOW_NORMAL)
cv2.resizeWindow('Bird Detection', 1200, 800)

while True:
    # Display current image
    display_img, pet_bird_found = show_image_with_detections(current_index)
    
    if display_img is not None:
        cv2.imshow('Bird Detection', display_img)
    
    # Wait for key press
    key = cv2.waitKey(0) & 0xFF
    
    if key == ord('q'):
        print("Quitting...")
        break
    elif key == ord('n'):
        # Move to next random image
        current_index = random.randint(0, len(image_files) - 1)
        door_triggered = False
        print(f"Next image: {image_files[current_index]}")

# Cleanup
cv2.destroyAllWindows()
if ser and ser.is_open:
    ser.close()
print("System closed")