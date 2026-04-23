import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import 'bootstrap/dist/css/bootstrap.min.css';

// Services
import { authService, tokenUtils } from './services/api';

// Pages
import LoginPage from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import RegisterStudentPage from './pages/RegisterStudentPage';
import AttendancePage from './pages/AttendancePage';
import RecordsPage from './pages/RecordsPage';
import SMSAlertsPage from './pages/SMSAlertsPage';

// Components
import ProtectedRoute from './components/ProtectedRoute';
import Sidebar from './components/Sidebar';

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [loading, setLoading] = useState(true);
  const [username, setUsername] = useState('');

  useEffect(() => {
    verifyAuth();
  }, []);

  const verifyAuth = async () => {
    try {
      if (tokenUtils.getToken() && !tokenUtils.isTokenExpired()) {
        await authService.verifyToken();
        setIsAuthenticated(true);
        setUsername(tokenUtils.getUsername() || 'Admin');
      } else {
        setIsAuthenticated(false);
        tokenUtils.logout();
      }
    } catch (error) {
      console.error('Auth verification failed:', error);
      setIsAuthenticated(false);
      tokenUtils.logout();
    } finally {
      setLoading(false);
    }
  };

  const handleLogin = (token, user) => {
    tokenUtils.setToken(token);
    tokenUtils.setUsername(user);
    setIsAuthenticated(true);
    setUsername(user);
  };

  const handleLogout = () => {
    tokenUtils.logout();
    setIsAuthenticated(false);
    setUsername('');
  };

  if (loading) {
    return (
      <div className="d-flex justify-content-center align-items-center" style={{ height: '100vh' }}>
        <div className="spinner-border" role="status">
          <span className="visually-hidden">Loading...</span>
        </div>
      </div>
    );
  }

  return (
    <Router>
      <Toaster position="top-right" />
      <div className="d-flex">
        {isAuthenticated && <Sidebar username={username} onLogout={handleLogout} />}
        <main style={{ flex: 1 }}>
          <Routes>
            <Route
              path="/login"
              element={
                isAuthenticated ? <Navigate to="/dashboard" /> : <LoginPage onLogin={handleLogin} />
              }
            />
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute isAuthenticated={isAuthenticated}>
                  <DashboardPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/register-student"
              element={
                <ProtectedRoute isAuthenticated={isAuthenticated}>
                  <RegisterStudentPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/attendance"
              element={
                <ProtectedRoute isAuthenticated={isAuthenticated}>
                  <AttendancePage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/records"
              element={
                <ProtectedRoute isAuthenticated={isAuthenticated}>
                  <RecordsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/sms-alerts"
              element={
                <ProtectedRoute isAuthenticated={isAuthenticated}>
                  <SMSAlertsPage />
                </ProtectedRoute>
              }
            />
            <Route path="/" element={<Navigate to={isAuthenticated ? "/dashboard" : "/login"} />} />
            <Route path="*" element={<Navigate to={isAuthenticated ? "/dashboard" : "/login"} />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import ProtectedRoute from './components/ProtectedRoute';
import Sidebar from './components/Sidebar';

// Pages
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import RegisterStudent from './pages/RegisterStudent';
import Attendance from './pages/Attendance';
import Records from './pages/Records';
import SMSAlerts from './pages/SMSAlerts';

import './App.css';

function App() {
  return (
    <Router>
      <Toaster position="top-right" />
      <Routes>
        {/* Public Route */}
        <Route path="/login" element={<Login />} />

        {/* Protected Routes */}
        <Route
          path="/*"
          element={
            <div className="app-container">
              <Sidebar />
              <div className="main-content">
                <Routes>
                  <Route path="/dashboard" element={<ProtectedRoute element={<Dashboard />} />} />
                  <Route path="/register-student" element={<ProtectedRoute element={<RegisterStudent />} />} />
                  <Route path="/attendance" element={<ProtectedRoute element={<Attendance />} />} />
                  <Route path="/records" element={<ProtectedRoute element={<Records />} />} />
                  <Route path="/sms-alerts" element={<ProtectedRoute element={<SMSAlerts />} />} />
                  <Route path="/" element={<Navigate to="/dashboard" replace />} />
                  <Route path="*" element={<Navigate to="/dashboard" replace />} />
                </Routes>
              </div>
            </div>
          }
        />
      </Routes>
    </Router>
  );
}

export default App;
