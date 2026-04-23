# MANUAL TESTING GUIDE - STEP BY STEP

**Quick verification that all fixes are working correctly**

---

## SETUP (5 minutes)

### Terminal 1 - Backend
```bash
cd c:\Projects\Myp\backend
python app.py
# Expected: "Running on http://127.0.0.1:5000"
```

### Terminal 2 - Frontend
```bash
cd c:\Projects\Myp\frontend
python -m http.server 8000
# Expected: "Serving HTTP on 0.0.0.0 port 8000"
```

### Terminal 3 - Tests
```bash
cd c:\Projects\Myp
python test_enhanced_system.py
# Expected: 100% pass rate (11/11 tests)
```

---

## TEST 1: LOGIN (1 minute)

1. Open browser: **http://127.0.0.1:8000**
2. See login page with:
   - ✓ Username field
   - ✓ Password field
   - ✓ 🔑 Login button
3. Enter:
   - Username: `admin`
   - Password: `admin123`
4. Click **🔑 Login**
5. **Expected Result:** ✅ Logged in, sidebar appears, dashboard loads

---

## TEST 2: CAMERA & REGISTRATION (3 minutes)

1. Click **👤 Register** in sidebar
2. Fill in form:
   - Student ID: `TEST_CAMERA_01`
   - Student Name: `Camera Test Student`
   - Roll Number: `A-100`
   - Branch: `Engineering`
   - Parent Phone: `9999999999`
3. See video element and buttons
4. Click **📷 Start Camera**
   - **Expected:** ✅ Live camera feed appears (NOT black screen)
   - **Expected:** ✅ Shows actual camera view
5. Position face in front of camera
6. Click **📸 Capture Photo**
   - **Expected:** ✅ Photo captured successfully message
   - **Expected:** ✅ Photo preview shown
   - **Expected:** ✅ Video feed stops automatically
   - **Expected:** ✅ Stop button hidden
7. Click **✅ Register Student**
   - **Expected:** ✅ Success message
   - **Expected:** ✅ Student added to database

---

## TEST 3: ATTENDANCE - ONLY DETECTED FACES (5 minutes)

### Setup
1. Register 2-3 students using steps from TEST 2
2. Note their names

### Actual Test
1. Click **✅ Attendance** in sidebar
2. Click **🎥 Start**
   - **Expected:** ✅ Message "Starting face recognition..."
   - **Expected:** ✅ "Waiting for face detection..."
3. Point camera at the face of the **FIRST student**
   - Wait 2-3 seconds
   - **Expected:** ✓ ONLY THAT STUDENT appears in recognized list
   - **Expected:** ✓ Shows "Marked Present + SMS Sent"
   - **Expected:** ✓ OTHER students NOT shown
4. Move camera away from face
5. Point camera at face of **SECOND student** (different person or photo)
   - Wait 2-3 seconds
   - **Expected:** ✓ ONLY THAT SECOND STUDENT appears
   - **Expected:** ✓ Both students now shown in list
   - **Expected:** ✓ Each marked with "Marked Present + SMS Sent"
6. Point camera at **empty space** or non-face object
   - Wait 2-3 seconds
   - **Expected:** ✓ NO new students added to list
   - **Expected:** ✓ System correctly ignores non-faces
7. Click **⏹️ Stop**
   - **Expected:** ✅ Message "Attendance capture stopped!"

---

## TEST 4: RECORDS - NEW FIELDS VISIBLE (2 minutes)

1. Click **📋 Records** in sidebar
2. Select today's date
3. Click **Load Records**
   - **Expected:** ✓ Table appears
   - **Expected:** ✓ Columns include:
     - Student ID
     - Name
     - **Roll Number** ← NEW FIELD
     - **Branch** ← NEW FIELD
     - Status
     - Time
4. Verify recognized students show "Present"
5. Verify data matches students registered

---

## TEST 5: LOGOUT & LOGIN PROTECTION (2 minutes)

1. Click **🔑 Logout** in header
   - **Expected:** ✅ Logged out
   - **Expected:** ✅ Login page appears
2. Refresh browser: F5
   - **Expected:** ✅ Still shows login page (not main app)
   - **Expected:** ✅ Token cleared from localStorage
3. Try entering wrong password: `wrongpass`
   - Click **🔑 Login**
   - **Expected:** ✅ Error message appears
   - **Expected:** ✅ NOT logged in
4. Login again with correct credentials
   - **Expected:** ✅ Works as expected

---

## TEST 6: DATABASE VERIFICATION (5 minutes)

Open MongoDB compass or mongo CLI:

```bash
# Connect to MongoDB
mongosh mongodb://localhost:27017/attendance_system

# Check students collection
db.students.find().pretty()
```

**Expected Fields in Each Student Document:**
- ✓ `student_id`
- ✓ `name`
- ✓ `roll_number` ← NEW
- ✓ `branch` ← NEW
- ✓ `parent_phone` ← NEW
- ✓ `face_label`
- ✓ `embedding` (array of 512 floats)
- ✓ `photo_data` (base64 encoded)
- ✓ `created_at` (timestamp)
- ✓ `updated_at` (timestamp)

**Expected in Attendance Collection:**
```bash
db.attendance.find().pretty()
```

- ✓ `student_id`
- ✓ `date` (YYYY-MM-DD format)
- ✓ `status` ("Present" or "Absent")
- ✓ `timestamp` (HH:MM:SS)

---

## TEST 7: SMS CONFIGURATION (Optional)

To enable actual SMS sending:

1. Get API key from: https://www.fast2sms.com
2. Create `.env` file in `c:\Projects\Myp\backend`:
   ```
   FAST2SMS_API_KEY=your_key_here
   ```
3. Restart backend
4. Register student with parent phone
5. Take attendance
   - **Expected:** ✅ SMS sent to parent phone
   - **Message Format:** "Your son/daughter {name} is present today at {time}. Regards, School Management"

---

## VERIFICATION CHECKLIST

- [ ] Camera shows live feed (not black screen)
- [ ] Only detected faces marked present (not all students)
- [ ] Roll number field visible during registration
- [ ] Branch field visible during registration
- [ ] Parent phone field visible during registration
- [ ] Photo captured successfully
- [ ] Attendance records show roll_number and branch
- [ ] Login required before accessing features
- [ ] Logout clears access
- [ ] Unprotected access returns error
- [ ] Tests pass 100% (11/11)

---

## TROUBLESHOOTING

### Camera still black?
- Check browser permissions (allow camera access)
- Ensure `autoplay muted playsinline` attributes in video element
- Try different browser (Chrome/Edge recommended)

### Only showing 1 face?
- System captures frames every 2 seconds
- Wait a moment between different faces
- Ensure good lighting for face detection

### Tests failing?
- Ensure backend is running on port 5000
- Ensure MongoDB is running
- Check for errors in terminal 1 (backend)
- Restart both backend and frontend

### SMS not sending?
- Without FAST2SMS_API_KEY, SMS logic still runs but doesn't send
- Tests will show "SMS API is configured" (test still passes)
- Configure API key to actually send SMS

---

**All features working correctly when all checks pass!** ✅
