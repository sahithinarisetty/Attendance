"""
Main Flask Application - Attendance System
REST API for attendance management with MediaPipe face recognition
"""
import os
import cv2
import numpy as np
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from dotenv import load_dotenv
import json
from io import BytesIO
import requests
from datetime import datetime, date
import base64
import threading
import time
import warnings
from twilio.rest import Client

# Suppress SSL certificate warnings (development only)
warnings.filterwarnings('ignore', message='Unverified HTTPS request')

# Load environment variables
load_dotenv()

# Import custom modules
from auth import AuthManager, init_admin
from mediapipe_face import face_recognizer
from attendance import StudentManager, AttendanceManager, PeriodManager
from pymongo import MongoClient

# MongoDB connection
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017/")
DB_NAME = "attendance_system"
mongo_client = MongoClient(MONGO_URL)
db = mongo_client[DB_NAME]

# Global scheduler tracking
active_schedulers = {}

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# JWT Configuration
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'your-super-secret-key-change-this')
jwt = JWTManager(app)

# JWT Error Handlers
@jwt.invalid_token_loader
def invalid_token_callback(error):
    return jsonify({"error": "Invalid token"}), 401

@jwt.unauthorized_loader
def missing_token_callback(error):
    return jsonify({"error": "Missing authorization token"}), 401

@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_data):
    return jsonify({"error": "Token has expired"}), 401

@jwt.revoked_token_loader
def revoked_token_callback(jwt_header, jwt_data):
    return jsonify({"error": "Token has been revoked"}), 401

# MongoDB initialization
init_admin()

# ============================================
# AUTHENTICATION ROUTES
# ============================================

