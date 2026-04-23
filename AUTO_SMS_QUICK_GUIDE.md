# Auto SMS System - Quick Reference

## Where SMS is Sent From?

The Auto SMS system is built into the attendance backend and sends SMS from **two locations**:

### 1. **Face Recognition Endpoint** (`/api/recognize-faces`)
**Location:** `backend/app.py` (Line ~254-273)

When a student's face is recognized:
```python
# Auto-mark attendance and send SMS for each recognized student
student = StudentManager.get_student(student_id)
if student and student.get('parent_phone') and api_key:
    message = f"Your son/daughter {student_name} is present today at {time}..."
    if send_fast2sms(api_key, parent_phone, message):
        AttendanceManager.mark_sms_sent_present(student_id, current_date)
```

**When:** Immediately when student is recognized via camera
**SMS Type:** "Student is PRESENT"

---

### 2. **Period Scheduler Thread** (`schedule_absent_sms()`)
**Location:** `backend/app.py` (Line ~461-525)

After period timeout (default 10 minutes):
```python
def schedule_absent_sms(delay_seconds, date_str):
    # Wait for the specified time
    # Then get absent students who haven't received SMS yet
    absent_students = PeriodManager.get_absent_students_not_sms_sent(date_str)
    
    # Send SMS to each absent student's parent
    for student in absent_students:
        message = f"Attendance Alert: {student_name} was absent today..."
        if send_fast2sms(api_key, parent_phone, message):
            AttendanceManager.mark_sms_sent_absent(student_id, date_str)
```

**When:** After configurable timeout (default 10 minutes from period start)
**SMS Type:** "Student is ABSENT"

---

## System Architecture

```
FRONTEND (index.html)
    ├── Dashboard Page
    │   └── Period Management
    │       └── Start Period Button
    │           ↓ (calls /api/period/start)
    │
    └── Alerts Page
        └── SMS Status Display
            └── Shows SMS sent/pending counts
            └── Detailed SMS status table

BACKEND (Flask - app.py)
    ├── POST /api/period/start
    │   └── Calls PeriodManager.start_period()
    │   └── Starts async scheduler thread
    │
    ├── POST /api/recognize-faces
    │   ├── Recognizes student face
    │   ├── Marks attendance as PRESENT
    │   └── Sends SMS to parent (async)
    │
    ├── Scheduler Thread (schedule_absent_sms)
    │   └── Waits for timeout
    │   └── Gets absent students
    │   └── Sends bulk SMS
    │   └── Updates database flags
    │
    └── POST /api/attendance/mark
        ├── Manual attendance marking
        └── No auto SMS (only for recognized faces)

DATABASE (MongoDB)
    ├── attendance collection
    │   └── sms_sent_present: boolean (1 = SMS sent)
    │   └── sms_sent_absent: boolean (1 = SMS sent)
    │
    └── periods collection
        └── Tracks period timing and SMS status
```

---

## SMS Sending Flow

### PRESENT Student SMS
```
1. Student arrives in class
   ↓
2. Admin uses "Take Attendance" page
   - Enables camera/face recognition
   ↓
3. Student's face is recognized
   ↓
4. Attendance marked as PRESENT
   ↓
5. Check if SMS already sent (sms_sent_present flag)
   ↓ NO DUPLICATE
6. Send SMS to parent:
   "Your son/daughter [NAME] is present today at [TIME]"
   ↓
7. Mark sms_sent_present = true in database
```

### ABSENT Student SMS
```
1. Period starts via Dashboard
   - All students marked ABSENT initially
   - 10-minute timer starts (configurable)
   ↓
2. During 10 minutes:
   - Students can be marked PRESENT
   - SMS sent immediately for each present student
   ↓
3. After 10 minutes:
   - Scheduler wakes up
   ↓
4. Get all students still marked ABSENT
   AND who haven't received SMS yet (sms_sent_absent = false)
   ↓
5. Send SMS to each parent:
   "Attendance Alert: [NAME] was absent today..."
   ↓
6. Mark sms_sent_absent = true in database
```

---

## Configuration

### Files to Configure:

**1. backend/.env**
```env
FAST2SMS_API_KEY=your-fast2sms-api-key-here
```

**2. Period Timeout (Frontend - Dashboard)**
- Default: 10 minutes
- Configurable before starting period
- Can be changed to 5, 15, 20+ minutes as needed

---

## Database Schema - SMS Tracking

```javascript
// attendance collection document
{
    _id: ObjectId,
    student_id: "101",
    date: "2026-04-20",
    status: "Present",                // or "Absent"
    timestamp: "09:15:00",
    period_id: ObjectId(...),         // Links to period
    
    // SMS Tracking Flags (NEW)
    sms_sent_present: false,          // 1 if SMS sent for present
    sms_sent_absent: false,           // 1 if SMS sent for absent
    
    created_at: ISODate(...),
    updated_at: ISODate(...)
}
```

---

## One-Time SMS Per Student Per Day

**How it works:**
```python
# Before sending SMS to present student
existing = attendance_collection.find_one({
    "student_id": student_id,
    "date": current_date
})

# Check if SMS already sent
if existing and existing.get('sms_sent_present'):
    # Skip SMS - already sent
    return
else:
    # Send SMS
    send_fast2sms(api_key, phone, message)
    # Mark as sent
    mark_sms_sent_present(student_id, date)
```

---

## Monitoring SMS Status

### SMS Status Page Features:
1. **SMS Statistics Box**
   - Shows total SMS sent to PRESENT students
   - Shows total SMS PENDING to send to ABSENT students

2. **Detailed Table**
   - Student ID, Name, Phone
   - Attendance Status (Present/Absent)
   - SMS Status (✅ Sent / ⏳ Pending / ❌ Not Sent)

3. **Manual Status Check**
   - Select any date
   - View SMS history for that date

---

## Key Features Implemented

✅ **Automatic SMS on Present** - No button, automatic when face recognized
✅ **Automatic SMS on Absent** - After timeout, automatic bulk send
✅ **No Duplicates** - Database flags prevent duplicate SMS
✅ **Period Management** - Configurable timeout per period
✅ **SMS Status Tracking** - View history and pending SMS
✅ **One-time Per Day** - Each student gets SMS once per day max
✅ **Parent Phone Storage** - Stored with each student record
✅ **API Integration** - Fast2SMS API for actual SMS sending
✅ **Scheduler Thread** - Non-blocking async SMS sending
✅ **Error Handling** - Graceful handling of SMS failures

---

## Testing the System

### Test Case 1: Present Student SMS
1. Register a test student with your phone number
2. Start a period on Dashboard
3. Use face recognition to mark attendance
4. ✅ You should receive SMS within 2 seconds

### Test Case 2: Absent Student SMS
1. Register test student #2 with your phone number
2. Start a period with 1-minute timeout
3. Don't mark attendance for the student
4. ✅ After 1 minute, you should receive SMS

### Test Case 3: No Duplicate SMS
1. Repeat Test Case 1 twice for same student
2. ✅ Should receive SMS only once
3. Check SMS Status page - sms_sent_present should be true

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| SMS not sending | Check API key in .env, restart backend |
| Wrong phone number | Verify 10 digits, no special characters |
| Duplicate SMS | Check database flags (sms_sent_present/absent) |
| Timeout not working | Verify backend is running, check logs |
| SSL Certificate Error | May show in logs, but SMS will retry |

---

**System Status:** ✅ Ready for Production  
**Last Updated:** April 20, 2026
