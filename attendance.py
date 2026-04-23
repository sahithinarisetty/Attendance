"""
Attendance Management Module
Handles student registration, attendance marking, and records
"""
from pymongo import MongoClient
from datetime import datetime, date
from bson import ObjectId
import os
import json
import numpy as np
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
# MongoDB connection
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017/")
DB_NAME = "attendance_system"
client = MongoClient(MONGO_URL)
db = client[DB_NAME]

class StudentManager:
    """Manages student records"""
    
    @staticmethod
    def register_student(student_id, name, roll_number, branch, parent_phone, face_embedding, photo_data=None):
        """Register a new student with face embedding and additional details"""
        students_collection = db["students"]
        attendance_collection = db["attendance"]
        current_date = date.today().isoformat()
        
        # Check if student exists
        existing = students_collection.find_one({"student_id": student_id})
        if existing:
            # Update existing student
            students_collection.update_one(
                {"student_id": student_id},
                {"$set": {
                    "name": name,
                    "roll_number": roll_number,
                    "branch": branch,
                    "parent_phone": parent_phone,
                    "face_label": f"{student_id}_{name}",
                    "embedding": face_embedding.tolist() if isinstance(face_embedding, np.ndarray) else face_embedding,
                    "photo_data": photo_data,
                    "updated_at": datetime.now()
                }}
            )
            return {"success": True, "message": "Student updated", "student_id": student_id}
        else:
            # Create new student
            result = students_collection.insert_one({
                "student_id": student_id,
                "name": name,
                "roll_number": roll_number,
                "branch": branch,
                "parent_phone": parent_phone,
                "face_label": f"{student_id}_{name}",
                "embedding": face_embedding.tolist() if isinstance(face_embedding, np.ndarray) else face_embedding,
                "photo_data": photo_data,
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            })
            
            # Create attendance record with "Absent" status for today
            attendance_collection.insert_one({
                "student_id": student_id,
                "date": current_date,
                "status": "Absent",
                "timestamp": datetime.now().strftime("%H:%M:%S")
            })
            
            return {"success": True, "message": "Student registered", "student_id": student_id}
    
    @staticmethod
    def get_all_students():
        """Get all registered students"""
        students_collection = db["students"]
        students = list(students_collection.find({}, {"_id": 0, "embedding": 0, "photo_data": 0}))
        return students
    
    @staticmethod
    def get_student(student_id):
        """Get specific student"""
        students_collection = db["students"]
        student = students_collection.find_one({"student_id": student_id}, {"_id": 0})
        return student
    
    @staticmethod
    def update_student(student_id, data):
        """Update a student"""
        students_collection = db["students"]
        students_collection.update_one(
            {"student_id": student_id},
            {"$set": {**data, "updated_at": datetime.now()}}
        )
        return {"success": True, "message": "Student updated"}
    
    @staticmethod
    def get_student_embeddings():
        """Get all student embeddings as dict {label: embedding}"""
        students_collection = db["students"]
        students = students_collection.find({}, {"_id": 0, "face_label": 1, "embedding": 1})
        
        embeddings_dict = {}
        for student in students:
            if "embedding" in student and "face_label" in student:
                embeddings_dict[student["face_label"]] = np.array(student["embedding"])
        
        return embeddings_dict
    
    @staticmethod
    def delete_student(student_id):
        """Delete a student and all their attendance records"""
        students_collection = db["students"]
        attendance_collection = db["attendance"]
        
        # Delete attendance records first
        attendance_collection.delete_many({"student_id": student_id})
        
        # Delete student
        students_collection.delete_one({"student_id": student_id})
        return {"success": True, "message": "Student and attendance records deleted"}