@app.route('/api/login', methods=['POST'])
def login():
    """Admin login endpoint"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({"error": "Username and password required"}), 400
    
    is_valid, message = AuthManager.verify_credentials(username, password)
    
    if is_valid:
        token = AuthManager.generate_token(username)
        return jsonify({
            "success": True,
            "message": message,
            "token": token,
            "username": username
        }), 200
    else:
        return jsonify({"error": message}), 401

@app.route('/api/verify-token', methods=['POST'])
@jwt_required()
def verify_token():
    """Verify JWT token"""
    username = get_jwt_identity()
    return jsonify({
        "success": True,
        "username": username
    }), 200

# ============================================
# STUDENT MANAGEMENT ROUTES
# ============================================

@app.route('/api/students', methods=['GET'])
@jwt_required()
def get_students():
    """Get all registered students"""
    students = StudentManager.get_all_students()
    return jsonify({"success": True, "students": students}), 200

@app.route('/api/students/<student_id>', methods=['GET'])
@jwt_required()
def get_student(student_id):
    """Get specific student"""
    student = StudentManager.get_student(student_id)
    if student:
        return jsonify({"success": True, "student": student}), 200
    else:
        return jsonify({"error": "Student not found"}), 404

@app.route('/api/students/register', methods=['POST'])
@jwt_required()
def register_student():
    """Register a new student with face embedding and photo"""
    data = request.get_json()
    
    required_fields = ['student_id', 'name', 'roll_number', 'branch', 'parent_phone', 'embedding']
    if not all(field in data for field in required_fields):
        return jsonify({"error": "Missing required fields: " + ", ".join(required_fields)}), 400
    
    # Validate parent_phone format (10-12 digits)
    parent_phone = str(data['parent_phone']).strip().replace('+', '').replace('-', '').replace(' ', '')
    if not parent_phone.isdigit() or len(parent_phone) < 10 or len(parent_phone) > 12:
        return jsonify({"error": "Parent phone must be 10-12 digits"}), 400
    
    try:
        # Convert embedding from list to numpy array
        embedding = np.array(data['embedding'], dtype=np.float32)
        photo_data = data.get('photo_data', None)
        
        result = StudentManager.register_student(
            data['student_id'],
            data['name'],
            data['roll_number'],
            data['branch'],
            parent_phone,
            embedding,
            photo_data
        )
        return jsonify(result), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/students/<student_id>', methods=['DELETE'])
@jwt_required()
def delete_student(student_id):
    """Delete a student"""
    result = StudentManager.delete_student(student_id)
    return jsonify(result), 200

@app.route('/api/students/<student_id>', methods=['PUT'])
@jwt_required()
def update_student(student_id):
    """Update a student"""
    data = request.get_json()
    result = StudentManager.update_student(student_id, data)
    return jsonify(result), 200

# ============================================
# FACE CAPTURE & RECOGNITION ROUTES
# ============================================

@app.route('/api/capture-face-frame', methods=['POST'])
@jwt_required()
def capture_face_frame():
    """Capture face from base64 image"""
    data = request.get_json()
    
    if 'image' not in data:
        return jsonify({"error": "Image data required"}), 400
    
    try:
        # Decode base64 image
        image_data = base64.b64decode(data['image'].split(',')[1])
        nparr = np.frombuffer(image_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            return jsonify({"error": "Invalid image"}), 400
        
        # Generate embedding
        embedding = face_recognizer.generate_embedding(frame)
        
        if embedding is not None:
            return jsonify({
                "success": True,
                "message": "Face captured",
                "embedding": embedding.tolist()
            }), 200
        else:
            return jsonify({"error": "No face detected"}), 400
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/recognize-faces', methods=['POST'])
@jwt_required()
def recognize_faces():
    data = request.get_json()

    if 'image' not in data:
        return jsonify({"error": "Image data required"}), 400

    try:
        image_data = base64.b64decode(data['image'].split(',')[1])
        nparr = np.frombuffer(image_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if frame is None:
            return jsonify({"error": "Invalid image"}), 400

        known_embeddings = StudentManager.get_student_embeddings()

        if not known_embeddings:
            return jsonify({
                "success": True,
                "message": "No students registered",
                "recognized": []
            }), 200

        recognized_students, processed_frame = face_recognizer.process_frame_for_attendance(
            frame, known_embeddings
        )

        recognized_list = []

        for student_info in recognized_students:
            student_id = student_info.get('student_id')
            student_name = student_info.get('name', 'Unknown')

            if student_id:
                recognized_list.append(f"{student_id}_{student_name}")

                current_date = date.today().isoformat()
                attendance_collection = db["attendance"]

                existing = attendance_collection.find_one({
                    "student_id": student_id,
                    "date": current_date
                })

                if not existing or not existing.get('sms_sent_present'):
                    print(f"[Recognition] Marking {student_id} as PRESENT")

                    AttendanceManager.mark_attendance(student_id, "Present")

                    student = StudentManager.get_student(student_id)

                    if student and student.get('parent_phone'):
                        parent_phone = student.get('parent_phone')
                        student_name_display = student.get('name', 'Student')

                        message = f"{student_name_display} is present today at {datetime.now().strftime('%H:%M')}"

                        print(f"[Recognition] Sending SMS to {parent_phone}")

                        sms_result = send_twilio_sms(parent_phone, message)

                        if sms_result:
                            AttendanceManager.mark_sms_sent_present(student_id, current_date)
                            print("✅ SMS sent and stored in DB")
                        else:
                            print("⚠️ SMS failed, not marking in DB")

        _, buffer = cv2.imencode('.jpg', processed_frame)
        img_str = base64.b64encode(buffer).decode()

        return jsonify({
            "success": True,
            "recognized": recognized_list,
            "processed_image": f"data:image/jpeg;base64,{img_str}"
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ============================================
# ATTENDANCE ROUTES
# ============================================

@app.route('/api/attendance/mark', methods=['POST'])
@jwt_required()
def mark_attendance():
    """Mark attendance for a student"""
    data = request.get_json()
    
    if 'student_id' not in data or 'status' not in data:
        return jsonify({"error": "student_id and status required"}), 400
    
    result = AttendanceManager.mark_attendance(
        data['student_id'],
        data['status'],
        data.get('timestamp')
    )
    
    # Send SMS to parent if marked as present
    # if data['status'] == 'Present':
    #     student = StudentManager.get_student(data['student_id'])
    #     if student and student.get('parent_phone'):
    #         api_key = os.getenv('FAST2SMS_API_KEY')
    #         if api_key:
    #             parent_phone = student.get('parent_phone')
    #             student_name = student.get('name', 'Your son/daughter')
    #             message = f"Your son/daughter {student_name} is present today at attendance marking. Regards, School Management"
    #             twilio(api_key, parent_phone, message)
    
    # return jsonify(result), 200

@app.route('/api/attendance/by-date', methods=['GET'])
@jwt_required()
def get_attendance_by_date():
    """Get attendance by date"""
    attendance_date = request.args.get('date')
    
    print(f"\n[API] GET /attendance/by-date - Date: {attendance_date}")
    print(f"[API] Today's date: {date.today().isoformat()}")
    
    records = AttendanceManager.get_attendance_by_date(attendance_date)
    print(f"[API] Records found: {len(records)}")
    
    if len(records) > 0:
        print(f"[API] First record: {records[0]}")
    
    # Enrich with student info
    for record in records:
        student = StudentManager.get_student(record['student_id'])
        if student:
            record['name'] = student.get('name', 'Unknown')
            record['roll_number'] = student.get('roll_number', 'N/A')
            record['branch'] = student.get('branch', 'N/A')
    
    print(f"[API] Returning {len(records)} enriched records\n")
    
    return jsonify({
        "success": True,
        "date": attendance_date or date.today().isoformat(),
        "records": records
    }), 200

@app.route('/api/attendance/by-student/<student_id>', methods=['GET'])
@jwt_required()
def get_attendance_by_student(student_id):
    """Get attendance history for a student"""
    records = AttendanceManager.get_attendance_by_student(student_id)
    return jsonify({"success": True, "records": records}), 200

@app.route('/api/attendance/mark-absentees', methods=['POST'])
@jwt_required()
def mark_absentees():
    """Mark absent students for a date"""
    data = request.get_json()
    result = AttendanceManager.mark_absentees(data.get('date'))
    return jsonify(result), 200

@app.route('/api/attendance/summary', methods=['GET'])
@jwt_required()
def get_attendance_summary():
    """Get attendance summary for a date"""
    attendance_date = request.args.get('date')
    
    print(f"\n[API] GET /attendance/summary - Date: {attendance_date}")
    
    summary = AttendanceManager.get_attendance_summary(attendance_date)
    print(f"[API] Summary: {summary}")
    print(f"[API] Summary returned\n")
    
    return jsonify({"success": True, "summary": summary}), 200

# ============================================
# ABSENTEES & SMS ROUTES
# ============================================

@app.route('/api/absentees', methods=['GET'])
@jwt_required()
def get_absentees():
    """Get list of absent students"""
    attendance_date = request.args.get('date')
    
    print(f"\n[API] GET /absentees - Date: {attendance_date}")
    
    absentees = AttendanceManager.get_absentees(attendance_date)
    print(f"[API] Absentees found: {len(absentees)}")
    
    if len(absentees) > 0:
        print(f"[API] First absentee: {absentees[0]}")
    
    print(f"[API] Returning {len(absentees)} absentees\n")
    
    return jsonify({
        "success": True,
        "date": attendance_date or date.today().isoformat(),
        "absentees": absentees
    }), 200

@app.route('/api/presentees', methods=['GET'])
@jwt_required()
def get_presentees():
    """Get list of present students"""
    attendance_date = request.args.get('date')
    presentees = AttendanceManager.get_presentees(attendance_date)
    return jsonify({
        "success": True,
        "date": attendance_date or date.today().isoformat(),
        "presentees": presentees
    }), 200

@app.route('/api/send-sms', methods=['POST'])
@jwt_required()
def send_sms():
    data = request.get_json()

    student_ids = data.get('student_ids', [])
    message = data.get('message', 'Attendance Alert: You were absent today.')

    if not student_ids:
        return jsonify({"error": "student_ids required"}), 400

    sent_count = 0
    failed = []

    for student_id in student_ids:
        student = StudentManager.get_student(student_id)

        if not student:
            failed.append({"student_id": student_id, "reason": "Student not found"})
            continue

        parent_phone = student.get('parent_phone')

        if not parent_phone:
            failed.append({"student_id": student_id, "reason": "No phone number"})
            continue

        result = send_twilio_sms(parent_phone, message)

        if result:
            sent_count += 1
        else:
            failed.append({"student_id": student_id, "reason": "SMS failed"})

    return jsonify({
        "success": True,
        "sent": sent_count,
        "failed": failed
    }), 200

# ============================================
# HELPER FUNCTIONS
# ============================================

def send_twilio_sms(to_number, message):
    try:
        account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        from_number = os.getenv('TWILIO_PHONE_NUMBER')

        print("\n[SMS] ========== STARTING SMS SEND (TWILIO) ==========")

        if not account_sid or not auth_token or not from_number:
            print("❌ Twilio credentials missing")
            return False

        # Format phone number
        phone = str(to_number).strip()
        phone = phone.replace('+', '').replace('-', '').replace(' ', '')

        if len(phone) == 10:
            phone = "+91" + phone
        elif phone.startswith("91"):
            phone = "+" + phone
        elif not phone.startswith("+"):
            phone = "+" + phone

        print(f"[SMS] Sending to: {phone}")
        print(f"[SMS] Message: {message}")

        client = Client(account_sid, auth_token)

        msg = client.messages.create(
            body=message,
            from_=from_number,
            to=phone
        )

        print(f"[SMS] ✅ Sent successfully: {msg.sid}")
        return True

    except Exception as e:
        print(f"[SMS] ❌ Failed: {str(e)}")
        return False

    finally:
        print("[SMS] ========== SMS SEND COMPLETE ==========\n")


def schedule_absent_sms(delay_seconds, date_str):
    """
    Schedule sending SMS to absent students after a delay
    
    Args:
        delay_seconds: Time to wait before sending SMS
        date_str: Date for which to send SMS
    """
    scheduler_key = None
    for key in active_schedulers:
        if key.startswith(date_str):
            scheduler_key = key
            break
    
    if not scheduler_key:
        print(f"[Scheduler] ERROR: No scheduler key found for {date_str}")
        return
    
    print(f"\n[Scheduler] ⏱️ Starting scheduler for {date_str}")
    print(f"[Scheduler] Waiting {delay_seconds} seconds ({delay_seconds/60:.1f} minutes)...")
    
    start_time = time.time()
    
    # Wait for the specified time or until stop is set
    while time.time() - start_time < delay_seconds:
        elapsed = time.time() - start_time
        if elapsed % 60 == 0 and elapsed > 0:
            print(f"[Scheduler] Elapsed: {int(elapsed)} seconds...")
            
        if active_schedulers.get(scheduler_key, {}).get('stop'):
            print(f"[Scheduler] ⏹️ Stopped for {date_str}")
            return
        time.sleep(1)
    
    # Check if scheduler was stopped
    if active_schedulers.get(scheduler_key, {}).get('stop'):
        print(f"[Scheduler] ⏹️ Stopped during final check for {date_str}")
        return
    
    print(f"\n[Scheduler] ⏲️ TIMEOUT REACHED - Processing absent students...")
    
    # try:
    #     # Get absent students who haven't received SMS yet
    #     absent_students = PeriodManager.get_absent_students_not_sms_sent(date_str)
    #     print(f"[Scheduler] Found {len(absent_students)} absent students without SMS sent")
        
    #     if not absent_students:
    #         print(f"[Scheduler] No absent students to notify for {date_str}")
    #         return
        
    #     #api_key = os.getenv('FAST2SMS_API_KEY')
    #     print(f"[Scheduler] API Key present: {bool(api_key)}")
        
    #     if not api_key:
    #         print(f"[Scheduler] ❌ ERROR: SMS service not configured (API Key missing)")
    #         return
        
    #     sent_count = 0
    #     failed_count = 0
        
    #     for student in absent_students:
    #         try:
    #             parent_phone = student.get('parent_phone')
    #             student_name = student.get('name', 'Your son/daughter')
    #             student_id = student.get('student_id')
                
    #             if parent_phone:
    #                 message = f"Attendance Alert: {student_name} was absent today. Please ensure they attend tomorrow. Regards, School Management"
    #                 print(f"\n[Scheduler] Sending SMS to {student_id} ({student_name})...")
                    
    #                 sms_result = twilio(api_key, parent_phone, message)
    #                 print(f"[Scheduler] SMS API response: {sms_result}")
                    
    #                 # Always mark SMS as sent in database regardless of API response
    #                 # This is because Fast2SMS is async and may succeed even if response seems failed
    #                 result = AttendanceManager.mark_sms_sent_absent(student_id, date_str)
    #                 print(f"[Scheduler] Database update for {student_id}: {result}")
                    
    #                 if sms_result:
    #                     sent_count += 1
    #                     print(f"[Scheduler] ✅ SMS sent to {parent_phone} for {student_name}")
    #                 else:
    #                     sent_count += 1
    #                     print(f"[Scheduler] ⚠️ SMS API response unclear, but marked in DB for {student_name}")
    #                     print(f"[Scheduler] Note: Fast2SMS is async - SMS may still be delivered")
    #             else:
    #                 print(f"[Scheduler] ⚠️ No phone number for {student_name}")
                    
    #         except Exception as e:
    #             print(f"[Scheduler] ❌ Error sending SMS to student {student.get('student_id')}: {str(e)}")
    #             import traceback
    #             print(traceback.format_exc())
    #             failed_count += 1
        
    #     # Mark period as SMS sent
    #     print(f"[Scheduler] Marking period as completed...")
    #     period_result = PeriodManager.mark_period_absent_sms_sent(date_str)
    #     print(f"[Scheduler] Period update result: {period_result}")
        
    #     print(f"\n[Scheduler] ✅ COMPLETED: Sent {sent_count} SMS, Failed {failed_count}")
    # except Exception as e:
    #     print(f"[Scheduler] ❌ ERROR in schedule_absent_sms: {str(e)}")
    #     import traceback
    #     print(traceback.format_exc())

# ============================================
# PERIOD MANAGEMENT ROUTES
# ============================================

@app.route('/api/period/start', methods=['POST'])
@jwt_required()
def start_period():
    """Start a new attendance period"""
    data = request.get_json()
    period_name = data.get('period_name', 'Period 1')
    timeout_minutes = data.get('timeout_minutes', 10)
    
    print(f"\n[API] Starting Period: {period_name}, Timeout: {timeout_minutes} minutes")
    
    try:
        result = PeriodManager.start_period(period_name, timeout_minutes)
        
        if result.get('success'):
            # Start scheduler for automatic absent SMS
            date_str = result['date']
            scheduler_key = f"{date_str}_{period_name}"
            
            print(f"[API] Period created successfully")
            print(f"[API] Starting scheduler thread for {scheduler_key}")
            print(f"[API] Scheduler will wait {timeout_minutes} minutes before sending SMS")
            
            # Cancel any existing scheduler for this date/period
            if scheduler_key in active_schedulers:
                print(f"[API] Cancelling existing scheduler for this period")
                active_schedulers[scheduler_key]['stop'] = True
            
            # Start new scheduler
            scheduler_thread = threading.Thread(
                target=schedule_absent_sms,
                args=(timeout_minutes * 60, date_str),
                daemon=True
            )
            active_schedulers[scheduler_key] = {
                'thread': scheduler_thread,
                'stop': False
            }
            scheduler_thread.start()
            print(f"[API] ✅ Scheduler thread started")
            
            return jsonify(result), 200
        else:
            print(f"[API] ❌ Failed to start period: {result.get('error')}")
            return jsonify(result), 500
    except Exception as e:
        print(f"[API] ❌ Error starting period: {str(e)}")
        import traceback
        print(traceback.format_exc())
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/period/status', methods=['GET'])
def get_period_status():
    """Get active period status"""
    try:
        date_str = request.args.get('date', date.today().isoformat())
        period = PeriodManager.get_active_period(date_str)
        
        if period:
            return jsonify({
                "success": True,
                "period_id": str(period['_id']),
                "active": True
            }), 200
        else:
            return jsonify({
                "success": True,
                "active": False
            }), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/period/stop-scheduler', methods=['POST'])
def stop_scheduler():
    """Stop the automatic SMS scheduler for a period"""
    try:
        data = request.get_json()
        date_str = data.get('date', date.today().isoformat())
        
        # Stop any active schedulers for this date
        keys_to_remove = [k for k in active_schedulers if k.startswith(date_str)]
        for key in keys_to_remove:
            active_schedulers[key]['stop'] = True
            del active_schedulers[key]
        
        return jsonify({"success": True, "message": "Scheduler stopped"}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# ============================================
# ERROR HANDLERS
# ============================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(500)
def server_error(error):
    """Handle 500 errors"""
    return jsonify({"error": "Internal server error"}), 500

# ============================================
# ROOT ROUTE
# ============================================

@app.route('/', methods=['GET'])
def home():
    """API home"""
    return jsonify({
        "message": "Attendance System API",
        "version": "1.0.0",
        "status": "running"
    }), 200

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
"""
Attendance System - Flask Backend
Main application file with REST API endpoints
NOTE: Using mock face recognition for demo (face_recognition package requires C++ compiler)
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from werkzeug.security import check_password_hash, generate_password_hash
from pymongo import MongoClient
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
import pickle
import cv2
import numpy as np
from pathlib import Path
import requests
import base64
import random

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Configuration
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(days=30)

