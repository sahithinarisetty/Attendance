# 📋 INSTALLATION & DEPLOYMENT GUIDE

## 🎯 Deployment Steps

This guide walks you through complete setup to production-ready system.

---

## Part 1: Environment Preparation

### 1.1 Install Python 3.12

```bash
# Download from https://www.python.org/downloads/
# Or use Windows Store: python 3.12
# Verify:
python --version  # Should show Python 3.12.x
```

### 1.2 Install Node.js

```bash
# Download from https://nodejs.org/
# LTS version recommended (v18 or v20)
# Verify:
node --version   # Should show v18.x or v20.x
npm --version    # Should show v9.x or v10.x
```

### 1.3 Install MongoDB

**Option A: Local Installation**
```bash
# Download: https://www.mongodb.com/try/download/community
# Install and start MongoDB service
# Verify connection:
mongo --version
```

**Option B: MongoDB Atlas (Cloud)**
```bash
1. Go to https://www.mongodb.com/cloud/atlas
2. Create free account
3. Create M0 (free) cluster
4. Get connection string: mongodb+srv://user:pass@...
5. Add to backend/.env as MONGO_URL
```

---

## Part 2: Backend Setup

### 2.1 Navigate to Backend Directory

```bash
cd c:\Projects\Myp\backend
```

### 2.2 Create Virtual Environment

```bash
# Create venv
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Linux/Mac)
source venv/bin/activate
```

### 2.3 Install Dependencies

```bash
# Upgrade pip
python -m pip install --upgrade pip

# Install requirements
pip install -r requirements.txt --only-binary=:all:

# Verify critical packages
python -c "import mediapipe; print('MediaPipe OK')"
python -c "import cv2; print('OpenCV OK')"
python -c "import pymongo; print('PyMongo OK')"
```

**Expected Output:**
```
MediaPipe OK
OpenCV OK
PyMongo OK
```

### 2.4 Configure Environment

Create/Edit `backend/.env`:

```env
# Flask Configuration
FLASK_ENV=development
DEBUG=True

# JWT Configuration
JWT_SECRET_KEY=your-super-secret-key-change-this-in-production-12345

# MongoDB Configuration
# Local:
MONGO_URL=mongodb://localhost:27017/
# OR Cloud (Atlas):
MONGO_URL=mongodb+srv://username:password@cluster.mongodb.net/

# Fast2SMS Configuration (Optional)
FAST2SMS_API_KEY=

# Server Configuration
HOST=0.0.0.0
PORT=5000
```

### 2.5 Verify Setup

```bash
# Test imports
python
>>> from auth import AuthManager, init_admin
>>> from mediapipe_face import face_recognizer
>>> from attendance import StudentManager, AttendanceManager
>>> print("All imports successful!")
>>> exit()

# Or run verification script (from project root)
python verify_setup.py
```

### 2.6 Start Backend Server

```bash
python app.py
```

**Expected Output:**
```
 * Running on http://0.0.0.0:5000
 * Debug mode: on
 * Restarting with reloader
✅ Default admin created: admin/admin123
 * WARNING: This is a development server...
```

**Keep this terminal open!**

---

## Part 3: Frontend Setup

### 3.1 Open New Terminal, Navigate to Frontend

```bash
cd c:\Projects\Myp\frontend
```

### 3.2 Install Dependencies

```bash
# Install npm packages
npm install

# Verify installation
npm list react react-router-dom bootstrap

# Expected: All packages listed with versions
```

### 3.3 Verify Configuration

Check `vite.config.js`:
```javascript
server: {
  port: 3000,
  proxy: {
    '/api': {
      target: 'http://localhost:5000',  // Backend URL
      changeOrigin: true,
    }
  }
}
```

### 3.4 Start Frontend Development Server

```bash
npm run dev
```

**Expected Output:**
```
VITE v5.0.8  ready in 345 ms

  ➜  Local:   http://localhost:3000/
  ➜  press q + enter to quit
```

**Keep this terminal open!**

---

## Part 4: Verify Complete System

### 4.1 Check Services Running

```bash
# Terminal 1: Backend should show
 * Running on http://0.0.0.0:5000

# Terminal 2: Frontend should show
➜  Local:   http://localhost:3000/

# Terminal 3 (optional): MongoDB
# mongod should be running if local installation
```

