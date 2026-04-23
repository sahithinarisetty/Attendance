"""
Face Recognition Module
Uses OpenCV for face detection and embedding generation
Compatible with all Python versions
"""
import cv2
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
import os

class MediaPipeFaceRecognizer:
    """Face recognition using OpenCV and simple embeddings"""
    
    def __init__(self):
        # Load OpenCV's pre-trained Haar Cascade for face detection
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.face_cascade = cv2.CascadeClassifier(cascade_path)
        
        # For better face detection, try to use DNN model
        self.use_dnn = False
        try:
            model_path = cv2.data.haarcascades + '../dnn/opencv_face_detector_uint8.pb'
            config_path = cv2.data.haarcascades + '../dnn/opencv_face_detector.pbtxt'
            if os.path.exists(model_path) and os.path.exists(config_path):
                self.net = cv2.dnn.readNetFromTensorflow(model_path, config_path)
                self.use_dnn = True
        except:
            pass
    
    def get_face_embeddings(self, frame):
        """Extract face embeddings from frame using simple histogram features"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Detect faces
        faces = self.face_cascade.detectMultiScale(gray, 1.3, 5)
        
        embeddings = []
        if len(faces) > 0:
            for (x, y, w, h) in faces:
                # Extract face ROI
                face_roi = gray[y:y+h, x:x+w]
                
                # Resize to consistent size
                face_roi = cv2.resize(face_roi, (128, 128))
                
                # Create embedding from histogram and other features
                hist = cv2.calcHist([face_roi], [0], None, [256], [0, 256])
                hist = cv2.normalize(hist, hist).flatten()
                
                # Add additional features (edge detection)
                edges = cv2.Canny(face_roi, 100, 200)
                edge_hist = cv2.calcHist([edges], [0], None, [256], [0, 256])
                edge_hist = cv2.normalize(edge_hist, edge_hist).flatten()
                
                # Combine features
                embedding = np.concatenate([hist, edge_hist])
                embeddings.append(embedding.astype(np.float32))
        
        return embeddings
    
    def get_face_with_bbox(self, frame):
        """Detect faces and return bounding boxes"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(gray, 1.3, 5)
        
        face_list = []
        for (x, y, w, h) in faces:
            face_list.append({
                'bbox': (x, y, x + w, y + h),
                'confidence': 0.5
            })
        
        return face_list
    
    def extract_face_roi(self, frame, bbox):
        """Extract region of interest (face) from frame"""
        x_min, y_min, x_max, y_max = bbox
        return frame[y_min:y_max, x_min:x_max]
    
    def generate_embedding(self, face_image):
        """Generate embedding for a single face image"""
        if face_image.size == 0:
            return None
            
        gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
        gray = cv2.resize(gray, (128, 128))
        gray = cv2.equalizeHist(gray)

        
        # Create embedding from histogram and other features
        hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
        hist = cv2.normalize(hist, hist).flatten()
        
        # Add edge features
        edges = cv2.Canny(gray, 100, 200)
        edge_hist = cv2.calcHist([edges], [0], None, [256], [0, 256])
        edge_hist = cv2.normalize(edge_hist, edge_hist).flatten()
        
        # Combine features
        embedding = np.concatenate([hist, edge_hist])
        embedding = embedding / (np.linalg.norm(embedding) + 1e-10)
        return embedding.astype(np.float32)
    
    def recognize_face(self, face_embedding, known_embeddings, threshold=0.5):
        """
        Recognize face by comparing embeddings
        threshold: cosine similarity threshold (0-1)
        Higher values = stricter matching
        """
        if not known_embeddings:
            return None, 0
        
        max_similarity = 0
        best_match = None
        
        for label, known_embedding in known_embeddings.items():
            # Convert to same shape if needed
            if face_embedding.shape != known_embedding.shape:
                continue
                
            similarity = cosine_similarity(
                [face_embedding],
                [known_embedding]
            )[0][0]
            
            if similarity > max_similarity:
                max_similarity = similarity
                best_match = label
        
        # If similarity is above threshold, return the match
        if max_similarity >= threshold:
            return best_match, float(max_similarity)
        
        return None, float(max_similarity)
    
    def draw_face_with_label(self, frame, bbox, label, color=(0, 255, 0)):
        """Draw bounding box with label on frame"""
        x_min, y_min, x_max, y_max = bbox
        cv2.rectangle(frame, (x_min, y_min), (x_max, y_max), color, 2)
        
        # Put label
        text_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0]
        cv2.rectangle(frame, (x_min, y_min - 30), (x_min + text_size[0], y_min), color, -1)
        cv2.putText(frame, label, (x_min, y_min - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return frame
    
    def process_frame_for_attendance(self, frame, known_embeddings):
        """
        Process frame and recognize all faces
        Returns list of recognized students and frame with annotations
        """
        recognized_students = []
        processed_frame = frame.copy()
        
        # Get faces in frame
        faces = self.get_face_with_bbox(frame)
        
        for face_info in faces:
            bbox = face_info['bbox']
            face_roi = self.extract_face_roi(frame, bbox)
            
            # Generate embedding
            embedding = self.generate_embedding(face_roi)
            
            if embedding is not None:
                # Recognize face
                label, similarity = self.recognize_face(embedding, known_embeddings)
                
                if label:
                    recognized_students.append({
                        'student_id': label.split('_')[0],
                        'name': label.split('_')[1] if '_' in label else label,
                        'similarity': similarity,
                        'bbox': bbox
                    })
                    processed_frame = self.draw_face_with_label(processed_frame, bbox, label, (0, 255, 0))
                else:
                    processed_frame = self.draw_face_with_label(processed_frame, bbox, "Unknown", (0, 0, 255))
            else:
                processed_frame = self.draw_face_with_label(processed_frame, bbox, "No Face", (255, 0, 0))
        
        return recognized_students, processed_frame
    
    def capture_face_samples(self, num_samples=20):
        """
        Capture multiple face samples from camera
        Returns list of embeddings
        """
        cap = cv2.VideoCapture(0)
        embeddings = []
        captured = 0
        
        while captured < num_samples:
            ret, frame = cap.read()
            if not ret:
                continue
            
            # Flip frame
            frame = cv2.flip(frame, 1)
            h, w, c = frame.shape
            
            # Get faces
            faces = self.get_face_with_bbox(frame)
            
            if faces:
                for face_info in faces:
                    bbox = face_info['bbox']
                    face_roi = self.extract_face_roi(frame, bbox)
                    
                    # Generate embedding
                    embedding = self.generate_embedding(face_roi)
                    if embedding is not None:
                        embeddings.append(embedding)
                        captured += 1
                        
                        # Draw progress
                        cv2.rectangle(frame, (10, 10), (300, 70), (0, 255, 0), -1)
                        cv2.putText(frame, f"Captured: {captured}/{num_samples}", (20, 50),
                                  cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
                        
                        # Draw bbox
                        frame = self.draw_face_with_label(frame, bbox, "Capturing...", (0, 255, 0))
            else:
                cv2.putText(frame, "No face detected", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            
            cv2.imshow('Capturing Face Samples', frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()
        
        # Average embeddings for better results
        if embeddings:
            avg_embedding = np.mean(embeddings, axis=0)
            return avg_embedding
        
        return None

# Global face recognizer instance
face_recognizer = MediaPipeFaceRecognizer()