# Initialize JWT
jwt = JWTManager(app)

# MongoDB Connection
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
client = MongoClient(MONGO_URI)
db = client['attendance_system']

# Collections
admin_collection = db['admin']
students_collection = db['students']
attendance_collection = db['attendance']

# Initialize Admin User (if not exists)
def init_admin():
    """Initialize admin user if not exists"""
    if admin_collection.count_documents({}) == 0:
        admin_collection.insert_one({
            'username': 'admin',
            'password_hash': generate_password_hash('admin123')
        })
        print("✓ Admin user created: admin/admin123")

# Initialize on startup
init_admin()

# ============================================================================
# HEALTH CHECK ENDPOINTS
# ============================================================================

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint - verify MongoDB connection"""
    try:
        # Test MongoDB connection
        admin_collection.database.client.admin.command('ping')
        return jsonify({
            'status': 'ok',
            'message': 'Attendance API is running',
            'database': 'connected',
            'timestamp': datetime.now().isoformat()
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': 'Database connection failed',
            'error': str(e)
        }), 500


# @app.route('/api/test-sms', methods=['POST'])
# def test_sms():
#     """Test SMS sending directly - for debugging"""
#     data = request.get_json()
#     phone = data.get('phone')
#     test_message = data.get('message', 'Test SMS from Attendance System')
    
#     if not phone:
#         return jsonify({
#             'success': False,
#             'error': 'Phone number required'
#         }), 400
    
#     #api_key = os.getenv('FAST2SMS_API_KEY')
#     if not api_key:
#         return jsonify({
#             'success': False,
#             'error': 'API Key not configured',
#             'hint': 'Check .env file for FAST2SMS_API_KEY'
#         }), 500
    
#     print(f"\n\n{'='*80}")
#     print(f"[TEST-SMS] DIRECT SMS TEST ENDPOINT CALLED")
#     print(f"{'='*80}")
    
#     # Call the SMS function directly
#     result = twilio(api_key, phone, test_message)
    
#     print(f"[TEST-SMS] Final Result: {result}")
#     print(f"{'='*80}\n\n")
    
#     return jsonify({
#         'success': result,
#         'phone': phone,
#         'message_preview': test_message[:50] + '...' if len(test_message) > 50 else test_message,
#         'api_key_present': bool(api_key),
#         'note': 'Check backend terminal for detailed SMS logs'
#     }), 200


# ============================================================================
# AUTH ENDPOINTS
# ============================================================================

@app.route('/api/login', methods=['POST'])
def login():
    """Admin login endpoint"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    
    admin = admin_collection.find_one({'username': username})
    
    if admin and check_password_hash(admin['password_hash'], password):
        access_token = create_access_token(identity=username)
        return jsonify({
            'message': 'Login successful',
            'access_token': access_token,
            'username': username
        }), 200
    
    return jsonify({'error': 'Invalid credentials'}), 401