### 4.2 Test in Browser

Open: **http://localhost:3000**

You should see login page with:
- Title: "📸 Attendance System"
- Username field
- Password field
- Test credentials displayed

### 4.3 Login Test

Enter:
- **Username**: admin
- **Password**: admin123

Click **Login**

Expected: Redirect to Dashboard with statistics

### 4.4 Test Each Feature

1. **Register Student**
   - Navigate to "👤 Register Student"
   - Enter Student ID: 101
   - Enter Name: Test Student
   - Enter Phone: 9999999999
   - Start Camera → Capture Face
   - Click Register

2. **View Records**
   - Navigate to "📋 Records"
   - Select today's date
   - Should show empty or previous records

3. **API Test** (Terminal)
   ```bash
   # Get token from login response or test directly
   curl -X GET http://localhost:5000/api/students \
     -H "Authorization: Bearer YOUR_TOKEN"
   ```

---

## Part 5: MongoDB Setup & Verification

### 5.1 Verify MongoDB Connection

```python
# Open Python shell in backend virtual environment
python
>>> from pymongo import MongoClient
>>> client = MongoClient("mongodb://localhost:27017/")
>>> db = client["attendance_system"]
>>> admin_col = db["admin"]
>>> print(admin_col.find_one())
# Should show admin document or None (if fresh)
>>> exit()
```

### 5.2 Check Collections Created

```bash
# Using MongoDB Shell
mongo

> use attendance_system
> db.admin.findOne()
> db.students.find()
> db.attendance.find()

> exit
```

### 5.3 Create Indexes (Optional but Recommended)

```javascript
// In MongoDB Shell
use attendance_system

db.students.createIndex({ student_id: 1 })
db.students.createIndex({ face_label: 1 })

db.attendance.createIndex({ student_id: 1, date: 1 })
db.attendance.createIndex({ date: 1, status: 1 })

db.admin.createIndex({ username: 1 })
```

---

## Part 6: Optional - Fast2SMS Setup

### 6.1 Register Fast2SMS Account

1. Visit: https://www.fast2sms.com
2. Create free account
3. Verify email
4. Go to Dashboard → API
5. Copy API Key

### 6.2 Configure API Key

Edit `backend/.env`:
```env
FAST2SMS_API_KEY=your_api_key_from_fast2sms
```

### 6.3 Test SMS Feature

1. Register 2 students
2. Go to "✅ Take Attendance"
3. Recognize 1 student (mark as Present)
4. End attendance (other student marked Absent)
5. Go to "📱 SMS Alerts"
6. Select absent student → Send SMS

If configured correctly, SMS will be sent!

---

## Part 7: Production Deployment

### 7.1 Frontend Production Build

```bash
cd frontend
npm run build

# Creates 'dist' folder with optimized files
# Size: ~200KB gzipped
```

### 7.2 Backend Production Server

```bash
# Install Gunicorn
pip install gunicorn

# Run with Gunicorn (4 workers)
gunicorn -w 4 -b 0.0.0.0:5000 app:app

# Or with Waitress (Windows friendly)
pip install waitress
waitress-serve --port=5000 app:app
```

### 7.3 Serve Frontend

```bash
# Option 1: Using Nginx
# Point to 'frontend/dist' folder

# Option 2: Using Python
cd frontend/dist
python -m http.server 3000

# Option 3: Docker (if using containers)
# Dockerfile provided separately
```

### 7.4 Environment Variables for Production

```env
FLASK_ENV=production
DEBUG=False
JWT_SECRET_KEY=very-long-random-secret-key-32-chars-min
MONGO_URL=mongodb+srv://prod-user:prod-pass@prod-cluster.mongodb.net/
FAST2SMS_API_KEY=production_api_key
HOST=0.0.0.0
PORT=5000
```

---

## Part 8: Monitoring & Troubleshooting

### 8.1 Check Logs

```bash
# Backend logs (terminal output)
# Look for errors, warnings

# Frontend console (Browser Dev Tools)
# Press F12 → Console tab
# Look for errors, network issues
```

### 8.2 Common Issues

