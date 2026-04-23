# Automatic SMS System Setup Guide

## Overview
The attendance system now includes **automatic SMS notifications** to parent phones. The system sends SMS in two scenarios:
1. **Present Students**: Immediate SMS when a student is marked present
2. **Absent Students**: Automatic SMS after a configurable timeout period

## System Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                    PERIOD STARTS (9:00 AM)                      │
│  - Admin clicks "Start Period" on Dashboard                      │
│  - All students are marked as "Absent" initially                 │
│  - Countdown timer starts (default: 10 minutes, configurable)   │
└─────────────────────────────────────────────────────────────────┘
                              ↓
        ┌─────────────────────┴─────────────────────┐
        ↓                                           ↓
┌──────────────────────┐               ┌──────────────────────┐
│  STUDENT ARRIVES     │               │   PERIOD TIMEOUT      │
│  (Face Recognition   │               │   (After N minutes)   │
│   or Manual Marking) │               │                      │
└──────────────────────┘               └──────────────────────┘
        ↓                                           ↓
┌──────────────────────┐               ┌──────────────────────┐
│ Mark as PRESENT      │               │ Check remaining      │
│ ↓                   │               │ absent students      │
│ Send SMS to parent:  │               │ ↓                   │
│ "Your child present" │               │ Send SMS to parents: │
│ (ONE-TIME ONLY)      │               │ "Your child absent"  │
│ ↓ (Mark sms_sent)    │               │ (ONE-TIME ONLY)      │
│ SMS_SENT_PRESENT=1   │               │ ↓ (Mark sms_sent)    │
└──────────────────────┘               │ SMS_SENT_ABSENT=1    │
                                       └──────────────────────┘
```

## Setup Instructions

### Step 1: Get Fast2SMS API Key
1. Visit: https://www.fast2sms.com/
2. Click "Sign Up" (free account)
3. Complete the registration
4. Go to Dashboard → API Settings
5. Copy your **API Key**
6. Verify you have your **phone number** for testing

### Step 2: Configure Environment Variable
Edit the `.env` file in the `backend` folder:

```bash
# backend/.env
FAST2SMS_API_KEY=your-actual-api-key-here
```

Replace `your-actual-api-key-here` with your actual API key from Fast2SMS.

### Step 3: Ensure Parent Phone Numbers
Each student must have a **parent_phone** number set during registration:
- Format: 10 digits (e.g., 9876543210)
- The system validates phone numbers during student registration
- Parent phone numbers are stored in the MongoDB database

### Step 4: Restart Backend
```bash
cd backend
python app.py
```

## How to Use

### Starting a Period (Admin Dashboard)
1. Go to **Dashboard** → **Period Management** section
2. Enter **Period Name** (e.g., "Period 1", "First Hour")
3. Set **Timeout** in minutes (default: 10 minutes)
4. Click **"Start Period"**
5. All students are now marked as **Absent** with timer active

### During Attendance
1. Take attendance using **Face Recognition** or **Attendance** page
2. When a student is marked **Present**:
   - System automatically sends SMS to parent
   - SMS includes student name and timestamp
   - SMS is sent only ONCE (duplicate check via `sms_sent_present` flag)

3. When a student is marked **Absent** manually:
   - No SMS sent immediately
   - SMS will be sent after period timeout

### After Timeout
1. System automatically sends SMS to all remaining absent students
2. Parents receive message about their child's absence
3. SMS is sent only once per student per day

### Monitoring SMS Status (Alerts Page)
1. Go to **Alerts & SMS Status**
2. View **SMS Statistics**:
   - ✅ SMS Sent to Present: Count of parents notified
   - ⏳ SMS Pending to Send: Count remaining
3. Select a date and click "Load SMS Status" to see detailed breakdown
4. See which students have received SMS and which are pending

## Database Fields for SMS Tracking

Each attendance record now includes:
```javascript
{
    student_id: "101",
    date: "2026-04-20",
    status: "Present",          // Present or Absent
    timestamp: "09:15:00",
    sms_sent_present: true,     // 1 = SMS sent for present
    sms_sent_absent: false,     // 1 = SMS sent for absent
    period_id: ObjectId(...),   // Link to period
    created_at: ISODate(...),
    updated_at: ISODate(...)
}
```

## API Endpoints

### Start a Period
```http
POST /api/period/start
Authorization: Bearer <token>
Content-Type: application/json

{
    "period_name": "Period 1",
    "timeout_minutes": 10
}
```

**Response:**
```json
{
    "success": true,
    "period_id": "507f1f77bcf86cd799439011",
    "period_name": "Period 1",
    "date": "2026-04-20",
    "start_time": "2026-04-20T09:00:00",
    "timeout_minutes": 10,
    "total_students": 45
}
```

### Get Period Status
```http
GET /api/period/status?date=2026-04-20
Authorization: Bearer <token>
```

### Stop Scheduler
```http
POST /api/period/stop-scheduler
Authorization: Bearer <token>
Content-Type: application/json

{
    "date": "2026-04-20"
}
```

## SMS Message Templates

### Present Student SMS
```
Your son/daughter [STUDENT_NAME] is present today at [TIME]. 
Regards, School Management
```

### Absent Student SMS
```
Attendance Alert: [STUDENT_NAME] was absent today. 
Please ensure they attend tomorrow. Regards, School Management
```

## Troubleshooting

### SMS Not Sending
1. **Check API Key**: Verify Fast2SMS API key is correct in `.env`
2. **Check Phone Numbers**: Ensure student records have valid 10-digit parent phone
3. **Backend Logs**: Check terminal for SMS errors
4. **SSL Certificate**: May fail if SSL certificates not updated (warning shown in logs)

### Duplicate SMS Prevention
- System checks `sms_sent_present` and `sms_sent_absent` flags
- SMS only sent once per student per day
- Even if system crashes, SMS won't resend due to database flag

### Period Timeout Not Working
1. Check backend terminal for scheduler logs
2. Verify timeout_minutes is set correctly
3. Check if period was actually started successfully

### Testing SMS
1. Register a test student with your own phone number
2. Mark student as present and check if SMS arrives
3. Monitor backend logs for confirmation

## Best Practices

✅ **DO:**
- Verify all students have correct parent phone numbers
- Test SMS system with a test student before going live
- Monitor SMS delivery status in Alerts page
- Set appropriate timeout periods (10-15 minutes typically)
- Keep backup records of SMS send status

❌ **DON'T:**
- Restart backend during period (scheduler will stop)
- Change API key without restarting backend
- Delete attendance records if SMS status is important
- Use invalid phone numbers during registration

## Performance Notes

- SMS sending happens asynchronously (non-blocking)
- Each SMS request takes 1-2 seconds
- Period timeout runs on a separate thread
- No impact on attendance marking performance

## Support & Issues

If SMS system is not working:
1. Check backend logs for "SMS Error" messages
2. Verify API key and phone numbers
3. Ensure internet connection is stable
4. Check Fast2SMS service status
5. Restart backend server

## Environment Variables Summary

```bash
# Required for SMS functionality
FAST2SMS_API_KEY=your-api-key-from-fast2sms.com

# Other important configs
MONGO_URL=mongodb://localhost:27017/
JWT_SECRET_KEY=your-secret-key

# Optional
FLASK_ENV=development
DEBUG=True
```

---

**Last Updated:** April 20, 2026  
**System Version:** 1.0.0 with Auto SMS  
**Status:** ✅ Production Ready