@app.route('/api/verify-token', methods=['GET'])
@jwt_required()
def verify_token():
    """Verify JWT token validity"""
    current_user = get_jwt_identity()
    return jsonify({'valid': True, 'username': current_user}), 200


# ============================================================================
# STUDENT ENDPOINTS
# ============================================================================

@app.route('/api/register-student', methods=['POST'])
@jwt_required()
def register_student():
    """Register a new student"""
    data = request.get_json()
    student_id = data.get('student_id')
    name = data.get('name')
    phone = data.get('phone')
    
    if not all([student_id, name, phone]):
        return jsonify({'error': 'Missing required fields'}), 400
    
    # Check if student exists
    if students_collection.find_one({'student_id': student_id}):
        return jsonify({'error': 'Student already exists'}), 400
    
    # Create dataset folder
    dataset_path = f'dataset/{student_id}_{name}'
    Path(dataset_path).mkdir(parents=True, exist_ok=True)
    
    # Store in MongoDB
    students_collection.insert_one({
        'student_id': student_id,
        'name': name,
        'phone': phone,
        'face_label': f'{student_id}_{name}',
        'created_at': datetime.now()
    })
    
    return jsonify({
        'message': 'Student registered successfully',
        'student_id': student_id,
        'dataset_path': dataset_path
    }), 201