| Issue | Solution |
|-------|----------|
| Port 3000 in use | `npx kill-port 3000` |
| Port 5000 in use | `netstat -ano \| find ":5000"` |
| MongoDB not found | Start mongod or check connection string |
| Face not detected | Improve lighting, position face frontally |
| CORS errors | Check backend CORS enabled, frontend proxy configured |
| Token expired | Clear localStorage, login again |
| SMS not sending | Check API key, student phone number, internet |

### 8.3 Performance Monitoring

```bash
# Monitor Flask performance
# Add to app.py:
from werkzeug.middleware.profiler import ProfilerMiddleware
app.wsgi_app = ProfilerMiddleware(app.wsgi_app)

# Monitor frontend (Chrome DevTools)
# Performance tab → Record
# Check render times, network requests
```

---

## Part 9: Backup & Recovery

### 9.1 Backup MongoDB

```bash
# Export all data
mongodump --uri="mongodb://localhost:27017/" --out=backup/

# For specific database
mongodump --uri="mongodb://localhost:27017/" -d attendance_system --out=backup/

# Export as JSON
mongoexport --uri="mongodb://localhost:27017/attendance_system" -c students -o students.json
```

### 9.2 Restore MongoDB

```bash
# Restore from dump
mongorestore --uri="mongodb://localhost:27017/" backup/

# Restore from JSON
mongoimport --uri="mongodb://localhost:27017/attendance_system" -c students --jsonArray -f students.json
```

### 9.3 Backup PostgreSQL (if using instead of MongoDB)

```bash
# Frontend build artifacts
zip -r frontend_backup.zip frontend/dist/

# .env file (KEEP SAFE!)
cp backend/.env backend/.env.backup
```

---

## Part 10: Security Checklist

Before production deployment:

- [ ] Change JWT_SECRET_KEY to strong random string
- [ ] Enable HTTPS/SSL certificates
- [ ] Set DEBUG=False in production
- [ ] Update admin password from default "admin123"
- [ ] Restrict MongoDB access (add firewall rules)
- [ ] Enable MongoDB authentication
- [ ] Keep API keys in .env (not in code)
- [ ] Use environment-specific configurations
- [ ] Set up regular backups
- [ ] Monitor error logs
- [ ] Test with load balancer
- [ ] Use CDN for static files
- [ ] Implement rate limiting
- [ ] Add request logging
- [ ] Security headers (HSTS, CSP, X-Frame-Options)

---

## Part 11: Docker Deployment (Optional)

### 11.1 Docker Setup

Create `Dockerfile` in root:

```dockerfile
# Use multi-stage build
FROM node:18 AS frontend-builder
WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

FROM python:3.12
WORKDIR /app

# Install backend dependencies
COPY backend/requirements.txt ./
RUN pip install -r requirements.txt

# Copy backend code
COPY backend/ ./backend/

# Copy frontend build
COPY --from=frontend-builder /frontend/dist ./frontend/dist

# Expose ports
EXPOSE 5000

# Run server
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "backend.app:app"]
```

### 11.2 Build & Run Docker Image

```bash
# Build image
docker build -t attendance-system:1.0 .

# Run container
docker run -p 5000:5000 -e MONGO_URL="mongodb://mongo:27017/" attendance-system:1.0

# Or with docker-compose
docker-compose up
```

---

## Part 12: Final Verification Checklist

✅ Python 3.12 installed and in PATH  
✅ Node.js and npm installed  
✅ MongoDB running (local or Atlas)  
✅ Backend dependencies installed  
✅ Frontend dependencies installed  
✅ .env file configured correctly  
✅ Backend server running on 5000  
✅ Frontend server running on 3000  
✅ Login works with admin/admin123  
✅ Dashboard loads with statistics  
✅ Student registration works  
✅ Camera access working  
✅ Face capture working  
✅ MongoDB storing data  
✅ API endpoints responding  
✅ CSV export working  
✅ (Optional) SMS alerts working  

---

## 🎉 Deployment Complete!

Your Attendance System is now running in **development mode**.

### URLs:
- Frontend: http://localhost:3000
- Backend API: http://localhost:5000
- MongoDB: mongodb://localhost:27017 (if local)

### Next Steps:
1. Test all features thoroughly
2. Register sample students
3. Take attendance capture
4. View records and export
5. Configure SMS (optional)
6. For production: Follow Part 7

---

**Questions? Check README.md, QUICK_START.md, or PROJECT_SUMMARY.md**

**Happy Attendance Tracking! 📸✅**