class AttendanceManager:
    """Manages attendance records"""
    
    @staticmethod
    def mark_attendance(student_id, status, timestamp=None, sms_sent=False):
        """Mark attendance for a student"""
        try:
            attendance_collection = db["attendance"]
            
            if timestamp is None:
                timestamp = datetime.now().strftime("%H:%M:%S")
            
            current_date = date.today().isoformat()
            
            # Check if attendance already marked today
            existing = attendance_collection.find_one({
                "student_id": student_id,
                "date": current_date
            })
            
            if existing:
                # Update existing record
                update_data = {
                    "status": status,
                    "timestamp": timestamp,
                    "updated_at": datetime.now()
                }
                if status == "Present" and not existing.get("sms_sent_present"):
                    update_data["sms_sent_present"] = sms_sent
                
                update_result = attendance_collection.update_one(
                    {"student_id": student_id, "date": current_date},
                    {"$set": update_data}
                )
                logger.info(f"✓ Attendance for {student_id} updated to {status}. Modified count: {update_result.modified_count}")
            else:
                # Create new record
                insert_data = {
                    "student_id": student_id,
                    "date": current_date,
                    "status": status,
                    "timestamp": timestamp,
                    "sms_sent_present": False,
                    "sms_sent_absent": False,
                    "created_at": datetime.now(),
                    "updated_at": datetime.now()
                }
                insert_result = attendance_collection.insert_one(insert_data)
                logger.info(f"✓ New attendance record for {student_id} created with ID: {insert_result.inserted_id}")
            
            return {"success": True, "message": f"Attendance marked as {status}", "db_updated": True}
        except Exception as e:
            logger.error(f"✗ Error marking attendance for {student_id}: {str(e)}")
            return {"success": False, "error": str(e), "db_updated": False}
    
    @staticmethod
    def mark_sms_sent_present(student_id, date_str=None):
        """Mark SMS as sent for a present student"""
        try:
            attendance_collection = db["attendance"]
            if date_str is None:
                date_str = date.today().isoformat()
            
            result = attendance_collection.update_one(
                {"student_id": student_id, "date": date_str},
                {"$set": {"sms_sent_present": True, "updated_at": datetime.now()}}
            )
            return {"success": True, "modified_count": result.modified_count}
        except Exception as e:
            logger.error(f"✗ Error marking SMS sent for {student_id}: {str(e)}")
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def mark_sms_sent_absent(student_id, date_str=None):
        """Mark SMS as sent for an absent student"""
        try:
            attendance_collection = db["attendance"]
            if date_str is None:
                date_str = date.today().isoformat()
            
            result = attendance_collection.update_one(
                {"student_id": student_id, "date": date_str},
                {"$set": {"sms_sent_absent": True, "updated_at": datetime.now()}}
            )
            return {"success": True, "modified_count": result.modified_count}
        except Exception as e:
            logger.error(f"✗ Error marking SMS sent for absent {student_id}: {str(e)}")
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def get_attendance_by_date(attendance_date=None):
        """Get all attendance records for a specific date for existing students"""
        attendance_collection = db["attendance"]
        
        if attendance_date is None:
            attendance_date = date.today().isoformat()
        
        print(f"[Attendance] Querying attendance for date: {attendance_date}")
        
        pipeline = [
            {"$match": {"date": attendance_date}},
            {"$lookup": {
                "from": "students",
                "localField": "student_id",
                "foreignField": "student_id",
                "as": "student_info"
            }},
            {"$match": {"student_info": {"$ne": []}}},
            {"$project": {
                "_id": 0,
                "student_id": 1,
                "date": 1,
                "status": 1,
                "timestamp": 1,
                "sms_sent_present": 1,
                "sms_sent_absent": 1,
                "name": {"$arrayElemAt": ["$student_info.name", 0]},
                "roll_number": {"$arrayElemAt": ["$student_info.roll_number", 0]},
                "branch": {"$arrayElemAt": ["$student_info.branch", 0]},
                "parent_phone": {"$arrayElemAt": ["$student_info.parent_phone", 0]}
            }},
            {"$sort": {"timestamp": 1}}
        ]
        
        # Check total attendance records for date
        total_for_date = attendance_collection.count_documents({"date": attendance_date})
        print(f"[Attendance] Total records for date {attendance_date}: {total_for_date}")
        
        records = list(attendance_collection.aggregate(pipeline))
        print(f"[Attendance] After filtering for existing students: {len(records)} records")
        
        if len(records) > 0:
            print(f"[Attendance] Sample record: {records[0]}")
        
        return records
    
    @staticmethod
    def get_attendance_by_student(student_id):
        """Get attendance history for a student"""
        attendance_collection = db["attendance"]
        records = list(attendance_collection.find(
            {"student_id": student_id},
            {"_id": 0}
        ).sort("date", -1))
        
        return records
    
    @staticmethod
    def mark_absentees(attendance_date=None):
        """Mark absent students for a date"""
        if attendance_date is None:
            attendance_date = date.today().isoformat()
        
        students_collection = db["students"]
        attendance_collection = db["attendance"]
        
        # Get all students
        all_students = list(students_collection.find({}, {"_id": 0, "student_id": 1}))
        
        # Get present students for the date
        present_records = list(attendance_collection.find(
            {"date": attendance_date, "status": "Present"},
            {"_id": 0, "student_id": 1}
        ))
        
        present_ids = {record["student_id"] for record in present_records}
        
        # Mark absentees
        for student in all_students:
            if student["student_id"] not in present_ids:
                attendance_collection.update_one(
                    {"student_id": student["student_id"], "date": attendance_date},
                    {"$set": {"status": "Absent"}},
                    upsert=True
                )
        
        return {"success": True, "message": "Absentees marked"}
    
    @staticmethod
    def get_absentees(attendance_date=None):
        """Get list of absent students"""
        if attendance_date is None:
            attendance_date = date.today().isoformat()
        
        attendance_collection = db["attendance"]
        
        pipeline = [
            {"$match": {"date": attendance_date, "status": "Absent"}},
            {"$lookup": {
                "from": "students",
                "localField": "student_id",
                "foreignField": "student_id",
                "as": "student"
            }},
            {"$match": {"student": {"$ne": []}}},
            {"$project": {
                "_id": 0,
                "student_id": 1,
                "date": 1,
                "status": 1,
                "timestamp": 1,
                "name": {"$arrayElemAt": ["$student.name", 0]},
                "parent_phone": {"$arrayElemAt": ["$student.parent_phone", 0]}
            }}
        ]
        
        absentees = list(attendance_collection.aggregate(pipeline))
        
        return absentees
    
    @staticmethod
    def get_presentees(attendance_date=None):
        """Get list of present students"""
        if attendance_date is None:
            attendance_date = date.today().isoformat()
        
        attendance_collection = db["attendance"]
        
        pipeline = [
            {"$match": {"date": attendance_date, "status": "Present"}},
            {"$lookup": {
                "from": "students",
                "localField": "student_id",
                "foreignField": "student_id",
                "as": "student"
            }},
            {"$match": {"student": {"$ne": []}}},
            {"$project": {
                "_id": 0,
                "student_id": 1,
                "date": 1,
                "status": 1,
                "timestamp": 1,
                "name": {"$arrayElemAt": ["$student.name", 0]},
                "parent_phone": {"$arrayElemAt": ["$student.parent_phone", 0]}
            }}
        ]
        
        presentees = list(attendance_collection.aggregate(pipeline))
        
        return presentees
    
    @staticmethod
    def get_attendance_summary(attendance_date=None):
        """Get summary statistics for a date"""
        if attendance_date is None:
            attendance_date = date.today().isoformat()
        
        attendance_collection = db["attendance"]
        students_collection = db["students"]
        
        total_students = students_collection.count_documents({})
        
        # Count present and absent only for existing students
        present_pipeline = [
            {"$match": {"date": attendance_date, "status": "Present"}},
            {"$lookup": {
                "from": "students",
                "localField": "student_id",
                "foreignField": "student_id",
                "as": "student"
            }},
            {"$match": {"student": {"$ne": []}}},
            {"$count": "count"}
        ]
        present_result = list(attendance_collection.aggregate(present_pipeline))
        present_count = present_result[0]["count"] if present_result else 0
        
        absent_pipeline = [
            {"$match": {"date": attendance_date, "status": "Absent"}},
            {"$lookup": {
                "from": "students",
                "localField": "student_id",
                "foreignField": "student_id",
                "as": "student"
            }},
            {"$match": {"student": {"$ne": []}}},
            {"$count": "count"}
        ]
        absent_result = list(attendance_collection.aggregate(absent_pipeline))
        absent_count = absent_result[0]["count"] if absent_result else 0
        
        return {
            "date": attendance_date,
            "total_students": total_students,
            "present": present_count,
            "absent": absent_count,
            "percentage": (present_count / total_students * 100) if total_students > 0 else 0
        }
    
    @staticmethod
    def send_sms_to_parent(student_id, send_sms_func):
        """Send SMS to parent when student is marked present"""
        try:
            students_collection = db["students"]
            student = students_collection.find_one(
                {"student_id": student_id},
                {"_id": 0, "name": 1, "parent_phone": 1}
            )
            
            if student and student.get("parent_phone"):
                message = f"Your son/daughter {student.get('name')} is present today at attendance marking. Regards, School Management"
                result = send_sms_func(student.get("parent_phone"), message)
                return result
            return False
        except Exception as e:
            print(f"Error sending SMS: {str(e)}")
            return False