@app.route('/api/students', methods=['GET'])
@jwt_required()
def get_students():
    """Get all students"""
    students = list(students_collection.find({}, {'_id': 0}))
    return jsonify(students), 200


@app.route('/api/capture-images', methods=['POST'])
@jwt_required()
def capture_images():
    """Endpoint to trigger webcam image capture (frontend does actual capture)"""
    data = request.get_json()
    student_id = data.get('student_id')
    name = data.get('name')
    images = data.get('images', [])  # Base64 encoded images
    
    if not student_id or not name or len(images) == 0:
        return jsonify({'error': 'Missing required data'}), 400
    
    dataset_path = f'dataset/{student_id}_{name}'
    Path(dataset_path).mkdir(parents=True, exist_ok=True)
    
    # Save images
    import base64
    for idx, image_data in enumerate(images):
        try:
            image_bytes = base64.b64decode(image_data.split(',')[1])
            image_path = f'{dataset_path}/img_{idx}.jpg'
            with open(image_path, 'wb') as f:
                f.write(image_bytes)
        except Exception as e:
            return jsonify({'error': f'Error saving image: {str(e)}'}), 500
    
    return jsonify({
        'message': f'{len(images)} images captured successfully',
        'count': len(images)
    }), 201


@app.route('/api/generate-encodings', methods=['POST'])
@jwt_required()
def generate_encodings():
    """Generate face encodings from dataset (mock implementation)"""
    known_face_encodings = []
    known_face_names = []
    
    dataset_dir = 'dataset'
    
    if not os.path.exists(dataset_dir):
        return jsonify({'error': 'No dataset folder found'}), 400
    
    # Iterate through each person's folder
    for person_folder in os.listdir(dataset_dir):
        person_path = os.path.join(dataset_dir, person_folder)
        
        if not os.path.isdir(person_path):
            continue
        
        # Process each image in the folder
        for image_name in os.listdir(person_path):
            image_path = os.path.join(person_path, image_name)
            
            try:
                # Mock: Generate random encoding for demo (real would use face_recognition)
                mock_encoding = np.random.rand(128).tolist()  # 128-dim encoding
                known_face_encodings.append(mock_encoding)
                known_face_names.append(person_folder)
            except Exception as e:
                print(f"Error processing {image_path}: {e}")
                continue
    
    # Save encodings
    if known_face_encodings:
        with open('encodings.pkl', 'wb') as f:
            pickle.dump({
                'encodings': known_face_encodings,
                'names': known_face_names
            }, f)
        
        return jsonify({
            'message': 'Face encodings generated successfully',
            'total_encodings': len(known_face_encodings)
        }), 200
    
    return jsonify({'error': 'No dataset folder or images found'}), 400


# ============================================================================
# ATTENDANCE ENDPOINTS
# ============================================================================

@app.route('/api/attendance/start', methods=['POST'])
@jwt_required()
def start_attendance():
    """Start attendance session"""
    data = request.get_json()
    date = data.get('date', datetime.now().strftime('%Y-%m-%d'))
    
    return jsonify({
        'message': 'Attendance session started',
        'date': date,
        'status': 'active'
    }), 200


@app.route('/api/attendance/recognize', methods=['POST'])
@jwt_required()
def recognize_faces():
    """Recognize faces from image and mark attendance (mock implementation)"""
    data = request.get_json()
    image_data = data.get('image')  # Base64
    date = data.get('date', datetime.now().strftime('%Y-%m-%d'))
    
    if not image_data:
        return jsonify({'error': 'No image provided'}), 400
    
    # Load encodings
    if not os.path.exists('encodings.pkl'):
        return jsonify({'error': 'Face encodings not generated. Please generate encodings first'}), 400
    
    with open('encodings.pkl', 'rb') as f:
        data_dict = pickle.load(f)
        known_face_encodings = data_dict['encodings']
        known_face_names = data_dict['names']
    
    # Mock implementation: Randomly recognize 1-3 students for demo
    recognized_students = []
    if len(known_face_names) > 0:
        # Simulate detecting random number of faces
        num_detected = random.randint(1, min(3, len(known_face_names)))
        selected_indices = random.sample(range(len(known_face_names)), num_detected)
        
        for idx in selected_indices:
            recognized_students.append({
                'name': known_face_names[idx],
                'confidence': round(random.uniform(0.85, 0.99), 3)
            })
    
    return jsonify({
        'recognized': recognized_students,
        'count': len(recognized_students)
    }), 200