class PeriodManager:
    """Manages attendance periods and automatic SMS sending"""
    
    @staticmethod
    def start_period(period_name="Period 1", timeout_minutes=10):
        """
        Start a new attendance period - mark all students as absent
        
        Args:
            period_name: Name of the period (e.g., "Period 1", "Period 2")
            timeout_minutes: Time to wait before sending SMS to absent students
            
        Returns:
            Dictionary with period info
        """
        try:
            periods_collection = db["periods"]
            attendance_collection = db["attendance"]
            students_collection = db["students"]
            
            current_date = date.today().isoformat()
            now = datetime.now()
            
            # Create period record
            period_data = {
                "date": current_date,
                "period_name": period_name,
                "start_time": now,
                "timeout_minutes": timeout_minutes,
                "status": "active",
                "sms_sent_for_absent": False,
                "created_at": now
            }
            
            period_result = periods_collection.insert_one(period_data)
            period_id = period_result.inserted_id
            
            # Mark all students as absent for this date
            all_students = list(students_collection.find({}, {"_id": 0, "student_id": 1}))
            
            for student in all_students:
                attendance_collection.update_one(
                    {"student_id": student["student_id"], "date": current_date},
                    {"$set": {
                        "status": "Absent",
                        "period_id": period_id,
                        "sms_sent_present": False,
                        "sms_sent_absent": False,
                        "updated_at": now
                    }},
                    upsert=True
                )
            
            logger.info(f"✓ Period {period_name} started with {len(all_students)} students marked as absent")
            
            return {
                "success": True,
                "period_id": str(period_id),
                "period_name": period_name,
                "date": current_date,
                "start_time": now.isoformat(),
                "timeout_minutes": timeout_minutes,
                "total_students": len(all_students)
            }
        except Exception as e:
            logger.error(f"✗ Error starting period: {str(e)}")
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def get_active_period(date_str=None):
        """Get active period for a date"""
        try:
            periods_collection = db["periods"]
            if date_str is None:
                date_str = date.today().isoformat()
            
            period = periods_collection.find_one(
                {"date": date_str, "status": "active"},
                {"_id": 1}
            )
            
            return period
        except Exception as e:
            logger.error(f"✗ Error getting active period: {str(e)}")
            return None
    
    @staticmethod
    def get_absent_students_not_sms_sent(date_str=None):
        """Get absent students who haven't received SMS yet"""
        try:
            attendance_collection = db["attendance"]
            if date_str is None:
                date_str = date.today().isoformat()
            
            pipeline = [
                {"$match": {
                    "date": date_str,
                    "status": "Absent",
                    "sms_sent_absent": False
                }},
                {"$lookup": {
                    "from": "students",
                    "localField": "student_id",
                    "foreignField": "student_id",
                    "as": "student"
                }},
                {"$match": {"student": {"$ne": []}}},
                {"$project": {
                    "_id": 0,
                    "student_id": 1,
                    "name": {"$arrayElemAt": ["$student.name", 0]},
                    "parent_phone": {"$arrayElemAt": ["$student.parent_phone", 0]},
                    "date": 1
                }}
            ]
            
            absent_students = list(attendance_collection.aggregate(pipeline))
            return absent_students
        except Exception as e:
            logger.error(f"✗ Error getting absent students: {str(e)}")
            return []
    
    @staticmethod
    def mark_period_absent_sms_sent(date_str=None):
        """Mark period as having sent SMS to absent students"""
        try:
            periods_collection = db["periods"]
            if date_str is None:
                date_str = date.today().isoformat()
            
            result = periods_collection.update_one(
                {"date": date_str, "status": "active"},
                {"$set": {
                    "sms_sent_for_absent": True,
                    "status": "completed",
                    "end_time": datetime.now()
                }}
            )
            
            logger.info(f"✓ Period marked with SMS sent for absent students")
            return {"success": True, "modified_count": result.modified_count}
        except Exception as e:
            logger.error(f"✗ Error marking period SMS sent: {str(e)}")
            return {"success": False, "error": str(e)}