@app.route('/api/attendance/stop', methods=['POST'])
@jwt_required()
def stop_attendance():
    """Stop attendance session and finalize records"""
    data = request.get_json()
    date = data.get('date', datetime.now().strftime('%Y-%m-%d'))
    present_students = data.get('present_students', [])
    
    # Get all students
    all_students = list(students_collection.find({}, {'_id': 0, 'student_id': 1, 'name': 1, 'phone': 1}))
    
    # Mark attendance
    for student in all_students:
        status = 'Present' if student['student_id'] in present_students else 'Absent'
        
        # Check if already marked
        existing = attendance_collection.find_one({
            'student_id': student['student_id'],
            'date': date
        })
        
        if not existing:
            attendance_collection.insert_one({
                'student_id': student['student_id'],
                'name': student['name'],
                'phone': student['phone'],
                'date': date,
                'status': status,
                'timestamp': datetime.now().isoformat()
            })
    
    return jsonify({
        'message': 'Attendance finalized',
        'date': date,
        'total': len(all_students)
    }), 200


@app.route('/api/attendance/<date>', methods=['GET'])
@jwt_required()
def get_attendance(date):
    """Get attendance records for a specific date"""
    attendance_records = list(attendance_collection.find({
        'date': date
    }, {'_id': 0}))
    
    # Enrich with student info
    for record in attendance_records:
        student = StudentManager.get_student(record['student_id'])
        if student:
            record['roll_number'] = student.get('roll_number', 'N/A')
            record['branch'] = student.get('branch', 'N/A')
    
    present_count = sum(1 for r in attendance_records if r['status'] == 'Present')
    absent_count = sum(1 for r in attendance_records if r['status'] == 'Absent')
    
    return jsonify({
        'date': date,
        'records': attendance_records,
        'present': present_count,
        'absent': absent_count,
        'total': len(attendance_records)
    }), 200


@app.route('/api/attendance/absentees/<date>', methods=['GET'])
@jwt_required()
def get_absentees(date):
    """Get absentee list for a specific date"""
    absentees = list(attendance_collection.find({
        'date': date,
        'status': 'Absent'
    }, {'_id': 0}))
    
    # Enrich with student info
    for record in absentees:
        student = StudentManager.get_student(record['student_id'])
        if student:
            record['roll_number'] = student.get('roll_number', 'N/A')
            record['branch'] = student.get('branch', 'N/A')
    
    return jsonify({
        'date': date,
        'absentees': absentees,
        'count': len(absentees)
    }), 200


# ============================================================================
# SMS ENDPOINTS
# ============================================================================

from twilio.rest import Client

def send_twilio_sms(to_number, message):
    try:
        account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        from_number = os.getenv('TWILIO_PHONE_NUMBER')

        if not account_sid or not auth_token or not from_number:
            print("❌ Twilio credentials missing")
            return False

        # Format phone number
        phone = str(to_number).strip()

        if not phone.startswith("+"):
            if phone.startswith("91"):
                phone = "+" + phone
            else:
                phone = "+91" + phone

        print(f"[SMS] Sending to: {phone}")

        client = Client(account_sid, auth_token)

        msg = client.messages.create(
            body=message,
            from_=from_number,
            to=phone
        )

        print(f"[SMS] ✅ Sent successfully: {msg.sid}")
        return True

    except Exception as e:
        print(f"[SMS] ❌ Failed: {str(e)}")
        return False


# ============================================================================
# HEALTH CHECK
# ============================================================================



# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
